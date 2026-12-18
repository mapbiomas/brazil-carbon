"""pilha_minima.py

Pilha de covariaveis do mapa (5I) montada SO com as vars do modelo, no estilo
do regressao_MA.js (funcao plano()): cada familia so entra se alguma var dela
e usada, e dentro do HLS / Landsat so os indices pedidos entram no reduce.

Por que: o D5.pilha chama obj.buildStack(aoi), que monta TODAS as familias
(HLS L30+S30 com todos os percentis, SMA, Landsat ano+seca, PALSAR, S1 com
preenchimento por 3 anos, topo, clima avancado, props MapBiomas, historico
LULC 1985-ano, fito, ...) e so depois faz .select(vars). O GEE nao poda tudo
o que fica sem uso (reduce de colecao com varias bandas, unmix,
ee.Algorithms.If), e o tile estoura memoria.

Diferencas em relacao a pilha do 5D (mesmas formulas da coleta, so menos
coisa calculada):
  - HLS percentis: .select(indices pedidos) ANTES do reduce(percentile).
    Continua L30 + S30 (a coleta das amostras usou os dois).
  - Landsat SMA: ano e seca so se pedidos; select dos indices antes da mediana.
  - Sentinel-1: sem ee.Algorithms.If. A colecao de cada ano leva uma imagem
    vazia (VV/VH mascarados), entao o composito sempre tem bandas e o
    preenchimento pelos anos vizinhos vira so unmask (bacia sem cena = valor
    do vizinho, como no 5D).
  - Var que nao casa com nenhuma familia conhecida: cai na pilha completa
    (obj.buildStack) so para ela, com aviso.

Resolucao de saida (independente da resolucao do modelo):
  30  -> sem reprojetar: covariaveis no pixel de 30 m da grade MapBiomas.
  100 -> reprojeta: media dos pixels de 30 m no pixel de 100 m (moda nas
         categoricas), igual ao quadrado de 100 m das amostras px100.
O export usa a grade da MapBiomas (crs + crsTransform), em 30 m ou em
proj30.atScale(100): sem reamostrar a pilha numa grade deslocada.
"""
from __future__ import annotations

import re

import ee

from collect_covars_IFN_anual import CATEGORICAS, LS_IDX, landsat_col  # noqa: E402

# ---------------------------------------------------------------------------
# Var -> familia
# ---------------------------------------------------------------------------
IDX_HLS = ['NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI', 'NBR', 'NBR2', 'MSI', 'GCVI', 'NDWI', 'NDDI']
RAW_HLS = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2']
RE_HLS_PCT = re.compile(r'^(%s)_(p10|p50|p90|amp)$' % '|'.join(IDX_HLS + RAW_HLS))
RE_LS = re.compile(r'^ls_(%s)(_seca)?$' % '|'.join(LS_IDX))
RE_CLIMA = re.compile(r'^(CWD_.*|Tmean_C|Prec_.*|VPD_.*|PET_mm|Dry_months_.*|aridity)$')
RE_HIST = re.compile(r'^(Native_.*|Current_class_.*|LULC_changes_.*)$')

NOMES = {
    'hls_seca': {'NDVI_seca', 'EVI_seca', 'NDMI_seca'},
    'sma_hls': {'gv', 'npv', 'soil', 'shade', 'ndfi', 'ndfia'},
    'palsar': {'HH_db', 'HV_db', 'HV_HH_ratio', 'RVI_palsar'},
    'hand': {'HAND_m', 'geomorph_class'},
    'topo': {'elevation', 'slope', 'hillshade', 'TPI', 'roughness', 'Terrain_laplacian',
             'UPA_log10_km2', 'TWI'},
    'solo': {'SOC_0_30_tha', 'stoniness50_cm', 'stoniness90_cm'},
    'lulc': {'mapbiomas_lulc'},
    'perc': {'floresta_perc', 'savana_perc', 'arbustiva_perc', 'antropico_perc'},
    'fito': {'fitofisionomia'},
    'nativo': {'nativo_perc_covar'},
}


def familia(v):
    if RE_HLS_PCT.match(v):
        return 'hls_pct'
    if RE_LS.match(v):
        return 'landsat'
    if v.startswith('s1_'):
        return 's1'
    if RE_CLIMA.match(v):
        return 'clima'
    if v.startswith('mb_'):
        return 'mbprops'
    if RE_HIST.match(v):
        return 'hist'
    for f, nomes in NOMES.items():
        if v in nomes:
            return f
    return 'completa'


def plano(vars_):
    """{familia: [vars]} na ordem das vars."""
    out = {}
    for v in vars_:
        out.setdefault(familia(v), []).append(v)
    return out


# ---------------------------------------------------------------------------
# Construtores enxutos (mesmas formulas da coleta)
# ---------------------------------------------------------------------------
def hls_percentis(obj, aoi, vs):
    """<idx>_p10/p50/p90/amp so dos indices/bandas pedidos (L30 + S30)."""
    base = list(dict.fromkeys(v.rsplit('_', 1)[0] for v in vs))
    col = obj.buildHlsCollection(aoi).select(base)
    pc = col.reduce(ee.Reducer.percentile([10, 50, 90]))
    amp = [b for b in base if f'{b}_amp' in vs]
    if amp:
        pc = pc.addBands(pc.select([f'{b}_p90' for b in amp])
                         .subtract(pc.select([f'{b}_p10' for b in amp]))
                         .rename([f'{b}_amp' for b in amp]))
    return pc.select(vs)


def landsat_sma(obj, aoi, vs):
    """ls_<idx> (mediana do ano) e ls_<idx>_seca (jul-set), so os pedidos."""
    y = obj.year
    partes = []
    ano = [v[3:] for v in vs if not v.endswith('_seca')]
    seca = [v[3:-5] for v in vs if v.endswith('_seca')]
    if ano:
        partes.append(landsat_col(aoi, f'{y}-01-01', f'{y + 1}-01-01').map(obj.add_sma)
                      .select(ano).median().rename([f'ls_{b}' for b in ano]))
    if seca:
        partes.append(landsat_col(aoi, f'{y}-07-01', f'{y}-10-01').map(obj.add_sma)
                      .select(seca).median().rename([f'ls_{b}_seca' for b in seca]))
    return ee.Image.cat(partes).select(vs)


def _s1_vazia():
    return (ee.Image.constant([0, 0]).rename(['VV', 'VH']).toFloat()
            .updateMask(ee.Image(0)))


def s1_ano(obj, ano, aoi):
    """Copia do ClassCollectGEDICovars.buildSentinel1, com 1 imagem vazia na
    colecao: o composito sempre tem as bandas (sem ee.Algorithms.If)."""
    opt = obj.options
    col = (ee.ImageCollection(opt['sentinel1'])
           .filterBounds(aoi).filterDate(f'{ano}-01-01', f'{ano + 1}-01-01')
           .filter(ee.Filter.eq('instrumentMode', 'IW'))
           .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
           .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
           .select(['VV', 'VH'])
           .merge(ee.ImageCollection([_s1_vazia()])))

    def _prep(img):
        vv = img.select('VV')
        vh = img.select('VH')
        edges = vv.gt(-30).And(vh.gt(-35))
        vvvh = vv.subtract(vh).rename('VV_VH')
        rvi = (vh.multiply(4)).divide(vv.add(vh)).rename('RVI_s1')
        return img.addBands([vvvh, rvi]).updateMask(edges)

    col = col.map(_prep)
    stack = col.select(['VV', 'VH', 'VV_VH', 'RVI_s1']).reduce(ee.Reducer.percentile([10, 50, 90]))
    p50 = col.select(['VV', 'VH']).reduce(ee.Reducer.percentile([50]))
    tex = (p50.reduceNeighborhood(ee.Reducer.stdDev(), ee.Kernel.square(3))
           .rename(['VV_nbstd', 'VH_nbstd']))
    stack = stack.addBands(tex)
    return stack.rename(stack.bandNames().map(lambda b: ee.String('s1_').cat(ee.String(b))))


def s1_preenchido(obj, aoi, vs, vizinhos):
    """S1 do ano preenchido pelos anos vizinhos (mesma ordem do D5.PilhaMapa)."""
    img = s1_ano(obj, obj.year, aoi).select(vs)
    if not vizinhos:
        return img
    fill = s1_ano(obj, vizinhos[-1], aoi).select(vs)
    for a in reversed(vizinhos[:-1]):
        fill = s1_ano(obj, a, aoi).select(vs).unmask(fill)
    return img.unmask(fill)


def construir(obj, aoi, fam, vs, vizinhos_s1):
    if fam == 'hls_pct':
        return hls_percentis(obj, aoi, vs)
    if fam == 'landsat':
        return landsat_sma(obj, aoi, vs)
    if fam == 's1':
        return s1_preenchido(obj, aoi, vs, vizinhos_s1)
    simples = {
        'hls_seca': lambda: obj.buildHlsSeca(aoi),
        'sma_hls': lambda: obj.buildSmaNdfi(aoi),
        'palsar': lambda: obj.buildPalsar(aoi),
        'hand': obj.buildHand,
        'topo': obj.buildTopoAdv,
        'clima': lambda: obj.buildClimate(aoi),
        'solo': obj.buildSolo,
        'lulc': obj.buildLulc,
        'mbprops': obj.buildMapbiomasProps,
        'hist': obj.buildLulcHistory,
        'perc': obj.buildLulcPerc,
        'fito': obj.buildFito,
        'nativo': lambda: obj.nativo_img(obj.year).rename('nativo_perc_covar'),
        'completa': lambda: obj.buildStack(aoi),
    }
    return simples[fam]().select(vs)


# ---------------------------------------------------------------------------
# Pilha e mascara na resolucao de saida
# ---------------------------------------------------------------------------
def proj_saida(proj30, res_saida):
    return proj30 if res_saida == 30 else proj30.atScale(100)


def pilha(obj, aoi, vars_, res_saida, proj30, vizinhos_s1=()):
    """Pilha so com vars_, em 30 m (sem reprojetar) ou agregada para 100 m."""
    pl = plano(vars_)
    if 'completa' in pl:
        print(f'    [aviso] vars sem familia conhecida -> pilha completa so para elas: {pl["completa"]}')
    st = ee.Image.cat([construir(obj, aoi, f, vs, list(vizinhos_s1)) for f, vs in pl.items()])
    st = st.select(vars_).toFloat().clip(aoi)
    if res_saida == 30:
        return st
    proj100 = proj_saida(proj30, 100)
    cat = [v for v in vars_ if v in CATEGORICAS]
    cont = [v for v in vars_ if v not in cat]
    base = st.reproject(proj30)
    partes = []
    if cont:
        partes.append(base.select(cont).reduceResolution(ee.Reducer.mean(), maxPixels=64)
                      .reproject(proj100))
    if cat:
        partes.append(base.select(cat).reduceResolution(ee.Reducer.mode(), maxPixels=64)
                      .reproject(proj100))
    return ee.Image.cat(partes).select(vars_)


def mascara(obj, ano, limiar, res_saida, proj30):
    """Vegetacao nativa do ano: 30 m pixel; 100 m % nativo no pixel >= limiar."""
    nat = obj.nativo_img(ano)          # 100 nativo / 0 nao
    if res_saida == 30:
        return nat.gte(limiar).selfMask()
    pct = (nat.reproject(proj30).reduceResolution(ee.Reducer.mean(), maxPixels=64)
           .reproject(proj_saida(proj30, 100)))
    return pct.gte(limiar).selfMask()


def grade_export(proj30, res_saida):
    """{'crs', 'crsTransform'} da grade MapBiomas na resolucao de saida (1 getInfo)."""
    p = proj_saida(proj30, res_saida).getInfo()
    return {'crs': p['crs'], 'crsTransform': p['transform']}


def resumo(vars_):
    return ', '.join(f'{f} {len(vs)}' for f, vs in plano(vars_).items())
