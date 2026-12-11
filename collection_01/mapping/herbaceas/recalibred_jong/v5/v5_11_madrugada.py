"""Vigia da madrugada (10→11/12/2026). OK do usuário para seguir sem esperar por ele. Roda em ciclos de 10 min:
  1 levantamento   espera as 10 tabelas de cenas anômalas (lote mbsa) -> v5_09 --baixar
  2 cartas_F       cada fluxo com as 549 cartas prontas (os agendadores rodam à parte, com --sem-nacional)
  3 refazer_F      cartas afetadas por cena anômala E exportadas sem o filtro -> reexporta em {PASTA}/{F}_f (sufixo _f),
                   pela mbsa em lote; NÃO apaga nada (o nacional usa a refeita no lugar da antiga)
  4 nacional_F     mosaico (cartas sem as substituídas + refeitas) -> {PASTA}/{F}_brasil, lote WS_IPAM_herbaceas_v5_nacional
  5 comparacao     v5_04 --enviar (lote) -> espera tabelas -> --baixar, --figuras; v5_12 (validação por bioma)
  6 resumo         03_saidas/33_v5/RESUMO_MADRUGADA.md
Falha numa etapa: registra e para só aquela etapa (e as que dependem dela). Exclusão: nenhuma (só os agendadores apagam o
par original/_rm, regra autorizada). Estado: 03_saidas/33_v5_madrugada_estado.json; log: 33_v5_madrugada.log.
"""
import json, os, subprocess, sys, time, traceback
import ee
import mbsa
import v5_00_e0_comum as C

PY = sys.executable
D = os.path.dirname(os.path.abspath(__file__))
EST = os.path.join(C.S, '33_v5_madrugada_estado.json')
LOG = os.path.join(C.S, '33_v5_madrugada.log')
SCRIPT = {'jong_bage': 'v5_01_jong_bage.py', 'jong_cd': 'v5_02_jong_cd.py'}
FLUXOS = list(SCRIPT)
ANOS = list(range(2013, 2026))
sa = mbsa.Client()


def log(*x):
    linha = f'{C.agora()} ' + ' '.join(map(str, x))
    print(linha, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(linha + '\n')


def le():
    return json.load(open(EST, encoding='utf-8')) if os.path.exists(EST) else {}


def grava(E):
    json.dump(E, open(EST + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(EST + '.tmp', EST)


def roda(args, saida):
    with open(os.path.join(C.S, saida), 'a', encoding='utf-8') as f:
        return subprocess.run([PY, '-W', 'ignore', '-u'] + args, cwd=D, stdout=f, stderr=subprocess.STDOUT).returncode


def dispara(args, saida):
    f = open(os.path.join(C.S, saida), 'a', encoding='utf-8')
    return subprocess.Popen([PY, '-W', 'ignore', '-u'] + args, cwd=D, stdout=f, stderr=subprocess.STDOUT).pid


def vivo(pid):
    out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], capture_output=True, text=True).stdout
    return str(pid) in out


def prontas(fluxo, cartas=None):
    L = C.Agendador(fluxo, None, {}, None).le_log()
    ok = set(L.loc[L.estado == 'SUCCEEDED', 'carta'])
    cartas = cartas or C.lista_cartas()
    aberta = set(L.loc[~L.estado.isin(C.FINAIS | {'CANCEL_REQUESTED'}), 'carta'])
    falhas = [c for c in cartas if c not in ok and c not in aberta and
              (L[(L.carta == c) & (L.estado != 'CANCELADA_LOTE')].shape[0] >= C.MAX_TENT)]
    return len([c for c in cartas if c in ok]), len(cartas), falhas


def lote_counts(nome):
    try:
        return sa.get_batch(name=nome).status().get('counts', {})
    except Exception as e:
        return {'erro': str(e)[:100]}


def passo(E):
    # 1 levantamento
    if E.get('levantamento') not in ('ok', 'falhou'):
        partes = [C.existe(f'{C.PASTA}/levantamento_anom/parte_{k}') for k in range(10)]
        cnt = lote_counts('WS_IPAM_herbaceas_v5_levantamento')
        if all(partes):
            rc = roda(['v5_09_levantar_cenas_anom.py', '--baixar'], '33_v5_madrugada_saidas.log')
            E['levantamento'] = 'ok' if rc == 0 else 'falhou'
            log('levantamento', E['levantamento'], 'rc', rc)
        elif cnt.get('FAILED'):
            E['levantamento'] = 'falhou'; log('levantamento FALHOU', cnt)
        else:
            log('levantamento: partes prontas', sum(partes), '/10', cnt)

    for F in FLUXOS:
        # 2 cartas
        if E.get(f'cartas_{F}') != 'ok':
            n, tot, falhas = prontas(F)
            if n == tot:
                E[f'cartas_{F}'] = 'ok'; log('cartas', F, 'ok', n)
            elif falhas:
                E[f'cartas_{F}'] = f'falhou: {len(falhas)} cartas sem sucesso após {C.MAX_TENT} tentativas'
                E[f'falhas_{F}'] = falhas; log('cartas', F, 'FALHOU', falhas[:20])
            else:
                log('cartas', F, n, '/', tot)
            continue
        # 3 refazer
        r = E.get(f'refazer_{F}', '')
        if r == '':
            if E.get('levantamento') == 'falhou':
                E[f'refazer_{F}'] = 'pulado (levantamento falhou)'; log('refazer', F, 'pulado'); continue
            if E.get('levantamento') != 'ok':
                continue
            import pandas as pd
            A = pd.read_csv(os.path.join(C.S, '33_v5_cenas_anom.csv'))
            com_filtro = set(ee.ImageCollection(f'{C.PASTA}/{F}').filter(ee.Filter.notNull(['filtro_cena']))
                             .aggregate_array('carta').getInfo())
            lista = sorted(set(A.carta) - com_filtro)
            arq = os.path.join(C.S, f'33_v5_refazer_{F}.txt')
            open(arq, 'w', encoding='utf-8').write('\n'.join(lista))
            E[f'refazer_lista_{F}'] = lista
            if not lista:
                E[f'refazer_{F}'] = 'ok'; log('refazer', F, 'nenhuma carta afetada'); continue
            pid = dispara([SCRIPT[F], '--agendar', '--sufixo', '_f', '--lista', arq, '--sem-nacional'],
                          f'33_v5_agendar_{F}_f.log')
            E[f'refazer_{F}'] = 'rodando'; E[f'refazer_pid_{F}'] = pid
            log('refazer', F, len(lista), 'cartas -> agendador _f pid', pid)
            continue
        if r == 'rodando':
            lista = E[f'refazer_lista_{F}']
            n, tot, falhas = prontas(F + '_f', lista)
            if n == tot:
                E[f'refazer_{F}'] = 'ok'; log('refazer', F, 'ok', n)
            elif falhas or not vivo(E[f'refazer_pid_{F}']):
                E[f'refazer_{F}'] = f'falhou ({n}/{tot}; falhas {falhas[:10]})'; log('refazer', F, 'FALHOU', n, tot, falhas[:10])
            else:
                log('refazer', F, n, '/', tot)
            continue
        if not (r == 'ok' or r.startswith('pulado')):
            continue   # refazer falhou: nacional desse fluxo para
        # 4 nacional
        aid = f'{C.PASTA}/{F}_brasil'
        nac = E.get(f'nacional_{F}', '')
        if nac == '':
            if C.existe(aid):
                E[f'nacional_{F}'] = 'ok'; continue
            refeitas = E.get(f'refazer_lista_{F}', [])
            base = ee.ImageCollection(f'{C.PASTA}/{F}')
            if refeitas:
                base = base.filter(ee.Filter.inList('carta', refeitas).Not()).merge(ee.ImageCollection(f'{C.PASTA}/{F}_f'))
            n = base.aggregate_count_distinct('carta').getInfo()
            if n != 549:
                E[f'nacional_{F}'] = f'falhou: mosaico com {n} cartas'; log('nacional', F, 'FALHOU contagem', n); continue
            img = base.mosaic().toFloat().set({'fluxo': F, 'versao': 'v5', 'unidade': 't C/ha', 'n_cartas': n,
                                               'n_refeitas_filtro_cena': len(refeitas), 'refazer': r,
                                               'criado': C.agora()})
            t = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v5_{F}_brasil', assetId=aid,
                                              region=C.BIOMAS.geometry().bounds(), crs='EPSG:4326', crsTransform=C.crs_t(),
                                              maxPixels=1e13, pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
            h = sa.submit(t, batch=C.lote_mbsa(sa, 'WS_IPAM_herbaceas_v5_nacional'))
            E[f'nacional_{F}'] = 'rodando'; E[f'nacional_task_{F}'] = h.id
            log('nacional', F, 'enviado', h.id, '| refeitas', len(refeitas))
        elif nac == 'rodando':
            st = sa.task(E[f'nacional_task_{F}']).status()
            if st['state'] == 'SUCCEEDED' and C.existe(aid):
                E[f'nacional_{F}'] = 'ok'; log('nacional', F, 'ok', aid)
            elif st['state'] in ('FAILED', 'CANCELLED'):
                E[f'nacional_{F}'] = f'falhou: {st.get("errorMessage")}'; log('nacional', F, 'FALHOU', st.get('errorMessage'))
            else:
                log('nacional', F, st['state'])

    # 5 comparação
    if all(E.get(f'nacional_{F}') == 'ok' for F in FLUXOS):
        cmp_ = E.get('comparacao', '')
        if cmp_ == '':
            rc = roda(['v5_04_comparar_v4_v5.py', '--enviar'], '33_v5_madrugada_saidas.log')
            E['comparacao'] = 'tabelas' if rc == 0 else f'falhou: enviar rc {rc}'; log('comparação enviar rc', rc)
        elif cmp_ == 'tabelas':
            falta = [y for y in ANOS for x in (f'{C.PASTA}/estatisticas_{y}', f'{C.PASTA}/p99_{y}') if not C.existe(x)]
            cnt = lote_counts('WS_IPAM_herbaceas_v5_estatisticas')
            if not falta:
                rc1 = roda(['v5_04_comparar_v4_v5.py', '--baixar'], '33_v5_madrugada_saidas.log')
                rc2 = roda(['v5_04_comparar_v4_v5.py', '--figuras'], '33_v5_madrugada_saidas.log')
                rc3 = roda(['v5_12_validar_mapas.py'], '33_v5_madrugada_saidas.log')
                E['comparacao'] = 'ok' if rc1 == rc2 == rc3 == 0 else f'parcial: baixar {rc1} figuras {rc2} validação {rc3}'
                log('comparação', E['comparacao'])
            elif cnt.get('FAILED'):
                E['comparacao'] = f'falhou: tabelas {cnt}'; log('comparação FALHOU', cnt)
            else:
                log('comparação: faltam', len(falta), 'tabelas', cnt)
    elif any(str(E.get(f'nacional_{F}', '')).startswith('falhou') for F in FLUXOS) or \
            any(str(E.get(f'refazer_{F}', '')).startswith('falhou') for F in FLUXOS) or \
            any(str(E.get(f'cartas_{F}', '')).startswith('falhou') for F in FLUXOS):
        E['comparacao'] = E.get('comparacao') or 'parada: falta nacional'
    return E


def resumo(E):
    L = ['# Herbáceas v5: madrugada de 10→11/12/2026', '', f'Gerado em {C.agora()}.', '', '| Etapa | Situação |', '|---|---|']
    for k in ['levantamento'] + [f'{e}_{F}' for F in FLUXOS for e in ('cartas', 'refazer', 'nacional')] + ['comparacao']:
        L.append(f'| {k} | {E.get(k, "não chegou")} |')
    L += ['', 'Endereços:']
    for F in FLUXOS:
        L += [f'- cartas: `{C.PASTA}/{F}`; refeitas: `{C.PASTA}/{F}_f` ({len(E.get(f"refazer_lista_{F}", []))})',
              f'- nacional: `{C.PASTA}/{F}_brasil`']
    L += ['- tabelas: `03_saidas/33_v5/` (comparacao_v4_v5_por_bioma.csv, estatisticas_v4_v5.csv, p99_bioma_ano.csv, '
          'validacao_cv_logo_por_bioma.csv, validacao_mapas_por_bioma.csv, figuras *.png)',
          '- cenas anômalas: `03_saidas/33_v5_cenas_anom.csv`; log do vigia: `03_saidas/33_v5_madrugada.log`']
    open(os.path.join(C.S, '33_v5', 'RESUMO_MADRUGADA.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def terminou(E):
    c = E.get('comparacao', '')
    return c == 'ok' or c.startswith('falhou') or c.startswith('parcial') or c.startswith('parada')


if __name__ == '__main__':
    os.makedirs(os.path.join(C.S, '33_v5'), exist_ok=True)
    log('vigia iniciado')
    while True:
        E = le()
        try:
            E = passo(E)
        except Exception as e:
            log('ERRO no ciclo (segue no próximo):', type(e).__name__, str(e)[:300]); log(traceback.format_exc()[-800:])
        grava(E); resumo(E)
        if terminou(E):
            log('vigia terminou:', E.get('comparacao')); break
        time.sleep(600)
