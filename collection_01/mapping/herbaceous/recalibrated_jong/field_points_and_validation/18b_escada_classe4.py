"""Exploratório. Escada do 18_escada_hls.py em bases que aceitam pontos na classe 4 do MapBiomas (formação savânica).
Pergunta: os pontos de campo que o MapBiomas chama de savana (classe 4) ajudam a predição de herbáceas?
  D1: f_principal_BR_savana (pureza_c4 >= 8/9), com Caatinga
  D2: classe 4 só conta se a fonte declara fisionomia de campo (campo limpo/sujo/rupestre, open savanna, parque, graminosa...)
      -> saem a caatinga arbustivo-arbórea e o "cerrado ralo"
  D3: D1 sem Caatinga
Sensor como a base B (HLS >= 2013; Landsat-Roy antes ou sem cena HLS). Mesmas funções do 18 (importadas, sem cópia de lógica).
Saídas: 03_saidas/18b_*.csv, 18_obs_prev_D*.png, 18_barras_D*.png, 18_calor_D*.png
"""
import os, re, importlib.util, numpy as np, pandas as pd
import selecao_fontes as SF
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py')); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
plt, matplotlib = m.plt, m.matplotlib
R, S, DR = m.R, m.S, m.DR

U = SF.ler(os.path.join(DR, '14_base_auditoria.csv'))
GA = m.GA
U['conf'] = U.uid.map(GA.groupby('uid').conf.agg(lambda s: max(s, key=lambda c: m.ordem.get(c, 1))))
U['bage'] = U.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))
U = U[U.f_principal_BR_savana].copy()
C = SF.ler(os.path.join(R, '01_dados', 'candidatos', '_CONSOLIDADO.csv'))
C['sid'] = C.fonte_codigo + ':' + C.lat.round(4).astype(str) + ':' + C.lon.round(4).astype(str)
fc = C.groupby('sid').fisionomia.agg(lambda x: '|'.join(sorted(set(x.dropna().astype(str)))))
U['fis_txt'] = U.fis.fillna('').astype(str) + '|' + U.sitio_id.map(fc).fillna('').astype(str)
CAMPO = re.compile(r'campo|open savanna|savana aberta|parque|graminosa|pastagem nativa|estepe', re.I)
NAO = re.compile(r'caatinga|cerrado ralo|cerrado s\.?s|cerrado sensu|arbust|arbór', re.I)
U['fis_campo'] = U.fis_txt.apply(lambda t: bool(CAMPO.search(t)) and not NAO.search(t))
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
B = m.prep(pd.DataFrame(rows))
B['maior_fonte'] = False
D1 = B
D2 = B[B.f_principal_BR.astype(bool) | B.fis_campo.astype(bool)]
D3 = B[B.bioma != 'Caatinga']
BASES = [('D1', 'D1 classe 4 com Caatinga', D1), ('D2', 'D2 classe 4 só se fonte diz campo', D2), ('D3', 'D3 classe 4 sem Caatinga', D3)]

def graficos(suf, rot, d, P, PT, MT, BT):
    cores = {'Amazônia': '#1b9e77', 'Cerrado': '#d95f02', 'Mata Atlântica': '#7570b3', 'Pampa': '#e7298a', 'Pantanal': '#66a61e', 'Caatinga': '#b8860b'}
    MAIN = ['N0', '1 E0 fiel', '2a Brasil: nível', '2b Brasil: a+β·E0', '2c Brasil: 4 coef', '3a bioma: intercepto', '3b bioma: a+β·E0 (pp)', '3c bioma: 4 coef (pp)',
            '4 melhor 1-2 índices (aninhado)', '4 ridge tudo+bioma (aninhado)', '4 ndvi+bioma', '4 NH nível bioma pooling']
    y = np.exp(d.y.values) / 1000; lim = max(y.max(), 1) * 1.1
    fig, ax = plt.subplots(3, 4, figsize=(16, 12)); ax = ax.ravel()
    for i, k in enumerate(MAIN):
        p = PT[k]; a_ = ax[i]
        for b in d.bioma.unique():
            q = (d.bioma == b).values; a_.scatter(y[q], np.clip(p[q], 0, lim * 1.5), s=22, c=cores.get(b, 'grey'), label=b, alpha=.8, edgecolor='k', lw=.3)
        a_.plot([0, lim], [0, lim], 'k--', lw=.8); a_.set_xlim(0, lim); a_.set_ylim(0, lim)
        r = MT[MT.degrau == k].iloc[0]
        a_.set_title(f'{k}\nfator ×{r.fator_unid:.2f} | razão vs N0 {r.razao_N0:.2f}', fontsize=9)
        a_.set_xlabel('observado (t MS/ha)', fontsize=8); a_.set_ylabel('previsto LOGO (t MS/ha)', fontsize=8)
        nf = int((p > lim).sum())
        if nf: a_.text(.02, .92, f'{nf} ponto(s) acima do eixo', transform=a_.transAxes, fontsize=7)
    ax[0].legend(fontsize=7, loc='lower right')
    fig.suptitle(f'Observado × previsto (LOGO 150 km) — {rot}. Eixos lineares, t MS/ha (C = 0,47 × MS)', fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(S, f'18_obs_prev_{suf}.png'), dpi=130); plt.close(fig)
    q = MT.set_index('degrau').loc[m.ORDEM]; XM = 3.0
    fig, a_ = plt.subplots(figsize=(11, 7)); yy = np.arange(len(q))[::-1]; rz = q.razao_N0.clip(upper=XM)
    a_.barh(yy, rz, color=['grey' if k == 'N0' else '#3182bd' if k[0] in '123' else '#9ecae1' for k in q.index])
    lo, hi = q.ic_lo.fillna(q.razao_N0).clip(upper=XM), q.ic_hi.fillna(q.razao_N0).clip(upper=XM)
    a_.errorbar(rz, yy, xerr=[(rz - lo).clip(lower=0), (hi - rz).clip(lower=0)], fmt='none', ecolor='k', capsize=3)
    a_.axvline(1, color='r', ls='--'); a_.set_yticks(yy); a_.set_yticklabels(q.index, fontsize=8); a_.set_xlim(0, XM + 0.6)
    for i_, (k, r) in enumerate(q.iterrows()):
        a_.text(min(max(hi.iloc[i_], rz.iloc[i_]), XM) + 0.03, yy[i_], f'×{r.fator_unid:.2f}' + (f'  (razão {r.razao_N0:.2f}, barra cortada)' if r.razao_N0 > XM else ''), va='center', fontsize=7)
    a_.set_xlabel('razão do fator típico de erro vs N0 (mediana do bioma); <1 = melhor. Barras = IC 95% bootstrap de grupos. Rótulo = fator típico')
    a_.set_title(f'Escada — {rot} ({int(q.n.iloc[0])} unidades, {int(q.grupos.iloc[0])} grupos de 150 km). Linha vermelha = N0')
    fig.tight_layout(); fig.savefig(os.path.join(S, f'18_barras_{suf}.png'), dpi=130); plt.close(fig)
    h = BT.pivot_table(index='degrau', columns='bioma', values='razao_N0').loc[m.ORDEM]; ng = BT.groupby('bioma').grupos.first()
    fig, a_ = plt.subplots(figsize=(10, 9))
    im = a_.imshow(np.log(h.values), cmap='RdBu_r', vmin=-np.log(4), vmax=np.log(4), aspect='auto')
    a_.set_xticks(range(h.shape[1])); a_.set_xticklabels([f'{c}\n({ng[c]} grupo{"s" if ng[c] > 1 else ""})' for c in h.columns], fontsize=8)
    a_.set_yticks(range(h.shape[0])); a_.set_yticklabels(h.index, fontsize=8)
    for i_ in range(h.shape[0]):
        for j_ in range(h.shape[1]):
            v = h.values[i_, j_]
            if v == v: a_.text(j_, i_, f'{v:.2f}', ha='center', va='center', fontsize=7, color='w' if abs(np.log(v)) > 0.9 else 'k')
    cb = fig.colorbar(im, ticks=np.log([0.25, 0.5, 1, 2, 4])); cb.ax.set_yticklabels(['0,25', '0,5', '1', '2', '4'])
    a_.set_title(f'Razão do fator de erro vs N0 por bioma (azul = melhor) — {rot}', fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(S, f'18_calor_{suf}.png'), dpi=130); plt.close(fig)

if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    MET, BIO, EST, CO, COMP = [], [], [], [], []
    for suf, rot, d in BASES:
        d = d.reset_index(drop=True)
        COMP.append(d.groupby('bioma').agg(n=('y', 'size'), grupos=('g150', 'nunique'), sitios=('sitio_id', 'nunique'),
                                           classe4=('f_principal_BR', lambda s: int((~s.astype(bool)).sum()))).reset_index().assign(base=rot, grupos_total=d.g150.nunique()))
        P, PT, inf = m.logo(d)
        mt = pd.DataFrame(m.metricas(d, P, rot, nboot=2000)); bt = pd.DataFrame(m.por_bioma(d, P, rot))
        MET.append(mt); BIO.append(bt); EST += m.estoque(d, PT, rot)
        Mm = m.degraus(d, 'g150')
        for k in ['3b bioma: a+β·E0 (pp)', '3a bioma: intercepto', 'N0', '4 NH nível bioma pooling']:
            f, t, ex = Mm[k]; sm = float(np.mean(np.exp(d.y.values - f(d))))
            for row in t: CO.append(dict(base=rot, degrau=k, escolha=ex, duan=sm, fator_C=m.FC, **row))
        graficos(suf, rot, d, P, PT, mt, bt); print('ok', rot)
    # referência: base B principal (sem classe 4) para comparar coeficientes 3b
    Bp = m.Bb.reset_index(drop=True); f, t, ex = m.degraus(Bp, 'g150')['3b bioma: a+β·E0 (pp)']
    for row in t: CO.append(dict(base='B principal (sem classe 4)', degrau='3b bioma: a+β·E0 (pp)', escolha=ex, duan=float(np.mean(np.exp(Bp.y.values - f(Bp)))), fator_C=m.FC, **row))
    MT = pd.concat(MET); BT = pd.concat(BIO); CT = pd.DataFrame(CO).dropna(axis=1, how='all'); CP = pd.concat(COMP)
    MT.to_csv(os.path.join(S, '18b_escada_metricas.csv'), index=False); BT.to_csv(os.path.join(S, '18b_escada_por_bioma.csv'), index=False)
    pd.DataFrame(EST).to_csv(os.path.join(S, '18b_estoque.csv'), index=False); CT.to_csv(os.path.join(S, '18b_coeficientes.csv'), index=False)
    CP.to_csv(os.path.join(S, '18b_composicao.csv'), index=False)
    print(CP.to_string(index=False))
    MT['ic'] = MT.ic_lo.round(2).astype(str) + '–' + MT.ic_hi.round(2).astype(str)
    print(MT[['base', 'degrau', 'n', 'grupos', 'fator_unid', 'fator_grupo', 'vies_prev_menos_obs', 'razao_N0', 'ic', 'grupos_melhor_N0', 'p_perm_N0', 'razao_anterior', 'grupos_melhor_ant', 'p_perm_ant']].round(3).to_string(index=False))
    for rot in BT.base.unique():
        print('==', rot); print(BT[BT.base == rot].pivot_table(index='degrau', columns='bioma', values='razao_N0').loc[m.ORDEM].round(2).to_string())
    print(CT[CT.degrau.str.startswith('3b')][['base', 'bioma', 'escolha', 'duan', 'intercepto', 'b_lnE0']].round(3).to_string(index=False))
    E = pd.DataFrame(EST); print(E[E.previsao.str.match(r'^(N0|1 |3b|4 NH|4 ridge)')][['base', 'previsao', 'obs_media_tMS', 'prev_media_tMS', 'vies_total_pct']].round(2).to_string(index=False))
