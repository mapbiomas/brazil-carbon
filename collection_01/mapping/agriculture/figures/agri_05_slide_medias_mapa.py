"""Agricultura: números e mapa para o slide do workshop (11/12/2026). Não exporta nada.

1. Média de carbono (t C/ha) de cana (20) e silvicultura (9) sobre os pixels MapBiomas (Col. 11), Brasil,
   com a mesma imagem do agri_03b montada em memória (o asset ainda estava exportando).
   Média ponderada por área: amostragem regular em ESCALA m (padrão 300), com a classe no pixel de 30 m.
2. Faixa municipal (p5–p95) da tabela 03_saidas/agricultura_v2_municipios.csv.
3. Miniatura do mapa de agricultura 2025 (4 grupos) com o limite dos biomas IBGE 2026 -> 03_saidas/figuras/.
Uso: python agri_05_slide_medias_mapa.py [escala]
"""
import ee, os, sys, json, urllib.request
import pandas as pd

ESCALA = int(sys.argv[1]) if len(sys.argv) > 1 else 300
ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
SAI = os.path.join(AQUI, '..', '03_saidas')
FIG = os.path.join(SAI, 'figuras')
os.makedirs(FIG, exist_ok=True)
TAB = os.path.join(SAI, 'agricultura_v2_municipios.csv')
C11 = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v1'
MUN = 'projects/ee-ipam/assets/IBGE/IBGE_BR_Municipios_2025'
BIO = 'projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026'

t = pd.read_csv(TAB, dtype={'cd_mun': str})
d = ee.Dictionary({r.cd_mun: [round(r.cana, 4), round(r.silv2013, 4), round(r.silv2022, 4)] for r in t.itertuples()})
nac = [round(t.cana.mean(), 4), round(t.silv2013.mean(), 4), round(t.silv2022.mean(), 4)]
fc = ee.FeatureCollection(MUN).filter(ee.Filter.inList('CD_MUN', d.keys()))
fc = fc.map(lambda f: f.set({'cana': ee.List(d.get(f.get('CD_MUN'))).get(0),
                             'silv13': ee.List(d.get(f.get('CD_MUN'))).get(1),
                             'silv22': ee.List(d.get(f.get('CD_MUN'))).get(2)}))
cana = ee.Image().float().paint(fc, 'cana').unmask(nac[0])
s13 = ee.Image().float().paint(fc, 'silv13').unmask(nac[1])
s22 = ee.Image().float().paint(fc, 'silv22').unmask(nac[2])
c11 = ee.Image(C11)
bio = ee.FeatureCollection(BIO)
br = bio.geometry().bounds()

res = {}
for y in (2013, 2025):
    c = c11.select(f'classification_{y}')
    silv = s13.add(s22.subtract(s13).multiply(min(y - 2013, 9) / 9))
    img = ee.Image.cat([cana.updateMask(c.eq(20)).rename('cana'), silv.updateMask(c.eq(9)).rename('silv')])
    r = img.reduceRegion(ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True), br, ESCALA,
                         maxPixels=1e13, tileScale=16).getInfo()
    res[y] = r
    print(y, json.dumps(r))

for col in ('cana', 'silv2013', 'silv2022'):
    print('municipal', col, 'p5', round(t[col].quantile(.05), 1), 'p95', round(t[col].quantile(.95), 1),
          'min', round(t[col].min(), 1), 'max', round(t[col].max(), 1))

# mapa 2025: 1 temporárias, 2 perenes, 3 cana, 4 silvicultura
c = c11.select('classification_2025')
g = c.remap([39, 40, 41, 62, 35, 46, 47, 48, 20, 9], [1, 1, 1, 1, 2, 2, 2, 2, 3, 4], 0).selfMask()
vis = g.visualize(min=1, max=4, palette=['e974ed', 'd082de', 'db7093', '7a5900'])
fundo = ee.Image(1).clip(bio).visualize(palette=['f1f1ee'])
linha = ee.Image().byte().paint(bio, 1, 1).visualize(palette=['333333'])
comp = ee.ImageCollection([fundo, vis, linha]).mosaic()
url = comp.getThumbURL({'region': br, 'dimensions': 1800, 'format': 'png', 'crs': 'EPSG:4326'})
out = os.path.join(FIG, 'agri_mapa_2025_bruto.png')
urllib.request.urlretrieve(url, out)
print('mapa', out)
json.dump({str(k): v for k, v in res.items()}, open(os.path.join(SAI, f'agri_05_medias_{ESCALA}m.json'), 'w'))
