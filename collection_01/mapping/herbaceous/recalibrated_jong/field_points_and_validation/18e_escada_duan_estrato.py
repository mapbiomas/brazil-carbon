"""[EXPLORATÓRIO — 09/12/2026] Escada com a correção: (1) úmido vira estrato próprio (bioma × úmido) em todos os modelos por bioma;
(2) retransformação (Duan) calculada POR ESTRATO no treino, em vez de um fator único.
Base E da 18c, LOGO 150 km. Compara nível previsto (t MS/ha) com o observado por estrato, para cada degrau.
Também dá o nível ajustado com todos os dados (o que o mapa exportado mostraria).
Saídas: 03_saidas/18e_nivel_por_estrato.csv, 18e_erro_por_estrato.csv, 18e_log.txt
"""
import os, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18c', os.path.join(D, '18c_escada_classes_umidos.py')); mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
m = mc.m; S = m.S

d = mc.E.reset_index(drop=True).copy()
d['bioma_orig'] = d.bioma
d['bioma'] = d.bioma + np.where(d.umido_any, ' (úmido)', '')   # estrato usado pelos modelos

def duan_estrato(tr, f):
    r = np.exp(tr.y.values - f(tr)); s = pd.Series(r).groupby(tr.bioma.values).mean(); return s, float(r.mean())

P, PT = {}, {}
for g in d.g150.unique():
    te = (d.g150 == g).values; tr, ts = d[~te], d[te]
    Mm = m.degraus(tr, 'g150')
    for k, (f, t, ex) in Mm.items():
        P.setdefault(k, np.full(len(d), np.nan))[te] = f(ts)
        if k == '1 E0 fiel': sm = np.ones(te.sum())
        else:
            s, glob = duan_estrato(tr, f); sm = np.array([s.get(b, glob) for b in ts.bioma])
        PT.setdefault(k, np.full(len(d), np.nan))[te] = np.exp(f(ts)) * sm / 1000
    ari = (np.exp(tr.y) / 1000).groupby(tr.bioma).mean(); gm = (np.exp(tr.y) / 1000).mean()
    PT.setdefault('N0 média aritmética', np.full(len(d), np.nan))[te] = [ari.get(b, gm) for b in ts.bioma]
    print('dobra', g, flush=True)
ORD = list(P.keys())

# ajuste com todos os dados (nível do mapa)
Mall = m.degraus(d, 'g150'); FULL = {}
for k, (f, t, ex) in Mall.items():
    if k == '1 E0 fiel': sm = np.ones(len(d))
    else:
        s, glob = duan_estrato(d, f); sm = np.array([s.get(b, glob) for b in d.bioma])
    FULL[k] = np.exp(f(d)) * sm / 1000

obs = np.exp(d.y.values) / 1000
NIV, ERR = [], []
for st, q in d.groupby('bioma'):
    i = q.index.values; e0 = d.y.values[i] - P['N0'][i]
    for k in ['N0 média aritmética'] + ORD:
        r = dict(estrato=st, n=len(i), grupos=q.g150.nunique(), modelo=k, obs_tMS=obs[i].mean(), logo_prev_tMS=np.nanmean(PT[k][i]))
        r['logo_vies_pct'] = 100 * (r['logo_prev_tMS'] / r['obs_tMS'] - 1)
        if k in FULL: r['todos_prev_tMS'] = FULL[k][i].mean(); r['todos_vies_pct'] = 100 * (r['todos_prev_tMS'] / r['obs_tMS'] - 1)
        NIV.append(r)
        if k in P:
            e = d.y.values[i] - P[k][i]; ERR.append(dict(estrato=st, n=len(i), grupos=q.g150.nunique(), modelo=k, fator=m.ftf(e), razao_N0=m.ftf(e) / m.ftf(e0)))
# total Brasil
for k in ['N0 média aritmética'] + ORD:
    r = dict(estrato='TOTAL', n=len(d), grupos=d.g150.nunique(), modelo=k, obs_tMS=obs.mean(), logo_prev_tMS=np.nanmean(PT[k]))
    r['logo_vies_pct'] = 100 * (r['logo_prev_tMS'] / r['obs_tMS'] - 1)
    if k in FULL: r['todos_prev_tMS'] = FULL[k].mean(); r['todos_vies_pct'] = 100 * (r['todos_prev_tMS'] / r['obs_tMS'] - 1)
    NIV.append(r)
    if k in P: e = d.y.values - P[k]; e0 = d.y.values - P['N0']; ERR.append(dict(estrato='TOTAL', n=len(d), grupos=d.g150.nunique(), modelo=k, fator=m.ftf(e), razao_N0=m.ftf(e) / m.ftf(e0)))
NV, ER = pd.DataFrame(NIV), pd.DataFrame(ERR)
NV.round(3).to_csv(os.path.join(S, '18e_nivel_por_estrato.csv'), index=False); ER.round(3).to_csv(os.path.join(S, '18e_erro_por_estrato.csv'), index=False)
pd.set_option('display.width', 300); pd.set_option('display.max_columns', 30)
print(NV.pivot_table(index='modelo', columns='estrato', values='logo_vies_pct', sort=False).round(0).to_string())
print(NV.pivot_table(index='modelo', columns='estrato', values='todos_vies_pct', sort=False).round(0).to_string())
print(ER.pivot_table(index='modelo', columns='estrato', values='razao_N0', sort=False).round(2).to_string())
print(NV[NV.modelo == 'N0'][['estrato', 'n', 'grupos', 'obs_tMS']].round(2).to_string(index=False))
