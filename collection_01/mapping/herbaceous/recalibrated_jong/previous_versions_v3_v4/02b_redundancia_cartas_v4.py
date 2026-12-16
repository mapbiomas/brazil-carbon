"""02b v4: cópias redundantes de cartas travadas no mbsa.
Para cada carta: 1 cópia pelo mbsa (sufixo _rm) + 1 pela conta própria (sufixo _rc), mesma imagem de
02_export_herbaceas_v4.task_de, gravadas na coleção dois_testes.
Acompanhamento: quando toda carta estiver coberta (original SUCCEEDED no log OU alguma cópia SUCCEEDED):
  - se alguma só foi coberta por cópia: encerra o agendador (--agendar), grava SUCCEEDED no log
    (o gatilho 04 lê o log) e dispara --nacional;
  - senão o agendador segue normal.
Cópias da conta própria ainda abertas depois que a carta foi coberta são canceladas; as do mbsa não têm cancel.
Duplicatas na coleção são idênticas (mesmo cálculo), então o mosaic não muda.
Uso: python 02b_redundancia_cartas_v4.py SC-24-Y-C SD-23-Z-A
Log: 03_saidas/28b_redundancia.log
"""
import os, sys, time, subprocess, datetime as dt
import pandas as pd

CARTAS = sys.argv[1:]
D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
LOG = os.path.join(S, '28_export_log.csv')
EXP = os.path.join(D, '02_export_herbaceas_v4.py')

sys_argv = sys.argv
sys.argv = [EXP, '--checar', '--carta', CARTAS[0]]
src = open(EXP, encoding='utf-8').read().split('# ------------------------------------------------------------------ main')[0]
M = {'__file__': EXP, '__name__': 'exp_v4'}
exec(compile(src, EXP, 'exec'), M)
sys.argv = sys_argv
ee = M['ee']
import mbsa
sa = mbsa.Client()
FIM_RUIM = {'FAILED', 'CANCELLED', 'CANCELED', 'CANCELLING'}


def log(*m):
    print(dt.datetime.now().isoformat(timespec='seconds'), *m, flush=True)


def aid(c, suf):
    return M['asset_de']('dois_testes', c) + suf


def task(c, suf):
    t = M['task_de']('dois_testes', c)
    t.config['assetExportOptions']['earthEngineDestination']['name'] = aid(c, suf)
    t.config['description'] = f'WS_IPAM_herbaceas_v4_dois_testes_{c.replace("-", "_")}{suf}'
    return t


VIAS = [('_rm', 'mbsa')]  # tudo pelo mbsa (pedido 09/12); conta própria ('_rc', 'conta') desligada
JA = {}  # cópias já enviadas em execuções anteriores (lidas do próprio log)
LOG_R = os.path.join(S, '28b_redundancia.log')
for f in [LOG_R, LOG_R + '.1']:
    if os.path.exists(f):
        for l in open(f, encoding='utf-8', errors='ignore'):
            p = l.split()
            if len(p) >= 6 and p[1] == 'enviada':
                JA[(p[3], p[4])] = (p[2], p[5])
copias = []  # dicts: carta, suf, via, id, obj
for c in CARTAS:
    for suf, via in VIAS:
        if (c, suf) in JA:
            copias.append(dict(carta=c, suf=suf, via=via, id=JA[(c, suf)][1], obj=None))
            log('reaproveitada', via, c, suf, JA[(c, suf)][1]); continue
        if M['existe'](aid(c, suf)):
            log('já existe', aid(c, suf)); copias.append(dict(carta=c, suf=suf, via=via, id='', obj=None)); continue
        t = task(c, suf)
        if via == 'mbsa':
            h = sa.submit(t); tid = h.id if hasattr(h, 'id') else str(h); obj = None
        else:
            t.start(); tid = t.id; obj = t
        copias.append(dict(carta=c, suf=suf, via=via, id=tid, obj=obj))
        log('enviada', via, c, suf, tid)


def estado(k):
    if not k['id']:
        return 'SUCCEEDED' if M['existe'](aid(k['carta'], k['suf'])) else 'FAILED'
    try:
        s = sa.task(k['id']).status()['state'] if k['via'] == 'mbsa' else k['obj'].status()['state']
    except Exception as e:
        return f'?{type(e).__name__}'
    return {'COMPLETED': 'SUCCEEDED'}.get(s, s)


def orig_ok(c):
    L = pd.read_csv(LOG, dtype=str).fillna('')
    return 'SUCCEEDED' in set(L[(L.teste == 'dois_testes') & (L.carta == c)].estado)


while True:
    est = {(k['carta'], k['suf']): estado(k) for k in copias}
    cob = {}
    for c in CARTAS:
        if orig_ok(c):
            cob[c] = 'orig'
        else:
            ok = [k for k in copias if k['carta'] == c and est[(c, k['suf'])] == 'SUCCEEDED']
            cob[c] = ok[0]['suf'] if ok else None
    log('cobertura', cob, '| cópias', est)
    if all(cob.values()):
        break
    abertas = [c for c in CARTAS if not cob[c] and any(est[(c, k['suf'])] not in FIM_RUIM for k in copias if k['carta'] == c)]
    if len(abertas) < sum(1 for c in CARTAS if not cob[c]):
        log('alguma carta sem cópia viva; segue esperando a original do mbsa')
    time.sleep(120)

for k in copias:
    if k['via'] == 'conta' and k['obj'] is not None and estado(k) not in FIM_RUIM | {'SUCCEEDED'}:
        k['obj'].cancel(); log('cancelada cópia conta própria (carta já coberta)', k['carta'])

so_copia = {c: s for c, s in cob.items() if s != 'orig'}
if not so_copia:
    log('originais venceram; agendador segue normal'); sys.exit(0)

out = subprocess.run(['powershell', '-NoProfile', '-Command',
                      "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                      "Where-Object { $_.CommandLine -like '*02_export_herbaceas_v4.py*--agendar*' } | "
                      "ForEach-Object { Stop-Process -Id $_.ProcessId -Force; $_.ProcessId }"], capture_output=True, text=True)
log('agendador encerrado', out.stdout.strip())
time.sleep(5)
L = pd.read_csv(LOG, dtype=str).fillna('')
agora = dt.datetime.now().isoformat(timespec='seconds')
for c, suf in so_copia.items():
    k = [k for k in copias if k['carta'] == c and k['suf'] == suf][0]
    L.loc[len(L)] = dict(carta=c, teste='dois_testes', task_id=k['id'], estado='SUCCEEDED', tentativa=suf.strip('_'),
                         asset=aid(c, suf), enviado_em='', atualizado_em=agora,
                         erro=f'cópia redundante ({k["via"]}); original mbsa ainda aberta')
L.to_csv(LOG + '.tmp', index=False, encoding='utf-8'); os.replace(LOG + '.tmp', LOG)
log('log atualizado', so_copia)
subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', EXP, '--nacional', '--teste', 'dois_testes'])
log('nacional disparado')
