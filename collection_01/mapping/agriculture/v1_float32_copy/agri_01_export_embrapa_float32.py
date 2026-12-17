"""Cópia float32 do carbono agrícola Embrapa (primeira versão da Coleção 1).

Origem em float64 (13 bandas carbon_stock_2013..2025, t C/ha) -> entregas/agricultura_brasil_embrapa_v1
com bandas b2013..b2025 em float32. Sem mudar valores, máscara nem grade (crs/crsTransform da origem).
Um único export pela conta GEE do projeto (projeto mapbiomas-brazil). Para se o destino já existir.
"""
import ee, os, hashlib, sys

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.abspath(__file__)
SHA1 = hashlib.sha1(open(AQUI, 'rb').read()).hexdigest()
SCRIPT = 'mapbiomas-carbono/collection_00/02_codigo/' + os.path.basename(AQUI)  # origem gravada nas propriedades dos mapas já exportados

SRC = 'projects/ee-ipam/assets/MAPBIOMAS/CARBON/AGRICULTURE/C_agriculture_c11_2013_2025'
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas'
DST = PASTA + '/agricultura_brasil_embrapa_v1'
TASK = 'WS_IPAM_CARBONO_agricultura_brasil_embrapa_v1'
ANOS = range(2013, 2026)


def existe(a):
    try:
        ee.data.getAsset(a)
        return True
    except ee.EEException:
        return False


if existe(DST):
    sys.exit(f'PARADO: destino já existe: {DST}')
if not existe(PASTA):
    ee.data.createAsset({'type': 'FOLDER'}, PASTA)
    print('pasta criada:', PASTA)

info = ee.data.getAsset(SRC)
g = info['bands'][0]['grid']
assert all(b['grid'] == g for b in info['bands']), 'bandas com grades diferentes'
assert [b['id'] for b in info['bands']] == [f'carbon_stock_{y}' for y in ANOS]
t = g['affineTransform']
crs = g['crsCode']
ct = [t['scaleX'], t.get('shearX', 0), t['translateX'], t.get('shearY', 0), t['scaleY'], t['translateY']]
w, h = g['dimensions']['width'], g['dimensions']['height']
x0, y0 = t['translateX'], t['translateY']
x1, y1 = x0 + w * t['scaleX'], y0 + h * t['scaleY']
regiao = ee.Geometry.Rectangle([x0, y1, x1, y0], crs, False)

img = (ee.Image(SRC)
       .select([f'carbon_stock_{y}' for y in ANOS], [f'b{y}' for y in ANOS])
       .toFloat()
       .set({'origem': SRC, 'responsavel': 'Embrapa', 'data_copia': '2026-12-10',
             'script': SCRIPT, 'sha1': SHA1, 'transformacao': 'double → float32',
             'unidade': 't C/ha', 'classes': '9,20,35,39,40,41,46,47,48,62'}))

task = ee.batch.Export.image.toAsset(
    image=img, description=TASK, assetId=DST, region=regiao, crs=crs, crsTransform=ct,
    maxPixels=1e13, pyramidingPolicy={'.default': 'mean'})
task.start()
print('sha1', SHA1)
print('task', task.id, task.status()['state'])
