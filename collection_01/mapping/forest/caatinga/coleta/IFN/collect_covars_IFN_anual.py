#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2

collect_covars_IFN_anual.py
===========================
Coleta de covariaveis do IFN (cruz de malta v3_1) POR ANO DE MEDICAO, em duas
resolucoes e dois assets. Nao altera os coletores antigos: herda a pilha de
CollectCovarsIFN (collect_covars_IFN_fromParcelas.py), que herda de
ClassCollectGEDICovars.

Entradas
  px30 : ifn_subunidades_cruz_malta_v3_1 -> 1 pixel (30 m) no centroide de cada
         subunidade; AGB = o da subunidade.
  px100: ifn_centroids_cruz_malta_v3_1   -> 1 ponto no centro da cruz de malta;
         AGB = media das subunidades da UA (+ sd/min/max/n_sub); covariaveis =
         media dos pixels de 30 m no quadrado de 100 x 100 m; categoricas
         (geomorph_class, fitofisionomia) pela moda; o mapbiomas_lulc vira
         floresta_perc / savana_perc / arbustiva_perc / antropico_perc.

Assets (por resolucao)
  pre2017 : amostras com ano < 2017, covariaveis do PROPRIO ano. So entram as
            familias que existem naquele ano (fontes_por_ano); prop
            'familias_ok' lista as que entraram.
  full2017: amostras com ano >= 2017 com covariaveis do proprio ano + amostras
            com ano < 2017 com covariaveis de 2017. Todas as familias.
  jan     : CENARIO 4 (janela movel, AGB transportado). Para cada ano Y de
            JANELA_C4, as amostras medidas na janela de Y recebem as
            covariaveis de Y (ano_covar = Y), todas as familias. Recoleta
            tudo (inclusive os pares que ja existem no full2017) para deixar o
            cenario num lugar so: pasta propria ifn_c4/px<res>, CSV na pasta
            do Drive <BIOMA>_IFN_c4. LULC de Y inexistente (ex.: 2025): ano
            mais proximo (prop lulc_ano).
  Conjunto 1 = pre2017 + full2017[ano_amostra >= 2017] (bandas comuns em
  covars_por_ano_<BIOMA>.json, do inventario_covars_ano.py).
  Conjunto 2 = full2017 inteiro.  Conjunto 3 = pre2017 + full2017 (por ano).
  Conjunto 4 = jan.

Saida
  .../{BIOMA}_FOREST/SAMPLES/ifn_anual/px<res>_<asset>/   (ex.: px30_full2017)
  .../{BIOMA}_FOREST/SAMPLES/ifn_c4/px<res>/              (asset jan)
      rois_IFN<res>_<asset>_<lote>    com split (is_train), pronto p/ regressao
      covar_IFN<res>_<asset>_<lote>   sem split (split_IFN_anual.py depois)
  lote = 'all' (1 task para o bioma), '<ano_covar>' ou '<regiao>'.
  Opcional: CSV no Drive rois_IFN<res>_<asset>_<BIOMA>_<lote>.csv (entrada
  do regressao/5A_montar_cenarios_ifn.py).
  Menu: resolucao 30/100/ambas e asset pre2017/full2017/ambos/janela c4
  (ENTER = ambos = pre2017 + full2017).

Split (ENTER = sim): is_train POR UA pelo centro da cruz de malta, com as
grades de dados/grids/grids_split_<bioma>.json (+ borda herdada do bioma
vizinho); divisa train/test -> train; a mesma is_train vai para px30 e px100.
UA com centro fora de todas as grades: fora (contada no log).

Pixel sem dado numa banda -> NODATA (-999); o ponto NAO e descartado.
Props em cada amostra: id_amostra, UA, ano_amostra, ano_covar, escala_m,
regiao, familias_ok, palsar_ano, soc_ano, hls_versao, nativo_perc_amostra
(LULC do ano da medicao) e nativo_perc_covar (LULC do ano da covariavel).
Nao filtra vegetacao nativa: so marca, o corte e decidido na regressao.
"""

import datetime
import os
import sys

import ee

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(_HERE)

# A importacao dispara ee.Initialize (modulo do coletor GEDI).
from collect_covars_IFN_fromParcelas import CollectCovarsIFN  # noqa: E402
from collect_covars_gedi_fromGrade import (  # noqa: E402
    ClassCollectGEDICovars,
    _bioma_samples_dir,
    normalize_bioma,
)
# Regioes por bioma (asset + prop), as mesmas do merge/dict de regioes.
from make_dictGrade_bacias import REGIONS  # noqa: E402
# Split train/test por grade (mesmo do merge IFN antigo).
from merge_rois_IFN_reg import (  # noqa: E402
    GRID_ASSET, GRID_ID, _DADOS, completar_split_borda, slug_file,
)
import json  # noqa: E402

# ── Entradas IFN v3_1 ─────────────────────────────────────────────────
_IFN_DS = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset/'
ASSET_SUB = _IFN_DS + 'ifn_subunidades_cruz_malta_v3_1'
ASSET_CEN = _IFN_DS + 'ifn_centroids_cruz_malta_v3_1'

# Nomes dos campos (conferir com o inventario_covars_ano.py).
CAMPO_ANO = 'ano'            # ano da medicao em campo
CAMPO_AGB = 'agb_Mgha'
CAMPO_UA = 'ua'
CAMPO_SUB = 'subunid'
CAMPO_BIOMA = 'bioma'        # no asset de subunidades

ANO_CORTE = 2017             # < ANO_CORTE: pre2017; covariaveis de 2017 no full2017
LADO_100 = 100               # lado do quadrado (m) da resolucao de 100 m
NODATA = -999
HLS_VERSAO = 2               # amostras so-IFN: reflectancia 0-1 sem divisao
SEM_REGIAO = 'sem_regiao'    # ponto que nao cai em nenhuma regiao

# ── Cenario 4: janela de anos de MEDICAO por ano de covariavel Y ───────
# Y: (primeiro, ultimo) ano de medicao aceito; AGB da medicao transportado
# para Y. 2017 = tudo ate 2017 (como o full2017); 2021/2022 = mesma de 2020
# (sem IFN suficiente); 2025 = 2023-2025 (sem IFN de 2025 ainda).
JANELA_C4 = {
    2017: (1900, 2017),
    2018: (2015, 2018),
    2019: (2016, 2019),
    2020: (2017, 2020),
    2021: (2017, 2020),
    2022: (2017, 2020),
    2023: (2020, 2023),
    2024: (2022, 2024),
    2025: (2023, 2025),
}

# ── Classes MapBiomas C11 -> percentuais no quadrado de 100 m ─────────
CLS_FLORESTA = [3, 5, 6, 49]
CLS_SAVANA = [4, 7]
CLS_ARBUSTIVA = [77, 12, 11, 32, 29, 50, 84]   # herbacea/arbustiva
# antropico_perc = todo o resto (inclui agua e areas nao vegetadas)
CLS_NATIVO = CLS_FLORESTA + CLS_SAVANA + CLS_ARBUSTIVA
CATEGORICAS = ['geomorph_class', 'fitofisionomia', 'mapbiomas_lulc']

# ── Landsat C02 L2 + SMA da MapBiomas C11 ─────────────────────────────
LANDSAT = {
    'LANDSAT/LT05/C02/T1_L2': ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7'],
    'LANDSAT/LE07/C02/T1_L2': ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7'],
    'LANDSAT/LC08/C02/T1_L2': ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'],
    'LANDSAT/LC09/C02/T1_L2': ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'],
}
OPTICAL = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
# Endmembers da MapBiomas (reflectancia x 10000). CONFERIR com o modulo C11.
ENDMEMBERS = [
    [119.0, 475.0, 169.0, 6250.0, 2399.0, 675.0],      # gv
    [1514.0, 1597.0, 1421.0, 3053.0, 7707.0, 1975.0],  # npv
    [1799.0, 2479.0, 3158.0, 5437.0, 7707.0, 6646.0],  # soil
    [4031.0, 8714.0, 7900.0, 8989.0, 7002.0, 6607.0],  # cloud
]
LS_IDX = ['shade', 'gvs', 'ndfi', 'sefi', 'wefi', 'fns']

# ── MapBiomas Solo col. 3 ─────────────────────────────────────────────
SOLO_BASE = 'projects/mapbiomas-public/assets/brazil/soil/collection3/'
SOLO_CARBONO = SOLO_BASE + 'mapbiomas_brazil_collection3_soil_carbon_v1'
SOLO_PEDREG = SOLO_BASE + 'mapbiomas_brazil_collection3_soil_stoniness_v2'

# Familias que variam no tempo (as demais existem em todos os anos).
FAMILIAS_TEMPO = ['hls', 's1', 'palsar', 'landsat']


# ============================================================================
# Fontes disponiveis por ano
# ============================================================================
_SOLO_TIPO = {}


def _solo_tipo(asset):
    if asset not in _SOLO_TIPO:
        t = str(ee.data.getAsset(asset)['type'])
        _SOLO_TIPO[asset] = 'COL' if 'COLLECTION' in t.upper() else 'IMG'
    return _SOLO_TIPO[asset]


def solo_banda(asset, banda):
    if _solo_tipo(asset) == 'COL':
        return (ee.ImageCollection(asset)
                .filter(ee.Filter.listContains('system:band_names', banda))
                .select(banda).mosaic())
    return ee.Image(asset).select(banda)


def anos_soc():
    """Anos com banda carbon_<ano> no asset de carbono do solo."""
    if _solo_tipo(SOLO_CARBONO) == 'COL':
        nomes = (ee.ImageCollection(SOLO_CARBONO)
                 .aggregate_array('system:band_names').getInfo())
        nomes = [b for lst in nomes for b in lst]
    else:
        nomes = ee.Image(SOLO_CARBONO).bandNames().getInfo()
    return sorted({int(b.split('_')[-1]) for b in nomes
                   if b.startswith('carbon_') and b.split('_')[-1].isdigit()})


_LULC_ANOS = []


def ano_lulc(ano):
    """Ano com classification_<ano> no MapBiomas; senao o mais proximo."""
    if not _LULC_ANOS:
        bandas = ee.Image(ClassCollectGEDICovars.options['lulc_asset']).bandNames().getInfo()
        _LULC_ANOS.extend(sorted(int(b.split('_')[-1]) for b in bandas
                                 if b.startswith('classification_')))
    return ano if ano in _LULC_ANOS else _mais_proximo(ano, _LULC_ANOS)


def _mais_proximo(ano, anos):
    return min(anos, key=lambda y: (abs(y - ano), y)) if anos else None


def landsat_col(aoi, ini, fim):
    """Landsat 5/7/8/9 C02 L2, bandas OPTICAL em reflectancia x 10000."""
    cols = None
    for cid, bands in LANDSAT.items():
        c = (ee.ImageCollection(cid).filterBounds(aoi).filterDate(ini, fim)
             .map(_prep_landsat_fn(bands)))
        cols = c if cols is None else cols.merge(c)
    return cols


def _prep_landsat_fn(bands):
    """Funcao de 1 argumento para o .map (o map nao aceita args extras)."""
    def _prep(img):
        qa = img.select('QA_PIXEL')
        # bits 1 dilated cloud, 2 cirrus, 3 cloud, 4 shadow, 5 snow
        ok = qa.bitwiseAnd(0b111110).eq(0)
        # SR C02 L2: DN * 0.0000275 - 0.2 -> x 10000 (escala dos ENDMEMBERS)
        sr = (img.select(bands, OPTICAL).multiply(0.275).add(-2000)
              .updateMask(ok))
        return ee.Image(sr.updateMask(sr.reduce(ee.Reducer.min()).gt(0))
                        .copyProperties(img, ['system:time_start']))
    return _prep


def fontes_por_ano(aoi, anos):
    """{ano: {...}} com contagens e anos de fallback das fontes temporais."""
    opt = ClassCollectGEDICovars.options
    lulc = set(ee.Image(opt['lulc_asset']).bandNames().getInfo())
    t0 = (ee.ImageCollection(opt['palsar']).filterBounds(aoi)
          .aggregate_array('system:time_start').getInfo())
    palsar_anos = sorted({datetime.datetime.fromtimestamp(
        t / 1000, datetime.timezone.utc).year for t in t0 or []})
    soc = anos_soc()

    def n(col, ano):
        return (ee.ImageCollection(col).filterBounds(aoi)
                .filterDate(f'{ano}-01-01', f'{ano + 1}-01-01').size())

    out = {}
    for ano in anos:
        s1 = (ee.ImageCollection(opt['sentinel1']).filterBounds(aoi)
              .filterDate(f'{ano}-01-01', f'{ano + 1}-01-01')
              .filter(ee.Filter.eq('instrumentMode', 'IW'))
              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
              .size())
        cont = ee.Dictionary({
            'l30': n(opt['hls_l30'], ano), 's30': n(opt['hls_s30'], ano),
            's1': s1,
            'landsat': landsat_col(aoi, f'{ano}-01-01', f'{ano + 1}-01-01').size(),
        }).getInfo()
        cont['lulc'] = f'classification_{ano}' in lulc
        cont['palsar'] = ano in palsar_anos
        cont['palsar_ano'] = ano if ano in palsar_anos else _mais_proximo(ano, palsar_anos)
        cont['soc_ano'] = ano if ano in soc else _mais_proximo(ano, soc)
        fam = []
        if cont['l30'] + cont['s30'] > 0:
            fam.append('hls')
        if cont['s1'] > 0:
            fam.append('s1')
        if cont['palsar']:
            fam.append('palsar')
        if cont['landsat'] > 0:
            fam.append('landsat')
        cont['familias'] = fam
        out[ano] = cont
    return out


def imprimir_fontes(fontes):
    print(f'{"ano":>6} {"LULC":>5} {"L30":>5} {"S30":>5} {"S1":>5} {"LS":>5} '
          f'{"PALSAR":>7} {"SOC":>5}  familias')
    for ano, c in sorted(fontes.items()):
        print(f'{ano:>6} {"sim" if c["lulc"] else "NAO":>5} {c["l30"]:>5} '
              f'{c["s30"]:>5} {c["s1"]:>5} {c["landsat"]:>5} '
              f'{str(c["palsar_ano"]) + ("" if c["palsar"] else "*"):>7} '
              f'{c["soc_ano"] or "-":>5}  {",".join(c["familias"])}')
    print('  (* = PALSAR de outro ano, usado so no full2017)')


# ============================================================================
# Coletor
# ============================================================================
class CollectCovarsIFNAnual(CollectCovarsIFN):
    """Pilha por ano com familias ligadas/desligadas + solo, HLS seca e
    Landsat SMA (mosaico C11)."""

    def __init__(self, name_bioma, year, familias, palsar_ano=None, soc_ano=None):
        super().__init__(name_bioma, year=year, hls_versao=HLS_VERSAO,
                         palsar_ano=palsar_ano)
        self.familias = list(familias)
        self.soc_ano = soc_ano or year
        self.s1_preench_ano = None   # ano proprio: sem preencher S1 com outro ano
        # Historico de cobertura so ate o ano da covariavel (sem olhar o futuro).
        # Os nomes das bandas (_1985_2020) ficam iguais para o merge.
        self.options['HIST_END'] = min(self.year, ClassCollectGEDICovars.options['HIST_END'])
        self.regiao_cfg = cfg_regioes(name_bioma)
        self.lulc_ano = ano_lulc(self.year)     # LULC do ano ou o mais proximo

    # ---- HLS seca (jul-set) ------------------------------------------------
    def buildHlsSeca(self, aoi):
        ini, fim = f'{self.year}-07-01', f'{self.year}-10-01'
        opt = self.options
        idx = ['NDVI', 'EVI', 'NDMI']
        hl = (ee.ImageCollection(opt['hls_l30']).filterBounds(aoi).filterDate(ini, fim)
              .select(self.BAND_L, self.BAND_NAME)
              .map(self.maskHlsClouds).map(self.addSpectralIndices))
        hs = (ee.ImageCollection(opt['hls_s30']).filterBounds(aoi).filterDate(ini, fim)
              .select(self.BAND_S, self.BAND_NAME)
              .map(self.maskHlsClouds).map(self.addSpectralIndices))
        return hl.merge(hs).select(idx).median().rename([b + '_seca' for b in idx])

    # ---- Landsat SMA (porta do add_sma da C11 + FNS) -----------------------
    @staticmethod
    def add_sma(img):
        """Fracoes 0-100, NDFI/SEFI/WEFI 0-200, FNS -1..1 (como no JS)."""
        fr = (img.select(OPTICAL).unmix(ENDMEMBERS).max(0).multiply(100)
              .rename(['gv', 'npv', 'soil', 'cloud']))
        gv, npv, soil = fr.select('gv'), fr.select('npv'), fr.select('soil')
        summed = gv.add(npv).add(soil)
        shade = summed.subtract(100).abs().rename('shade')
        gvs = gv.divide(summed).multiply(100).rename('gvs')
        ndfi = (ee.Image.cat(gvs, npv.add(soil)).normalizedDifference()
                .multiply(100).add(100).rename('ndfi'))
        gvnpv_s = gv.add(npv).divide(summed).multiply(100)
        sefi = (ee.Image.cat(gvnpv_s, soil).normalizedDifference()
                .multiply(100).add(100).rename('sefi'))
        wefi = (ee.Image.cat(gv.add(npv), soil.add(shade)).normalizedDifference()
                .multiply(100).add(100).rename('wefi'))
        gvshade = gv.add(shade.byte())
        fns = ee.Image.cat(gvshade, soil).normalizedDifference().rename('fns')
        return ee.Image(ee.Image.cat([shade, gvs, ndfi, sefi, wefi, fns])
                        .copyProperties(img, ['system:time_start']))

    def buildLandsatSma(self, aoi):
        y = self.year
        ano = landsat_col(aoi, f'{y}-01-01', f'{y + 1}-01-01').map(self.add_sma)
        seca = landsat_col(aoi, f'{y}-07-01', f'{y}-10-01').map(self.add_sma)
        return ee.Image.cat([
            ano.select(LS_IDX).median().rename(['ls_' + b for b in LS_IDX]),
            seca.select(LS_IDX).median().rename(['ls_' + b + '_seca' for b in LS_IDX]),
        ])

    # ---- Solo --------------------------------------------------------------
    def buildSolo(self):
        return ee.Image.cat([
            solo_banda(SOLO_CARBONO, f'carbon_{self.soc_ano}').rename('SOC_0_30_tha'),
            solo_banda(SOLO_PEDREG, 'soil_depth_stoniness_50_v2').rename('stoniness50_cm'),
            solo_banda(SOLO_PEDREG, 'soil_depth_stoniness_90_v2').rename('stoniness90_cm'),
        ])

    # ---- Percentuais de classe (so 100 m) ----------------------------------
    def buildLulc(self):
        return (self.lulc_img.select(f'classification_{self.lulc_ano}')
                .rename('mapbiomas_lulc').toInt16())

    def buildLulcPerc(self):
        cls = self.lulc_img.select(f'classification_{self.lulc_ano}')
        flo = cls.remap(CLS_FLORESTA, [1] * len(CLS_FLORESTA), 0)
        sav = cls.remap(CLS_SAVANA, [1] * len(CLS_SAVANA), 0)
        arb = cls.remap(CLS_ARBUSTIVA, [1] * len(CLS_ARBUSTIVA), 0)
        ant = flo.add(sav).add(arb).eq(0)
        return (ee.Image.cat([flo, sav, arb, ant]).multiply(100).toFloat()
                .rename(['floresta_perc', 'savana_perc', 'arbustiva_perc',
                         'antropico_perc']))

    # ---- Pilha -------------------------------------------------------------
    def buildStack(self, aoi):
        f = self.familias
        partes = []
        if 'hls' in f:
            partes.append(self.buildHlsStack(aoi))
            partes.append(self.buildHlsSeca(aoi))
            if self.options['INCLUDE_SMA_NDFI']:
                partes.append(self.buildSmaNdfi(aoi))
        if 'landsat' in f:
            partes.append(self.buildLandsatSma(aoi))
        if 'palsar' in f:
            partes.append(self.buildPalsar(aoi))
        if 's1' in f and self.options['INCLUDE_SENTINEL1']:
            partes.append(self.buildSentinel1(aoi))
        partes.append(self.buildHand())
        if self.options['INCLUDE_TOPO_ADV']:
            partes.append(self.buildTopoAdv())
        partes.append(self.buildClimate(aoi))
        partes.append(self.buildSolo())
        partes.append(self.buildLulc())
        if self.options['INCLUDE_MB_PROPS']:
            partes.append(self.buildMapbiomasProps())
        if self.options['INCLUDE_LULC_HISTORY']:
            partes.append(self.buildLulcHistory())
        if self.options['INCLUDE_FITO']:
            partes.append(self.buildFito())
        partes.append(self.nativo_img(self.year).rename('nativo_perc_covar'))
        return ee.Image.cat(partes).toFloat().clip(aoi)

    def nativo_img(self, ano):
        cls = self.lulc_img.select(f'classification_{ano_lulc(ano)}')
        return cls.remap(CLS_NATIVO, [100] * len(CLS_NATIVO), 0).toFloat()

    # ---- Regiao (join espacial que NAO descarta ponto sem regiao) ----------
    def _attach_region(self, pts):
        """Regiao do bioma (REGIONS do make_dictGrade_bacias.py), outer join:
        ponto fora das regioes (ou prop ausente) fica com regiao = SEM_REGIAO
        em vez de sumir. Bioma sem sub-regioes (Pampa) -> nome do bioma."""
        cfg = self.regiao_cfg
        if cfg is None:
            return pts.map(lambda ft: ft.set('regiao', SEM_REGIAO))
        if cfg.get('whole_biome'):
            return pts.map(lambda ft: ft.set('regiao', cfg['nome']))
        prop = cfg['prop']
        joined = ee.Join.saveFirst(matchKey='regiao_match', outer=True).apply(
            pts, ee.FeatureCollection(cfg['asset']),
            ee.Filter.intersects(leftField='.geo', rightField='.geo'))

        def _set(ft):
            reg = ee.Algorithms.If(
                ee.Algorithms.IsEqual(ft.get('regiao_match'), None), SEM_REGIAO,
                ee.Feature(ft.get('regiao_match')).get(prop))
            reg = ee.Algorithms.If(ee.Algorithms.IsEqual(reg, None), SEM_REGIAO, reg)
            return ft.set('regiao', reg).set('regiao_match', None)
        return ee.FeatureCollection(joined).map(_set)

    # ---- Extracao ----------------------------------------------------------
    def _proj(self):
        return self.lulc_img.select(0).projection()   # grade 30 m do MapBiomas

    def extrair(self, pts, res):
        """pts: pontos com props (ano_amostra etc.). res 30 -> pixel; 100 ->
        quadrado. Retorna FC de pontos com as covariaveis + NODATA."""
        aoi = pts.geometry().bounds(1).buffer(LADO_100 * 2, 1)
        stack = self.buildStack(aoi)
        proj = self._proj()
        if res == 30:
            out = stack.reduceRegions(collection=pts, reducer=ee.Reducer.first(),
                                      crs=proj, tileScale=self.options['TILE_SCALE'])
            nomes = stack.bandNames()
        else:
            stack = stack.addBands(self.buildLulcPerc())
            nomes = stack.bandNames().remove('mapbiomas_lulc')
            cat = [c for c in CATEGORICAS if c != 'mapbiomas_lulc']
            cont = stack.select(nomes.removeAll(cat))
            quad = pts.map(lambda ft: ft.setGeometry(
                ft.geometry().buffer(LADO_100 / 2, 1).bounds(1))
                .set('_lon', ft.geometry().coordinates().get(0),
                     '_lat', ft.geometry().coordinates().get(1)))
            out = cont.reduceRegions(collection=quad, reducer=ee.Reducer.mean(),
                                     crs=proj, tileScale=self.options['TILE_SCALE'])
            cat_img = stack.select(cat)
            out = cat_img.reduceRegions(
                collection=out,
                reducer=ee.Reducer.mode().setOutputs(cat) if len(cat) == 1
                else ee.Reducer.mode(),
                crs=proj, tileScale=self.options['TILE_SCALE'])
            out = out.map(lambda ft: ft.setGeometry(
                ee.Geometry.Point([ft.get('_lon'), ft.get('_lat')]))
                .set('_lon', None, '_lat', None))

        def _fill(ft):
            vals = nomes.map(lambda b: ee.Algorithms.If(
                ee.Algorithms.IsEqual(ft.get(b), None), NODATA, ft.get(b)))
            return ft.set(ee.Dictionary.fromLists(nomes, vals))
        return out.map(_fill).map(lambda ft: ft.set(
            'ano_covar', self.year, 'escala_m', res,
            'familias_ok', ','.join(sorted(self.familias)),
            'palsar_ano', self.palsar_ano if 'palsar' in self.familias else 0,
            'soc_ano', self.soc_ano, 'hls_versao', HLS_VERSAO,
            'lulc_ano', self.lulc_ano))


def cfg_regioes(bioma):
    """{'asset', 'prop'} ou {'whole_biome', 'nome'} do bioma; None se nao ha."""
    for nome, cfg in REGIONS.items():
        if normalize_bioma(nome) == normalize_bioma(str(bioma)):
            return dict(cfg, nome=normalize_bioma(nome).lower())
    print(f'[aviso] {bioma}: sem regioes em REGIONS (make_dictGrade_bacias.py);'
          f' regiao = {SEM_REGIAO}.')
    return None


# ============================================================================
# Amostras IFN por bioma
# ============================================================================
def _txt(v):
    """Campo numerico ou texto -> ee.String (numero sem casas decimais)."""
    eh_txt = ee.Algorithms.ObjectType(v).compareTo('String').eq(0)
    return ee.String(ee.Algorithms.If(eh_txt, v, ee.Number(v).format('%d')))


def _ano_int(v):
    s = str(v)
    try:
        return int(float(s))
    except ValueError:
        return int(s[:4])


def checar_campos():
    props = set(ee.FeatureCollection(ASSET_SUB).first().propertyNames().getInfo())
    falta = [c for c in (CAMPO_ANO, CAMPO_AGB, CAMPO_UA, CAMPO_SUB, CAMPO_BIOMA)
             if c not in props]
    if falta:
        sys.exit(f'[erro] campos {falta} nao existem em {ASSET_SUB}.\n'
                 f'  props: {sorted(props)}\n  ajuste CAMPO_* no topo do script.')
    props_c = set(ee.FeatureCollection(ASSET_CEN).first().propertyNames().getInfo())
    if CAMPO_UA not in props_c:
        sys.exit(f'[erro] {CAMPO_UA} nao existe em {ASSET_CEN}: {sorted(props_c)}')


def biomas_ifn():
    return sorted(ee.FeatureCollection(ASSET_SUB)
                  .aggregate_array(CAMPO_BIOMA).distinct().getInfo())


def anos_ifn(bioma):
    """{ano_int: [valores brutos do campo]} das subunidades do bioma."""
    brutos = (ee.FeatureCollection(ASSET_SUB)
              .filter(ee.Filter.eq(CAMPO_BIOMA, bioma))
              .aggregate_array(CAMPO_ANO).distinct().getInfo())
    out = {}
    for v in brutos:
        if v is None:
            continue
        out.setdefault(_ano_int(v), []).append(v)
    return out


def pontos_px30(bioma, brutos, ano_amostra):
    """Centroide de cada subunidade do(s) ano(s) informados."""
    sub = (ee.FeatureCollection(ASSET_SUB)
           .filter(ee.Filter.eq(CAMPO_BIOMA, bioma))
           .filter(ee.Filter.inList(CAMPO_ANO, brutos)))

    def _pt(ft):
        id_am = _txt(ft.get(CAMPO_UA)).cat('_S').cat(_txt(ft.get(CAMPO_SUB)))
        return (ee.Feature(ft.geometry().centroid(1), ft.toDictionary())
                .set('id_amostra', id_am, 'agb_Mg_ha', ft.get(CAMPO_AGB),
                     'ano_amostra', ano_amostra))
    return sub.map(_pt)


def pontos_px100(bioma, brutos, ano_amostra):
    """Centro da cruz de malta com a media do AGB das subunidades da UA."""
    sub = (ee.FeatureCollection(ASSET_SUB)
           .filter(ee.Filter.eq(CAMPO_BIOMA, bioma))
           .filter(ee.Filter.inList(CAMPO_ANO, brutos)))
    uas = sub.aggregate_array(CAMPO_UA).distinct()
    cen = ee.FeatureCollection(ASSET_CEN).filter(ee.Filter.inList(CAMPO_UA, uas))
    joined = ee.Join.saveAll(matchesKey='subs').apply(
        cen, sub, ee.Filter.equals(leftField=CAMPO_UA, rightField=CAMPO_UA))

    def _ua(ft):
        subs = ee.FeatureCollection(ee.List(ft.get('subs')))
        return (ee.Feature(ft.geometry().centroid(1), ft.toDictionary())
                .set('subs', None,
                     'id_amostra', _txt(ft.get(CAMPO_UA)).cat('_C'),
                     'agb_Mg_ha', subs.aggregate_mean(CAMPO_AGB),
                     'agb_Mg_ha_sd', subs.aggregate_total_sd(CAMPO_AGB),
                     'agb_Mg_ha_min', subs.aggregate_min(CAMPO_AGB),
                     'agb_Mg_ha_max', subs.aggregate_max(CAMPO_AGB),
                     'n_sub', subs.size(),
                     'ano_amostra', ano_amostra))
    return ee.FeatureCollection(joined).map(_ua)


def marcar_nativo_amostra(pts, ano_amostra, res, lulc_img):
    """nativo_perc_amostra = % nativo na LULC do ano da medicao."""
    cls = lulc_img.select(f'classification_{ano_amostra}')
    img = cls.remap(CLS_NATIVO, [100] * len(CLS_NATIVO), 0).toFloat() \
             .rename('nativo_perc_amostra')
    proj = lulc_img.select(0).projection()
    if res == 30:
        return img.reduceRegions(collection=pts, reducer=ee.Reducer.first(),
                                 crs=proj, tileScale=4) \
                  .map(lambda ft: ft.set('nativo_perc_amostra',
                                         ft.get('first')).set('first', None))
    quad = pts.map(lambda ft: ft.set('_geo', ft.geometry())
                   .setGeometry(ft.geometry().buffer(LADO_100 / 2, 1).bounds(1)))
    out = img.reduceRegions(collection=quad, reducer=ee.Reducer.mean(),
                            crs=proj, tileScale=4)
    return out.map(lambda ft: ft.setGeometry(ee.Geometry(ft.get('_geo')))
                   .set('nativo_perc_amostra', ft.get('mean'),
                        'mean', None, '_geo', None))


# ============================================================================
# Pastas, retomada e menu
# ============================================================================
# ============================================================================
# Split train/test por UA (usado aqui e no split_IFN_anual.py)
# ============================================================================
def carregar_split(bioma):
    """(grades train, grades test) do bioma, com as de borda completadas."""
    with open(os.path.join(_DADOS, 'grids_by_biome.json'), encoding='utf-8') as fp:
        gj = json.load(fp)
    nomes = list(gj['grids_by_biome'])
    match = [b for b in nomes if normalize_bioma(b) == normalize_bioma(str(bioma))]
    if not match:
        sys.exit(f'[erro] {bioma} nao esta em grids_by_biome.json ({nomes})')
    b = match[0]
    sl = slug_file(b)
    path = os.path.join(_DADOS, f'grids_split_{sl}.json')
    if not os.path.exists(path):
        sys.exit(f'[erro] falta {path} (split_grids_train_test.py).')
    with open(path, encoding='utf-8') as fp:
        split = json.load(fp)
    tr = {int(i) for i in split.get('train', [])}
    te = {int(i) for i in split.get('test', [])}
    completar_split_borda(gj['grids_by_biome'][b], sl, tr, te)
    print(f'split: {len(tr)} grades train | {len(te)} test')
    return sorted(tr), sorted(te)


def lado_por_ua(uas, gr_train, gr_test):
    """FC (sem geometria) {ua, is_train} pelo centro da UA."""
    grid = ee.FeatureCollection(GRID_ASSET)
    fc_tr = grid.filter(ee.Filter.inList(GRID_ID, gr_train))
    fc_te = grid.filter(ee.Filter.inList(GRID_ID, gr_test))
    cen = ee.FeatureCollection(ASSET_CEN).filter(ee.Filter.inList(CAMPO_UA, uas))
    tr = cen.filterBounds(fc_tr).map(
        lambda ft: ee.Feature(None, {CAMPO_UA: ft.get(CAMPO_UA), 'is_train': True}))
    te = (cen.filterBounds(fc_te)
          .filter(ee.Filter.bounds(fc_tr.geometry()).Not())
          .map(lambda ft: ee.Feature(None, {CAMPO_UA: ft.get(CAMPO_UA), 'is_train': False})))
    return tr.merge(te)


def aplicar_lado(fc, lado):
    """Join por UA: grava is_train; amostra sem lado sai."""
    joined = ee.Join.saveFirst(matchKey='lado').apply(
        fc, lado, ee.Filter.equals(leftField=CAMPO_UA, rightField=CAMPO_UA))
    return ee.FeatureCollection(joined).map(
        lambda ft: ft.set('is_train', ee.Feature(ft.get('lado')).get('is_train'),
                          'lado', None))


def pasta_saida(bioma, res, asset):
    # 1 nivel so (px<res>_<asset>): o GEE aceita no maximo 8 niveis apos
    # projects/*/assets/ para o asset de tabela; px30/full2017/<nome> dava 9.
    if asset == 'jan':
        return f'{_bioma_samples_dir(bioma)}/ifn_c4/px{res}'
    return f'{_bioma_samples_dir(bioma)}/ifn_anual/px{res}_{asset}'


def criar_pastas(path):
    base = path.split('/SAMPLES/')[0] + '/SAMPLES'
    atual = base
    for parte in path.split('/SAMPLES/')[1].split('/'):
        atual += '/' + parte
        try:
            ee.data.createAsset({'type': 'FOLDER'}, atual)
            print('  pasta criada ->', atual)
        except ee.EEException:
            pass


def listar_nomes(folder):
    nomes, tok = set(), None
    try:
        while True:
            params = {'parent': folder}
            if tok:
                params['pageToken'] = tok
            resp = ee.data.listAssets(params)
            nomes |= {a['name'].split('/')[-1] for a in resp.get('assets', [])}
            tok = resp.get('nextPageToken')
            if not tok:
                break
    except ee.EEException:
        pass
    return nomes


def _escolher(msg, opcoes, padrao):
    esc = input(f'{msg} {opcoes} (ENTER = {padrao}): ').strip().lower()
    return esc if esc in opcoes else padrao


def _escolher_bioma(biomas):
    for i, b in enumerate(biomas):
        print(f'  [{i}] {b}')
    while True:
        esc = input('bioma (nome ou index): ').strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas):
            return biomas[int(esc)]
        m = [b for b in biomas if normalize_bioma(str(b)) == normalize_bioma(esc)]
        if m:
            return m[0]
        print('  bioma invalido.')


def grupos_por_ano_covar(asset, anos):
    """{ano_covar: [anos_amostra]} conforme o asset."""
    if asset == 'jan':
        g = {y: [a for a in sorted(anos) if ini <= a <= fim]
             for y, (ini, fim) in JANELA_C4.items()}
        return {y: v for y, v in g.items() if v}
    g = {}
    for a in sorted(anos):
        if asset == 'pre2017':
            if a < ANO_CORTE:
                g.setdefault(a, []).append(a)
        else:
            g.setdefault(max(a, ANO_CORTE), []).append(a)
    return g


def montar_grupo(bioma, res, ano_covar, anos_am, anos_brutos, fontes, asset, lulc_img):
    """FC de um ano de covariavel (todas as amostras desse grupo)."""
    c = fontes[ano_covar]
    if asset == 'pre2017':
        familias = c['familias']
    else:
        familias = list(FAMILIAS_TEMPO)
        if 'palsar' not in c['familias']:
            print(f'    [aviso] {ano_covar}: PALSAR de {c["palsar_ano"]}')
        faltam = [f for f in ('hls', 's1', 'landsat') if f not in c['familias']]
        if faltam:
            print(f'    [aviso] {ano_covar}: sem {faltam} no full2017; ano pulado.')
            return None
    obj = CollectCovarsIFNAnual(bioma, ano_covar, familias,
                                palsar_ano=c['palsar_ano'], soc_ano=c['soc_ano'])
    fn_pts = pontos_px30 if res == 30 else pontos_px100
    partes = []
    for a in anos_am:
        pts = fn_pts(bioma, anos_brutos[a], a)
        partes.append(marcar_nativo_amostra(pts, a, res, lulc_img))
    pts = ee.FeatureCollection(partes).flatten()
    pts = obj._attach_region(pts)
    return pts, obj


def main():
    checar_campos()
    biomas = biomas_ifn()
    print('Biomas no IFN v3_1:')
    bioma = _escolher_bioma(biomas)
    anos_brutos = anos_ifn(bioma)
    anos = sorted(anos_brutos)
    print(f'anos de medicao ({bioma}): {anos}')

    esc = _escolher('resolucao [30] / [100] / [a]mbas', ['30', '100', 'a'], 'a')
    resolucoes = [30, 100] if esc == 'a' else [int(esc)]
    esc = _escolher('asset [p]re2017 / [f]ull2017 / [a]mbos / [j]anela c4',
                    ['p', 'f', 'a', 'j'], 'a')
    assets = {'p': ['pre2017'], 'f': ['full2017'], 'a': ['pre2017', 'full2017'],
              'j': ['jan']}[esc]

    lulc_img = ee.Image(ClassCollectGEDICovars.options['lulc_asset'])
    lulc_bandas = set(lulc_img.bandNames().getInfo())
    sem_lulc = [a for a in anos if f'classification_{a}' not in lulc_bandas]
    if sem_lulc:
        print(f'[aviso] anos de medicao sem LULC (fora): {sem_lulc}')
    grupos_por_asset = {}
    for asset in assets:
        g = grupos_por_ano_covar(asset, anos)
        g = {k: [a for a in v if a not in sem_lulc]
             for k, v in g.items() if k not in sem_lulc}
        g = {k: v for k, v in g.items() if v}
        if g:
            grupos_por_asset[asset] = g
        else:
            print(f'[aviso] {asset}: nenhuma amostra; fora.')
    if not grupos_por_asset:
        return

    aoi = (ee.FeatureCollection(ASSET_SUB)
           .filter(ee.Filter.eq(CAMPO_BIOMA, bioma)).geometry().bounds(1))
    anos_cov = sorted({k for g in grupos_por_asset.values() for k in g})
    print('verificando fontes por ano de covariavel ...')
    fontes = fontes_por_ano(aoi, anos_cov)
    imprimir_fontes(fontes)

    lote = _escolher('lote [b]ioma inteiro / por [a]no / por [r]egiao',
                     ['b', 'a', 'r'], 'b')
    com_split = _escolher('aplicar split train/test (is_train)? [s/n]', ['s', 'n'], 's') == 's'
    drive = _escolher('exportar CSV para o Drive tambem? [s/n]', ['s', 'n'], 's') == 's'
    pasta_drive = ''
    if drive:
        padrao = f'{normalize_bioma(str(bioma))}_IFN_' + ('c4' if assets == ['jan'] else 'anual')
        pasta_drive = input(f'pasta do Drive (ENTER = {padrao}): ').strip() or padrao

    lado = None
    if com_split:
        gr_train, gr_test = carregar_split(bioma)
        uas = (ee.FeatureCollection(ASSET_SUB).filter(ee.Filter.eq(CAMPO_BIOMA, bioma))
               .aggregate_array(CAMPO_UA).distinct())
        lado = lado_por_ua(uas, gr_train, gr_test)

    print('=' * 60)
    print(f'BIOMA {bioma} | px{"+px".join(map(str, resolucoes))} | '
          f'{"+".join(grupos_por_asset)} | lote {lote} | split {com_split} | '
          f'CSV {pasta_drive or "-"}')
    for asset, g in grupos_por_asset.items():
        for k, v in sorted(g.items()):
            lu = '' if ano_lulc(k) == k else f' (LULC de {ano_lulc(k)})'
            print(f'  {asset}: covariaveis {k}{lu} <- amostras {v}')
    for asset in grupos_por_asset:
        for res in resolucoes:
            print(f'saida: {pasta_saida(bioma, res, asset)}')
    print('=' * 60)
    if input('submeter? [S/n]: ').strip().lower() == 'n':
        return
    for asset, grupos in grupos_por_asset.items():
        for res in resolucoes:
            print(f'--- px{res} {asset} ---')
            submeter(bioma, res, asset, lote, grupos, anos_brutos, fontes,
                     lulc_img, lado, pasta_drive)


def submeter(bioma, res, asset, lote, grupos, anos_brutos, fontes, lulc_img,
             lado=None, pasta_drive=''):
    """Monta e exporta as tasks de UMA resolucao x asset."""
    out_dir = pasta_saida(bioma, res, asset)
    criar_pastas(out_dir)
    feitos = listar_nomes(out_dir)
    prefixo = f'{"rois" if lado is not None else "covar"}_IFN{res}_{asset}_'
    bioma_u = normalize_bioma(str(bioma))

    def exportar(fc, sufixo):
        nome = prefixo + str(sufixo)
        if nome in feitos:
            print(f'  {nome}: ja existe; pulando.')
            return
        task = ee.batch.Export.table.toAsset(
            collection=fc, description=nome, assetId=f'{out_dir}/{nome}')
        try:
            task.start()
            print(f'  exportando => {nome}')
        except ee.EEException as e:
            print(f'  [aviso] {nome} nao submetido ({e}); seguindo.')
            return
        if pasta_drive:
            arq = f'{prefixo}{bioma_u}_{sufixo}'
            try:
                ee.batch.Export.table.toDrive(
                    collection=fc, description=arq + '_csv', folder=pasta_drive,
                    fileNamePrefix=arq, fileFormat='CSV').start()
                print(f'  exportando CSV => Drive/{pasta_drive}/{arq}.csv')
            except ee.EEException as e:
                print(f'  [aviso] CSV {arq} nao submetido ({e})')

    resultados = []
    for ano_covar, anos_am in sorted(grupos.items()):
        r = montar_grupo(bioma, res, ano_covar, anos_am, anos_brutos,
                         fontes, asset, lulc_img)
        if r is None:
            continue
        pts, obj = r
        if lado is not None:
            pts = aplicar_lado(pts, lado)
        # Diagnostico leve: sem pontos, sem regiao ou sem lado -> avisa.
        info = ee.Dictionary({
            'reg': pts.aggregate_histogram('regiao'),
            'lado': pts.aggregate_histogram('is_train') if lado is not None else {},
        }).getInfo()
        n_pts = sum(info['reg'].values())
        print(f'  covariaveis {ano_covar}: {n_pts} pontos | is_train {info["lado"]}'
              f' | regioes {len(info["reg"])}'
              f' (sem_regiao {info["reg"].get(SEM_REGIAO, 0)})')
        if n_pts == 0:
            print(f'  [aviso] {ano_covar}: nenhum ponto; nada exportado.')
            continue
        if lote == 'r':
            # valores brutos (o histograma converte numero em texto)
            regioes = pts.aggregate_array('regiao').distinct().getInfo()
            for reg in sorted(regioes, key=str):
                sub = pts.filter(ee.Filter.eq('regiao', reg))
                exportar(obj.extrair(sub, res), f'{ano_covar}_{reg}')
            continue
        fc = obj.extrair(pts, res)
        if lote == 'a':
            exportar(fc, ano_covar)
        else:
            resultados.append(fc)

    if lote == 'b' and resultados:
        exportar(ee.FeatureCollection(resultados).flatten(), 'all')

if __name__ == '__main__':
    main()
