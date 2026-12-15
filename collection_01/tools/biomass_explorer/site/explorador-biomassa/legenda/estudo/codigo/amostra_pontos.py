"""Amostra uniforme no Brasil (peso pela área), com coordenadas, do mapa oficial V3 2025. Só leitura."""
import ee, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
ee.Initialize(project='mapbiomas-brazil')
FIN = ee.Image('projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1')
COL = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
img = FIN.select('aboveground_biomass_carbon_2025').rename('c').addBands(COL.select('classification_2025').rename('k'))
G = np.load('grades/biomas_002.npy'); p = 0.02; x0, y0 = -74.0, 5.3
yy, xx = np.nonzero(G > 0); lat = y0 - (yy + .5) * p; wt = np.cos(np.radians(lat)); wt /= wt.sum()
r = np.random.default_rng(2025); N = 40000; j = r.choice(len(yy), N, p=wt)
X = x0 + (xx[j] + r.random(N)) * p; Y = y0 - (yy[j] + r.random(N)) * p; B = G[yy[j], xx[j]]
def roda(k):
    s = slice(k, k + 2000)
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(a), float(b)]), {'x': float(a), 'y': float(b), 'b': int(c)}) for a, b, c in zip(X[s], Y[s], B[s])])
    for t in range(3):
        try:
            f = img.sampleRegions(collection=fc, scale=30, geometries=False).getInfo()['features']; print(k, len(f), flush=True)
            return pd.DataFrame([x['properties'] for x in f])
        except Exception as e:
            print('erro', k, str(e)[:100], flush=True)
    return pd.DataFrame()
with ThreadPoolExecutor(6) as ex:
    d = pd.concat(list(ex.map(roda, range(0, N, 2000))))
d.to_csv('amostra_pontos_2025.csv', index=False); print('ok', len(d))
