"""Massa e volume: troca a QCN retificada pela original nos 9 lugares × 25 pixels (só a original no site, decisão de 12/12/2026).
Antes confere se a leitura reproduz os valores retificados que já estavam no arquivo. Só leitura no GEE. Uso: <pasta massa-volume>"""
import json, sys, ee
ee.Initialize(project='mapbiomas-brazil')
import re, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '35_explorador_estatisticas.py'), encoding='utf8').read()
Q4 = re.search(r"^Q4\s*=\s*'([^']+)'", src, re.M).group(1)
M = sys.argv[1]; J = json.load(open(M + '/dados.json', encoding='utf8')); d = 0.00026949458523585647
im = ee.Image.cat(ee.Image(Q4 + 'qcn_brazil_historical_biomass_carbon_v1').select(['AGB'], ['o']), ee.Image(Q4 + 'qcn_brazil_historical_biomass_carbon_qcn_rect_v1').select(['AGB'], ['r'])).unmask(-9999, False)
ok = 0
for pid, p in J.items():
    pts = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(p['lon'] + (q - 2) * d, p['lat'] - (r - 2) * d), {'i': r * 5 + q}) for r in range(5) for q in range(5)])
    o, t = [None] * 25, [None] * 25
    for f in im.reduceRegions(pts, ee.Reducer.first(), 30, 'EPSG:4326').getInfo()['features']:
        g = f['properties']; o[g['i']], t[g['i']] = (None if g[k] < -9998 else round(g[k], 3) for k in 'or')
    v = p['d']['qcnr']; igual = sum(a == b or (a is not None and b is not None and abs(a - b) < .02) for a, b in zip(v, t)); ok += igual
    print(pid, 'retificada reproduzida', igual, '/25 | centro', v[12], '→ original', o[12], '| média', round(sum(x or 0 for x in v) / 25, 2), '→', round(sum(x or 0 for x in o) / 25, 2)); p['d']['qcnr'] = o
assert ok >= 220, ok
json.dump(J, open(M + '/dados.json', 'w', encoding='utf8'), ensure_ascii=False); print('gravado')
