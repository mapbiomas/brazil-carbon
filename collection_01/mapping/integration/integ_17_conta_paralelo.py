"""Cópia pela CONTA do usuário (sem cancelar a mbsa), pedido do usuário 11/12 ~12h30.
Mesmos grafos da mbsa; assets com sufixo _rm (a primeira via que terminar vale; a outra é cancelada; se a _rm vencer,
renomeia para o nome padrão). Ordem: _ft02_kg primeiro, depois _ft02, _ft02_kg_classe, _ft02_t_int, _ft01.
Uso: py integ_17_conta_paralelo.py [go]   (sem 'go' só monta e lista)"""
import sys, ee
import integ_03_exportar_encadeado as I3
import integ_16_plataforma_kg as I16
import integ_08_ft02_espacial as I8
I2 = I3.I2
BASE = I3.DEST + 'carbono_agb_integrado_beta_v1_0'
ft01 = I3.imagem('jong_bage', 'ft01', BASE)
f2 = I8.preencher(I2.preencher(ee.Image(BASE)))
ft02 = ee.Image.cat(f2.select('agb_.*').toFloat(), f2.select('fonte_.*').toInt16()).set(
    I3.props('jong_bage', 'ft02', BASE + ' (ft01+ft02 em memória)'))
N = 'carbono_agb_integrado_beta_v1_0'
pir_f = {'.default': 'mean', **{f'fonte_{y}': 'mode' for y in I3.I1.ANOS}}
itens = [
    (N + '_ft02_kg', I16.kg(ft02.select('agb_.*')), {'.default': 'mean'}),
    (N + '_ft02', ft02, pir_f),
    (N + '_ft02_kg_classe', I16.kg_classe(ft02.select('agb_.*')), {'.default': 'sample'}),
    (N + '_ft02_t_int', I16.t_int(ft02.select('agb_.*'), 'uint16'), {'.default': 'mean'}),
    (N + '_ft01', ft01, pir_f),
]
for nome, img, pir in itens:
    img = img.set('origem', BASE + ' (filtros em memória; cópia pela conta)')
    t = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_CARBONO_{nome}_rm', assetId=I3.DEST + nome + '_rm',
        region=I3.COL11.geometry(), crs=I3.PROJ['crs'], crsTransform=I3.PROJ['transform'], maxPixels=1e13,
        pyramidingPolicy=pir)
    if len(sys.argv) > 1 and sys.argv[1] == 'go':
        t.start(); print('ENVIADA conta', nome + '_rm', t.id, flush=True)
    else:
        print('montada', nome + '_rm')
