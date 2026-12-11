"""35: estatísticas para o explorador de biomassa (rodada 10/12/2026): 4CN, herbáceas v5, agricultura v2 e integração.

Uma redução por asset × ano, agrupada por bioma IBGE 2026 × classe Col. 11 × código de fonte, com Σ área (ha) e Σ carbono (t C),
arredondados para inteiro (nunca float64). Formato longo, combinado com a sessão de integração:
  produto, etapa, variante, ano, bioma, classe_c11, grupo, fonte_cod, preenchido, area_ha, carbono_tC
  fonte_cod = código base da fonte (integração: 1–5 GT florestal, 10 BAP, 20 Jong CD, 21 Jong Bagé, 30 LAPIG uGPP, 40 Embrapa,
              90 zero; 0 = sem valor). preenchido = 0 valor da base, 2 herdado do passado (_ft01), 3 do futuro (_ft01),
              4 vizinhança da mesma classe e 5 mediana do estrato bioma × ano (_ft02, proposta). Na fonte_YYYY (int16):
              código + 100 × preenchido (confirmado pela sessão de integração em 10/12).
Na tabela do GEE: feature com geometria de ponto fixo (a geometria nula derruba o toAsset) e os grupos em JSON.

Modos (nenhum dispara task sem --disparar; a skill mbsa-exports pede o OK do usuário antes):
  py 35_explorador_estatisticas.py --plano                       lista itens (asset × ano), quais existem e o que já está pronto
  py 35_explorador_estatisticas.py --vigiar [--disparar] [--via mbsa|conta|misto]
        voltas de 10 min: descobre assets novos, (com --disparar) envia as tabelas, acompanha, baixa e chama 36_explorador_paginas.py
  py 35_explorador_estatisticas.py --baixar                      só junta as tabelas prontas no CSV longo
4CN: --asset-4cn CAMINHO --banda-4cn AGB --ano-4cn 2013 --fator-4cn 1 (fator para t C/ha). Sem --asset-4cn, a 4CN fica de fora.
Log (padrão da skill): 03_saidas/35_explorador/35_export_log.csv; CSV longo: 03_saidas/35_explorador/estatisticas_longas.csv.
"""
import argparse, csv, datetime as dt, json, os, re, subprocess, sys, time
import ee

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
OUT = os.path.join(R, '03_saidas', '35_explorador')
LOG = os.path.join(OUT, '35_export_log.csv')
VLOG = os.path.join(OUT, '35_vigia.log')
LONGO = os.path.join(OUT, 'estatisticas_longas.csv')

M = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
PFA = M + 'public_final_assets/'
INTEG = PFA + 'integrado/'
DEST = PFA + '_trabalho/estatisticas_explorador'
LOTE = 'WS_IPAM_CARBONO_estatisticas_integracao'      # nome combinado com a orquestradora (10/12)
# 4CN (resposta do usuário 10/12: "Os dois. O primeiro e o original e o segundo o retificado")
Q4 = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/'
VERS_4CN = {'original': Q4 + 'qcn_brazil_historical_biomass_carbon_v1', 'retificada': Q4 + 'qcn_brazil_historical_biomass_carbon_qcn_rect_v1'}
BANDAS_4CN = ['AGB', 'BGB', 'CDW', 'LITTER', 'TOTAL']    # unidade inferida: t C/ha (A CONFIRMAR com o usuário)
ANO_CLS_4CN = 2010                                        # classe Col. 11 de 2010, como nas tabelas VALIDACAO/*QCN4Com_2010
SLUG = {'Amazônia': 'amazonia', 'Caatinga': 'caatinga', 'Cerrado': 'cerrado', 'Mata Atlântica': 'mata_atlantica',
        'Pampa': 'pampa', 'Pantanal': 'pantanal'}
ANOS = list(range(2013, 2026))
BIOMAS = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
C_FLOR, C_HERB, C_PAST = [3, 4, 5, 6, 49], [7, 11, 12, 29, 50, 77, 84], [15, 21]
C_AGRI = [9, 20, 35, 39, 40, 41, 46, 47, 48, 62]
C_ZERO = [23, 24, 25, 30, 31, 32, 33, 75]
GRUPO = {**{c: 'floresta' for c in C_FLOR}, **{c: 'herbácea' for c in C_HERB}, **{c: 'pastagem' for c in C_PAST},
         **{c: 'agricultura' for c in C_AGRI}, **{c: 'sem vegetação' for c in C_ZERO}}
FINAIS = {'SUCCEEDED', 'FAILED', 'CANCELLED'}
CAMPOS = ['item', 'task_id', 'via', 'lote', 'estado', 'tentativa', 'asset', 'enviado_em', 'iniciado_em', 'atualizado_em',
          'duracao_s', 'erro']

# produtos fixos: (id, asset, padrão da banda, classes onde a área conta, código de fonte)
FIXOS = [
    ('herbaceas_v5', 'jong_bage', M + 'HERBACEAS/BRASIL_v5/jong_bage_brasil', 'b{y}', C_HERB, 21),
    ('herbaceas_v5', 'jong_cd', M + 'HERBACEAS/BRASIL_v5/jong_cd_brasil', 'b{y}', C_HERB, 20),
    ('agricultura_v2', '-', PFA + 'entregas/agricultura_brasil_embrapa_v2', 'b{y}', C_AGRI, 40),
]


def agora():
    return dt.datetime.now().isoformat(timespec='seconds')


def vlog(*m):
    t = agora() + ' ' + ' '.join(map(str, m))
    print(t, flush=True)
    os.makedirs(OUT, exist_ok=True)
    open(VLOG, 'a', encoding='utf-8').write(t + '\n')


def existe(a):
    try:
        ee.data.getAsset(a); return True
    except ee.EEException:
        return False


# ------------------------------------------------------------------ itens

BASES_INTEG = {'carbono_agb_integrado_beta_v1_0': 'jong_bage',            # opção B do usuário (10/12), via sessão de integração
               'carbono_agb_integrado_beta_v1_0_alt_jongcd': 'jong_cd'}


def variante_de(stem):
    if stem in BASES_INTEG:
        return BASES_INTEG[stem]
    s = stem.lower()
    return 'jong_bage' if re.search(r'jong_?bage', s) else 'jong_cd' if re.search(r'jong_?cd', s) else None


def integrados():
    """Descobre os integrados pela listagem de integrado/. Etapa pelo sufixo (_ft01 gapfill, _ft02 filtro espacial;
    sem sufixo = base); variante pelo nome-base (BASES_INTEG; senão jongbage/jongcd no nome). Sufixo _ft00 (nome antigo) é ignorado."""
    try:
        lista = ee.data.listAssets({'parent': INTEG.rstrip('/')}).get('assets', [])
    except ee.EEException:
        return []
    out = []
    for a in lista:
        n = a['name'].split('/')[-1]
        if a['type'] != 'IMAGE' or n.endswith('_rm') or '_alt_jongcd' in n or n.endswith(('_kg', '_kg_classe', '_t_int')):   # alt cancelada pelo usuário (11/12 ~11h35)     # _rm = cópia da redundância da integração (vira o nome padrão)
            continue
        m = re.search(r'_ft(\d\d)$', n)
        if m and m.group(1) == '00':
            continue
        stem = n[:m.start()] if m else n
        var = variante_de(stem)
        if var is None:
            continue
        etapa = f'ft{m.group(1)}' if m else 'base'
        out.append(dict(produto='integracao_v1', etapa=etapa, variante=var, asset=a['name']))
    return out


def itens(a):
    """Lista de dicts (um por asset × ano) com o que existe hoje."""
    its = []
    if a.asset_4cn:
        its.append(dict(produto='4cn', etapa='referencia', variante='-', asset=a.asset_4cn, ano=a.ano_4cn,
                        banda=a.banda_4cn, fator=a.fator_4cn, classes=None, cod=50, integ=False))
    for prod, var, asset, pad, classes, cod in FIXOS:
        if existe(asset):
            its += [dict(produto=prod, etapa='-', variante=var, asset=asset, ano=y, banda=pad.format(y=y), fator=1.0,
                         classes=classes, cod=cod, integ=False) for y in ANOS]
    for g in integrados():
        its += [dict(g, ano=y, banda=f'agb_{y}', fator=1.0, classes=None, cod=None, integ=True) for y in ANOS]
    for i in its:
        i['item'] = re.sub(r'[^A-Za-z0-9_]', '_', f"{i['produto']}_{i['etapa']}_{i['variante']}_{i['ano']}").replace('__', '_')
        i['destino'] = f"{DEST}/{i['item']}"
    return its


# ------------------------------------------------------------------ redução

_BIO = None
def bio_img():
    global _BIO
    if _BIO is None:
        fc = ee.FeatureCollection(PFA + 'auxiliares/biomas_ibge_2026')
        im = ee.Image(0)
        for k, n in BIOMAS.items():
            im = im.where(ee.Image(0).paint(fc.filter(ee.Filter.eq('Bioma', n)), 1).eq(1), k)
        _BIO = (im.toInt(), fc.geometry().bounds())
    return _BIO


COL11 = None
def feature(i):
    """ee.Feature com a redução do item (geometria de ponto fixo; grupos em JSON com inteiros)."""
    global COL11
    if COL11 is None:
        COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    bio, regiao = bio_img()
    ano_cls = i['ano']
    classe = COL11.select(f'classification_{ano_cls}')
    img = ee.Image(i['asset'])
    agb = img.select(i['banda']).multiply(i['fator'])
    ha = ee.Image.pixelArea().divide(1e4)
    if i['integ']:
        fonte = img.select(f"fonte_{i['ano']}").unmask(0).toInt()
        area_m = classe.gt(0)
    else:
        fonte = agb.mask().gt(0).multiply(i['cod']).unmask(0).toInt()
        area_m = classe.remap(i['classes'], [1] * len(i['classes']), 0) if i['classes'] else classe.gt(0)
        area_m = area_m.Or(agb.mask().gt(0))
    chave = bio.multiply(1000000).add(classe.unmask(0).multiply(1000)).add(fonte).rename('chave').updateMask(area_m.And(bio.gt(0)))
    tc = agb.unmask(0).multiply(ha).rename('tc')
    r = ee.Image.cat([ha.rename('ha'), tc, chave]).reduceRegion(
        ee.Reducer.sum().repeat(2).group(2, 'chave'), regiao, 30, maxPixels=1e13, tileScale=16)
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {
        'item': i['item'], 'produto': i['produto'], 'etapa': i['etapa'], 'variante': i['variante'], 'ano': i['ano'],
        'asset': i['asset'], 'banda': i['banda'], 'grupos': ee.String.encodeJSON(g)})


def task_de(i):
    return ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([feature(i)]),
                                         description=f"WS_IPAM_CARBONO_estatisticas_{i['item']}", assetId=i['destino'])


def itens_4cn():
    return [dict(item=f'4cn_{v}_{SLUG[b]}', versao=v, bioma=b, k=k, asset=VERS_4CN[v], destino=f'{DEST}/4cn_{v}_{SLUG[b]}')
            for v in VERS_4CN for k, b in BIOMAS.items()]


def feature_4cn(i):
    """Σ área e Σ (banda × área) das 5 bandas, dentro do bioma, por classe Col. 11 de 2010 × tem/não tem valor."""
    global COL11
    if COL11 is None:
        COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    fc = ee.FeatureCollection(PFA + 'auxiliares/biomas_ibge_2026').filter(ee.Filter.eq('Bioma', i['bioma']))
    no_bioma = ee.Image(0).paint(fc, 1).eq(1)
    classe = COL11.select(f'classification_{ANO_CLS_4CN}').unmask(0)
    img = ee.Image(i['asset']).select(BANDAS_4CN)
    ha = ee.Image.pixelArea().divide(1e4)
    fonte = img.select('AGB').mask().gt(0).multiply(50).unmask(0).toInt()
    chave = ee.Image(i['k']).multiply(1000000).add(classe.multiply(1000)).add(fonte).toInt().rename('chave').updateMask(no_bioma)
    somas = img.unmask(0).multiply(ha)
    r = ee.Image.cat([ha.rename('ha'), somas, chave]).reduceRegion(
        ee.Reducer.sum().repeat(1 + len(BANDAS_4CN)).group(1 + len(BANDAS_4CN), 'chave'), fc.geometry().bounds(),
        int(os.environ.get('HERB_ESC_TESTE', 30)),
        maxPixels=1e13, tileScale=16)
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {
        'item': i['item'], 'produto': '4cn', 'etapa': f'classe_c11_{ANO_CLS_4CN}', 'variante': i['versao'], 'ano': ANO_CLS_4CN,
        'asset': i['asset'], 'bandas': ee.String.encodeJSON(ee.List(['ha'] + BANDAS_4CN)), 'unidade': 't C/ha (a confirmar)',
        'grupos': ee.String.encodeJSON(g)})


def enviar_4cn(L):
    """4CN pela conta Wallace (OK do usuário 10/12): 2 versões × 6 biomas; pula pronta ou aberta."""
    if not existe(DEST):
        ee.data.createAsset({'type': 'FOLDER'}, DEST); vlog('pasta criada', DEST)
    ativas = {t['description'] for t in ee.data.getTaskList() if t['state'] in ('READY', 'RUNNING')}
    for i in itens_4cn():
        nome = f"WS_IPAM_CARBONO_estatisticas_{i['item']}"
        u = ultimo(L, i['item'])
        if existe(i['destino']) or nome in ativas or (u and u['estado'] not in FINAIS):
            vlog('4cn já pronta/aberta', i['item']); continue
        tk = ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([feature_4cn(i)]), description=nome, assetId=i['destino'])
        tk.start()
        L.append(dict(item=i['item'], task_id=tk.id, via='conta', lote='', estado='QUEUED',
                      tentativa=sum(1 for l in L if l['item'] == i['item']) + 1, asset=i['destino'], enviado_em=agora(),
                      iniciado_em='', atualizado_em=agora(), duracao_s='', erro=''))
        vlog('enviada conta', i['item'], tk.id)
    return L


# ------------------------------------------------------------------ log e envio

def ler_log():
    if not os.path.exists(LOG):
        return []
    return list(csv.DictReader(open(LOG, encoding='utf-8')))


def gravar_log(L):
    os.makedirs(OUT, exist_ok=True)
    tmp = LOG + '.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, CAMPOS); w.writeheader(); w.writerows(L)
    os.replace(tmp, LOG)


def ultimo(L, item):
    for l in reversed(L):
        if l['item'] == item:
            return l
    return None


TRAD = {'COMPLETED': 'SUCCEEDED', 'READY': 'QUEUED', 'PENDING': 'QUEUED', 'UNSUBMITTED': 'QUEUED',
        'RUNNING': 'RUNNING', 'FAILED': 'FAILED', 'CANCELLED': 'CANCELLED', 'CANCEL_REQUESTED': 'CANCELLED'}


def atualizar(L, sa):
    for l in L:
        if l['estado'] in FINAIS or not l['task_id']:
            continue
        try:
            if l['via'] == 'mbsa':
                st = sa.task(l['task_id']).status(); est, err = st.get('state'), st.get('errorMessage') or ''
            else:
                st = ee.data.getTaskStatus(l['task_id'])[0]; est, err = TRAD.get(st['state'], st['state']), st.get('error_message', '')
        except Exception as e:
            vlog('erro consultando', l['item'], e); continue
        if est != l['estado']:
            l['estado'], l['erro'], l['atualizado_em'] = est, (err or '')[:300], agora()
            if est == 'RUNNING' and not l['iniciado_em']:
                l['iniciado_em'] = agora()
            if est in FINAIS and l['iniciado_em']:
                l['duracao_s'] = str(int((dt.datetime.now() - dt.datetime.fromisoformat(l['iniciado_em'])).total_seconds()))
    return L


def pendentes(L, its):
    out = []
    for i in its:
        if existe(i['destino']):
            continue
        u = ultimo(L, i['item'])
        if u and u['estado'] not in FINAIS:
            continue                                     # task aberta: não reenviar
        rm = ultimo(L, i['item'] + '_rm')
        if rm and rm['estado'] != 'FAILED' and rm['estado'] != 'CANCELLED':
            continue                                     # a cópia _rm está aberta ou já exportou: redundancia() resolve
        tent = sum(1 for l in L if l['item'] == i['item'])
        if tent >= 3:
            continue
        out.append((i, tent + 1))
    return out


def enviar(L, its, via, sa, produtos):
    its = [i for i in its if i['produto'] in produtos]          # só o que o usuário liberou
    pend = pendentes(L, its)
    if not pend:
        return L
    ativas = {t['description'] for t in ee.data.getTaskList() if t['state'] in ('READY', 'RUNNING')}
    pend = [(i, t) for i, t in pend if f"WS_IPAM_CARBONO_estatisticas_{i['item']}" not in ativas]
    pasta = DEST
    if not existe(pasta):
        ee.data.createAsset({'type': 'FOLDER'}, pasta); vlog('pasta criada', pasta)
    conta, mb = [], []
    if via == 'conta':
        conta = pend
    elif via == 'mbsa':
        mb = pend
    else:  # misto: conta pega do fim, só rodando + 1 (regra do usuário, skill mbsa-exports)
        aberta = [l for l in L if l['via'] == 'conta' and l['estado'] not in FINAIS]
        alvo = sum(1 for l in aberta if l['estado'] == 'RUNNING') + 1 - len(aberta)
        conta = list(reversed(pend))[:max(alvo, 0)]
        ids = {i['item'] for i, _ in conta}
        mb = [(i, t) for i, t in pend if i['item'] not in ids]
    if mb:
        from mbsa.errors import NotFound
        try:
            lote = sa.get_batch(name=LOTE)
        except NotFound:
            lote = sa.batch(LOTE, tags=['ipam', 'CARBONO', 'estatisticas_integracao'])
        try:
            vagas = max(0, int(sa.limits()['policy']['maxQueued']) - int(sa.limits().get('open', 0)) - 20)
        except Exception:
            vagas = len(mb)
        for i, t in mb[:vagas]:
            h = sa.submit(task_de(i), batch=lote, priority=98)   # integração base 100 > _ft01 99 > estatísticas 98 (usuário, 11/12)
            L.append(dict(item=i['item'], task_id=h.id, via='mbsa', lote=lote.id, estado='QUEUED', tentativa=t,
                          asset=i['destino'], enviado_em=agora(), iniciado_em='', atualizado_em=agora(), duracao_s='', erro=''))
            vlog('enviada mbsa', i['item'], h.id)
    for i, t in conta:
        tk = task_de(i); tk.start()
        L.append(dict(item=i['item'], task_id=tk.id, via='conta', lote='', estado='QUEUED', tentativa=t,
                      asset=i['destino'], enviado_em=agora(), iniciado_em='', atualizado_em=agora(), duracao_s='', erro=''))
        vlog('enviada conta', i['item'], tk.id)
    return L


# ------------------------------------------------------------------ redundância (_rm)
# Pedido do usuário (11/12, via orquestradora), mesmo protocolo dos exports da integração: task em QUEUED > 45 min ou
# RUNNING > RM_RUNNING_H → cópia {destino}_rm pela outra via. A primeira que exportar vale; a outra só é cancelada
# depois disso. Duas exportadas: apaga a que terminou depois (só o par exato item × item_rm, autorização de 10/12);
# se ficou a _rm, renomeia para o nome padrão.
RM_QUEUED_MIN = 45
RM_AUTOMATICA = False
_avisadas = set()
RM_RUNNING_H = 3        # as tabelas da 4CN levaram até ~1 h


def _cancelar(l, sa):
    if l['via'] == 'mbsa':
        sa.task(l['task_id']).cancel()
    else:
        ee.data.cancelTask(l['task_id'])
    vlog('cancelada (a outra versão já exportou)', l['item'], l['task_id'])


def redundancia(L, its, sa):
    por_item = {i['item']: i for i in its}
    agora_ = dt.datetime.now()
    # Regra do usuário (11/12 ~11h35): _rm só para RUNNING muito além das irmãs (trata_lentas): fila nunca dispara cópia.
    # irmãs = mesmo produto e etapa (prefixo do item sem o ano); com menos de 5 irmãs prontas não há referência: não dispara
    def irmas(item):
        return item.rsplit('_', 1)[0]

    def lim_h(item):
        d = sorted(float(l['duracao_s']) / 3600 for l in L if l.get('estado') == 'SUCCEEDED' and l.get('duracao_s')
                   and not l['item'].endswith('_rm') and irmas(l['item']) == irmas(item))
        return max(1.0, 3 * d[len(d) // 2]) if len(d) >= 5 else None
    for item, i in por_item.items():
        o, r = ultimo(L, item), ultimo(L, item + '_rm')
        if o is None or (r is None and o['estado'] in FINAIS):
            continue
        padrao, copia = i['destino'], i['destino'] + '_rm'
        try:
            if r is None:                                 # original aberta: precisa de cópia?
                env = dt.datetime.fromisoformat(o['enviado_em']) if o['enviado_em'] else None
                ini = dt.datetime.fromisoformat(o['iniciado_em']) if o['iniciado_em'] else None
                motivo = None
                lh = lim_h(item) if o['estado'] == 'RUNNING' else None
                if lh and ini and agora_ - ini > dt.timedelta(hours=lh):
                    motivo = f'RUNNING há mais de {lh:.1f} h (3 × mediana das irmãs)'
                if not motivo:
                    continue
                if not RM_AUTOMATICA:                         # usuário, 11/12 ~11h45: só avisa, não envia
                    if item not in _avisadas:
                        _avisadas.add(item); vlog('LENTA (candidata a _rm, não enviada sem OK):', item, motivo)
                    continue
                via = 'mbsa'                                  # redundância sempre pela mbsa
                if sa is None:
                    continue
                tk = ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([feature(i)]),
                                                   description=f"WS_IPAM_CARBONO_estatisticas_{item}_rm", assetId=copia)
                if via == 'mbsa':
                    from mbsa.errors import NotFound
                    try:
                        lote = sa.get_batch(name=LOTE)
                    except NotFound:
                        lote = sa.batch(LOTE, tags=['ipam', 'CARBONO', 'estatisticas_integracao'])
                    tid, lid = sa.submit(tk, batch=lote, priority=98).id, lote.id
                else:
                    tk.start(); tid, lid = tk.id, ''
                L.append(dict(item=item + '_rm', task_id=tid, via=via, lote=lid, estado='QUEUED', tentativa=1, asset=copia,
                              enviado_em=agora(), iniciado_em='', atualizado_em=agora(), duracao_s='', erro=f'redundância: {motivo}'))
                vlog('enviada _rm', item, via, tid, '—', motivo)
                continue
            ok = [x for x in (o, r) if x['estado'] == 'SUCCEEDED']
            abertas = [x for x in (o, r) if x['estado'] not in FINAIS]
            if not ok:
                continue
            if abertas:
                for x in abertas:
                    _cancelar(x, sa)
                continue                                  # mexe nos assets quando a cancelada fechar
            if r.get('erro', '').startswith('resolvida'):
                continue
            vale = min(ok, key=lambda x: x['atualizado_em'])
            acoes = []
            if len(ok) == 2:
                apagar = copia if vale is o else padrao
                if existe(apagar):
                    ee.data.deleteAsset(apagar); acoes.append(f'apagada {apagar}')
            if vale is r and existe(copia) and not existe(padrao):
                ee.data.renameAsset(copia, padrao); acoes.append(f'renomeada {copia} → {padrao}')
            r['erro'] = 'resolvida: ' + ('; '.join(acoes) or 'nada a mexer')
            vlog('redundância resolvida', item, r['erro'])
        except Exception as e:                            # noqa: BLE001
            vlog('erro na redundância', item, type(e).__name__, e)
    return L


# ------------------------------------------------------------------ baixar

def baixar():
    try:
        tabs = [a['name'] for a in ee.data.listAssets({'parent': DEST}).get('assets', [])
                if a['type'] == 'TABLE' and not a['name'].endswith('_rm')]     # _rm: cópia da redundância, não soma
    except ee.EEException:
        tabs = []
    linhas, l4 = [], []
    for t in tabs:
        for f in ee.FeatureCollection(t).getInfo()['features']:
            p = f['properties']
            if p['produto'] == '4cn':
                nomes = json.loads(p['bandas'])
                for gr in json.loads(p['grupos']):
                    k = int(gr['chave']); d = dict(zip(nomes, gr['sum']))
                    b, cl, fo = k // 1000000, (k // 1000) % 1000, k % 1000
                    base = dict(produto='4cn', etapa=p['etapa'], variante=p['variante'], ano=p['ano'], bioma=BIOMAS.get(b, '?'),
                                classe_c11=cl, grupo=GRUPO.get(cl, 'outra'), fonte_cod=fo % 100, preenchido=fo // 100,
                                area_ha=int(d['ha']))
                    linhas.append(dict(base, carbono_tC=int(d['AGB'])))          # principal: AGB
                    l4.append(dict(base, **{f'{bn.lower()}_tC': int(d[bn]) for bn in BANDAS_4CN}, unidade=p.get('unidade', '')))
                continue
            for gr in json.loads(p['grupos']):
                k = int(gr['chave']); ha, tc = gr['sum']
                b, cl, fo = k // 1000000, (k // 1000) % 1000, k % 1000
                if b not in BIOMAS:
                    continue
                linhas.append(dict(produto=p['produto'], etapa=p['etapa'], variante=p['variante'], ano=p['ano'],
                                   bioma=BIOMAS[b], classe_c11=cl, grupo=GRUPO.get(cl, 'outra'), fonte_cod=fo % 100,
                                   preenchido=fo // 100, area_ha=int(ha), carbono_tC=int(tc)))
    os.makedirs(OUT, exist_ok=True)
    tmp = LONGO + '.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['produto', 'etapa', 'variante', 'ano', 'bioma', 'classe_c11', 'grupo', 'fonte_cod', 'preenchido',
                               'area_ha', 'carbono_tC'])
        w.writeheader(); w.writerows(linhas)
    os.replace(tmp, LONGO)
    if l4:
        p4 = os.path.join(OUT, 'estatisticas_4cn_bandas.csv')
        with open(p4 + '.tmp', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(l4[0])); w.writeheader(); w.writerows(l4)
        os.replace(p4 + '.tmp', p4)
    vlog('baixadas', len(tabs), 'tabelas;', len(linhas), 'linhas ->', LONGO)
    return len(tabs)


def paginas(mapas=False):
    # --mapas: miniaturas (getThumbURL, sem task) de cada integrado; só quando aparece asset novo em integrado/
    subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', os.path.join(D, '36_explorador_paginas.py')] + (['--mapas'] if mapas else []))


# ------------------------------------------------------------------ main

ap = argparse.ArgumentParser()
for f in ['plano', 'vigiar', 'disparar', 'baixar', 'enviar_4cn']:
    ap.add_argument('--' + f.replace('_', '-'), action='store_true')
ap.add_argument('--produtos', default='integracao_v1', help='produtos que o vigia pode disparar (OK do usuário 10/12: integração)')
ap.add_argument('--via', default='misto', choices=['mbsa', 'conta', 'misto'])
ap.add_argument('--asset-4cn'); ap.add_argument('--banda-4cn', default='AGB')
ap.add_argument('--ano-4cn', type=int, default=2013); ap.add_argument('--fator-4cn', type=float, default=1.0)
a = ap.parse_args()
ee.Initialize(project='mapbiomas-brazil')
os.makedirs(OUT, exist_ok=True)
json.dump({'asset_4cn': a.asset_4cn, 'banda_4cn': a.banda_4cn, 'ano_4cn': a.ano_4cn, 'fator_4cn': a.fator_4cn},
          open(os.path.join(OUT, 'config.json'), 'w', encoding='utf-8'))   # o 36 lê para os mapas

if a.plano:
    its = itens(a); L = ler_log()
    print(f'{len(its)} itens (asset × ano) com o asset de origem já existente:')
    for i in its:
        u = ultimo(L, i['item'])
        print(f"  {i['item']:<45} {'pronta' if existe(i['destino']) else (u['estado'] if u else 'não enviada'):<12} {i['asset']}")
    print('Nada foi enviado (modo --plano).')
    sys.exit(0)

if a.baixar:
    baixar(); paginas(); sys.exit(0)

if os.environ.get('HERB_ESC_TESTE'):   # teste interativo da redução 4CN em escala grossa (sem task)
    i = [x for x in itens_4cn() if x['item'] == '4cn_original_pampa'][0]
    p = feature_4cn(i).getInfo()['properties']
    nomes = json.loads(p['bandas']); g = json.loads(p['grupos'])
    tot = {n: sum(gr['sum'][k] for gr in g) for k, n in enumerate(nomes)}
    print(len(g), 'grupos | Σ', {n: f'{v:,}' for n, v in tot.items()}, '| AGB médio t C/ha', round(tot['AGB'] / tot['ha'], 2))
    sys.exit(0)

if a.enviar_4cn:
    L = enviar_4cn(ler_log()); gravar_log(L); sys.exit(0)

if a.vigiar:
    sa = None
    if a.disparar and a.via in ('mbsa', 'misto'):
        import mbsa; sa = mbsa.Client()
    feitas = -1
    vistos = None                       # integrados já com miniatura (pedido do usuário 11/12 ~00h50)
    while True:
        try:
            its = itens(a); L = atualizar(ler_log(), sa)
            if a.disparar:
                L = redundancia(L, its, sa)
                L = enviar(L, its, a.via, sa, set(a.produtos.split(',')))
            gravar_log(L)
            prontas = sum(1 for i in its + itens_4cn() if existe(i['destino']))
            vlog('itens', len(its), '| tabelas prontas', prontas, '| abertas', sum(1 for l in L if l['estado'] not in FINAIS),
                 '| disparo', 'ligado' if a.disparar else 'DESLIGADO (sem OK)')
            novos = {g['asset'] for g in integrados()}
            if vistos is None or novos - vistos:
                vlog('miniaturas do explorador para', sorted(x.split('/')[-1] for x in novos - (vistos or set())))
                baixar(); paginas(mapas=True); feitas = prontas; vistos = novos
            elif prontas != feitas:
                baixar(); paginas(); feitas = prontas
        except Exception as e:
            vlog('erro na volta', type(e).__name__, e)
        time.sleep(600)
