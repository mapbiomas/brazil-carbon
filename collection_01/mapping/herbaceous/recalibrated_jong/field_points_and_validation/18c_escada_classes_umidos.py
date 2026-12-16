"""Exploratório. Escada (funções do 18) em bases com pureza recalculada pela Col. 11 (classes_3x3_unidades.csv, denominador n_tot)
e COM campos úmidos/alagáveis (a predição precisa cobrir campo úmido).
Classes que contam como campo na janela 3×3:
  sempre: 11, 12, 50, 4
  15 pastagem: sempre no Pantanal; fora dele só se a fonte declara campo nativo
  33 água: só se a unidade é úmida/alagável (flag umido ou fisionomia declarada)
  3 floresta: nunca
Bases: E (BR, sem filtro de úmido) ; E sem Caatinga ; E só úmidos (estrato próprio?) ; E sem úmidos (comparação)
Saídas: 03_saidas/18c_*.csv, 18_obs_prev_E*.png, 18_barras_E*.png, 18_calor_E*.png
"""
import os, re, importlib.util, numpy as np, pandas as pd
import selecao_fontes as SF
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18b', os.path.join(D, '18b_escada_classe4.py')); mb = importlib.util.module_from_spec(spec); spec.loader.exec_module(mb)
m = mb.m; S, DR = m.S, m.DR

U = SF.ler(os.path.join(DR, '14_base_auditoria.csv'))
U = U[U.pais == 'BR'].copy()
U['conf'] = U.uid.map(m.GA.groupby('uid').conf.agg(lambda s: max(s, key=lambda c: m.ordem.get(c, 1))))
U['bage'] = U.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))
U['fis_txt'] = U.fis.fillna('').astype(str) + '|' + U.sitio_id.map(mb.fc).fillna('').astype(str)
U['fis_campo'] = U.fis_txt.apply(lambda t: bool(mb.CAMPO.search(t)) and not mb.NAO.search(t))
UMI = re.compile(r'úmid|umid|alag|inund|várzea|varzea|hidróf|hidrof|turfo|brejo|banhado|floodplain|macróf|vereda', re.I)
U['umido_any'] = (U.umido == 1) | U.fis_txt.str.contains(UMI)
K = SF.ler(os.path.join(DR, 'classes_3x3_unidades.csv'))
for c in ['n_c11', 'n_c12', 'n_c50', 'n_c4', 'n_c15', 'n_c33', 'n_c3']:
    if c not in K: K[c] = 0
U = U.merge(K, on='uid', how='left')
pant = U.bioma == 'Pantanal'
num = U.n_c11 + U.n_c12 + U.n_c50 + U.n_c4 + U.n_c15 * (pant | U.fis_campo) + U.n_c33 * U.umido_any
U['pureza_E'] = np.where(U.n_tot > 0, num / U.n_tot, np.nan)
U['pureza_11'] = np.where(U.n_tot > 0, (U.n_c11 + U.n_c12 + U.n_c50) / U.n_tot, np.nan)
U = U[U.pureza_E >= 8 / 9 - 1e-9].copy()
U = U.drop(columns=[c for c in ['bio_jong', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'ln_jong', 'ndti'] if c in U])

uh, ul = m.anexa(U, m.HLS), m.anexa(U, m.LS)
uh, ul = uh.set_index('uid'), ul.set_index('uid')
rows = []
for uid, r in ul.iterrows():
    if r.ano >= 2013 and uid in uh.index and uh.loc[uid, 'ok']:
        q = uh.loc[uid].copy(); q['sensor'] = 'HLS'
    elif r.ok:
        q = r.copy(); q['sensor'] = 'Landsat-Roy' if r.ano < 2013 else 'Landsat-Roy (sem HLS no mês)'
    else: continue
    q['uid'] = uid; rows.append(q)
E = m.prep(pd.DataFrame(rows)); E['maior_fonte'] = False
E['umido_any'] = E.umido_any.astype(bool)
BASES = [('E', 'E Col.11 +4 +15 +33úmido, com úmidos', E), ('E_semCaat', 'E sem Caatinga', E[E.bioma != 'Caatinga']),
         ('E_umidos', 'E só úmidos/alagáveis', E[E.umido_any]), ('E_secos', 'E sem úmidos (comparação)', E[~E.umido_any])]

if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    # registro das unidades úmidas (todas as BR da 14_base, antes da pureza)
    T = SF.ler(os.path.join(DR, '14_base_auditoria.csv')).merge(K, on='uid', how='left')
    T = T[T.pais == 'BR']
    print('unidades BR com umido=1 na 14_base:', int((T.umido == 1).sum()), '| com água (n_c33>0):', int(((T.umido == 1) & (T.n_c33 > 0)).sum()))
    print('Composição E:'); print(E.groupby(['bioma', 'umido_any']).agg(n=('y', 'size'), grupos=('g150', 'nunique'), sitios=('sitio_id', 'nunique'),
                                                                      med_tMS=('y', lambda v: np.exp(np.median(v)) / 1000)).round(2).to_string())
    print('grupos E:', E.g150.nunique(), '| sensores:', E.sensor.value_counts().to_dict())
    MET, BIO, EST, CO, COMP = [], [], [], [], []
    for suf, rot, d in BASES:
        d = d.reset_index(drop=True)
        COMP.append(d.groupby(['bioma', 'umido_any']).agg(n=('y', 'size'), grupos=('g150', 'nunique'), sitios=('sitio_id', 'nunique')).reset_index().assign(base=rot, grupos_total=d.g150.nunique()))
        if d.g150.nunique() < 4:
            print('pula escada (menos de 4 grupos):', rot, len(d), d.g150.nunique()); continue
        P, PT, inf = m.logo(d)
        mt = pd.DataFrame(m.metricas(d, P, rot, nboot=2000)); bt = pd.DataFrame(m.por_bioma(d, P, rot))
        MET.append(mt); BIO.append(bt); EST += m.estoque(d, PT, rot)
        Mm = m.degraus(d, 'g150')
        for k in ['3b bioma: a+β·E0 (pp)', 'N0', '4 NH nível bioma pooling', '4 ndti+bioma']:
            f, t, ex = Mm[k]; sm = float(np.mean(np.exp(d.y.values - f(d))))
            for row in t: CO.append(dict(base=rot, degrau=k, escolha=ex, duan=sm, fator_C=m.FC, **row))
        mb.graficos(suf, rot, d, P, PT, mt, bt); print('ok', rot, len(d), d.g150.nunique())
    MT = pd.concat(MET); BT = pd.concat(BIO); CT = pd.DataFrame(CO).dropna(axis=1, how='all'); CP = pd.concat(COMP)
    MT.to_csv(os.path.join(S, '18c_escada_metricas.csv'), index=False); BT.to_csv(os.path.join(S, '18c_escada_por_bioma.csv'), index=False)
    pd.DataFrame(EST).to_csv(os.path.join(S, '18c_estoque.csv'), index=False); CT.to_csv(os.path.join(S, '18c_coeficientes.csv'), index=False)
    CP.to_csv(os.path.join(S, '18c_composicao.csv'), index=False)
    MT['ic'] = MT.ic_lo.round(2).astype(str) + '–' + MT.ic_hi.round(2).astype(str)
    print(MT[['base', 'degrau', 'n', 'grupos', 'fator_unid', 'vies_prev_menos_obs', 'razao_N0', 'ic', 'grupos_melhor_N0', 'p_perm_N0']].round(3).to_string(index=False))
    for rot in BT.base.unique():
        print('==', rot); print(BT[BT.base == rot].pivot_table(index='degrau', columns='bioma', values='razao_N0').loc[m.ORDEM].round(2).to_string())
    print(CT[CT.degrau.str.startswith('3b')][['base', 'bioma', 'escolha', 'duan', 'intercepto', 'b_lnE0']].round(3).to_string(index=False))
    Es = pd.DataFrame(EST); print(Es[Es.previsao.str.match(r'^(N0|1 |3b|4 NH)')][['base', 'previsao', 'obs_media_tMS', 'prev_media_tMS', 'vies_total_pct']].round(2).to_string(index=False))
    # úmidos × secos dentro de E: mesmo bioma, nível e resíduo da 3b ajustada em E
    d = E.reset_index(drop=True); P, PT, _ = m.logo(d)
    r = d.assign(res_N0=d.y - P['N0'], res_3b=d.y - P['3b bioma: a+β·E0 (pp)'], res_E0=d.y - d.lnE0)
    print(r.groupby(['bioma', 'umido_any'])[['res_N0', 'res_3b', 'res_E0']].agg(['mean', 'size']).round(2).to_string())
