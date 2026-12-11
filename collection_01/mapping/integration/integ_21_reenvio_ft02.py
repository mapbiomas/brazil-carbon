"""Reenvio pela mbsa do _ft02 e do _ft02_kg (as cópias da conta foram canceladas por fora às 14h27 de 11/12/2026).
Mesmos grafos do integ_17 (ft01 + ft02 em memória a partir da base salva); lote _final, prioridade 100, sem _rm."""
import ee, mbsa
import integ_03_exportar_encadeado as I3
import integ_16_plataforma_kg as I16
import integ_08_ft02_espacial as I8
from mbsa.errors import NotFound
I2 = I3.I2
BASE = I3.DEST + 'carbono_agb_integrado_beta_v1_0'
N = 'carbono_agb_integrado_beta_v1_0'
f2 = I8.preencher(I2.preencher(ee.Image(BASE)))
ft02 = ee.Image.cat(f2.select('agb_.*').toFloat(), f2.select('fonte_.*').toInt16()).set(
    I3.props('jong_bage', 'ft02', BASE + ' (ft01+ft02 em memória)'))
pir_f = {'.default': 'mean', **{f'fonte_{y}': 'mode' for y in I3.I1.ANOS}}
sa = mbsa.Client()
try:
    lote = sa.get_batch(name='WS_IPAM_CARBONO_integracao_v1_final')
except NotFound:
    lote = sa.batch('WS_IPAM_CARBONO_integracao_v1_final', tags=['ipam', 'carbono', 'integracao_v1'])
for nome, img, pir in ((N + '_ft02', ft02, pir_f),
                       (N + '_ft02_kg', I16.kg(ft02.select('agb_.*')).set('origem', BASE + ' (filtros em memória)'), {'.default': 'mean'})):
    if I3.I1.existe(I3.DEST + nome):
        print('já existe', nome); continue
    t = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_CARBONO_{nome}', assetId=I3.DEST + nome,
        region=I3.COL11.geometry(), crs=I3.PROJ['crs'], crsTransform=I3.PROJ['transform'], maxPixels=1e13,
        pyramidingPolicy=pir)
    h = sa.submit(t, batch=lote, priority=100)
    print('ENVIADA', nome, h.id, flush=True)
