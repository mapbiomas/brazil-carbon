"""01l: área das classes de interesse (máscara frouxa) por carta 1:250.000.

Máscara frouxa = pixel que, em algum ano de 2013 a 2025 (Col. 11), foi
  classe 7 (savana alagada, beta), 11 (campo alagado/pantanoso), 12 (campo), 29 (afloramento rochoso, zerado na integração)
  50 (restinga herbácea), 77 (formação herbáceo-arbustiva, antiga 13) ou 84 (marisma).
  Classes 4 e 15 ficam fora (decisão de 08/12/2026; só entram para comparar com outras predições).
Área aproximada: soma de pixelArea amostrada na escala ESC (sem export; getInfo em lotes).
Saída: 03_saidas/20_cartas_interesse.csv
"""
import os
import ee
import pandas as pd

ee.Initialize(project='mapbiomas-brazil')

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', '..', '03_saidas', '20_cartas_interesse.csv')
ESC = 120  # m; suficiente para filtrar cartas

col = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
anos = list(range(2013, 2026))
biomas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old')
pantanal = ee.Image(0).paint(biomas.filter(ee.Filter.eq('Bioma', 'Pantanal')), 1)

CLASSES = [7, 11, 12, 29, 50, 77, 84]  # 7 = savana alagada (beta); 77 = antiga 13 (Formação Herbáceo Arbustiva); 84 = Marisma; 29 zerado na integração; 4 e 15 fora


def interesse(ano):
    c = col.select(f'classification_{ano}')
    return c.remap(CLASSES, [1] * len(CLASSES), 0).rename('m').toByte()

frouxa = ee.ImageCollection([interesse(a) for a in anos]).max().selfMask()
area = ee.Image.pixelArea().divide(1e4).rename('ha')  # ha
img = area.updateMask(frouxa).addBands(ee.Image.pixelArea().divide(1e4).rename('ha_carta'))

cartas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas')
lista = cartas.toList(1000)
n = cartas.size().getInfo()
linhas = []
for i in range(0, n, 100):
    lote = ee.FeatureCollection(lista.slice(i, i + 100))
    r = img.reduceRegions(lote, ee.Reducer.sum(), scale=ESC, tileScale=4).getInfo()
    for f in r['features']:
        p = f['properties']
        linhas.append({'grid_name': p['grid_name'], 'ha_interesse': p.get('ha', 0) or 0,
                       'ha_carta': p.get('ha_carta', 0) or 0})
    print(i + 100, 'de', n)

d = pd.DataFrame(linhas)

# 2ª passada: cartas que deram 0 a 120 m são conferidas a 30 m (basta 1 pixel para a carta entrar)
zeros = d.loc[d.ha_interesse <= 0, 'grid_name'].tolist()
d['pixel_30m'] = d.ha_interesse > 0
for g in zeros:
    geo = cartas.filter(ee.Filter.eq('grid_name', g)).geometry()
    v = frouxa.unmask(0).reduceRegion(ee.Reducer.max(), geo, 30, maxPixels=1e10, tileScale=4).values().get(0).getInfo()
    d.loc[d.grid_name == g, 'pixel_30m'] = bool(v)
    print('carta zerada a 120 m:', g, '-> tem pixel a 30 m?', bool(v))
d['entra'] = d.pixel_30m
d['frac'] = d.ha_interesse / d.ha_carta
d = d.sort_values('ha_interesse', ascending=False)
d.to_csv(SAIDA, index=False)
print(d.describe())
print(int(d.entra.sum()), 'cartas entram (ao menos 1 pixel);', int((~d.entra).sum()), 'ficam fora')
