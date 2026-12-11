"""[09/12/2026] Base ampliada para o teste "os pontos de fora melhoram a predição?" (sem export).

Pré-registro (escrito antes de ver resultado):
- Unidades: as mesmas de 14a (unidades.csv + unidades_cand.csv, só BR), SEM o filtro antigo de cena Landsat no mês.
- Espectro: HLS (mês exato) se ano >= 2013; senão Landsat-Roy mês exato; senão Landsat-Roy ±1 mês (marcado janela=1).
- Pureza 3×3 Col. 11 (recalculada no GEE para unidades que faltam).
- Dossel: Meta 1 m, fração ≥ 2 m na janela 90 m (19_dossel_pontos_grupos.csv), casado pela coordenada.
- Variantes:
    V0 = F atual (11/12/50, mês exato, filtro antigo)        -> referência
    V1 = 11/12/50, mês exato, HLS recuperado
    V2 = V1 + Landsat ±1 mês
    V3 = V2 + classe 4 com dossel ≥2 m < 10 % (campo pela estrutura)
    V4 = V2 + classe 4 com dossel ≥2 m < 30 % (savana aberta, inclui Caatinga)
- O mapa continua só na máscara 7/11/12/29/50/77/84: os pontos da classe 4 servem só para calibrar.
Saída: 01_dados/restrito/27_base_ampliada.csv
"""
import os, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')

# 1) unidades antes do filtro de cena (reaproveita o bloco de montagem do 14a, linhas até a formação de grupos)
src = open(os.path.join(D, '14a_base_auditoria.py'), encoding='utf-8').read()
src = src.split("base = d0[(d0.janela == 0)")[0].replace("D = os.path.dirname(os.path.abspath(__file__))", f"D = r'{D}'")
ns = {}; exec(src, ns); U = ns['d0']
U = U[U.pais == 'BR'].copy()
U = U.drop(columns=[c for c in ['bio_eliana', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'ln_eli', 'ndti', 'g50', 'g150', 'g300'] if c in U])

# 2) espectro com janela 0/1
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
VARS = m.VARS
def anexa(u, x):
    c = u[u.origem == 'nova'].merge(x[['uid'] + VARS + ['n_cenas', 'janela']], on='uid', how='left')
    b = u[u.origem == 'base'].copy(); b['latr'] = b.lat.round(4); b['lonr'] = b.lon.round(4)
    xs = x.groupby(['latr', 'lonr', 'ano', 'mes'])[VARS + ['n_cenas', 'janela']].mean().reset_index()
    e1 = b.merge(xs, on=['latr', 'lonr', 'ano', 'mes'], how='left')
    falta = e1.bio_eliana.isna().values
    if falta.any():
        xs2 = x.groupby(['sitio_id', 'ano', 'mes'])[VARS + ['n_cenas', 'janela']].mean().reset_index()
        e2 = b[falta].merge(xs2, on=['sitio_id', 'ano', 'mes'], how='left')
        e1 = pd.concat([e1[~falta], e2], ignore_index=True)
    o = pd.concat([c, e1], ignore_index=True)
    o['tem'] = (o.n_cenas >= 1) & o.bio_eliana.notna()
    return o.set_index('uid')
uh, ul = anexa(U, m.HLS), anexa(U, m.LS)
rows = []
for r in U.itertuples():
    q = None
    if r.ano >= 2013 and r.uid in uh.index and uh.loc[r.uid, 'tem'] and uh.loc[r.uid, 'janela'] == 0:
        q = uh.loc[r.uid]; sensor = 'HLS'
    elif r.uid in ul.index and ul.loc[r.uid, 'tem']:
        q = ul.loc[r.uid]; sensor = 'Landsat-Roy' + (' ±1 mês' if ul.loc[r.uid, 'janela'] != 0 else '')
    if q is None: continue
    d = r._asdict(); d.pop('Index', None)
    d.update({k: q[k] for k in VARS + ['n_cenas', 'janela']}); d['sensor'] = sensor
    rows.append(d)
B = pd.DataFrame(rows)
B['janela'] = B.janela.astype(int)
print('unidades BR:', len(U), '-> com espectro:', len(B), B.sensor.value_counts().to_dict())

# 3) pureza 3x3 Col. 11 (completa no GEE o que falta)
K = pd.read_csv(os.path.join(DR, 'classes_3x3_unidades.csv'))
falta = B[~B.uid.isin(K.uid)]
if len(falta):
    import ee
    ee.Initialize(project='mapbiomas-brazil')
    COB = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    lin = []
    falta = falta.assign(ano_cob=falta.ano.clip(1985, 2024).astype(int))
    for a, Q in falta.groupby('ano_cob'):
        img = COB.select('classification_%d' % a).rename('c')
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(45).bounds(), {'uid': r.uid}) for r in Q.itertuples()])
        for f in img.reduceRegions(fc, ee.Reducer.frequencyHistogram().unweighted(), 30).getInfo()['features']:
            h = f['properties'].get('histogram') or {}
            dd = {'uid': f['properties']['uid'], 'ano_cob': a}; dd.update({'n_c%s' % k: int(v) for k, v in h.items()}); lin.append(dd)
    X = pd.DataFrame(lin).fillna(0); nc = [c for c in X.columns if c.startswith('n_c')]
    X[nc] = X[nc].astype(int); X['n_tot'] = X[nc].sum(axis=1)
    K = pd.concat([K, X], ignore_index=True).fillna(0)
    K.to_csv(os.path.join(DR, '27_classes_3x3_ampliada.csv'), index=False)
    print('pureza calculada no GEE para', len(X), 'unidades')
B = B.merge(K, on='uid', how='left')
for c in ['n_c11', 'n_c12', 'n_c50', 'n_c4', 'n_c15', 'n_tot']:
    B[c] = B[c].fillna(0) if c in B else 0
B['p_nat'] = (B.n_c11 + B.n_c12 + B.n_c50) / B.n_tot
B['p_nat4'] = (B.n_c11 + B.n_c12 + B.n_c50 + B.n_c4) / B.n_tot

# 4) dossel Meta (casado pela coordenada mais próxima, até 300 m)
Dz = pd.read_csv(os.path.join(S, '19_dossel_pontos_grupos.csv'))
from scipy.spatial import cKDTree
t = cKDTree(np.c_[Dz.lat, Dz.lon]); dist, ix = t.query(np.c_[B.lat, B.lon])
B['dossel2'] = np.where(dist < 0.003, Dz.meta_ge2.values[ix], np.nan)
print('dossel casado em', B.dossel2.notna().sum(), 'de', len(B))

# 5) variantes
ok8 = 8 / 9 - 1e-9
B['V1'] = (B.p_nat >= ok8) & (B.janela == 0)
B['V2'] = (B.p_nat >= ok8)
B['V3'] = B.V2 | ((B.p_nat4 >= ok8) & (B.dossel2 < 0.10))
B['V4'] = B.V2 | ((B.p_nat4 >= ok8) & (B.dossel2 < 0.30))
spec = importlib.util.spec_from_file_location('m18d', os.path.join(D, '18d_escada_nativas.py'))
md = importlib.util.module_from_spec(spec); spec.loader.exec_module(md)
ch = lambda d: d.sitio_id + '|' + d.ano.astype(int).astype(str) + '|' + d.mes.astype(int).astype(str)
B['V0'] = ch(B).isin(set(ch(md.F)))
B.to_csv(os.path.join(DR, '27_base_ampliada.csv'), index=False)
pd.set_option('display.width', 250)
print(pd.DataFrame({v: B[B[v]].groupby('bioma').size() for v in ['V0', 'V1', 'V2', 'V3', 'V4']}).fillna(0).astype(int).assign())
print('V0 em F:', len(md.F), ' V0 achadas aqui:', int(B.V0.sum()))
