"""Avaliação da equação da Eliana com HLS (E0-HLS) — sem recalibração.
1) Ponte: HLS (Roy e cru) × Landsat original nos mesmos pontos e meses (ambos com cena no mês exato).
2) Campo: E0-HLS e E0-Landsat × observado, contra o nulo (mediana/média do bioma, validação deixando grupo de 150 km de fora),
   na mesma unidade pixel-mês (unidades.csv), só anos >= 2013.
3) Tabela ponto a ponto para a reunião.
Saídas em 03_saidas/: hls_ponte.csv, hls_avaliacao.csv, hls_ponto_a_ponto.csv
"""
import os, numpy as np, pandas as pd
from scipy import stats

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
H = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_hls_599.csv'))
L = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_mensal_599.csv'))
U = pd.read_csv(os.path.join(R, '03_saidas', 'unidades.csv'))
U['uid'] = ['U%03d' % i for i in range(len(U))]
X86 = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_mensal_86.csv'))
pd.set_option('display.width', 220)

# ---------- 1) ponte ----------
p = H[['uid', 'bioma', 'bio_hls_roy', 'bio_hls_raw', 'janela', 'n_l30', 'n_s30']].merge(
    L[['uid', 'bio_eliana', 'janela']].rename(columns={'janela': 'janela_l'}), on='uid')
p = p[(p.janela == 0) & (p.janela_l == 0)].dropna(subset=['bio_hls_roy', 'bio_eliana'])
linhas = []
for bm in ['todos'] + sorted(p.bioma.unique()):
    q = p if bm == 'todos' else p[p.bioma == bm]
    if len(q) < 3: continue
    for v in ['bio_hls_roy', 'bio_hls_raw']:
        dl = np.log(q[v]) - np.log(q.bio_eliana)
        linhas.append(dict(bioma=bm, variante=v, n=len(q), razao_mediana_hls_landsat=round(np.exp(dl.median()), 2),
                           r_ln=round(np.corrcoef(np.log(q[v]), np.log(q.bio_eliana))[0, 1], 2),
                           dif_ln_dp=round(dl.std(), 2)))
PONTE = pd.DataFrame(linhas)
PONTE.to_csv(os.path.join(R, '03_saidas', 'hls_ponte.csv'), index=False)
print('=== 1) PONTE HLS x Landsat original (mesmo ponto e mês) ==='); print(PONTE.to_string(index=False))

# ---------- 2) campo, unidade pixel-mês ----------
Pm = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'pontos_gee_599.csv')).rename(columns={'id': 'uid'})
Hs = H.merge(Pm[['uid']], on='uid')
Hs = Hs[Hs.janela == 0].groupby(['sitio_id', 'ano', 'mes'], as_index=False)[['bio_hls_roy', 'bio_hls_raw', 'n_l30', 'n_s30']].median()
d = U.merge(Hs, on=['sitio_id', 'ano', 'mes'], how='inner').merge(
    X86[['uid', 'bio_eliana', 'janela', 'pureza', 'pureza_c4']], on='uid', how='left')
d['ln_campo'] = d.ln + np.log(1000)


def avalia(d, rot):
    d = d.reset_index(drop=True)
    o = np.full(len(d), np.nan)
    for g in d.g.unique():
        te = (d.g == g).values; tr = d[~te]
        mu = tr.groupby('bioma').ln_campo.median()
        o[te] = [mu.get(b, tr.ln_campo.median()) for b in d.bioma[te]]
    P = {'E0-HLS (Roy)': np.log(d.bio_hls_roy).values, 'E0-HLS (cru)': np.log(d.bio_hls_raw).values,
         'E0-Landsat original': np.log(d.bio_eliana).values, 'N0 mediana do bioma': o}
    out = []
    for k, pr in P.items():
        for bm in ['todos'] + sorted(d.bioma.unique()):
            m = np.isfinite(pr) & ((d.bioma == bm).values if bm != 'todos' else True)
            if m.sum() < 3: continue
            e = d.ln_campo.values[m] - pr[m]
            out.append(dict(filtro=rot, modelo=k, bioma=bm, n=int(m.sum()), grupos=d.g[m].nunique(),
                            vies_ln=round(e.mean(), 2), razao_obs_prev=round(np.exp(np.median(e)), 2),
                            fator_tipico=round(np.exp(np.sqrt((e ** 2).mean())), 2),
                            spearman=round(stats.spearmanr(d.ln_campo.values[m], pr[m]).correlation, 2) if np.ptp(pr[m]) > 0 else np.nan))
    return pd.DataFrame(out), d.assign(prev_nulo=np.exp(o))


A1, d1 = avalia(d[d.pureza >= 8 / 9 - 1e-9], 'principal: mês exato, pureza>=8/9, ano>=2013')
A2, d2 = avalia(d[d.pureza_c4 >= 8 / 9 - 1e-9], 'sens.: pureza incluindo savana, ano>=2013')
A = pd.concat([A1, A2]); A.to_csv(os.path.join(R, '03_saidas', 'hls_avaliacao.csv'), index=False)
print('\n=== 2) CAMPO x E0 (sem recalibrar) vs nulo, grupo de 150 km fora ==='); print(A.to_string(index=False))

# ---------- 3) ponto a ponto ----------
T = d2.assign(campo_t_ha=np.exp(d2.ln).round(2), hls_roy_t_ha=(d2.bio_hls_roy / 1000).round(2),
              landsat_t_ha=(d2.bio_eliana / 1000).round(2), mediana_bioma_t_ha=(d2.prev_nulo / 1000).round(2))
T = T[['uid', 'sitio_id', 'bioma', 'fis', 'ano', 'mes', 'g', 'pureza', 'campo_t_ha', 'hls_roy_t_ha', 'landsat_t_ha', 'mediana_bioma_t_ha']]
T.to_csv(os.path.join(R, '03_saidas', 'hls_ponto_a_ponto.csv'), index=False)
print('\n=== 3) ponto a ponto (pureza incl. savana) — primeiras linhas ==='); print(T.head(15).to_string(index=False))
print('unidades >=2013 com HLS:', len(d), '| principal:', len(d1), '| savana:', len(d2))
