"""Degrau 3: anos sem fogo no pixel (MapBiomas Fogo col. 5.1, annual_burned) para os 86 pixel-mês.
anos_sem_fogo = ano − último ano queimado < ano; nunca queimou desde 1985 -> ano − 1984, censurado = 1.
Saída: 01_dados/restrito/fogo_86.csv
"""
import os
import ee
import pandas as pd, sys
import numpy as np
SUF = sys.argv[1] if len(sys.argv) > 1 else '86'   # ex.: cand -> pontos_gee_cand.csv

ee.Initialize(project='mapbiomas-brazil')
D = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(D, '..', '..')
P = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', f'pontos_gee_{SUF}.csv'))
# opcional (países vizinhos): argv[2] = asset annual_burned do país, argv[3] = prefixo da banda, argv[4] = primeiro ano
FOGO = ee.Image(sys.argv[2] if len(sys.argv) > 2 else 'projects/mapbiomas-public/assets/brazil/fire/collection5_1/mapbiomas_fire_collection51_annual_burned_v1')
PREF = sys.argv[3] if len(sys.argv) > 3 else 'burned_area_'
ANO0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1985
ANOS = list(range(ANO0, 2026))
# imagem com uma banda por ano: valor = ano se queimou, 0 se não
if len(sys.argv) > 2 and sys.argv[2] == 'MCD64A1':
    # fallback sem MapBiomas Fogo: MODIS MCD64A1 v6.1 (500 m, desde nov/2000); BurnDate > 0 em algum mês do ano = queimou
    M = ee.ImageCollection('MODIS/061/MCD64A1').select('BurnDate')
    anos_img = ee.Image.cat([M.filterDate(f'{a}-01-01', f'{a + 1}-01-01').max().gt(0).unmask(0).multiply(a).rename(f'q{a}') for a in ANOS])
else:
    anos_img = ee.Image.cat([FOGO.select(f'{PREF}{a}').gt(0).unmask(0).multiply(a).rename(f'q{a}') for a in ANOS])
fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {'uid': r.uid}) for r in P.itertuples()])
vals = anos_img.reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']
rows = []
for f in vals:
    p = f['properties']; rows.append({'uid': p['uid'], **{a: p.get(f'q{a}', 0) or 0 for a in ANOS}})
Q = pd.DataFrame(rows).merge(P[['uid', 'ano']], on='uid')
def ult(r):
    prev = [a for a in ANOS if a < r.ano and r[a] > 0]
    return (max(prev), 0) if prev else (ANO0 - 1, 1)
Q[['ultimo_fogo', 'censurado']] = Q.apply(lambda r: pd.Series(ult(r)), axis=1)
Q['anos_sem_fogo'] = Q.ano - Q.ultimo_fogo
# ano anterior ao início da coleção de fogo: sem informação (não é "0 anos" nem negativo)
Q.loc[Q.ano <= ANO0 - 1, ['ultimo_fogo', 'anos_sem_fogo']] = np.nan
Q['n_anos_queimados_antes'] = Q.apply(lambda r: sum(1 for a in ANOS if a < r.ano and r[a] > 0), axis=1)
out = Q[['uid', 'ano', 'ultimo_fogo', 'anos_sem_fogo', 'censurado', 'n_anos_queimados_antes']]
out.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', f'fogo_{SUF}.csv'), index=False)
print(out.describe().round(1).to_string()); print('censurados:', int(out.censurado.sum()))

