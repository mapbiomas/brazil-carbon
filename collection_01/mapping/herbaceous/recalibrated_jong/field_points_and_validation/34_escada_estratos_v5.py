"""[10/12/2026] Opções de estrato para o Jong (CD) v5, antes do export (pedido da equipe).

Mesma base canônica v4 (198 unidades, 27 grupos), mesmo LOGO de 150 km, mesmo ajuste do 18_escada_hls.py
(pen_fit: ln B = a′ + β·ln E0 com pooling parcial, λ aninhado por LOGO interno). Só muda o ESTRATO:
  A  Brasil único            uma equação só (a, β)
  B  bioma + Úmido           o atual (v4/v5): 6 biomas; pixels 7/11 = 'Úmido'
  C  bioma                   6 biomas, sem estrato úmido
  D  grassyn                 tipo de campo do GrassSyn (Overbeck et al. 2022), sem bioma
  E  grassyn + Úmido         idem, com o estrato úmido
e, sem satélite, a mediana por estrato de cada esquema. Referência fixa para todos: N0 = mediana por bioma+Úmido (v4).
Rótulo grassyn: dentro do polígono; senão o mais próximo até 2 km (regra do 07/12a); senão 'fora do gsyn'.
Saídas: 03_saidas/34_escada_estratos_v5.csv (métricas), 34_estratos_por_bioma.csv, 34_grassyn_unidades.csv
"""
import os, importlib.util, numpy as np, pandas as pd, geopandas as gpd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rng = np.random.default_rng(42)

U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = m.prep(U[U.entra].copy())

# ---------------------------------------------------------------- rótulo grassyn
g = gpd.read_file(os.path.join(R, 'dados_externos', '20220601_gsyn_major_grassy_ecosystems.shp'), engine='pyogrio')[['grasssyn', 'geometry']]
pts = gpd.GeoDataFrame(d[['chave']], geometry=gpd.points_from_xy(d.lon.astype(float), d.lat.astype(float)), crs=4326).to_crs(g.crs)
j = gpd.sjoin(pts, g, how='left', predicate='within').groupby(level=0).grasssyn.first()
falta = j.isna()
if falta.any():
    a_, b_ = pts[falta.values].to_crs(5880), g.to_crs(5880)
    k = gpd.sjoin_nearest(a_, b_, how='left', max_distance=2000).groupby(level=0).grasssyn.first()
    j.loc[k.index] = k
d['grassyn'] = j.fillna('fora do gsyn').values
d['bioma_ibge'] = d.bioma
d['umido_b'] = d.estrato.eq('Úmido')
d[['chave', 'bioma_ibge', 'estrato', 'grassyn', 'g150']].to_csv(os.path.join(S, '34_grassyn_unidades.csv'), index=False, encoding='utf-8')
print('grassyn nas 198 unidades (unidades / grupos 150 km):')
print(d.groupby('grassyn').agg(unid=('y', 'size'), grupos=('g150', 'nunique')).sort_values('unid', ascending=False).to_string())

ESQ = {'A Brasil único': None,
       'B bioma + Úmido (atual)': d.estrato,
       'C bioma': d.bioma_ibge,
       'D grassyn': d.grassyn,
       'E grassyn + Úmido': d.grassyn.where(~d.umido_b, 'Úmido')}


def fit_pred(tr, te, col):
    """devolve (pred satélite, pred mediana) para te, ajustando em tr com o estrato col."""
    if col is None:
        f, _ = m.pen_fit(tr.assign(bioma='x'), ['lnE0'], 1e9, dev_slopes=False, dev_int=False)
        return f(te.assign(bioma='x')), np.full(len(te), tr.y.median())
    tr2, te2 = tr.assign(bioma=tr[col]), te.assign(bioma=te[col])
    mk = lambda dd, l: m.pen_fit(dd, ['lnE0'], l)
    lam = m.nested_lam(tr2, 'g150', mk)
    f, _ = mk(tr2, lam)
    med = tr2.groupby('bioma').y.median()
    return f(te2), np.array([med.get(b, tr2.y.median()) for b in te2.bioma]), lam


for nome, s in ESQ.items():
    if s is not None:
        d['_' + nome[0]] = s.values
P, LAM = {}, {}
for gg in d.g150.unique():
    te = (d.g150 == gg).values; tr, ts = d[~te], d[te]
    med_ref = tr.groupby('estrato').y.median()
    P.setdefault('N0 referência (mediana bioma+Úmido)', np.full(len(d), np.nan))[te] = [med_ref.get(b, tr.y.median()) for b in ts.estrato]
    for nome, s in ESQ.items():
        r = fit_pred(tr, ts, None if s is None else '_' + nome[0])
        P.setdefault(f'{nome} | a+β·lnE0', np.full(len(d), np.nan))[te] = r[0]
        if s is not None:
            P.setdefault(f'{nome} | mediana (sem satélite)', np.full(len(d), np.nan))[te] = r[1]
            LAM.setdefault(nome, []).append(r[2])

y, gr = d.y.values, d.g150.values
ug = np.unique(gr); idx = {u: np.where(gr == u)[0] for u in ug}
bsi = [np.concatenate([idx[u] for u in rng.choice(ug, len(ug))]) for _ in range(2000)]
ref = P['N0 referência (mediana bioma+Úmido)']; e0 = y - ref
atual = P['B bioma + Úmido (atual) | a+β·lnE0']; ea = y - atual
msg = lambda p: np.array([np.mean((y[idx[u]] - p[idx[u]]) ** 2) for u in ug])
out = []
for k, p in P.items():
    e = y - p
    bs0 = [m.ftf(e[s_]) / m.ftf(e0[s_]) for s_ in bsi]
    bsa = [m.ftf(e[s_]) / m.ftf(ea[s_]) for s_ in bsi]
    out.append(dict(modelo=k, fator_tipico=m.ftf(e), vies=float(-e.mean()),
                    razao_vs_mediana_bioma=m.ftf(e) / m.ftf(e0), ic95=f'{np.percentile(bs0, 2.5):.2f}–{np.percentile(bs0, 97.5):.2f}',
                    grupos_melhor_que_mediana=f'{int((msg(p) < msg(ref)).sum())}/{len(ug)}',
                    razao_vs_atual=m.ftf(e) / m.ftf(ea), ic95_vs_atual=f'{np.percentile(bsa, 2.5):.2f}–{np.percentile(bsa, 97.5):.2f}',
                    grupos_melhor_que_atual=f'{int((msg(p) < msg(atual)).sum())}/{len(ug)}',
                    lambda_mais_comum=(pd.Series(LAM[k.split(' | ')[0]]).mode().iloc[0] if k.split(' | ')[0] in LAM and '| a+β' in k else np.nan)))
O = pd.DataFrame(out)
O.to_csv(os.path.join(S, '34_escada_estratos_v5.csv'), index=False, encoding='utf-8')
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20)
print(O.round(3).to_string(index=False))

# por bioma IBGE (fator típico de cada esquema dentro do bioma)
pb = []
for b, q in d.groupby('bioma_ibge'):
    i = q.index.values
    for k, p in P.items():
        pb.append(dict(bioma=b, n=len(i), grupos=q.g150.nunique(), modelo=k, fator=m.ftf(y[i] - p[i]),
                       razao_vs_mediana_bioma=m.ftf(y[i] - p[i]) / m.ftf(e0[i])))
PB = pd.DataFrame(pb); PB.to_csv(os.path.join(S, '34_estratos_por_bioma.csv'), index=False, encoding='utf-8')
print(PB.pivot_table(index='modelo', columns='bioma', values='razao_vs_mediana_bioma').round(2).to_string())
