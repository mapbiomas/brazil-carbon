"""Passo 5 do brief uGPP: confere o export pastagem_mosaico_brasil_lapigugpp_v1 contra o LAPIG v4,
por bioma × classe (15, 21) × ano (2013–2025), com pontos aleatórios (na grade da Col. 11).

Saída: 03_saidas/ugpp_03_conferencia_bioma_classe_ano.csv e _pontos.csv
Colunas do resumo:
  n_classe        pontos da classe no ano (Col. 11) dentro do bioma
  cob_export      fração com valor no export (esperado 1,0)
  cob_lapig       fração com LAPIG v4 > 0 (o buraco que o export preenche)
  media_export    média do export (t C/ha) em todos os pontos da classe
  media_lapig     média do LAPIG nos pontos com LAPIG > 0
  media_export_mesmos  média do export nesses mesmos pontos
  razao_mesmos    media_export_mesmos / media_lapig (esperado ≈ 1, ±1%)
"""
import ee, csv, os, random, statistics as st
from collections import defaultdict

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', '03_saidas')

EXP = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1'
L = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock/'
C = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
B = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
ANOS = list(range(2013, 2026))
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']  # CD_BIOMA 1..6
BBOX = {'Amazônia': (-74, -17, -43, 5.3), 'Caatinga': (-45, -17, -35, -2.7), 'Cerrado': (-61, -25, -41, -2),
        'Mata Atlântica': (-58, -30, -34.8, -3), 'Pampa': (-57.7, -33.8, -50, -28), 'Pantanal': (-59.2, -22.2, -54.8, -15.1)}
N_PTS = 6000
PROJ = C.projection().getInfo()
BIO = B.map(lambda f: f.set('cd', ee.Number.parse(f.get('CD_BIOMA')))).reduceToImage(['cd'], ee.Reducer.first()).rename('bio')

exp = ee.Image(EXP)
lap = ee.Image.cat([ee.Image(L + f'{y}-4').select('c_stock_aboveground').multiply(0.01).rename(f'l{y}') for y in ANOS])
cls = C.select([f'classification_{y}' for y in ANOS], [f'c{y}' for y in ANOS])
img = exp.addBands(lap).addBands(cls).addBands(BIO)

pontos = []
for i, bi in enumerate(BIOMAS):
    x0, y0, x1, y1 = BBOX[bi]
    rnd = random.Random(500 + i)
    pts = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(rnd.uniform(x0, x1), rnd.uniform(y0, y1)))
                                for _ in range(N_PTS)])
    fc = img.reduceRegions(collection=pts, reducer=ee.Reducer.first(),
                           crs=PROJ['crs'], crsTransform=PROJ['transform'], tileScale=4)
    fc = fc.filter(ee.Filter.eq('bio', i + 1))
    feats = fc.getInfo()['features']
    for f in feats:
        p = f['properties']
        for y in ANOS:
            c = p.get(f'c{y}')
            if c in (15, 21):
                pontos.append(dict(bioma=bi, ano=y, classe=c, export=p.get(f'b{y}'), lapig=p.get(f'l{y}')))
    print(bi, len(feats), flush=True)

with open(os.path.join(SAIDA, 'ugpp_03_conferencia_pontos.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=['bioma', 'ano', 'classe', 'export', 'lapig']); w.writeheader(); w.writerows(pontos)

g = defaultdict(list)
for p in pontos:
    g[(p['bioma'], p['classe'], p['ano'])].append(p)
res = []
for (bi, c, y), v in sorted(g.items()):
    ex = [p for p in v if p['export'] is not None]
    la = [p for p in v if p['lapig'] and p['lapig'] > 0]
    mesmos = [p for p in la if p['export'] is not None]
    ml = st.mean(p['lapig'] for p in mesmos) if mesmos else None
    me = st.mean(p['export'] for p in mesmos) if mesmos else None
    res.append(dict(bioma=bi, classe=c, ano=y, n_classe=len(v),
                    cob_export=round(len(ex) / len(v), 3), cob_lapig=round(len(la) / len(v), 3),
                    media_export=round(st.mean(p['export'] for p in ex), 3) if ex else '',
                    media_lapig=round(ml, 3) if ml else '', media_export_mesmos=round(me, 3) if me else '',
                    razao_mesmos=round(me / ml, 4) if ml else ''))
with open(os.path.join(SAIDA, 'ugpp_03_conferencia_bioma_classe_ano.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
for r in res:
    print(r)
