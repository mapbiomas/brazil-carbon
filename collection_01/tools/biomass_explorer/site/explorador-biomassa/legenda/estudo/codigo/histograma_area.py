"""Histograma de área do mapa de carbono (Coleção 1), por bioma, grupo de cobertura e ano, 2013-2025.

Conta o mapa inteiro (sem amostra). Para cada pixel de 30 m:
  valor  = carbono em g C/m² (asset _gm2, int16; 1 g C/m² = 0,01 t C/ha)
  caixa  = 0 se valor <= 0; senão 1 + floor(ln(valor) / 0,005)   (caixas de ~0,5% em log)
  grupo  = cobertura da Coleção 11 no mesmo ano: 1 floresta e savana, 2 herbácea nativa,
           3 pastagem e mosaico, 4 agricultura, 5 silvicultura, 0 outros
  chave  = grupo * 10000 + caixa
Soma a área real do pixel (ha) por chave, dentro de cada bioma (IBGE 2026). A região é o retângulo do
bioma e o limite entra como máscara (paint), o que deixa a tarefa leve. Uso: python histograma_area.py [anos]
Saída: uma tabela (asset) por bioma e ano, uma linha por chave. Envio pela mbsa, em lote.
"""
import ee, mbsa, csv, os, datetime as dt
from mbsa.errors import NotFound
ee.Initialize(project='mapbiomas-brazil')
P = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/'
G = ee.Image(P + 'mapbiomas_brazil_collection1_aboveground_biomass_carbon_gm2_v1')
COL = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
BIO = ee.FeatureCollection('projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026')
DEST = P + '_trabalho/'
DE = [3, 4, 5, 6, 49, 7, 11, 12, 29, 50, 77, 84, 15, 21, 9, 18, 19, 20, 35, 36, 39, 40, 41, 46, 47, 48, 62]
PARA = [1] * 5 + [2] * 7 + [3] * 2 + [5] + [4] * 12
BIOMAS = {'Amazônia': 'amazonia', 'Caatinga': 'caatinga', 'Cerrado': 'cerrado', 'Mata Atlântica': 'mata_atlantica', 'Pampa': 'pampa', 'Pantanal': 'pantanal'}
import sys
ANOS = [int(a) for a in sys.argv[1:]] or list(range(2013, 2026))
LOG = 'histograma_area_log_v2.csv'   # v1 falhou: linha sem geometria


def chave(ano):
    v = G.select(f'aboveground_biomass_carbon_gm2_{ano}')
    k = COL.select(f'classification_{ano}').remap(DE, PARA, 0)
    b = v.max(1).log().divide(0.005).floor().add(1).where(v.lte(0), 0).int()
    return k.multiply(10000).add(b).rename('k').updateMask(v.mask())


feitos = set()
if os.path.exists(LOG):
    feitos = {r['item'] for r in csv.DictReader(open(LOG, encoding='utf8'))}
sa = mbsa.Client()
NOME = 'WS_IPAM_CARBONO_paleta_histograma'
try:
    lote = sa.get_batch(name=NOME)
except NotFound:
    lote = sa.batch(NOME, tags=['ipam', 'carbono', 'paleta'])
print('lote', lote.id, lote.url, flush=True)
novo = not os.path.exists(LOG)
f = open(LOG, 'a', newline='', encoding='utf8'); w = csv.writer(f)
if novo:
    w.writerow(['item', 'task_id', 'via', 'lote', 'asset', 'enviado_em'])
for nome, cod in BIOMAS.items():
    fb = BIO.filter(ee.Filter.eq('NM_BIOMA', nome))
    mascara = ee.Image(0).paint(fb, 1).selfMask()      # limite real do bioma como máscara
    geom = fb.geometry().bounds()                       # região leve: só o retângulo
    for ano in ANOS:
        item = f'histograma_{cod}_{ano}'
        if item in feitos:
            continue
        img = ee.Image.pixelArea().divide(1e4).addBands(chave(ano)).updateMask(mascara)
        res = img.reduceRegion(ee.Reducer.sum().group(1, 'k'), geom, 30, maxPixels=1e13, tileScale=4)
        fc = ee.FeatureCollection(ee.List(res.get('groups')).map(lambda g: ee.Feature(ee.Geometry.Point([-50, -15]), ee.Dictionary(g))))
        asset = DEST + 'hist_paleta_' + cod + '_' + str(ano) + '_v2'
        t = ee.batch.Export.table.toAsset(collection=fc, description='WS_IPAM_CARBONO_' + item + '_v2', assetId=asset)
        h = sa.submit(t, batch=lote)
        w.writerow([item, h.id, 'mbsa', lote.id, asset, dt.datetime.now().isoformat(timespec='seconds')]); f.flush()
        print(item, h.id, flush=True)
f.close()
print('enviadas', flush=True)
