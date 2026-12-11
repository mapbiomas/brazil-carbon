"""[EXPLORATÓRIO — 09/12/2026] Tempo desde o último fogo (MapBiomas Fogo col. 5.1, já extraído: fogo_86/fogo_cand → coluna anos_sem_fogo
da 14_base) como covariável, na base E (Col. 11, úmido como estrato), LOGO 150 km. Repete o degrau 3 antigo (09_degrau3_fogo.py,
23–52 unidades) com a base maior e a escada nova.
xf = ln(1 + anos_sem_fogo); cens = nunca queimou desde 1985 (censurado). Unidades sem dado de fogo ficam fora de TODOS os modelos.
Saídas: 03_saidas/18f_fogo_metricas.csv, 18f_fogo_por_estrato.csv, 18f_coeficientes.csv, 18f_log.txt
"""
import os, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18c', os.path.join(D, '18c_escada_classes_umidos.py')); mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
m = mc.m; S, DR = m.S, m.DR

F = pd.concat([pd.read_csv(os.path.join(DR, 'fogo_86.csv')), pd.read_csv(os.path.join(DR, 'fogo_cand.csv'))])[['uid', 'anos_sem_fogo', 'censurado', 'n_anos_queimados_antes']]
d = mc.E.drop(columns=[c for c in ['anos_sem_fogo', 'censurado', 'n_anos_queimados_antes'] if c in mc.E]).merge(F, on='uid', how='left')
print('sem dado de fogo:', int(d.anos_sem_fogo.isna().sum()), 'de', len(d))
d = d[d.anos_sem_fogo.notna()].reset_index(drop=True)
d['bioma'] = d.bioma + np.where(d.umido_any, ' (úmido)', '')
d['xf'] = np.log1p(d.anos_sem_fogo); d['cens'] = d.censurado.astype(float); d['nq'] = np.log1p(d.n_anos_queimados_antes)
print(d.groupby('bioma').agg(n=('y', 'size'), grupos=('g150', 'nunique'), censurado=('cens', 'mean'), anos_med=('anos_sem_fogo', 'median'),
                             r_fogo_y=('y', lambda v: np.corrcoef(v, d.loc[v.index, 'xf'])[0, 1] if d.loc[v.index, 'xf'].std() > 0 else np.nan)).round(2).to_string())

def modelos(tr):
    M = {}
    mb = tr.groupby('bioma').y.median(); gl = tr.y.median()
    M['N0'] = lambda te, mb=mb, gl=gl: np.array([mb.get(b, gl) for b in te.bioma])
    for nm, feats in [('bioma (nível)', []), ('fogo+bioma', ['xf']), ('fogo+censurado+bioma', ['xf', 'cens']), ('nº anos queimados+bioma', ['nq']),
                      ('lnE0+bioma', ['lnE0']), ('lnE0+fogo+bioma', ['lnE0', 'xf']), ('ndvi+bioma', ['ndvi']), ('ndvi+fogo+bioma', ['ndvi', 'xf']),
                      ('ndti+bioma', ['ndti']), ('ndti+fogo+bioma', ['ndti', 'xf'])]:
        M[nm] = m.pen_fit(tr, feats, 1e-3, dev_slopes=False)[0]
    for nm, feats in [('3b bioma: a+β·E0 (pp)', ['lnE0']), ('3b + fogo (pp)', ['lnE0', 'xf']), ('fogo por bioma (pp)', ['xf'])]:
        mk = lambda dd, l, feats=feats: m.pen_fit(dd, feats, l)
        M[nm] = mk(tr, m.nested_lam(tr, 'g150', mk))[0]
    return M

P = {}
for g in d.g150.unique():
    te = (d.g150 == g).values
    for k, f in modelos(d[~te]).items(): P.setdefault(k, np.full(len(d), np.nan))[te] = f(d[te])
    print('dobra', g, flush=True)
m.ORDEM = list(P.keys()); m.ANT = {}
MT = pd.DataFrame(m.metricas(d, P, 'E com fogo', nboot=2000)); MT.to_csv(os.path.join(S, '18f_fogo_metricas.csv'), index=False)
MT['ic'] = MT.ic_lo.round(2).astype(str) + '–' + MT.ic_hi.round(2).astype(str)
pd.set_option('display.width', 250)
print(MT[['degrau', 'n', 'grupos', 'fator_unid', 'razao_N0', 'ic', 'grupos_melhor_N0']].round(3).to_string(index=False))
R = []
for st, q in d.groupby('bioma'):
    i = q.index.values; e0 = d.y.values[i] - P['N0'][i]
    for k in m.ORDEM: R.append(dict(estrato=st, n=len(i), grupos=q.g150.nunique(), modelo=k, razao_N0=m.ftf(d.y.values[i] - P[k][i]) / m.ftf(e0)))
R = pd.DataFrame(R); R.to_csv(os.path.join(S, '18f_fogo_por_estrato.csv'), index=False)
print(R.pivot_table(index='modelo', columns='estrato', values='razao_N0', sort=False).loc[m.ORDEM].round(2).to_string())
# coeficientes com todos os dados
CO = []
for nm, feats, lam in [('fogo+bioma', ['xf'], 1e-3), ('lnE0+fogo+bioma', ['lnE0', 'xf'], 1e-3), ('fogo por bioma (pp)', ['xf'], 1.0)]:
    for row in m.pen_fit(d, feats, lam, dev_slopes=(lam > 0.01))[1]: CO.append(dict(modelo=nm, **row))
CO = pd.DataFrame(CO); CO.to_csv(os.path.join(S, '18f_coeficientes.csv'), index=False); print(CO.round(3).to_string(index=False))
