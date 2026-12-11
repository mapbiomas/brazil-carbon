"""[08/12/2026] Escada e coeficientes só com pontos em classes campestres nativas (Col. 11).
Decisão do usuário: a regressão não inclui classes que não sejam campestres nativas.
Base F = unidades da base E (18c) com pureza (11 + 12 + 50) / n_tot >= 8/9 na janela 3x3.
  Classe 4 (savânica), 15 (pastagem) e 33 (água) não contam como campo.
  Classe 29 (afloramento) não aparece nas janelas dos pontos; entra só na máscara e é zerada na integração.
Saídas: 03_saidas/18d_escada_metricas.csv, 18d_escada_por_bioma.csv, 18d_coeficientes.csv, 18d_composicao.csv
"""
import os, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18c', os.path.join(D, '18c_escada_classes_umidos.py'))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
m, S = mc.m, mc.S

p11 = mc.U.set_index('uid').pureza_11
E = mc.E.copy(); E['pureza_11'] = E.uid.map(p11)
F = E[E.pureza_11 >= 8 / 9 - 1e-9].reset_index(drop=True)
BASES = [('F', 'F nativas (11/12/50)', F), ('F_secos', 'F sem úmidos', F[~F.umido_any].reset_index(drop=True))]
DEG = ['N0', '1 E0 fiel', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma', '4 ndti+bioma', '4 NH nível bioma pooling']

if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    print('E:', len(E), 'unid.,', E.g150.nunique(), 'grupos  ->  F:', len(F), 'unid.,', F.g150.nunique(), 'grupos')
    MET, BIO, CO, COMP = [], [], [], []
    for suf, rot, d in BASES:
        COMP.append(d.groupby(['bioma', 'umido_any']).agg(n=('y', 'size'), grupos=('g150', 'nunique')).reset_index().assign(base=rot))
        if d.g150.nunique() < 4:
            print('pula (menos de 4 grupos):', rot); continue
        P, PT, inf = m.logo(d)
        MET.append(pd.DataFrame(m.metricas(d, P, rot, nboot=2000))); BIO.append(pd.DataFrame(m.por_bioma(d, P, rot)))
        Mm = m.degraus(d, 'g150')
        for k in DEG:
            f, t, ex = Mm[k]; sm = float(np.mean(np.exp(d.y.values - f(d))))
            for row in t: CO.append(dict(base=rot, degrau=k, escolha=ex, duan=sm, fator_C=m.FC, **row))
    MT, BT, CT, CP = pd.concat(MET), pd.concat(BIO), pd.DataFrame(CO).dropna(axis=1, how='all'), pd.concat(COMP)
    MT.to_csv(os.path.join(S, '18d_escada_metricas.csv'), index=False); BT.to_csv(os.path.join(S, '18d_escada_por_bioma.csv'), index=False)
    CT.to_csv(os.path.join(S, '18d_coeficientes.csv'), index=False); CP.to_csv(os.path.join(S, '18d_composicao.csv'), index=False)
    print(CP.to_string(index=False))
    MT['ic'] = MT.ic_lo.round(2).astype(str) + '–' + MT.ic_hi.round(2).astype(str)
    print(MT[MT.degrau.isin(DEG)][['base', 'degrau', 'n', 'grupos', 'fator_unid', 'razao_N0', 'ic', 'grupos_melhor_N0']].round(3).to_string(index=False))
    for rot in BT.base.unique():
        print('==', rot); print(BT[(BT.base == rot) & BT.degrau.isin(DEG)].pivot_table(index='degrau', columns='bioma', values='razao_N0').round(2).to_string())
    print(CT[CT.degrau.isin(['3b bioma: a+β·E0 (pp)', '4 ndvi+bioma'])].round(3).to_string(index=False))
