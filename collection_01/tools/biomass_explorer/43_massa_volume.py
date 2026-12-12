"""Massa e volume: valores do Integrado (2013–2025) e mapa do Brasil da v1 completa (ft03). Só leitura no GEE.
Troca em dados.json apenas as séries integrado_*, nos mesmos 9 lugares × 25 pixels; o resto fica. Uso: python 43_massa_volume.py <pasta massa-volume>"""
import io, json, sys, urllib.request
import ee
from PIL import Image
ee.Initialize(project='mapbiomas-brazil')
M = sys.argv[1]; B = 'mapbiomas_brazil_collection1_aboveground_biomass_carbon'
C = ee.ImageCollection(f'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/integrado/{B}_kgha_ft03')
A = range(2013, 2026); d = 0.00026949458523585647; J = json.load(open(M + '/dados.json', encoding='utf8'))
for pid, p in J.items():
    pts = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(p['lon'] + (q - 2) * d, p['lat'] - (r - 2) * d), {'i': r * 5 + q}) for r in range(5) for q in range(5)])
    im = C.filterBounds(pts.geometry().bounds()).mosaic().select([f'aboveground_biomass_carbon_kgha_{y}' for y in A], [f'integrado_{y}' for y in A]).divide(1000).unmask(-9999, False)
    for y in A: p['d'][f'integrado_{y}_'] = [None] * 25
    for f in im.reduceRegions(pts, ee.Reducer.first(), 30, 'EPSG:4326').getInfo()['features']:
        for y in A: v = f['properties'][f'integrado_{y}']; p['d'][f'integrado_{y}_'][f['properties']['i']] = None if v < -9998 else round(v, 3)
    a, n = ([p['d'][f'integrado_{y}{s}'] for y in A] for s in ('', '_'))
    print(pid, 'centro antes', [x[12] for x in a], '\n   agora', [x[12] for x in n], '| vazios', sum(v is None for x in a for v in x), '→', sum(v is None for x in n for v in x),
          '| mudaram', sum(u is not None and abs(u - v) > .02 for x, z in zip(a, n) for u, v in zip(x, z) if v is not None))
    for y in A: p['d'][f'integrado_{y}'] = p['d'].pop(f'integrado_{y}_')
pal = 'D9D9D4 FFF5B8 F3DF7E D6D27A B2C47F 98B98D 7FA99B 5F9590 40807F 2C6A70 2C5A63 2F444A 3B332E'.split()
a = C.select('aboveground_biomass_carbon_kgha_2025').mosaic().divide(1000); f = ee.Image(0)
for l in [0, .25, .5, .75, 1, 2, 5, 10, 25, 50, 100, 150]: f = f.add(a.gt(l))
lim = ee.Image().byte().paint(ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026'), 1, 1).visualize(palette=['2a2119'])
u = f.updateMask(a.mask()).visualize(min=0, max=12, palette=pal).blend(lim).getThumbURL(dict(region=ee.Geometry.Rectangle([-74.2, -34, -34.6, 5.5], None, False), dimensions='900', format='png'))
i = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=300).read())).convert('RGBA'); assert i.size == Image.open(M + '/brasil.webp').size, i.size
i.save(M + '/brasil.webp', quality=80); json.dump(J, open(M + '/dados.json', 'w', encoding='utf8'), ensure_ascii=False)
