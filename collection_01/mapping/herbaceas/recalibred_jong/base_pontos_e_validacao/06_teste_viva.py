"""Diagnóstico pré-registrado (adendo do PRE_REGISTRO): E0 contra biomassa VIVA em vez do total em pé.
Unidade: mediana por sitio_id × ano × mes das medições que passaram o funil (unidades.csv define grupos g).
Saída: 03_saidas/teste_viva.csv
"""
import os, json, re, numpy as np, pandas as pd
from scipy import stats

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
s = open(os.path.join(R, '01_dados', 'restrito', 'dados.js'), encoding='utf-8').read()
js = json.loads(re.search(r'window\.PC\s*=\s*(\{.*\})\s*;?\s*$', s, re.S).group(1))
B = pd.DataFrame(js['pontos'], columns=js['campos'])
H = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_hls_599.csv'))[['uid', 'bio_hls_roy', 'janela']]
L = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_mensal_599.csv'))[['uid', 'bio_eliana', 'janela', 'pureza', 'pureza_c4']]
U = pd.read_csv(os.path.join(R, '03_saidas', 'unidades.csv'))[['sitio_id', 'ano', 'mes', 'g', 'bioma']]

M = (B.rename(columns={'id': 'uid'})[['uid', 'sitio_id', 'ano', 'mes', 'bio', 'viva']]
     .merge(L.rename(columns={'janela': 'jl'}), on='uid').merge(H.rename(columns={'janela': 'jh'}), on='uid', how='left'))
M = M[M.viva.notna() & (M.viva > 0) & (M.jl == 0)]
G = M.groupby(['sitio_id', 'ano', 'mes'], as_index=False).agg(
    viva=('viva', 'median'), bio=('bio', 'median'), bio_eliana=('bio_eliana', 'median'),
    bio_hls_roy=('bio_hls_roy', 'median'), pureza=('pureza', 'median'), pureza_c4=('pureza_c4', 'median'))
d0 = G.merge(U, on=['sitio_id', 'ano', 'mes'])          # só unidades que passaram o funil


def roda(d, alvo, rot):
    d = d.reset_index(drop=True); y = np.log(d[alvo].values * 1000)
    o = np.full(len(d), np.nan)
    for g in d.g.unique():
        te = (d.g == g).values; tr = d[~te]; ytr = y[~te]
        mu = pd.Series(ytr).groupby(tr.bioma.values).median()
        o[te] = [mu.get(b, np.median(ytr)) for b in d.bioma[te]]
    out = []
    for k, p in {'E0-Landsat original': np.log(d.bio_eliana.values), 'E0-HLS (Roy)': np.log(d.bio_hls_roy.values),
                 'N0 mediana do bioma': o}.items():
        for bm in ['todos'] + sorted(d.bioma.unique()):
            m = np.isfinite(p) & ((d.bioma == bm).values if bm != 'todos' else True)
            if m.sum() < 3: continue
            e = y[m] - p[m]
            out.append(dict(filtro=rot, alvo=alvo, modelo=k, bioma=bm, n=int(m.sum()), grupos=d.g[m].nunique(),
                            razao_obs_prev=round(np.exp(np.median(e)), 2),
                            fator_tipico=round(np.exp(np.sqrt((e ** 2).mean())), 2),
                            spearman=round(stats.spearmanr(y[m], p[m]).correlation, 2) if np.ptp(p[m]) > 0 else np.nan))
    return out


res = []
for sub, rot in [(d0[d0.pureza >= 8 / 9 - 1e-9], 'principal: pureza>=8/9'), (d0[d0.pureza_c4 >= 8 / 9 - 1e-9], 'sens.: incl. savana')]:
    for alvo in ['viva', 'bio']:
        res += roda(sub, alvo, rot)
T = pd.DataFrame(res); T.to_csv(os.path.join(R, '03_saidas', 'teste_viva.csv'), index=False)
pd.set_option('display.width', 220); print(T.to_string(index=False))
print('unidades com viva:', len(d0), '| por bioma:', d0.bioma.value_counts().to_dict())
