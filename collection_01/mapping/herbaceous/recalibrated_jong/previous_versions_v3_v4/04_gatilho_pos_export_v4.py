"""04 v4: gatilho pós-export das herbáceas v4 (voltas de 10 min). Espera:
  - todas as cartas de 20_cartas_lista.txt com SUCCEEDED em 28_export_log.csv (teste dois_testes)
  - BRASIL_v4/mediana_brasil existir
  - a Eliana fiel (BRASIL_v3/eliana_original_brasil ou, na falta, a coleção tres_testes, que já está completa)
Então: 03_estatisticas_v4.py --enviar, espera as 13 tabelas, --baixar, --figuras, grava 03_saidas/22_v4_PRONTO.txt.
Log: 03_saidas/22_v4_gatilho.log. Não toca no v3.
"""
import os, subprocess, sys, time, datetime as dt
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
V4 = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v4'
ANOS = list(range(2013, 2026))
PY = [sys.executable, '-W', 'ignore', os.path.join(D, '03_estatisticas_v4.py')]
ee.Initialize(project='mapbiomas-brazil')


def log(*m):
    print(dt.datetime.now().isoformat(timespec='seconds'), *m, flush=True)


def existe(x):
    try:
        ee.data.getAsset(x); return True
    except ee.EEException:
        return False


def cartas_prontas():
    cartas = [l.strip() for l in open(os.path.join(S, '20_cartas_lista.txt'), encoding='utf-8') if l.strip()]
    L = pd.read_csv(os.path.join(S, '28_export_log.csv'), dtype=str).fillna('')
    ok = set(L[(L.teste == 'dois_testes') & (L.estado == 'SUCCEEDED')].carta)
    return len(ok & set(cartas)), len(cartas)


while True:
    try:
        n, tot = cartas_prontas(); med = existe(f'{V4}/mediana_brasil')
        log('cartas v4 prontas', n, 'de', tot, '| mediana_brasil', med)
        if n >= tot and med:
            break
    except Exception as e:
        log('erro lendo estado', e)
    time.sleep(600)

log('entradas completas; enviando estatísticas v4')
subprocess.run(PY + ['--enviar'])
while True:
    falta = [y for y in ANOS if not existe(f'{V4}/estatisticas_{y}')]
    log('tabelas v4 faltando', falta)
    if not falta:
        break
    time.sleep(600)
subprocess.run(PY + ['--baixar'])
subprocess.run(PY + ['--figuras'])
open(os.path.join(S, '22_v4_PRONTO.txt'), 'w', encoding='utf-8').write(dt.datetime.now().isoformat(timespec='seconds') + '\n')
log('pronto: 03_saidas/22_v4/')
