"""05: export duplicado de uma carta lenta (corrida entre duas tasks) — v3 tres_testes.
Envia a cópia para {asset}_b e acompanha as duas a cada 2 min:
  - se a original (A) terminar primeiro: cancela B e apaga {asset}_b se existir;
  - se B terminar primeiro: copia {asset}_b -> {asset} (id canônico), cancela A, apaga {asset}_b.
    O agendador (02 --agendar) vê A CANCELLED, encontra o asset canônico e marca SUCCEEDED; o gatilho 22 segue o log.
Assim só um asset fica na coleção (sem duplicar nas estatísticas) e nenhum script em execução precisa mudar.
Uso: py 05_duplicata_carta.py SE-22-Z-D            (log: 03_saidas/23_duplicata_<carta>.log)
"""
import os, sys, time, runpy, datetime as dt
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
CARTA = sys.argv[1]
sys.argv = ['02', '--teste', 'tres_testes', '--carta', CARTA]   # sem ação: só carrega as funções do 02
G = runpy.run_path(os.path.join(D, '02_export_herbaceas_v3.py'))
ee, FINAIS = G['ee'], G['FINAIS']
import mbsa
sa = mbsa.Client()


def log(*m):
    print(dt.datetime.now().isoformat(timespec='seconds'), *m, flush=True)


L = pd.read_csv(os.path.join(S, '21_export_log.csv'), dtype=str).fillna('')
r = L[(L.teste == 'tres_testes') & (L.carta == CARTA)].iloc[-1]
A, ASSET = r.task_id, r.asset
ASSET_B = ASSET + '_b'

t = ee.batch.Export.image.toAsset(
    image=G['anual_tres'](G['geom_carta'](CARTA)).set({'carta': CARTA, 'teste': 'tres_testes', 'versao': 'v3', 'unidade': 't C/ha',
                                                       'fator_C': G['FC'], 'duplicata': 'corrida com ' + A}),
    description=f'WS_IPAM_herbaceas_v3_tres_testes_{CARTA.replace("-", "_")}_b', assetId=ASSET_B,
    region=G['geom_carta'](CARTA).bounds(), crs='EPSG:4326', crsTransform=G['CRS_T'], maxPixels=1e13,
    pyramidingPolicy={'.default': 'mean'})
B = sa.submit(t).id
log('enviada B', B, '->', ASSET_B, '| A =', A)

while True:
    sa_, sb = sa.task(A).status(), sa.task(B).status()
    ea, eb = sa_.get('state'), sb.get('state')
    log('A', ea, round(sa_.get('progress') or 0, 3), '| B', eb, round(sb.get('progress') or 0, 3))
    if ea == 'SUCCEEDED':
        if eb not in FINAIS:
            sa.task(B).cancel(); log('B cancelada')
        time.sleep(60)
        if G['existe'](ASSET_B):
            ee.data.deleteAsset(ASSET_B); log('apagado', ASSET_B)
        break
    if eb == 'SUCCEEDED':
        if not G['existe'](ASSET):
            ee.data.copyAsset(ASSET_B, ASSET); log('copiado', ASSET_B, '->', ASSET)
        if ea not in FINAIS:
            sa.task(A).cancel(); log('A cancelada')
        ee.data.deleteAsset(ASSET_B); log('apagado', ASSET_B)
        break
    if ea in FINAIS and eb in FINAIS:
        log('as duas falharam; o agendador reenvia a original'); break
    time.sleep(120)
log('fim')
