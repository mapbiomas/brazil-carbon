"""v5_00: módulo comum das herbáceas v5 (importado por v5_01_jong_bage.py e v5_02_jong_cd.py). Não roda sozinho.

Plano: PLANO_V5_HERBACEAS.md (10/12/2026). O que fica aqui, igual para os dois fluxos:
- HLS L30 + S30 v002, Fmask bits 0-3 = 0 (cirrus, nuvem, adjacente, sombra), filtro CLOUD_COVERAGE por cena;
- harmonização Roy 2016 invertida, OLI -> ETM+ (mesmos slopes/itcps da v3/v4);
- E0 = equação da Eliana por cena: exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2), kg MS/ha;
  teto opcional por cena (clamp(0, teto)): o Jong (Bagé) usa 3000 como o herbaceas_geral.js; o Jong (CD) não usa;
- estação de crescimento por bioma (tabela do herbaceas_geral.js); a banda bYYYY leva o ano de início da estação;
- máscara: união 2013-2025 das classes 7/11/12/29/50/77/84 da Col. 11; grade da Col. 11; float32; t C/ha (C = 0,47·MS);
- agendador mbsa por carta (549), com redundância _rm de tasks lentas. Diferença da v4: NADA é apagado
  (duplicata só vai para o log de alertas; a decisão de apagar fica com o usuário). Sem fallback pela conta própria.

Pixel fora dos biomas IBGE 2026 (faixa costeira): usa a estação do bioma dominante da carta (aproxima "bioma mais próximo").
"""
import csv, datetime as dt, hashlib, os, sys, time
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
S = os.path.join(RAIZ, '03_saidas')
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v5'
ANOS = list(range(2013, 2026))
CLASSES = [7, 11, 12, 29, 50, 77, 84]
FC = 0.47
NOMES_BIOMA = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

# estação de crescimento (mês inicial, mês final, inclusive); cruza a virada quando final < inicial
GRUPOS = {'out-abr': (10, 4), 'out-mar': (10, 3), 'set-mar': (9, 3), 'fev-abr': (2, 4)}
ESTACAO = {'Amazônia': 'out-abr', 'Cerrado': 'out-abr', 'Mata Atlântica': 'out-mar', 'Pantanal': 'out-mar',
           'Pampa': 'set-mar', 'Caatinga': 'fev-abr'}

ee.Initialize(project='mapbiomas-brazil')
COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
PROJ = COL11.select(0).projection()
CARTAS = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas')
BIOMAS = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
_CRS_T = None


def crs_t():
    global _CRS_T
    if _CRS_T is None:
        _CRS_T = PROJ.getInfo()['transform']
    return _CRS_T


def sha1(caminho):
    return hashlib.sha1(open(caminho, 'rb').read()).hexdigest()[:12]


# ------------------------------------------------------------------ E0 por cena
NOMES = ['blue', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)  # Roy 2016
ITCPS = ee.Image.constant([0.0003, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)
BANDAS_L30 = ['B2', 'B4', 'B5', 'B6', 'B7']
BANDAS_S30 = ['B2', 'B4', 'B8A', 'B11', 'B12']


# Cena anômala (decisão do usuário, 10/12/2026, depois da cena L30 de 18/10/2025 nos Campos Gerais, que o Fmask não pegou):
# descarta a cena inteira se mais de ANOM_FRAC dos pixels válidos dela, dentro da região, têm E0 bruto > ANOM_KG.
ANOM_KG = 20000     # kg MS/ha = o teto por cena do CD (9,4 t C/ha); nenhuma unidade de campo passa disso
ANOM_FRAC = 0.10
ANOM_ESCALA = 500   # m, só para estimar a fração (barato)


def e0_cena(bandas, teto=None, geom=None):
    def f(img):
        img = img.updateMask(img.select('Fmask').bitwiseAnd(0b1111).eq(0))
        r = img.select(bandas, NOMES).toFloat().subtract(ITCPS).divide(SLOPES)
        e0 = r.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                          {k: r.select(k) for k in ['red', 'swir1', 'swir2']}).rename('e0')
        frac = None
        if geom is not None:
            frac = e0.gt(ANOM_KG).reduceRegion(ee.Reducer.mean(), geom, ANOM_ESCALA, maxPixels=1e9, bestEffort=True).get('e0')
        if teto is not None:
            e0 = e0.clamp(0, teto)
        out = e0.toFloat().copyProperties(img, ['system:time_start'])
        return out.set('frac_anom', ee.Algorithms.If(frac, frac, 0)) if geom is not None else out
    return f


def hls_e0(geom, ini, fim, nuvem_max, teto=None, tira_anom=True):
    """coleção de E0 por cena (kg MS/ha), L30 + S30, entre ini (inclusive) e fim (exclusive).
    tira_anom: descarta cenas anômalas (ver ANOM_*)."""
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate(ini, fim)
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', nuvem_max)))
    g = geom if tira_anom else None
    col = (f('NASA/HLS/HLSL30/v002').map(e0_cena(BANDAS_L30, teto, g))
           .merge(f('NASA/HLS/HLSS30/v002').map(e0_cena(BANDAS_S30, teto, g))))
    return col.filter(ee.Filter.lte('frac_anom', ANOM_FRAC)) if tira_anom else col


VAZIO = ee.Image.constant(0).rename('e0').toFloat().updateMask(0)


def media(col):
    """média por pixel; coleção vazia vira imagem mascarada (não quebra a banda)."""
    return col.merge(ee.ImageCollection([VAZIO])).mean()


def periodo(ano, grupo):
    mi, mf = GRUPOS[grupo]
    ini = ee.Date.fromYMD(ano, mi, 1)
    fim = ee.Date.fromYMD(ano + 1 if mf < mi else ano, mf, 1).advance(1, 'month')
    return ini, fim


def meses(ano, grupo):
    """[(ano, mês), ...] da estação que começa em `ano`."""
    mi, mf = GRUPOS[grupo]
    out, y, m = [], ano, mi
    while True:
        out.append((y, m))
        if (y, m) == ((ano + 1 if mf < mi else ano), mf):
            return out
        m += 1
        if m == 13:
            y, m = y + 1, 1


# ------------------------------------------------------------------ regiões e máscara
def regiao_bioma(nome, geom=None):
    fc = BIOMAS.filter(ee.Filter.eq('Bioma', nome))
    if geom is not None:
        fc = fc.filterBounds(geom)
    return ee.Image(0).paint(fc, 1).eq(1)


def mascara_frouxa():
    ims = [COL11.select(f'classification_{y}').remap(CLASSES, [1] * len(CLASSES), 0).rename('m').toByte() for y in ANOS]
    return ee.ImageCollection(ims).max().selfMask()


CARTAS_BIOMAS = os.path.join(S, '33_v5_cartas_biomas.csv')


def tabela_cartas_biomas():
    """carta -> biomas presentes e bioma dominante (histograma da imagem de biomas a 2 km). Cache em CSV."""
    if os.path.exists(CARTAS_BIOMAS):
        return pd.read_csv(CARTAS_BIOMAS, encoding='utf-8').set_index('carta')
    img = ee.Image(0)
    for k, n in enumerate(NOMES_BIOMA, 1):
        img = img.where(regiao_bioma(n), k)
    fc = img.rename('b').toInt().reduceRegions(CARTAS, ee.Reducer.frequencyHistogram(), 2000, tileScale=4)
    linhas = []
    for f in fc.getInfo()['features']:
        p = f['properties']
        h = {NOMES_BIOMA[int(k) - 1]: v for k, v in (p.get('histogram') or {}).items() if int(k) > 0}
        if not h:
            h = {'Cerrado': 1}
        linhas.append(dict(carta=p['grid_name'], biomas='|'.join(sorted(h)), dominante=max(h, key=h.get)))
    t = pd.DataFrame(linhas).drop_duplicates('carta')
    t.to_csv(CARTAS_BIOMAS, index=False, encoding='utf-8')
    return t.set_index('carta')


def biomas_de(geom, carta=None):
    """(lista de biomas presentes, dominante) da geometria; usa o cache quando é carta."""
    if carta is not None:
        r = tabela_cartas_biomas().loc[carta]
        return r.biomas.split('|'), r.dominante
    img = ee.Image(0)
    for k, n in enumerate(NOMES_BIOMA, 1):
        img = img.where(regiao_bioma(n, geom), k)
    h = img.rename('b').toInt().reduceRegion(ee.Reducer.frequencyHistogram(), geom, 500, bestEffort=True).getInfo()['b'] or {}
    h = {NOMES_BIOMA[int(k) - 1]: v for k, v in h.items() if int(k) > 0} or {'Cerrado': 1}
    return sorted(h), max(h, key=h.get)


def por_estacao(geom, biomas, dominante, f_grupo):
    """compõe a imagem: cada pixel recebe f_grupo(grupo) da estação do seu bioma; fora dos biomas, a do dominante."""
    grupos = sorted({ESTACAO[b] for b in biomas})
    uniao = ee.Image(0)
    for b in biomas:
        uniao = uniao.Or(regiao_bioma(b, geom))
    fora = uniao.Not()
    partes = []
    for g in grupos:
        m = ee.Image(0)
        for b in biomas:
            if ESTACAO[b] == g:
                m = m.Or(regiao_bioma(b, geom))
        if g == ESTACAO[dominante]:
            m = m.Or(fora)
        partes.append(ee.Image(f_grupo(g)).updateMask(m))
    return ee.ImageCollection(partes).mosaic()


# ------------------------------------------------------------------ agendador mbsa (por carta)
CAMPOS = ['carta', 'teste', 'task_id', 'estado', 'tentativa', 'asset', 'enviado_em', 'atualizado_em', 'erro',
          'iniciado_em', 'duracao_s', 'via', 'lote']
LOTE_TAGS = ['ipam', 'herbaceas', 'v5']


def lote_mbsa(sa, nome):
    """reaproveita o lote nomeado entre ciclos; cria se não existir."""
    from mbsa.errors import NotFound
    try:
        lote = sa.get_batch(name=nome)
    except NotFound:
        lote = sa.batch(nome, tags=LOTE_TAGS)
    print('lote', nome, lote.id, lote.url, flush=True)
    return lote
FINAIS = {'SUCCEEDED', 'FAILED', 'CANCELLED', 'CANCELED', 'DUPLICATA', 'CANCELADA_LOTE'}  # CANCELADA_LOTE não conta tentativa
# estados do GEE (conta própria) -> vocabulário do mbsa
EST_GEE = {'COMPLETED': 'SUCCEEDED', 'SUCCEEDED': 'SUCCEEDED', 'READY': 'QUEUED', 'PENDING': 'QUEUED', 'RUNNING': 'RUNNING',
           'FAILED': 'FAILED', 'CANCELLED': 'CANCELLED', 'CANCEL_REQUESTED': 'CANCEL_REQUESTED', 'UNSUBMITTED': 'QUEUED'}


def status_conta(tid):
    """estado de uma task da conta própria (earthengine-api direto), no mesmo formato do mbsa."""
    st = ee.data.getTaskStatus(tid)[0]
    out = {'state': EST_GEE.get(st.get('state'), st.get('state')), 'errorMessage': st.get('error_message')}
    if st.get('start_timestamp_ms'):
        out['startedAt'] = pd.Timestamp(int(st['start_timestamp_ms']), unit='ms', tz='UTC').isoformat()
    if out['state'] in FINAIS and st.get('update_timestamp_ms'):
        out['finishedAt'] = pd.Timestamp(int(st['update_timestamp_ms']), unit='ms', tz='UTC').isoformat()
    return out
MAX_TENT = 3
# prioridade na mbsa (teto da política 100; maior passa na frente). Ordem do usuário (11/12 ~00h40):
# cartas _f CD / Bagé MA-Pampa = 100 (padrão) > integração (padrão 100, enviada depois) > _rm 80 > nacionais 60 > resto Bagé 20
PRIO_RM, PRIO_NACIONAL, PRIO_RESTO = 80, 60, 20


def agora():
    return dt.datetime.now().isoformat(timespec='seconds')


def utc(s):
    t = pd.Timestamp(s)
    return t.tz_convert('UTC') if t.tzinfo else t.tz_localize('UTC')


def existe(asset):
    try:
        ee.data.getAsset(asset); return True
    except ee.EEException:
        return False


def cria(p, tipo):
    if not existe(p):
        ee.data.createAsset({'type': tipo}, p)
        print('criado', tipo, p, flush=True)


def geom_carta(carta):
    return CARTAS.filter(ee.Filter.eq('grid_name', carta)).geometry()


def lista_cartas():
    return [l.strip() for l in open(os.path.join(S, '20_cartas_lista.txt'), encoding='utf-8') if l.strip()]


class Agendador:
    """fluxo: 'jong_bage' | 'jong_cd'; imagem(geom, carta) -> ee.Image com bandas b2013..b2025 (float32);
    props: dict de propriedades gravadas no asset."""

    def __init__(self, fluxo, imagem, props, args):
        fluxo = fluxo + (getattr(args, 'sufixo', '') or '')   # ex.: jong_bage_f = cartas refeitas com o filtro de cena
        self.fluxo, self.imagem, self.props, self.a = fluxo, imagem, props, args
        self.col = f'{PASTA}/{fluxo}'
        self.log = os.path.join(S, f'33_v5_export_log_{fluxo}.csv')
        self.alertas = os.path.join(S, f'33_v5_alertas_{fluxo}.csv')

    def asset_de(self, carta):
        return f'{self.col}/{self.fluxo}_{carta.replace("-", "_")}'

    def task_de(self, carta, suf=''):
        g = geom_carta(carta)
        img = self.imagem(g, carta).toFloat().set(dict(
            self.props, carta=carta, criado=dt.date.today().isoformat(),
            filtro_cena=f'descarta cena com > {ANOM_FRAC:.0%} dos pixels da carta com E0 bruto > {ANOM_KG} kg MS/ha'))
        return ee.batch.Export.image.toAsset(
            image=img, description=f'WS_IPAM_herbaceas_v5_{self.fluxo}_{carta.replace("-", "_")}{suf}',
            assetId=self.asset_de(carta) + suf, region=g.bounds(), crs='EPSG:4326', crsTransform=crs_t(),
            maxPixels=1e13, pyramidingPolicy={'.default': 'mean'})

    # ---- log
    def le_log(self):
        if not os.path.exists(self.log):
            return pd.DataFrame(columns=CAMPOS)
        L = pd.read_csv(self.log, dtype=str, encoding='utf-8').fillna('')
        for c in CAMPOS:
            if c not in L.columns:
                L[c] = ''
        return L

    def grava_log(self, L):
        L[CAMPOS].to_csv(self.log + '.tmp', index=False, encoding='utf-8', quoting=csv.QUOTE_MINIMAL)
        # OneDrive às vezes trava o arquivo por segundos: tenta de novo antes de desistir
        for i in range(12):
            try:
                os.replace(self.log + '.tmp', self.log); return
            except PermissionError:
                if i == 11: raise
                time.sleep(5)

    def alerta(self, linha):
        novo = not os.path.exists(self.alertas)
        with open(self.alertas, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            if novo:
                w.writerow(['quando', 'evento', 'carta', 'task_id', 'minutos_running', 'limite_min', 'ref_min', 'detalhe'])
            w.writerow(linha)
        print('ALERTA', ' | '.join(map(str, linha)), flush=True)

    def atualiza(self, sa, L):
        for i, r in L.iterrows():
            if r.task_id and r.estado not in FINAIS:
                try:
                    st = status_conta(r.task_id) if r.via == 'conta' else sa.task(r.task_id).status()
                    L.at[i, 'estado'] = st.get('state', r.estado)
                    L.at[i, 'erro'] = str(st.get('errorMessage') or '')[:300]
                    L.at[i, 'atualizado_em'] = agora()
                    if st.get('startedAt'):
                        L.at[i, 'iniciado_em'] = st['startedAt']
                    if st.get('startedAt') and st.get('finishedAt'):
                        L.at[i, 'duracao_s'] = str(int((utc(st['finishedAt']) - utc(st['startedAt'])).total_seconds()))
                except Exception as e:
                    print('status falhou', r.task_id, e)
        return L

    def limite_lenta(self, L):
        d = pd.to_numeric(L.loc[L.estado == 'SUCCEEDED', 'duracao_s'], errors='coerce').dropna() / 60
        ref = float(d.median()) if len(d) >= 20 else float(self.a.lenta_ref)
        return max(self.a.lenta_piso, self.a.lenta_fator * ref), ref

    def trata_lentas(self, sa, L):
        """lenta (RUNNING >> mediana) -> cópia _rm pelo mbsa. Quando uma versão exporta, cancela as outras abertas.
        Se as duas exportarem, a segunda vira DUPLICATA no log e no alerta; NÃO é apagada (pedir OK ao usuário)."""
        lim, ref = self.limite_lenta(L)
        agora_utc = pd.Timestamp.now(tz='UTC')
        for c, g in L.groupby('carta'):
            oks = g[g.estado == 'SUCCEEDED']
            if len(oks):
                for i, r in g[~g.estado.isin(FINAIS | {'CANCEL_REQUESTED'}) & (g.task_id != '')].iterrows():
                    try:
                        (ee.data.cancelTask(r.task_id) if r.via == 'conta' else sa.task(r.task_id).cancel())
                        L.at[i, 'estado'] = 'CANCEL_REQUESTED'; L.at[i, 'atualizado_em'] = agora()
                        self.alerta([agora(), 'cancelada (outra versão exportou)', c, r.task_id, '', round(lim), round(ref), r.asset])
                    except Exception as e:
                        print('cancel falhou', r.task_id, e)
                fica = oks.sort_values('atualizado_em').iloc[0]
                for i, r in oks.iterrows():
                    if i != fica.name and r.asset != fica.asset:
                        L.at[i, 'estado'] = 'DUPLICATA'
                        # par original × _rm da mesma carta (nossa redundância): o usuário autorizou apagar a que
                        # terminou depois sem pedir OK (10/12/2026). Qualquer outro caso: só alerta, não apaga.
                        par = {r.asset, fica.asset} == {self.asset_de(c), self.asset_de(c) + '_rm'}
                        if par and existe(r.asset):
                            try:
                                ee.data.deleteAsset(r.asset)
                                self.alerta([agora(), 'duplicata apagada (redundância)', c, r.task_id, '', round(lim),
                                             round(ref), f'{r.asset} (fica {fica.asset})'])
                            except Exception as e:
                                self.alerta([agora(), 'duplicata: falhou apagar', c, r.task_id, '', round(lim), round(ref),
                                             f'{r.asset}: {e}'[:200]])
                        elif existe(r.asset):
                            self.alerta([agora(), 'duplicata (não apagada)', c, r.task_id, '', round(lim), round(ref),
                                         f'{r.asset} (fica {fica.asset})'])
                # a que ficou é a cópia _rm e o nome padrão está livre: renomeia (autorizado pelo usuário, 10/12/2026)
                padrao = self.asset_de(c)
                if fica.asset == padrao + '_rm' and not existe(padrao) and existe(fica.asset):
                    try:
                        ee.data.renameAsset(fica.asset, padrao)
                        L.at[fica.name, 'asset'] = padrao
                        self.alerta([agora(), 'renomeada _rm -> nome padrão', c, fica.task_id, '', round(lim), round(ref),
                                     f'{fica.asset} -> {padrao}'])
                    except Exception as e:
                        self.alerta([agora(), 'falhou renomear _rm', c, fica.task_id, '', round(lim), round(ref), str(e)[:200]])
                continue
            # só conta _rm viva (cancelada para reenvio não bloqueia o protocolo)
            if ((g.tentativa == 'rm') & (g.estado != 'CANCELADA_LOTE')).any() or self.lote is None:  # sem lote (modo só conta): nada pela mbsa
                continue
            for i, r in g[(g.estado == 'RUNNING') & (g.iniciado_em != '')].iterrows():
                minutos = (agora_utc - utc(r.iniciado_em)).total_seconds() / 60
                if minutos < lim:
                    continue
                aid = self.asset_de(c) + '_rm'
                if existe(aid):
                    continue
                try:
                    h = sa.submit(self.task_de(c, '_rm'), batch=self.lote, priority=PRIO_RM)
                    L.loc[len(L)] = dict(carta=c, teste=self.fluxo, task_id=h.id, estado='QUEUED', tentativa='rm', asset=aid,
                                         enviado_em=agora(), atualizado_em=agora(), erro=f'redundante: original {r.task_id} lenta',
                                         iniciado_em='', duracao_s='', via='mbsa', lote=self.lote.id)
                    self.alerta([agora(), 'lenta -> cópia _rm no mbsa', c, r.task_id, round(minutos), round(lim), round(ref), h.id])
                except Exception as e:
                    self.alerta([agora(), 'lenta; falhou enviar cópia', c, r.task_id, round(minutos), round(lim), round(ref), str(e)[:200]])
                break
        return L

    def pendentes(self, L, cartas):
        hist = {}
        for _, r in L.iterrows():
            if r.estado != 'CANCELADA_LOTE':
                hist.setdefault(r.carta, []).append(r)
        out = []
        for c in cartas:
            h = hist.get(c, [])
            if any(x.estado == 'SUCCEEDED' for x in h) or any(x.estado not in FINAIS for x in h) or len(h) >= MAX_TENT:
                continue
            out.append((c, len(h) + 1))
        return out

    def envia(self, sa, L, lista, n):
        k = 0
        for c, tent in lista:
            if k >= n:
                break
            aid = self.asset_de(c)
            if existe(aid):  # nunca sobrescreve
                L.loc[len(L)] = dict(carta=c, teste=self.fluxo, task_id='', estado='SUCCEEDED', tentativa=str(tent), asset=aid,
                                     enviado_em='', atualizado_em=agora(), erro='asset já existia', iniciado_em='', duracao_s='')
                continue
            try:
                h = sa.submit(self.task_de(c), batch=self.lote, priority=getattr(self.a, 'prioridade', None))
                L.loc[len(L)] = dict(carta=c, teste=self.fluxo, task_id=h.id, estado='QUEUED', tentativa=str(tent), asset=aid,
                                     enviado_em=agora(), atualizado_em=agora(), erro='', iniciado_em='', duracao_s='',
                                     via='mbsa', lote=self.lote.id)
                k += 1
                print('enviada', self.fluxo, c, 'tentativa', tent, flush=True)
            except Exception as e:
                print('ERRO ao enviar', c, type(e).__name__, e, flush=True)
                if 'permiss' in str(e).lower() or 'Nenhuma conta' in str(e):
                    self.grava_log(L); sys.exit('destino sem permissão de escrita para o pool; parar e perguntar ao usuário')
            if k and k % 20 == 0:
                self.grava_log(L)
        self.grava_log(L)
        return k

    def envia_conta(self, L, lista, n):
        """fim da fila -> conta própria (earthengine-api, projeto mapbiomas-brazil), mesmo nome de task e asset."""
        k = 0
        for c, tent in reversed(lista):
            if k >= n:
                break
            aid = self.asset_de(c)
            if existe(aid):
                continue
            try:
                t = self.task_de(c); t.start()
                L.loc[len(L)] = dict(carta=c, teste=self.fluxo, task_id=t.id, estado='QUEUED', tentativa=str(tent), asset=aid,
                                     enviado_em=agora(), atualizado_em=agora(), erro='', iniciado_em='', duracao_s='', via='conta')
                k += 1
                print('enviada (conta)', self.fluxo, c, 'tentativa', tent, flush=True)
            except Exception as e:
                print('ERRO ao enviar (conta)', c, type(e).__name__, e, flush=True)
            if k and k % 20 == 0:
                self.grava_log(L)
        self.grava_log(L)
        return k

    def resumo(self, L):
        if len(L) == 0:
            print('log vazio'); return
        ordem = {'SUCCEEDED': 0, 'RUNNING': 1, 'QUEUED': 2}
        ult = L.assign(_o=L.estado.map(ordem).fillna(3)).sort_values('_o').groupby('carta').head(1)
        print(self.fluxo, ult.estado.value_counts().to_dict(), flush=True)

    def nacional(self, sa):
        aid = f'{PASTA}/{self.fluxo}_brasil'
        if existe(aid):
            print('já existe', aid); return
        col = ee.ImageCollection(self.col)
        n = col.size().getInfo()
        img = col.mosaic().toFloat().set(dict(self.props, n_cartas=n))
        task = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v5_{self.fluxo}_brasil', assetId=aid,
                                             region=BIOMAS.geometry().bounds(), crs='EPSG:4326', crsTransform=crs_t(),
                                             maxPixels=1e13, pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
        h = sa.submit(task, batch=lote_mbsa(sa, 'WS_IPAM_herbaceas_v5_nacional'))
        print('enviada nacional', self.fluxo, n, 'cartas ->', aid, h.id, flush=True)

    def roda(self):
        import mbsa
        a = self.a
        sa = mbsa.Client()
        cria(PASTA, 'FOLDER'); cria(self.col, 'IMAGE_COLLECTION')
        # --max 0 = modo só conta Wallace: nenhum envio pela mbsa (nem _rm nem nacional)
        self.lote = None if (a.max == 0 or a.status) else lote_mbsa(sa, f'WS_IPAM_herbaceas_v5_{self.fluxo}_cartas')
        if a.nacional:
            self.nacional(sa); return
        if a.lista:
            cartas = [l.strip() for l in open(a.lista, encoding='utf-8') if l.strip()]
        else:
            cartas = [a.carta] if a.carta else lista_cartas()
        cartas = [c for c in cartas if c not in set(filter(None, a.excluir.split(',')))]
        tabela_cartas_biomas()
        L = self.le_log()
        while True:
            L = self.atualiza(sa, L); L = self.trata_lentas(sa, L); self.grava_log(L)
            if a.status:
                self.resumo(L); return
            lim = sa.limits()
            vagas = int(lim['policy']['maxQueued']) - int(lim.get('open', 0)) - a.folga
            lista = self.pendentes(L, cartas)
            n = max(0, min(vagas, a.max))
            print(agora(), self.fluxo, '| abertas', lim.get('open'), '| vagas', vagas, '| pendentes', len(lista), flush=True)
            libera = True
            if a.conta_apos:  # conta só depois que a task prioritária (ex.: agricultura) começar a rodar
                st = status_conta(a.conta_apos)['state']
                libera = st in ('RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELLED')
                print('task prioritária', a.conta_apos, st, '-> conta', 'liberada' if libera else 'em espera', flush=True)
            if lista and a.conta and libera:  # fim da fila pela conta própria; o mbsa pega do começo
                aberta = (L.via == 'conta') & ~L.estado.isin(FINAIS | {'CANCEL_REQUESTED'})
                if a.conta_mais1:  # na conta: só as que estão rodando + 1 na espera (a conta roda poucas por vez)
                    alvo = min(a.conta, int((aberta & (L.estado == 'RUNNING')).sum()) + 1)
                else:
                    alvo = a.conta
                if alvo - int(aberta.sum()) > 0:
                    self.envia_conta(L, lista, alvo - int(aberta.sum()))
                    lista = self.pendentes(L, cartas)
            if a.conta_puxa and a.conta and libera and not lista:
                # tudo já foi para a mbsa: puxa do FIM da fila da mbsa (QUEUED, nunca _rm/RUNNING) para a conta própria
                aberta = (L.via == 'conta') & ~L.estado.isin(FINAIS | {'CANCEL_REQUESTED'})
                alvo = min(a.conta, int((aberta & (L.estado == 'RUNNING')).sum()) + 1) if a.conta_mais1 else a.conta
                vaga = alvo - int(aberta.sum())
                if vaga > 0:
                    fila = L[(L.via != 'conta') & (L.estado == 'QUEUED') & (L.tentativa != 'rm') & (L.task_id != '')]
                    for i, r in fila.sort_values('enviado_em', ascending=False).head(vaga).iterrows():
                        try:
                            st = sa.task(r.task_id).status()['state']
                            if st != 'QUEUED':
                                L.at[i, 'estado'] = st; continue
                            sa.task(r.task_id).cancel()
                            L.at[i, 'estado'] = 'CANCELADA_LOTE'; L.at[i, 'erro'] = 'puxada do fim da fila mbsa para a conta'
                        except Exception as e:
                            print('puxar para a conta falhou', r.task_id, e, flush=True)
                    lista = self.pendentes(L, cartas)
                    if lista:
                        self.envia_conta(L, lista, vaga)
                        lista = self.pendentes(L, cartas)
            if lista and n:
                self.envia(sa, L, lista, n)
            self.resumo(L)
            if not a.agendar:
                return
            ok = set(L.loc[L.estado == 'SUCCEEDED', 'carta'])
            em_and = (~L[~L.carta.isin(ok)].estado.isin(FINAIS)).sum()
            if not self.pendentes(L, cartas) and em_and == 0:
                falhas = [c for c in cartas if c not in ok]
                print('fim:', len(ok), 'cartas ok |', len(falhas), 'falhas', falhas[:20], flush=True)
                if not falhas and not a.carta and not a.excluir and not a.lista and not a.sem_nacional and self.lote is not None:
                    self.nacional(sa)
                return
            time.sleep(a.intervalo)


def argumentos(doc):
    import argparse
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--checar', action='store_true', help='janelas de teste, sem exportar')
    ap.add_argument('--ano', type=int, default=2020)
    ap.add_argument('--carta')
    ap.add_argument('--enviar', action='store_true')
    ap.add_argument('--agendar', action='store_true')
    ap.add_argument('--status', action='store_true')
    ap.add_argument('--nacional', action='store_true')
    ap.add_argument('--max', type=int, default=10 ** 6)
    ap.add_argument('--excluir', default='')
    ap.add_argument('--folga', type=int, default=20)
    ap.add_argument('--conta', type=int, default=0, help='mantém até N tasks abertas na conta própria, puxadas do fim da fila')
    ap.add_argument('--sufixo', default='', help='sufixo do fluxo (ex.: _f = refeitas com filtro de cena)')
    ap.add_argument('--lista', default='', help='arquivo com as cartas (uma por linha) em vez das 549')
    ap.add_argument('--sem-nacional', action='store_true', help='não dispara o nacional no fim (quem dispara é o vigia)')
    ap.add_argument('--conta-mais1', action='store_true', help='na conta: só as RUNNING + 1 na espera (teto --conta)')
    ap.add_argument('--conta-apos', default='', help='id de task da conta que precisa estar RUNNING antes de enviar pela conta')
    ap.add_argument('--conta-puxa', action='store_true', help='sem pendentes: cancela QUEUED do fim da fila mbsa e manda pela conta')
    ap.add_argument('--prioridade', type=int, default=None, help='prioridade mbsa das cartas (0-100; padrão do servidor 100)')
    ap.add_argument('--intervalo', type=int, default=600)
    ap.add_argument('--lenta-fator', type=float, default=4.0)
    ap.add_argument('--lenta-piso', type=int, default=45)
    ap.add_argument('--lenta-ref', type=int, default=25)
    return ap.parse_args()
