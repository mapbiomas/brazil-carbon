"""Congela a floresta da Caatinga (entrega do GT) em entregas/ (integração v1, 10/12/2026).

Origem: CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado. São 637 imagens (13 anos × 49 bacias) com banda AGB em
int32, Mg/ha × 100, sem LandTrendr. É o asset final, indicado pelo usuário em 10/12.
Destino: entregas/florestal_caatinga_gt_v1, uma imagem com 13 bandas b2013..b2025, float32, t C/ha.
Transformação: C = AGB / 100 × 0,47. Por ano faz o mosaico das bacias, sem recortar classe nem bioma
(a integração escolhe). Grade da Col. 11. Um único export pela conta do usuário. Para se o destino já existir.
"""
import ee, os, hashlib, sys

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.abspath(__file__)
SHA1 = hashlib.sha1(open(AQUI, 'rb').read()).hexdigest()
SCRIPT = 'mapbiomas-carbono/collection_00/02_codigo/' + os.path.basename(AQUI)

SRC = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado'
DST = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/florestal_caatinga_gt_v1'
TASK = 'WS_IPAM_CARBONO_florestal_caatinga_gt_v1'
ANOS = range(2013, 2026)
COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')

try:
    ee.data.getAsset(DST)
    sys.exit(f'PARADO: destino já existe: {DST}')
except ee.EEException:
    pass

col = ee.ImageCollection(SRC)
n = col.size().getInfo()
assert n == 637, f'esperava 637 imagens, achei {n}'
bandas = [col.filter(ee.Filter.eq('year', y)).select('AGB').mosaic().multiply(0.0047).toFloat().rename(f'b{y}')
          for y in ANOS]
img = ee.Image.cat(bandas).set({
    'origem': SRC, 'responsavel': 'GT Caatinga', 'data_copia': '2026-12-10', 'script': SCRIPT, 'sha1': SHA1,
    'transformacao': 'AGB (Mg/ha × 100, int32) ÷ 100 × 0,47 → t C/ha; mosaico das 49 bacias por ano; float32',
    'unidade': 't C/ha', 'classes': '3,4,5,6,49 (a integração recorta)', 'landtrendr': 'não'})

proj = COL11.select(0).projection().getInfo()
regiao = col.geometry().bounds(1000)
task = ee.batch.Export.image.toAsset(image=img, description=TASK, assetId=DST, region=regiao, crs=proj['crs'],
                                     crsTransform=proj['transform'], maxPixels=1e13,
                                     pyramidingPolicy={'.default': 'mean'})
task.start()
print('sha1', SHA1)
print('task', task.id, task.status()['state'])
