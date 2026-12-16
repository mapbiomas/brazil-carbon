"""v5_00: módulo comum das herbáceas v5 (importado por v5_01_jong_bage.py e v5_02_jong_cd.py). Não roda sozinho.

O que fica aqui, igual para os dois fluxos:
- HLS L30 + S30 v002, Fmask bits 0-3 = 0 (cirrus, nuvem, adjacente, sombra), filtro CLOUD_COVERAGE por cena;
- harmonização Roy 2016 invertida, OLI -> ETM+ (mesmos slopes/itcps da v3/v4);
- E0 = modelo Jong (Fonseca, 2004) por cena: exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2), kg MS/ha;
  teto opcional por cena (clamp(0, teto)): o Jong original usa 3000, como o herbaceas_geral.js, e o Jong recalibrado usa 20000;
- estação de crescimento por bioma (tabela do herbaceas_geral.js); a banda bYYYY leva o ano de início da estação;
- máscara: união 2013-2025 das classes 7/11/12/29/50/77/84 da Col. 11; grade da Col. 11; float32; t C/ha (C = 0,5·MS no Jong original e 0,47·MS no Jong recalibrado);
- export por carta 1:250.000 (549) e imagem nacional, montada com o mosaico das cartas.

Pixel fora dos biomas IBGE 2026 (faixa costeira): usa a estação do bioma dominante da carta (aproxima "bioma mais próximo").
"""
import datetime as dt, hashlib, os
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


# Cena anômala (nuvem ou sombra que sobra depois da máscara Fmask; ex.: L30 de 18/10/2025 nos Campos Gerais):
# descarta a cena inteira se mais de ANOM_FRAC dos pixels válidos dela, dentro da região, têm E0 bruto > ANOM_KG.
ANOM_KG = 20000     # kg MS/ha = o teto por cena do Jong recalibrado (9,4 t C/ha); nenhuma unidade de campo passa disso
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


# ------------------------------------------------------------------ export por carta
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


class Exportador:
    """fluxo: 'jong_bage' | 'jong_cd'; imagem(geom, carta) -> ee.Image com bandas b2013..b2025 (float32);
    props: dict de propriedades gravadas no asset; sufixo: ex. '_f' = cartas refeitas com o filtro de cena."""

    def __init__(self, fluxo, imagem=None, props=None, sufixo=''):
        self.fluxo, self.imagem, self.props = fluxo + sufixo, imagem, props or {}
        self.col = f'{PASTA}/{self.fluxo}'

    def asset_de(self, carta):
        return f'{self.col}/{self.fluxo}_{carta.replace("-", "_")}'

    def prontas(self):
        """{carta: asset} das cartas já exportadas."""
        col = ee.ImageCollection(self.col)
        cartas, nomes = ee.List([col.aggregate_array('carta'), col.aggregate_array('system:index')]).getInfo()
        return {c: f'{self.col}/{n}' for c, n in zip(cartas, nomes)}

    def task_de(self, carta):
        g = geom_carta(carta)
        img = self.imagem(g, carta).toFloat().set(dict(
            self.props, carta=carta, criado=dt.date.today().isoformat(),
            filtro_cena=f'descarta cena com > {ANOM_FRAC:.0%} dos pixels da carta com E0 bruto > {ANOM_KG} kg MS/ha'))
        return ee.batch.Export.image.toAsset(
            image=img, description=f'WS_IPAM_herbaceas_v5_{self.fluxo}_{carta.replace("-", "_")}',
            assetId=self.asset_de(carta), region=g.bounds(), crs='EPSG:4326', crsTransform=crs_t(),
            maxPixels=1e13, pyramidingPolicy={'.default': 'mean'})

    def exporta_cartas(self, cartas):
        """uma task por carta; pula a que já tem asset (nunca sobrescreve)."""
        cria(PASTA, 'FOLDER'); cria(self.col, 'IMAGE_COLLECTION')
        for c in cartas:
            if existe(self.asset_de(c)):
                print('já existe', c); continue
            t = self.task_de(c); t.start()
            print('enviada', self.fluxo, c, t.id, flush=True)

    def exporta_nacional(self):
        """mosaico das cartas numa imagem só. Rodar depois que todas as cartas terminarem."""
        aid = f'{PASTA}/{self.fluxo}_brasil'
        if existe(aid):
            print('já existe', aid); return
        col = ee.ImageCollection(self.col)
        n = col.size().getInfo()
        img = col.mosaic().toFloat().set(dict(self.props, n_cartas=n))
        t = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v5_{self.fluxo}_brasil', assetId=aid,
                                          region=BIOMAS.geometry().bounds(), crs='EPSG:4326', crsTransform=crs_t(),
                                          maxPixels=1e13, pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
        t.start()
        print('enviada nacional', self.fluxo, n, 'cartas ->', aid, t.id, flush=True)


def roda(doc, fluxo, imagem, props):
    """linha de comando comum do v5_01 e do v5_02."""
    import argparse
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--enviar', action='store_true', help='exporta as cartas que ainda não existem')
    ap.add_argument('--carta', help='só esta carta')
    ap.add_argument('--lista', help='arquivo com as cartas (uma por linha) em vez das 549')
    ap.add_argument('--sufixo', default='', help='sufixo do fluxo (ex.: _f = refeitas com o filtro de cena)')
    ap.add_argument('--nacional', action='store_true', help='mosaico das cartas numa imagem nacional')
    a = ap.parse_args()
    x = Exportador(fluxo, imagem, props, a.sufixo)
    if a.enviar:
        x.exporta_cartas([a.carta] if a.carta else
                         [l.strip() for l in open(a.lista, encoding='utf-8') if l.strip()] if a.lista else lista_cartas())
    elif a.nacional:
        x.exporta_nacional()
    else:
        print(doc)
