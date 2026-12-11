"""E3: ln B = a + b·red + c·swir1 + d·swir2, os 4 coeficientes ajustados com o Brasil (+ Duan).
Candidato registrado em PRE_REGISTRO_fase2_3.md antes de ver o resultado.
Mesma unidade, filtros e validação deixando um grupo de 150 km de fora do 03_recalibrar.py.
Compara com E0, E1 e N0 nos mesmos pixel-mês. Saída: 03_saidas/recalibracao_e3.csv e coeficientes_e3.csv.
"""
import os, numpy as np, pandas as pd
from scipy import stats

D = os.path.dirname(os.path.abspath(__file__))
X = pd.read_csv(os.path.join(D, '..', '01_dados', 'restrito', 'extracao_mensal_86.csv'))
U = pd.read_csv(os.path.join(D, '..', '03_saidas', 'unidades.csv'))
U['uid'] = ['U%03d' % i for i in range(len(U))]
d0 = U.merge(X[['uid', 'bio_eliana', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'pureza', 'pureza_c4']], on='uid')
d0['ln_campo'] = d0.ln + np.log(1000)          # t/ha -> kg/ha
d0['espec'] = 26.1616 * d0.red + 21.6240 * d0.swir1 - 48.9521 * d0.swir2
COEF0 = np.array([5.8195, 26.1616, 21.6240, -48.9521])


def ols(tr):
    A = np.column_stack([np.ones(len(tr)), tr.red, tr.swir1, tr.swir2])
    b, *_ = np.linalg.lstsq(A, tr.ln_campo.values, rcond=None)
    r = tr.ln_campo.values - A @ b
    return b, np.log(np.mean(np.exp(r)))       # Duan


def pred(b, duan, te):
    return b[0] + b[1] * te.red.values + b[2] * te.swir1.values + b[3] * te.swir2.values + duan


def roda(d, rot):
    d = d.reset_index(drop=True)
    def lgo(fn):
        o = np.full(len(d), np.nan)
        for g in d.g.unique():
            te = (d.g == g).values
            o[te] = fn(d[~te], d[te])
        return o
    def e1(tr, te):
        r = tr.ln_campo - tr.espec; mu = r.groupby(tr.bioma).mean()
        duan = np.log(np.mean(np.exp(r - r.groupby(tr.bioma).transform('mean'))))
        return np.array([mu.get(b, r.mean()) for b in te.bioma]) + te.espec.values + duan
    def e3(tr, te):
        b, du = ols(tr); return pred(b, du, te)
    def n0(tr, te):
        mu = tr.groupby('bioma').ln_campo.mean()
        return np.array([mu.get(b, tr.ln_campo.mean()) for b in te.bioma])
    P = {'E0 Eliana original sem teto': np.log(d.bio_eliana).values,
         'E1 espectral fixo + intercepto bioma': lgo(e1),
         'E3 4 coeficientes Brasil': lgo(e3),
         'N0 média do bioma': lgo(n0)}
    out = []
    for k, p in P.items():
        for bm in ['todos'] + sorted(d.bioma.unique()):
            m = np.isfinite(p) & ((d.bioma == bm).values if bm != 'todos' else True)
            if m.sum() < 3: continue
            e = d.ln_campo.values[m] - p[m]
            out.append(dict(filtro=rot, modelo=k, bioma=bm, n=int(m.sum()), grupos=d.g[m].nunique(),
                            vies_ln=round(e.mean(), 2), fator_tipico=round(np.exp(np.sqrt((e ** 2).mean())), 2),
                            spearman=round(stats.spearmanr(d.ln_campo.values[m], p[m]).correlation, 2)
                            if np.ptp(p[m]) > 0 else np.nan))
    b, du = ols(d)
    coef = dict(filtro=rot, n=len(d), a=b[0], b_red=b[1], c_swir1=b[2], d_swir2=b[3], duan=du)
    return pd.DataFrame(out), coef


base = d0[(d0.janela == 0) & (d0.n_cenas >= 1)]
res, coefs = [], []
for sub, rot in [(base[base.pureza >= 8 / 9 - 1e-9], 'principal: mês exato, pureza>=8/9'),
                 (base[base.pureza_c4 >= 8 / 9 - 1e-9], 'sens.: pureza incluindo savana'),
                 (d0[(d0.n_cenas >= 1) & (d0.pureza >= 8 / 9 - 1e-9)], 'sens.: aceita ±1 mês')]:
    r, c = roda(sub, rot); res.append(r); coefs.append(c)
R = pd.concat(res); C = pd.DataFrame(coefs)
R.to_csv(os.path.join(D, '..', '03_saidas', 'recalibracao_e3.csv'), index=False)
C.to_csv(os.path.join(D, '..', '03_saidas', 'coeficientes_e3.csv'), index=False)
pd.set_option('display.width', 200)
print(R.to_string(index=False)); print(); print('Eliana:', COEF0); print(C.round(3).to_string(index=False))
