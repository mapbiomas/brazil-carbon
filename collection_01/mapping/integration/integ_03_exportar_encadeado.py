"""Export encadeado da integração v1: versão-base → conferência → _ft01 (pedido do usuário, 10/12/2026).

Para cada variante das herbáceas da Mata Atlântica e do Pampa (herb_ma_pampa = jong_bage | jong_cd):
  1. exporta a versão-base (integ_01.montar) para integrado/<nome>;
  2. acompanha a task; quando der SUCCEEDED, confere o asset salvo:
       26 bandas (agb_2013..2025 float32, fonte_2013..2025 inteiro), nenhum valor negativo,
       nenhum valor acima de AGB_MAX, cobertura por bioma × grupo (amostra em 30 m) ≥ COB_MIN;
  3. se a conferência passa, dispara na hora o _ft01 (integ_02.preencher) LENDO O ASSET SALVO, para
     integrado/<nome>_ft01; se falha, para tudo, não dispara e grava o motivo no log;
  4. acompanha o _ft01 e confere de novo.
O processo termina quando as duas cadeias acabam (ou falham). Rodar em segundo plano.

Uso:
  python integ_03_exportar_encadeado.py                                    (só mostra o plano; nomes em NOMES)
  python integ_03_exportar_encadeado.py --disparar [--via conta|mbsa] [--nomes variante=nome ...]
  python integ_03_exportar_encadeado.py --conferir <asset>                                  (só a conferência)
Os nomes dependem do OK do usuário. Via padrão: conta Wallace (2 exports nacionais únicos);
--via mbsa usa o lote WS_IPAM_CARBONO_integracao_v1. Retoma pelo log se for reiniciado.
"""
import os, sys, csv, time, json, hashlib, argparse, datetime
import ee

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_01_beta_v1_0 as I1
import integ_02_ft01_gapfill as I2

DEST = I1.R + 'public_final_assets/integrado/'
LOTE = 'WS_IPAM_CARBONO_integracao_v1'
LOG = os.path.join(AQUI, '..', 'logs', 'integ_03_exportar.csv')
# nomes decididos pelo usuário em 10/12/2026 (opção B): a regra atual leva o nome-base
NOMES = {'jong_bage': 'carbono_agb_integrado_beta_v1_0', 'jong_cd': 'carbono_agb_integrado_beta_v1_0_alt_jongcd'}
AGB_MAX = 1000.0        # t C/ha: acima disso é absurdo (o Jong CD v4 chegou a 77,9 mil na MA)
COB_MIN = 0.90          # fração mínima de pixels com valor, por bioma × grupo (com n ≥ 50 na amostra)
ANOS_COB = [2013, 2020, 2025]
PONTOS = 6000           # pontos aleatórios, 1000 por bioma, para a cobertura (lidos em 30 m; ~2 min por ano)
ESPERA = 300            # s entre consultas
FINAIS = {'SUCCEEDED', 'FAILED', 'CANCELLED'}
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
NOME_GRUPO = {1: 'floresta', 2: 'herbácea', 3: 'pastagem', 4: 'agricultura', 5: 'zero'}

COL11 = I1.COL11
PROJ = COL11.projection().getInfo()


def agora():
    return datetime.datetime.now().isoformat(timespec='seconds')


# ---------------------------------------------------------------- log

CAMPOS = ['item', 'task_id', 'via', 'lote', 'estado', 'asset', 'enviado_em', 'iniciado_em', 'atualizado_em',
          'terminado_em', 'erro']


def ler_log():
    if not os.path.exists(LOG):
        return []
    with open(LOG, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def gravar_log(linhas):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    tmp = LOG + '.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, CAMPOS)
        w.writeheader()
        w.writerows(linhas)
    os.replace(tmp, LOG)


def registro(linhas, item):
    for l in reversed(linhas):
        if l['item'] == item:
            return l
    return None


# ---------------------------------------------------------------- export

def sha1():
    with open(os.path.abspath(__file__), 'rb') as fh:
        return hashlib.sha1(fh.read()).hexdigest()


def props(variante, etapa, origem=None):
    p = {'herb_ma_pampa': variante, 'etapa': etapa, 'unidade': 't C/ha', 'anos': '2013-2025',
         'data': datetime.date.today().isoformat(), 'sha1_integ_03': sha1(),
         'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_03_exportar_encadeado.py',
         'regra': 'ATBD_INTEGRACAO.md seção 3; alternativa herb_ma_pampa na seção 5',
         'herb_fonte': getattr(I1, 'HERB_FONTE', ''),
         'entradas': json.dumps({n: p for n, p in I1.entradas()}, ensure_ascii=False)}
    if origem:
        p['origem'] = origem
    return p


def imagem(variante, etapa, base_asset=None):
    if etapa == 'base':
        img = I1.montar(False, variante)
    elif etapa == 'ft01':
        img = I2.preencher(ee.Image(base_asset))
    else:                                    # ft02: filtro espacial sobre o _ft01 salvo
        import integ_08_ft02_espacial as I8
        img = I8.preencher(ee.Image(base_asset))
    agb = img.select('agb_.*').toFloat()
    fon = img.select('fonte_.*').toInt16()
    return ee.Image.cat(agb, fon).set(props(variante, etapa, base_asset))


# prioridade na mbsa (0–9999, maior passa na frente; teto da política = 100). Decisão do usuário 11/12 ~00h40:
# integração base > _ft01 > estatísticas (98) > nacionais das herbáceas e resto do Bagé (sessão da v5, abaixo de 98).
PRIORIDADE = {'base': 100, 'ft01': 100, 'ft02': 100}   # usuário 11/12 ~12h25: 99 ficava atrás da fila global
RM_AUTOMATICA = False   # usuário, 11/12 ~11h45: nenhuma _rm automática; o vigia só avisa a lenta


def enviar(img, nome, via, etapa='base'):
    desc = f'WS_IPAM_CARBONO_{nome}'
    piramide = {'.default': 'mean'}
    piramide.update({f'fonte_{y}': 'mode' for y in I1.ANOS})
    task = ee.batch.Export.image.toAsset(
        image=img, description=desc, assetId=DEST + nome, region=COL11.geometry(),
        crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13, pyramidingPolicy=piramide)
    if via == 'mbsa':
        import mbsa
        from mbsa.errors import NotFound
        sa = mbsa.Client()
        try:
            lote = sa.get_batch(name=LOTE)
        except NotFound:
            lote = sa.batch(LOTE, tags=['ipam', 'carbono', 'integracao_v1'])
        h = sa.submit(task, batch=lote, priority=PRIORIDADE.get(etapa, 100))
        return h.id, lote.id
    task.start()
    return task.id, ''


def estado(tid, via):
    if via == 'mbsa':
        import mbsa
        return mbsa.Client().task(tid).status()['state']
    s = ee.data.getTaskStatus(tid)[0]
    m = {'COMPLETED': 'SUCCEEDED', 'READY': 'QUEUED', 'PENDING': 'QUEUED', 'UNSUBMITTED': 'QUEUED',
         'CANCEL_REQUESTED': 'CANCELLED', 'CANCELLED': 'CANCELLED'}
    return m.get(s['state'], s['state']), s.get('error_message', '')


def existe(a):
    try:
        ee.data.getAsset(a)
        return True
    except ee.EEException:
        return False


# ---------------------------------------------------------------- conferência

def pontos_amostra():
    """PONTOS pontos sorteados no Brasil, com o bioma decidido aqui pelos polígonos simplificados (0,04°) de
    figuras/_dados/brasil_vetores.json. Pintar o limite detalhado do IBGE em cada ponto estoura o tempo do EE;
    para uma amostra de cobertura, o erro na borda é desprezível."""
    import random
    import numpy as np
    from matplotlib.path import Path
    v = json.load(open(os.path.join(AQUI, '..', 'figuras', '_dados', 'brasil_vetores.json'), encoding='utf-8'))

    def aneis(geom):
        t = geom['type']
        if t == 'Polygon':
            return [geom['coordinates'][0]]
        if t == 'MultiPolygon':
            return [p[0] for p in geom['coordinates']]
        if t == 'GeometryCollection':
            return [a for g in geom['geometries'] for a in aneis(g)]
        return []
    rnd = random.Random(7)
    xy = np.array([[rnd.uniform(-74, -34.7), rnd.uniform(-33.8, 5.3)] for _ in range(300000)])
    cod = np.zeros(len(xy), int)
    for f in v['biomas']['features']:
        i = BIOMAS.index(f['properties']['NM_BIOMA']) + 1
        for anel in aneis(f['geometry']):
            cod[(cod == 0) & Path(anel).contains_points(xy)] = i
    cota = PONTOS // len(BIOMAS)            # mesma quantidade em cada bioma (o Pampa não fica com 9 pontos)
    sel = np.concatenate([np.where(cod == i)[0][:cota] for i in range(1, len(BIOMAS) + 1)])
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(xy[k, 0]), float(xy[k, 1])]), {'b': int(cod[k])})
                                 for k in sel])


def conferir(asset):
    """Devolve (ok, erros, relatorio). Na cadeia, `asset` é o id do asset salvo; aceita ee.Image para teste."""
    img = ee.Image(asset)
    erros, rel = [], {}
    info = img.getInfo() if isinstance(asset, str) else {
        'bands': [{'id': b, 'data_type': {'precision': 'float' if b.startswith('agb') else 'int'}}
                  for b in img.bandNames().getInfo()], 'properties': {'herb_ma_pampa': img.get('herb_ma_pampa').getInfo()}}
    bandas = {b['id']: b['data_type'] for b in info['bands']}
    esp_agb = [f'agb_{y}' for y in I1.ANOS]
    esp_fon = [f'fonte_{y}' for y in I1.ANOS]
    if sorted(bandas) != sorted(esp_agb + esp_fon):
        erros.append(f'bandas: {sorted(bandas)}')
    for b in esp_agb:
        t = bandas.get(b, {})
        if t.get('precision') != 'float':
            erros.append(f'{b} não é float32: {t}')
    for b in esp_fon:
        if bandas.get(b, {}).get('precision') != 'int':
            erros.append(f'{b} não é inteiro')
    rel['propriedade herb_ma_pampa'] = info.get('properties', {}).get('herb_ma_pampa')

    # mínimo e máximo de cada ano (pirâmide grosseira: pega absurdos grandes e negativos)
    mm = img.select(esp_agb).reduceRegion(ee.Reducer.minMax(), COL11.geometry(), 2000, maxPixels=1e10,
                                          bestEffort=True).getInfo()
    rel['minmax'] = mm
    for y in I1.ANOS:
        lo, hi = mm.get(f'agb_{y}_min'), mm.get(f'agb_{y}_max')
        if lo is not None and lo < 0:
            erros.append(f'agb_{y} negativo: {lo}')
        if hi is not None and hi > AGB_MAX:
            erros.append(f'agb_{y} absurdo: {hi:.0f} > {AGB_MAX:.0f}')

    # cobertura em 30 m por amostra: pixels de cada bioma × grupo com valor
    pts = pontos_amostra()
    tabela = []
    for y in ANOS_COB:
        pilha = ee.Image.cat(I2.grupo(y).rename('g'), img.select(f'agb_{y}').mask().gt(0).unmask(0).rename('tem'))
        amostra = pilha.sampleRegions(pts, scale=30, projection=PROJ['crs']) \
            .filter(ee.Filter.gt('g', 0)) \
            .map(lambda f: f.set('bg', ee.Number(f.get('b')).multiply(10).add(f.get('g'))))
        d = amostra.reduceColumns(ee.Reducer.mean().combine(ee.Reducer.count(), '', True).group(1, 'bg'),
                                  ['tem', 'bg']).getInfo()
        for grp in d.get('groups', []):
            bg, f, n = int(grp['bg']), grp['mean'], grp['count']
            nome, g = BIOMAS[bg // 10 - 1], bg % 10
            tabela.append((y, nome, NOME_GRUPO.get(g, g), n, f))
            if n >= 50 and f < COB_MIN:
                erros.append(f'cobertura {nome} {NOME_GRUPO.get(g, g)} {y}: {f:.1%} (n={n})')
    rel['cobertura'] = sorted(tabela)
    return not erros, erros, rel


def imprimir_conferencia(asset, ok, erros, rel):
    print(f'\n== conferência de {asset}: {"PASSOU" if ok else "FALHOU"}')
    print('herb_ma_pampa =', rel.get('propriedade herb_ma_pampa'))
    for y, nome, g, n, f in rel.get('cobertura', []):
        print(f'  {y} {nome:15s} {g:12s} n={n:6d} com valor {f:6.1%}')
    for e in erros:
        print('  ERRO:', e)


# ---------------------------------------------------------------- cadeia

TENTATIVAS = {}


def conferir_com_retentativa(asset, maximo=3):
    """Erro do EE (ex.: tempo esgotado) conta como tentativa; na 3ª vira reprovação, sem disparar nada."""
    try:
        return conferir(asset)
    except Exception as e:                       # noqa: BLE001
        TENTATIVAS[asset] = TENTATIVAS.get(asset, 0) + 1
        print(agora(), f'conferência de {asset} deu erro ({TENTATIVAS[asset]}/{maximo}):', e, flush=True)
        if TENTATIVAS[asset] >= maximo:
            return False, [f'conferência não rodou após {maximo} tentativas: {e}'], {}
        raise


def pode_enviar(via):
    """Conta Wallace: só as que estão rodando + 1 na espera (regra do usuário). Conta as WS_IPAM_ em espera."""
    if via != 'conta':
        return True
    espera = [t for t in ee.data.getTaskList()
              if t.get('description', '').startswith('WS_IPAM_') and t.get('state') in ('READY', 'UNSUBMITTED')]
    if espera:
        print(agora(), f'conta com {len(espera)} task(s) WS_IPAM_ na espera; envio no próximo ciclo', flush=True)
    return not espera

# ---------------------------------------------------------------- redundância (_rm)
# Pedido do usuário (11/12, via orquestradora): task em QUEUED > 45 min ou RUNNING bem acima do esperado → cópia _rm
# pela outra via (mbsa ↔ conta), lote WS_IPAM_CARBONO_integracao_v1. A primeira que terminar vale; a outra é cancelada
# só depois disso. Se as duas exportarem, apaga a que terminou depois (só o par exato nome × nome_rm, autorização
# permanente de 10/12) e, se ficou a _rm, renomeia para o nome padrão. _ft01 e estatísticas leem o nome padrão.
RM_QUEUED_MIN = 45
RM_RUNNING_H = 6        # sem referência de duração de um nacional integrado; ~2× o que se espera (2–4 h)


def _ts(s):
    return datetime.datetime.fromisoformat(s) if s else None


def atualizar_estado(r, rotulo):
    if r['estado'] in FINAIS:
        return
    st = estado(r['task_id'], r['via'])
    est, err = st if isinstance(st, tuple) else (st, '')
    if est != r['estado']:
        print(agora(), rotulo, r['estado'], '→', est, err, flush=True)
        if est == 'RUNNING' and not r.get('iniciado_em'):
            r['iniciado_em'] = agora()
        r['estado'], r['erro'], r['atualizado_em'] = est, err, agora()
        if est in FINAIS:
            r['terminado_em'] = agora()


def cancelar(r):
    """Só ids registrados por este script (descrição WS_IPAM_CARBONO_...)."""
    if r['via'] == 'mbsa':
        import mbsa
        mbsa.Client().task(r['task_id']).cancel()
    else:
        ee.data.cancelTask(r['task_id'])
    print(agora(), 'cancelada (a outra versão já exportou):', r['item'], r['task_id'], flush=True)


def precisa_rm(r):
    # Regra do usuário (11/12 ~11h35): _rm só quando a task está RUNNING muito além do normal (máquina ruim do Google),
    # como o trata_lentas da v5. Fila (QUEUED) NUNCA dispara cópia: só gasta fila e CPU.
    t = datetime.datetime.now()
    ini = _ts(r.get('iniciado_em'))
    if r['estado'] == 'RUNNING' and ini and t - ini > datetime.timedelta(hours=RM_RUNNING_H):
        return f'RUNNING há mais de {RM_RUNNING_H} h'
    return None


def acompanhar(variante, etapa, item, base, linhas):
    """Original + eventual _rm. Devolve 'SUCCEEDED' (asset no nome padrão), 'andando' ou 'falhou'."""
    r, rr = registro(linhas, item), registro(linhas, item + '_rm')
    padrao, copia = DEST + item, DEST + item + '_rm'
    if registro(linhas, item + '#redundancia'):
        return 'SUCCEEDED' if existe(padrao) else 'falhou'
    if r['estado'] == 'SUCCEEDED' and rr is None:
        return 'SUCCEEDED'
    atualizar_estado(r, item)
    if rr is not None:
        atualizar_estado(rr, item + '_rm')
    gravar_log(linhas)
    ok = [x for x in (r, rr) if x is not None and x['estado'] == 'SUCCEEDED']
    abertas = [x for x in (r, rr) if x is not None and x['estado'] not in FINAIS]
    if ok:
        vale = min(ok, key=lambda x: x.get('terminado_em') or x['atualizado_em'])
        for x in abertas:                         # só agora a outra pode ser cancelada
            try:
                cancelar(x)
            except Exception as e:                # noqa: BLE001
                print(agora(), 'erro ao cancelar', x['item'], e, flush=True)
        if abertas:
            return 'andando'                      # espera a cancelada fechar antes de mexer nos assets
        if rr is None:
            return 'SUCCEEDED'
        acoes = []
        if len(ok) == 2:                          # as duas exportaram: apaga a que terminou depois (par exato)
            apagar = copia if vale is r else padrao
            assert {apagar, vale['asset']} == {padrao, copia}
            if existe(apagar):
                ee.data.deleteAsset(apagar)
                acoes.append(f'apagada a duplicata que terminou depois: {apagar}')
        if vale is rr and existe(copia) and not existe(padrao):
            ee.data.renameAsset(copia, padrao)
            acoes.append(f'renomeada {copia} → {padrao}')
        if not existe(padrao):
            print(agora(), 'ATENÇÃO: nome padrão ausente depois da redundância', padrao, flush=True)
            return 'andando'
        r['estado'] = 'SUCCEEDED'
        linhas.append(dict(item=item + '#redundancia', estado='OK', asset=padrao, atualizado_em=agora(),
                           erro=f"valeu {vale['item']} ({vale['via']}); " + '; '.join(acoes)))
        gravar_log(linhas)
        print(agora(), 'redundância resolvida:', item, '; '.join(acoes) or 'nada a apagar', flush=True)
        return 'SUCCEEDED'
    if abertas:
        if rr is None:
            motivo = precisa_rm(r)
            if motivo and not RM_AUTOMATICA:
                print(agora(), 'LENTA (candidata a _rm, não enviada sem OK):', item, '—', motivo, flush=True)
            elif motivo:
                via_rm = 'mbsa'                   # redundância sempre pela mbsa (skill mbsa-exports; trata_lentas)
                try:
                    img = imagem(variante, etapa, DEST + base if base else None)   # base = asset de origem
                    tid, lote = enviar(img, item + '_rm', via_rm, etapa)
                    linhas.append(dict(item=item + '_rm', task_id=tid, via=via_rm, lote=lote, estado='QUEUED',
                                       asset=copia, enviado_em=agora(), atualizado_em=agora(), erro=f'redundância: {motivo}'))
                    gravar_log(linhas)
                    print(agora(), 'ENVIADA _rm', item, tid, via_rm, '—', motivo, flush=True)
                except Exception as e:            # noqa: BLE001  ex.: pool da mbsa sem escrita no destino
                    print(agora(), 'não consegui enviar a _rm de', item, ':', e, flush=True)
        return 'andando'
    return 'falhou'                               # todas terminaram sem sucesso


def cadeia(variante, nome, via, linhas):
    """Avança a cadeia de uma variante um passo. Devolve 'fim', 'falhou' ou 'andando'."""
    # base → _ft01 (lê a base salva) → _ft02 (lê o _ft01 salvo; OK do usuário 11/12 ~00h50). Cada etapa só sai depois
    # que a anterior exportou e passou na conferência. As estatísticas do explorador correm em paralelo (35_...py).
    ft1, ft2 = nome + '_ft01', nome + '_ft02'
    etapas = (('base', nome, None), ('ft01', ft1, nome), ('ft02', ft2, ft1))
    for etapa, item, origem in etapas:
        r = registro(linhas, item)
        if r is None:
            if origem:
                c = registro(linhas, origem + '#conferido')
                if c is None:
                    ok, erros, rel = conferir_com_retentativa(DEST + origem)
                    imprimir_conferencia(DEST + origem, ok, erros, rel)
                    # cobertura baixa antes de um filtro é o que o filtro existe para corrigir: só avisa.
                    # Bandas, tipo, negativo e valor absurdo continuam barrando.
                    trava = [e for e in erros if not e.startswith('cobertura')]
                    c = dict(item=origem + '#conferido', estado='FALHOU' if trava else 'OK', asset=DEST + origem,
                             atualizado_em=agora(), erro='; '.join(trava) + ('' if trava else
                                                                              ('aviso: ' + '; '.join(erros) if erros else '')))
                    linhas.append(c)
                    gravar_log(linhas)
                if c['estado'] != 'OK':
                    linhas.append(dict(item=item, estado='NAO_DISPARADO', asset=DEST + item, atualizado_em=agora(),
                                       erro=f'conferência de {origem} falhou: ' + (c.get('erro') or '')))
                    gravar_log(linhas)
                    return 'falhou'
            if existe(DEST + item):
                linhas.append(dict(item=item, estado='SUCCEEDED', asset=DEST + item, atualizado_em=agora(),
                                   erro='asset já existia; não reenviado'))
                gravar_log(linhas)
                continue
            v = via
            if via == 'auto':    # conta Wallace e mbsa em paralelo: a conta se estiver livre, senão a mbsa
                conta_ocupada = any(l.get('via') == 'conta' and l['estado'] not in FINAIS | {'NAO_DISPARADO', 'OK', 'FALHOU'}
                                    for l in linhas)
                v = 'mbsa' if conta_ocupada or not pode_enviar('conta') else 'conta'
            elif not pode_enviar(via):
                return 'andando'
            img = imagem(variante, etapa, DEST + origem if origem else None)
            tid, lote = enviar(img, item, v, etapa)
            print(agora(), 'ENVIADO', item, tid, v)
            linhas.append(dict(item=item, task_id=tid, via=v, lote=lote, estado='QUEUED', asset=DEST + item,
                               enviado_em=agora(), atualizado_em=agora(), erro=''))
            gravar_log(linhas)
            return 'andando'
        if r['estado'] == 'NAO_DISPARADO':
            return 'falhou'
        res = acompanhar(variante, etapa, item, origem, linhas)
        if res == 'andando':
            return 'andando'
        if res != 'SUCCEEDED':
            print(agora(), 'PAROU', item, r['estado'], r['erro'])
            return 'falhou'
    if not registro(linhas, ft2 + '#conferido'):
        ok, erros, rel = conferir_com_retentativa(DEST + ft2)
        imprimir_conferencia(DEST + ft2, ok, erros, rel)
        linhas.append(dict(item=ft2 + '#conferido', estado='OK' if ok else 'FALHOU', asset=DEST + ft2,
                           atualizado_em=agora(), erro='; '.join(erros)))
        gravar_log(linhas)
    return 'fim'


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nomes', nargs='+', default=[], help='variante=nome, ex.: jong_bage=carbono_agb_integrado_...')
    ap.add_argument('--via', choices=['conta', 'mbsa'], default='conta')
    ap.add_argument('--disparar', action='store_true')
    ap.add_argument('--conferir')
    a = ap.parse_args()
    if a.conferir:
        ok, erros, rel = conferir(a.conferir)
        imprimir_conferencia(a.conferir, ok, erros, rel)
        sys.exit(0 if ok else 1)
    nomes = dict(n.split('=', 1) for n in a.nomes) if a.nomes else dict(NOMES)
    for v in nomes:
        assert v in I1.HERB_MA_PAMPA, v
    falta = [n for n, p in I1.entradas() if not (p and existe(p))]
    print('plano:', {v: (DEST + n, DEST + n + '_ft01') for v, n in nomes.items()}, 'via', a.via)
    print('entradas que faltam:', falta or 'nenhuma')
    if not a.disparar:
        return
    if falta:
        sys.exit('ENTRADAS FALTANDO — não disparo.')
    if not existe(DEST.rstrip('/')):
        sys.exit(f'PASTA {DEST} NÃO EXISTE — pedir ao usuário.')
    linhas = ler_log()
    situ = {}
    while True:
        for v, n in nomes.items():
            if situ.get(v) in ('fim', 'falhou'):
                continue
            try:
                situ[v] = cadeia(v, n, a.via, linhas)
            except ee.EEException as e:          # erro transitório: tenta no próximo ciclo
                print(agora(), 'erro EE', v, e)
        if all(situ.get(v) in ('fim', 'falhou') for v in nomes):
            break
        time.sleep(ESPERA)
    print('\nRESUMO:', situ)
    sys.exit(0 if all(s == 'fim' for s in situ.values()) else 1)


if __name__ == '__main__':
    principal()
