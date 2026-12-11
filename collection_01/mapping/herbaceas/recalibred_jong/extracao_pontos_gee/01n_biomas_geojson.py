"""[09/12/2026] Baixa o limite de biomas IBGE 2026 simplificado (para figuras offline).
Saída: dados_externos/biomas_ibge2026_simpl.geojson
"""
import os, json, ee
ee.Initialize(project='mapbiomas-brazil')
D = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
fc = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
print(fc.first().propertyNames().getInfo())
fc = fc.map(lambda f: f.setGeometry(f.geometry().simplify(2000)))
gj = fc.getInfo()
out = os.path.join(D, 'dados_externos', 'biomas_ibge2026_simpl.geojson')
json.dump(gj, open(out, 'w', encoding='utf-8'))
print(out, len(gj['features']))
