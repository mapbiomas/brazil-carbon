"""Passo 1 do brief export uGPP (10/12/2026): confere k em C_aereo_LAPIG ≈ k × uGPP.

Amostra pixels da classe 15 (Col. 11) com LAPIG v4 > 0, por bioma, em 2013/2020/2025,
na grade da Col. 11. Saída: 03_saidas/ugpp_01_conferir_k_{pontos.csv,resumo.csv}.
"""
import ee, csv, os, statistics as st
from collections import defaultdict

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', '03_saidas')
os.makedirs(SAIDA, exist_ok=True)

L = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock/'
C = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
U = ee.ImageCollection('projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m')
B = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
K0 = 0.001732
import random
# ordem = CD_BIOMA 1..6 do IBGE 2026; pontos aleatórios no retângulo do bioma, filtrados pelo raster de biomas
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
BBOX = {'Amazônia': (-74, -17, -43, 5.3), 'Caatinga': (-45, -17, -35, -2.7), 'Cerrado': (-61, -25, -41, -2),
        'Mata Atlântica': (-58, -30, -34.8, -3), 'Pampa': (-57.7, -33.8, -50, -28), 'Pantanal': (-59.2, -22.2, -54.8, -15.1)}
N_PTS = 4000
BIO_IMG = B.map(lambda f: f.set('cd', ee.Number.parse(f.get('CD_BIOMA')))).reduceToImage(['cd'], ee.Reducer.first())
PROJ = C.projection().getInfo()

pontos = []
for y in [2013, 2020, 2025]:
    lap = ee.Image(L + f'{y}-4').select('c_stock_aboveground').multiply(0.01).rename('lap')
    ug = ee.Image(f'projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m/{y}').rename('ug')
    img = (lap.addBands(ug).addBands(C.select(f'classification_{y}').rename('cls'))
           .addBands(BIO_IMG.rename('bio')))
    for bi in BIOMAS:
        x0, y0, x1, y1 = BBOX[bi]
        rnd = random.Random(y * 10 + BIOMAS.index(bi))
        pts = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(rnd.uniform(x0, x1), rnd.uniform(y0, y1)))
                                    for _ in range(N_PTS)])
        fc = img.reduceRegions(collection=pts, reducer=ee.Reducer.first(),
                               crs=PROJ['crs'], crsTransform=PROJ['transform'], tileScale=4)
        fc = (fc.filter(ee.Filter.eq('bio', BIOMAS.index(bi) + 1)).filter(ee.Filter.eq('cls', 15))
              .filter(ee.Filter.gt('lap', 0)).limit(200))
        try:
            feats = fc.getInfo()['features']
        except Exception as e:
            print('ERRO', y, bi, str(e)[:120], flush=True); continue
        for f in feats:
            p = f['properties']
            if p.get('ug') is not None and p['ug'] > 0:
                pontos.append(dict(ano=y, bioma=bi, lap=p['lap'], ug=p['ug']))
        print(y, bi, sum(1 for p in pontos if p['ano'] == y and p['bioma'] == bi), flush=True)

with open(os.path.join(SAIDA, 'ugpp_01_conferir_k_pontos.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['ano', 'bioma', 'lap', 'ug']); w.writeheader(); w.writerows(pontos)

g = defaultdict(list)
for p in pontos:
    g[(p['ano'], p['bioma'])].append(p)
    g[(p['ano'], 'TODOS')].append(p)
res = []
for (y, bi), v in sorted(g.items()):
    k_ls = sum(p['lap'] * p['ug'] for p in v) / sum(p['ug'] ** 2 for p in v)
    ks = [p['lap'] / p['ug'] for p in v]
    # erro relativo da previsão com K0 (após arredondar a 0,01 como o LAPIG grava)
    big = [p for p in v if p['lap'] >= 1.0]
    rel = [abs(round(K0 * p['ug'], 2) - p['lap']) / p['lap'] for p in big]
    ab = [abs(K0 * p['ug'] - p['lap']) for p in v]
    res.append(dict(ano=y, bioma=bi, n=len(v), k_ls=round(k_ls, 7), k_mediana=round(st.median(ks), 7),
                    k_p05=round(sorted(ks)[int(.05 * len(ks))], 7), k_p95=round(sorted(ks)[int(.95 * len(ks)) - 1], 7),
                    erro_rel_max_lap_ge1=round(max(rel), 4) if rel else '', erro_rel_medio=round(st.mean(rel), 5) if rel else '',
                    erro_abs_max=round(max(ab), 4), soma_rel=round(abs(sum(K0 * p['ug'] for p in v) / sum(p['lap'] for p in v) - 1), 5)))
with open(os.path.join(SAIDA, 'ugpp_01_conferir_k_resumo.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
for r in res:
    print(r)
