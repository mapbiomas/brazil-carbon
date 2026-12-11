"""04: gatilho pós-export das herbáceas v3. Roda solto (Start-Process) e espera, em voltas de 10 min:
  1. todas as cartas de 03_saidas/20_cartas_lista.txt com SUCCEEDED em 03_saidas/21_export_log.csv (teste tres_testes)
  2. envia as 13 tabelas de estatística (03_estatisticas_v3.py --enviar) via mbsa
  3. espera as 13 tabelas existirem, baixa o CSV (--baixar) e gera gráficos e mapas (--figuras)
  4. grava 03_saidas/22_PRONTO.txt com o horário
Não reenvia cartas (isso é do agendador 02_export_herbaceas_v3.py --agendar). Log: 03_saidas/22_gatilho.log.
"""
import os, subprocess, sys, time, datetime as dt
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v3'
ANOS = list(range(2013, 2026))
PY = [sys.executable, '-W', 'ignore', os.path.join(D, '03_estatisticas_v3.py')]
ee.Initialize(project='mapbiomas-brazil')


def log(*m):
    print(dt.datetime.now().isoformat(timespec='seconds'), *m, flush=True)


def cartas_prontas():
    cartas = [l.strip() for l in open(os.path.join(S, '20_cartas_lista.txt'), encoding='utf-8') if l.strip()]
    L = pd.read_csv(os.path.join(S, '21_export_log.csv'), dtype=str).fillna('')
    ok = set(L[(L.teste == 'tres_testes') & (L.estado == 'SUCCEEDED')].carta)
    return len(ok & set(cartas)), len(cartas)


def existe(a):
    try:
        ee.data.getAsset(a); return True
    except ee.EEException:
        return False


while True:
    n, tot = cartas_prontas()
    log('cartas prontas', n, 'de', tot)
    if n >= tot:
        break
    time.sleep(600)

log('cartas completas; enviando estatísticas')
subprocess.run(PY + ['--enviar'])
while True:
    falta = [y for y in ANOS if not existe(f'{PASTA}/estatisticas_{y}')]
    log('tabelas faltando', falta)
    if not falta:
        break
    time.sleep(600)
subprocess.run(PY + ['--baixar'])
subprocess.run(PY + ['--figuras'])
open(os.path.join(S, '22_PRONTO.txt'), 'w', encoding='utf-8').write(dt.datetime.now().isoformat(timespec='seconds') + '\n')
log('pronto: 03_saidas/22_estatisticas_v3.csv e 03_saidas/22_figuras/')
