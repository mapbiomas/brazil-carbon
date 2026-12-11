"""[09/12/2026] Os pontos de fora melhoram a predição? (sem export)
Grupos de 150 km calculados sobre os sítios da V4 (superconjunto), iguais para todas as variantes.
LOGO: para cada grupo, treina a variante sem o grupo e prevê as unidades do grupo.
Teste A (justo): erro só nas 65 unidades da V0 (mesmo conjunto de teste para todas as variantes).
Teste B: erro em todas as unidades da própria variante (inclui os novos pontos).
Saídas: 03_saidas/27_teste_A.csv, 27_teste_B.csv, 27_por_bioma.csv
"""
import os, importlib.util, numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
B = pd.read_csv(os.path.join(DR, '27_base_ampliada.csv'))
B = B[B.V4 | B.V0].reset_index(drop=True)
sit = B.groupby('sitio_id')[['lat', 'lon']].median()
la, lo = np.radians(sit.lat.values), np.radians(sit.lon.values); dd = []
for i in range(len(sit)):
    for j in range(i + 1, len(sit)):
        a = np.sin((la[j] - la[i]) / 2) ** 2 + np.cos(la[i]) * np.cos(la[j]) * np.sin((lo[j] - lo[i]) / 2) ** 2
        dd.append(2 * 6371 * np.arcsin(np.sqrt(a)))
B['g150'] = B.sitio_id.map(pd.Series(fcluster(linkage(np.array(dd), 'single'), 150, 'distance'), index=sit.index))
B = m.prep(B)
MOD = ['N0', '1 E0 fiel', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma', '4 ndti+bioma', '4 ridge tudo+bioma (aninhado)', '4 NH nível bioma pooling']
VS = ['V0', 'V1', 'V2', 'V3', 'V4']
PRED = {v: {k: np.full(len(B), np.nan) for k in MOD} for v in VS}
for g in sorted(B.g150.unique()):
    te = (B.g150 == g).values
    for v in VS:
        tr = B[(~te) & B[v].values]
        if tr.g150.nunique() < 3: continue
        Mm = m.degraus(tr, 'g150')
        for k in MOD:
            if k in Mm: PRED[v][k][te] = Mm[k][0](B[te])
    print('grupo', g, 'ok', flush=True)
ftf = lambda e: float(np.exp(np.sqrt(np.mean(np.square(e)))))
rng = np.random.default_rng(20261209)
def bloco(mask, rot):
    y, gg = B.y.values[mask], B.g150.values[mask]; ug = np.unique(gg); out = []
    ref = PRED['V0']['N0'][mask]
    for v in VS:
        for k in MOD:
            p = PRED[v][k][mask]
            if np.isnan(p).any(): continue
            e, e0 = y - p, y - ref
            bs = []
            for _ in range(2000):
                s = rng.choice(ug, len(ug)); ii = np.concatenate([np.where(gg == u)[0] for u in s])
                bs.append(ftf(e[ii]) / ftf(e0[ii]))
            out.append(dict(teste=rot, variante=v, modelo=k, n=int(mask.sum()), grupos=len(ug), fator=ftf(e),
                            razao_vs_N0_V0=ftf(e) / ftf(e0), ic_lo=np.percentile(bs, 2.5), ic_hi=np.percentile(bs, 97.5),
                            vies=float(np.mean(-e))))
    return pd.DataFrame(out)
A = bloco(B.V0.values, 'A: 65 unidades da V0')
A.to_csv(os.path.join(S, '27_teste_A.csv'), index=False)
TB = pd.concat([bloco(B[v].values, f'B: unidades da {v}').query('variante == @v') for v in VS])
TB.to_csv(os.path.join(S, '27_teste_B.csv'), index=False)
bio = []
for v in VS:
    for b, q in B[B[v]].groupby('bioma'):
        ii = q.index.values
        for k in ['N0', '1 E0 fiel', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma']:
            e = B.y.values[ii] - PRED[v][k][ii]
            if np.isnan(e).any(): continue
            bio.append(dict(variante=v, bioma=b, modelo=k, n=len(ii), grupos=q.g150.nunique(), fator=ftf(e), vies=float(np.mean(-e))))
pd.DataFrame(bio).to_csv(os.path.join(S, '27_por_bioma.csv'), index=False)
pd.set_option('display.width', 250)
for T in (A, TB):
    T['ic'] = T.ic_lo.round(2).astype(str) + '–' + T.ic_hi.round(2).astype(str)
    print(T.pivot_table(index='modelo', columns='variante', values='fator').round(2).to_string())
    print(T[['teste', 'variante', 'modelo', 'n', 'grupos', 'fator', 'razao_vs_N0_V0', 'ic']].round(3).to_string(index=False))
