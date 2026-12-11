"""Degrau 3 (PRE_REGISTRO): fogo como covariável de mapa. x = ln(1 + anos_sem_fogo) do MapBiomas Fogo col. 5.1.
F1: mediana do bioma + β·(x − x̄_bioma)   |   F2: Eliana + intercepto bioma + β·x (+Duan)   |   N0 mediana do bioma.
Saídas: 03_saidas/degrau3_fogo.csv, degrau3_coeficientes.csv
"""
import os, numpy as np, pandas as pd
from scipy import stats

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
U = pd.read_csv(os.path.join(R, '03_saidas', 'unidades.csv')); U['uid'] = ['U%03d' % i for i in range(len(U))]
X = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_mensal_86.csv'))
F = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'fogo_86.csv'))
d0 = U.merge(X[['uid', 'bio_eliana', 'n_cenas', 'janela', 'pureza', 'pureza_c4']], on='uid').merge(F[['uid', 'anos_sem_fogo', 'censurado']], on='uid')
d0['ln_campo'] = d0.ln + np.log(1000); d0['x'] = np.log1p(d0.anos_sem_fogo); d0['ln_eli'] = np.log(d0.bio_eliana)


def roda(d, rot):
    d = d.reset_index(drop=True); n = len(d)
    P = {k: np.full(n, np.nan) for k in ['N0 mediana bioma', 'F1 mediana bioma + fogo', 'F2 Eliana + intercepto bioma + fogo']}
    for g in d.g.unique():
        te = (d.g == g).values; tr = d[~te]; t = d[te]
        mb = tr.groupby('bioma').ln_campo.median(); glob = tr.ln_campo.median()
        xb = tr.groupby('bioma').x.mean()
        n0 = np.array([mb.get(b, glob) for b in t.bioma])
        r = tr.ln_campo - tr.bioma.map(mb); xc = tr.x - tr.bioma.map(xb)
        beta = np.polyfit(xc, r, 1)[0] if xc.std() > 0 else 0.0
        f1 = n0 + beta * (t.x.values - np.array([xb.get(b, tr.x.mean()) for b in t.bioma]))
        bios = sorted(tr.bioma.unique())
        A = np.column_stack([tr.ln_eli.values, tr.x.values] + [(tr.bioma == b).astype(float).values for b in bios])
        y = tr.ln_campo.values - tr.ln_eli.values                     # Eliana fixa com coeficiente 1 (offset)
        coef, *_ = np.linalg.lstsq(A[:, 1:], y, rcond=None)
        res = y - A[:, 1:] @ coef; duan = np.log(np.mean(np.exp(res)))
        ib = dict(zip(bios, coef[1:])); b2 = coef[0]
        f2 = t.ln_eli.values + b2 * t.x.values + np.array([ib.get(b, np.mean(coef[1:])) for b in t.bioma]) + duan
        P['N0 mediana bioma'][te] = n0; P['F1 mediana bioma + fogo'][te] = f1; P['F2 Eliana + intercepto bioma + fogo'][te] = f2
    out = []
    for k, p in P.items():
        for bm in ['todos'] + sorted(d.bioma.unique()):
            m = np.isfinite(p) & ((d.bioma == bm).values if bm != 'todos' else True)
            if m.sum() < 3: continue
            e = d.ln_campo.values[m] - p[m]
            out.append(dict(filtro=rot, modelo=k, bioma=bm, n=int(m.sum()), grupos=d.g[m].nunique(),
                            vies_ln=round(e.mean(), 2), fator_tipico=round(np.exp(np.sqrt((e ** 2).mean())), 2),
                            spearman=round(stats.spearmanr(d.ln_campo.values[m], p[m]).correlation, 2) if np.ptp(p[m]) > 0 else np.nan))
    r = d.ln_campo - d.groupby('bioma').ln_campo.transform('median'); xc = d.x - d.groupby('bioma').x.transform('mean')
    coef = dict(filtro=rot, n=len(d), beta_F1_todos=round(np.polyfit(xc, r, 1)[0], 3),
                spearman_residuo_x=round(stats.spearmanr(r, d.x).correlation, 2))
    return pd.DataFrame(out), coef


base = d0[(d0.janela == 0) & (d0.n_cenas >= 1)]
res, cf = [], []
for sub, rot in [(base[base.pureza >= 8 / 9 - 1e-9], 'principal: mês exato, pureza>=8/9'),
                 (base[base.pureza_c4 >= 8 / 9 - 1e-9], 'sens.: pureza incluindo savana'),
                 (base[(base.pureza_c4 >= 8 / 9 - 1e-9) & (base.censurado == 0)], 'sens.: incl. savana, sem censurados')]:
    a, c = roda(sub, rot); res.append(a); cf.append(c)
A = pd.concat(res); A.to_csv(os.path.join(R, '03_saidas', 'degrau3_fogo.csv'), index=False)
C = pd.DataFrame(cf); C.to_csv(os.path.join(R, '03_saidas', 'degrau3_coeficientes.csv'), index=False)
pd.set_option('display.width', 220); print(A.to_string(index=False)); print(); print(C.to_string(index=False))
