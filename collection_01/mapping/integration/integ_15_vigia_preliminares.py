"""Vigia único das tabelas preliminares 2013/2025 (substitui os laços do PowerShell, que morreram no reinício da sessão).
A cada 5 min, enquanto houver algo pendente:
  - integ_12b --baixar   (sem município; resumo parcial a cada tabela nova)
  - integ_13  --baixar   (rápidas bioma × classe com filtros em memória; resumo parcial)
  - municipais: se a task nacional de uma versão × ano FALHOU, envia a versão dividida por UF (integ_12c, mbsa, 98);
    integ_12c --baixar junta nacional/UFs em numeros_30m.csv
  - integ_14 (coropléticos munic/UF) para cada versão assim que as tabelas por município de 2013 e 2025 existirem
Não cancela nada. Log: integracao_v1/logs/integ_15_vigia.log
"""
import csv, datetime, os, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
LOG = os.path.join(AQUI, '..', 'logs', 'integ_15_vigia.log')
FIG = os.path.join(AQUI, '..', 'figuras', 'preliminar_2013_2025')
NACIONAIS_MUN = {  # versão, ano → task nacional (integ_12, 07h07)
    ('principal', 2013): 'be22878d-7ad8-4932-9714-04562eef48b0', ('principal', 2025): '603ab57e-6339-4da0-bd34-3ff330072ae9',
    ('alt_jongcd', 2013): 'c548991d-6769-4ac4-bb76-f7aceede6d11', ('alt_jongcd', 2025): '809bf6c8-4849-413f-a147-c6f4a2c42625'}


def log(*m):
    t = datetime.datetime.now().isoformat(timespec='seconds') + ' ' + ' '.join(map(str, m))
    print(t, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(t + '\n')


def roda(*args, timeout=1800):
    try:
        r = subprocess.run([PY, '-X', 'utf8', '-u', *args], cwd=AQUI, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout)
        out = (r.stdout + r.stderr).strip().splitlines()
        return out[-1] if out else ''
    except subprocess.TimeoutExpired:
        return 'tempo esgotado'


def ja_dividida(var, y):
    arq = os.path.join(FIG, 'export_log_mun_por_uf.csv')
    if not os.path.exists(arq):
        return False
    return any(l['item'].startswith(f'prelim_nac_mun_{var}_{y}_uf') for l in csv.DictReader(open(arq, encoding='utf-8')))


def main():
    log('vigia das preliminares ligado, PID', os.getpid())
    feito = {'sem_mun': False, 'rapida': False, 'mun': False, 'coro_principal': False}
    while not all(feito.values()):
        if not feito['sem_mun']:
            r = roda('integ_12b_sem_municipio.py', '--baixar'); feito['sem_mun'] = r.startswith('pronto'); log('sem município:', r[:200])
        if not feito['rapida']:
            r = roda('integ_13_rapida_bioma_classe.py', '--baixar'); feito['rapida'] = r.startswith('pronto'); log('rápidas:', r[:200])
        if not feito['mun']:
            try:
                import mbsa
                sa = mbsa.Client()
                for (v, y), tid in NACIONAIS_MUN.items():
                    if v != 'principal':      # alt cancelada (11/12 ~11h35)
                        continue
                    if sa.task(tid).status()['state'] == 'FAILED' and not ja_dividida(v, y):
                        log('municipal nacional falhou:', v, y, '→ envia dividida por UF')
                        log(roda('integ_12c_municipio_por_uf.py', '--exportar', v, str(y)))
            except Exception as e:      # noqa: BLE001
                log('erro ao checar municipais:', e)
            r = roda('integ_12c_municipio_por_uf.py', '--baixar'); feito['mun'] = r.startswith('pronto'); log('municipais:', r[:200])
        for v in ('principal',):
            k = f'coro_{v}'
            if not feito[k]:
                ok = roda('-c', f"import sys; sys.argv=['x']; import integ_14_mapas_municipio_uf as C; print('sim' if C.pronto('{v}') else 'nao')")
                if ok == 'sim':
                    r = roda('integ_14_mapas_municipio_uf.py', '--versao', v, timeout=3600); feito[k] = r.startswith('pronto')
                    log('coropléticos', v, ':', r[:200])
        if not all(feito.values()):
            time.sleep(300)
    log('FIM: tudo baixado e desenhado')


if __name__ == '__main__':
    main()
