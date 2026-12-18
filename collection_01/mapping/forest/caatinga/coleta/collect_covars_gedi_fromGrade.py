#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
@author: geodatin

collect_covars_gedi_fromGrade.py
================================
Coletor de covariaveis sobre os pontos GEDI, iterando por grade.

Fluxo:
  1. Le `grids_by_biome.json` (gerado por build_grids_by_biome.py) para saber
     quais indices de grade pertencem a cada bioma.
  2. Para cada grade do bioma selecionado:
       - carrega os pontos GEDI ja salvos da grade (points_grid_<indice>, de
         build_points_gedi_fromGrade.py), que ja trazem agbd, agbd_se,
         pft_class, classe, grid_id, bioma, year;
       - monta o STACK de covariaveis do ano-alvo (uniao das covariaveis de
         view_variables_2023.js + familias do notebook GEDI, sem repetir);
       - adiciona a camada de fitofisionomia IBGE (250mil, 2023);
       - amostra as covariaveis NESSES pontos (sampleRegions, scale 30 m),
         preservando as propriedades do GEDI/classe;
       - anexa 'regiao' (join espacial) e longitude/latitude;
       - exporta 1 FeatureCollection por grade em .../covariaveis_gedi.
  3. Gerenciador de contas e retomada espelhados do coletor legado.

O ano-alvo (YEAR) dirige tanto as covariaveis quanto o GEDI e as janelas
temporais (fogo etc). GEDI L4A so existe a partir de abr/2019; use YEAR>=2019.
"""

import collections
import json
import os
import sys
import unicodedata
from pathlib import Path

import ee

collections.Callable = collections.abc.Callable

_HERE = os.path.dirname(os.path.abspath(__file__))
_DADOS = os.path.join(os.path.dirname(_HERE), 'dados', 'grids')  # Florestas/dados/grids
_ROOT = os.path.dirname(_HERE)          # raiz do repo (onde estao os modulos)
sys.path.append(_ROOT)
projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException:
    print('The Earth Engine package failed to initialize!')
    raise
except Exception:
    print("Unexpected error:", sys.exc_info()[0])
    raise


class ClassCollectGEDICovars:

    options = {
        # ---- Ano-alvo (dirige covariaveis, GEDI e janelas temporais) --------
        'YEAR': 2023,

        # ---- Assets de entrada ----------------------------------------------
        'bioma_asset': 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026',
        'bioma_prop': 'Bioma',
        'grid_asset': 'projects/nexgenmap/SAD_MapBiomas/DL/SHP_grades_BR_35pathces_AllBrV3',
        'grid_id_field': 'indice',

        # Regioes de bioma (para anexar 'regiao' por ponto via join espacial).
        'regions_asset': 'users/geomapeamentoipam/AUXILIAR/regioes_biomas_col2',
        # Campo com o nome/codigo da regiao nesse asset. AJUSTE se necessario:
        # rode inspecionar_regioes() abaixo para ver as propriedades disponiveis.
        'regions_prop': 'mapb_regia',

        # LULC MapBiomas (mascara de classes de vegetacao + campo 'classe').
        'lulc_asset': 'projects/mapbiomas-public/assets/brazil/lulc/collection11/'
                      'mapbiomas_brazil_collection11_coverage_v3',
        'lulc_classes': [3, 4, 12, 77],

        # Fitofisionomia IBGE 250mil (camada de entrada extra pedida).
        'fito_asset': 'projects/mapbiomas-solos-workspace/assets/covariates/'
                      'vegetation/IBGE_fitofissionomia_250mil_2023',

        # Fontes das covariaveis.
        'hls_l30': 'NASA/HLS/HLSL30/v002',
        'hls_s30': 'NASA/HLS/HLSS30/v002',
        'palsar': 'JAXA/ALOS/PALSAR/YEARLY/SAR_EPOCH',
        'sentinel1': 'COPERNICUS/S1_GRD',
        'hand': 'users/gena/global-hand/hand-100',
        'era5': 'ECMWF/ERA5_LAND/MONTHLY_AGGR',
        'dem': 'USGS/SRTMGL1_003',
        # MERIT Hydro (elv, upa): usado para TWI e UPA_log10_km2 no TOPO_ADV.
        'merit': 'MERIT/Hydro/v1_0_1',
        # MapBiomas Fogo C5 (desativado por ora; ligar em INCLUDE_FIRE):
        # 'fire_asset': 'projects/mapbiomas-public/assets/brazil/fire/collection5/'
        #               'mapbiomas_fire_collection5_annual_burned_v1',
        'gedi_col': 'LARSE/GEDI/GEDI04_A_002_MONTHLY',

        # ---- Toggles por familia (desligue se um asset falhar) --------------
        'INCLUDE_HLS_EXTRA': False,     # indices extras (NBR, NBR2, MSI, GCVI, NDWI)
        'INCLUDE_HLS_RAW': True,       # reflectancia bruta p10/p50/p90
        'INCLUDE_TEXTURES': False,      # GLCM sobre bandas-chave
        'INCLUDE_SMA_NDFI': True,      # GV, NPV, Soil, Shade, NDFI
        'INCLUDE_SENTINEL1': True,     # S1 VV/VH + texturas
        'INCLUDE_TOPO_ADV': True,      # slope, TPI, roughness
        'INCLUDE_CLIMATE_ADV': True,   # VPD, PET, aridez, meses secos
        'INCLUDE_FIRE': False,         # frequencia/% queimado + anos desde fogo (fire_asset comentado)
        'INCLUDE_FITO': True,          # fitofisionomia IBGE
        'INCLUDE_MB_PROPS': True,      # proporcoes/pureza de classes nativas MapBiomas
        'INCLUDE_LULC_HISTORY': True,  # historico de cobertura 1985-2020

        # ---- Janela do historico de cobertura (MapBiomas C11 vai ate 2020) --
        'HIST_START': 1985,
        'HIST_END': 2020,

        # ---- Amostragem ------------------------------------------------------
        'SCALE': 30,
        'NUM_POINTS': 80,
        'TILE_SCALE': 16,

        # ---- GEDI L4A QC (espelha mask_gedi_l4a do notebook) ----------------
        'GEDI_MIN_SENSITIVITY': 0.95,
        'GEDI_MAX_REL_ERROR': 0.50,
        'GEDI_VALID_BEAMS': [0, 1, 2, 3, 5, 6, 8, 11],

        # ---- Entrada: pontos GEDI ja salvos (build_points_gedi_fromGrade.py) -
        # Cada grade tem um FeatureCollection points_grid_<indice> com os campos
        # agbd, agbd_se, pft_class, classe, grid_id, bioma, year. O coletor
        # amostra as covariaveis NESSES pontos (nao recalcula o GEDI).
        # Sobrescrito no __init__ por points_gedi_asset(bioma).
        'points_input': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
                        'COLLECTION_00/CAATINGA_FOREST/SAMPLES/points_gedi',
        'points_prefix': 'points_grid_',

        # ---- Saida -----------------------------------------------------------
        # Sobrescrito no __init__ por covar_gedi_asset(bioma).
        'asset_output': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
                        'COLLECTION_00/CAATINGA_FOREST/SAMPLES/covar_gedi',
    }

    # Bandas espectrais HLS renomeadas.
    BAND_L = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'Fmask']
    BAND_S = ['B2', 'B3', 'B4', 'B8A', 'B11', 'B12', 'Fmask']
    BAND_NAME = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', 'Fmask']
    RAW_BANDS = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2']
    IDX_CORE = ['NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI']
    IDX_EXTRA = ['NBR', 'NBR2', 'MSI', 'GCVI', 'NDWI', 'NDDI']
    TEXTURE_BANDS = ['NIR', 'SWIR1', 'SWIR2', 'NDVI', 'NDMI']

    # MapBiomas C11: classes nativas (id -> banda de proporcao), ordem do .md.
    MB_NATIVE_IDS = [3, 6, 4, 7, 5, 49, 12, 77, 11, 84, 50, 32, 29]
    MB_NATIVE_BANDS = [
        'mb_forest_pct', 'mb_floodable_forest_pct', 'mb_savanna_pct',
        'mb_flooded_savanna_pct', 'mb_mangrove_pct', 'mb_wooded_restinga_pct',
        'mb_grassland_pct', 'mb_herbaceous_shrub_pct', 'mb_wetland_pct',
        'mb_saltmarsh_pct', 'mb_herbaceous_restinga_pct', 'mb_apicum_pct',
        'mb_rocky_outcrop_pct',
    ]

    def __init__(self, name_bioma, year):
        self.options['YEAR'] = int(year)
        self.year = int(self.options['YEAR'])
        assert self.year >= 2019, "GEDI L4A so existe a partir de 2019."
        # Pastas por bioma (sem ano); o ano vai no nome de cada amostra:
        # .../{BIOMA}_FOREST/SAMPLES/points_gedi/points_grid_<id>_<ano> (entrada)
        # .../{BIOMA}_FOREST/SAMPLES/covar_gedi/covars_grid_<id>_<ano>  (saida)
        self.options['points_input'] = points_gedi_asset(name_bioma)
        self.options['asset_output'] = covar_gedi_asset(name_bioma)
        self.grid_fc = ee.FeatureCollection(self.options['grid_asset'])
        self.regions_fc = ee.FeatureCollection(self.options['regions_asset'])
        self.lulc_img = ee.Image(self.options['lulc_asset'])

    # ========================================================================
    # HLS - limpeza e indices
    # ========================================================================
    # Versao da escala HLS gravada em cada amostra (prop 'hls_versao'):
    #   1 = coletas ate 2026-10 com .divide(10000) sobre o HLS v002, que JA vem em
    #       reflectancia 0-1 -> bandas ~1e-5, EVI/SAVI/BAI degenerados, SMA com
    #       shade ~ 1 (assets sem a prop sao versao 1);
    #   2 = reflectancia 0-1 sem divisao (correto).
    # Nao misturar versoes no mesmo merge/modelo; o template de predicao tem de
    # usar a mesma versao das amostras (HLS_VERSAO no predicao_onthefly_template.js).
    HLS_VERSAO = 2

    def maskHlsClouds(self, img):
        qa = img.select('Fmask')
        clear = (qa.bitwiseAnd(1 << 1).eq(0)      # cloud
                 .And(qa.bitwiseAnd(1 << 2).eq(0))  # shadow
                 .And(qa.bitwiseAnd(1 << 0).eq(0)))  # cirrus
        # HLS v002 no GEE ja esta em reflectancia 0-1: sem .divide(10000)
        return (img.updateMask(clear)
                .copyProperties(img, ['system:time_start']))

    def addSpectralIndices(self, img):
        ndvi = img.normalizedDifference(['NIR', 'Red']).rename('NDVI')
        evi = img.expression(
            '2.5 * ((NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1))',
            {'NIR': img.select('NIR'), 'Red': img.select('Red'),
             'Blue': img.select('Blue')}).rename('EVI')
        ndmi = img.normalizedDifference(['NIR', 'SWIR1']).rename('NDMI')
        bai = img.expression(
            '1.0 / ((0.1 - Red) ** 2 + (0.06 - NIR) ** 2)',
            {'Red': img.select('Red'), 'NIR': img.select('NIR')}).rename('BAI')
        savi = img.expression(
            '1.5 * (NIR - Red) / (NIR + Red + 0.5)',
            {'Red': img.select('Red'), 'NIR': img.select('NIR')}).rename('SAVI')
        bsi = img.expression(
            '(SWIR1 + Red - NIR - Blue) / (SWIR1 + Red + NIR + Blue)',
            {'SWIR1': img.select('SWIR1'), 'Red': img.select('Red'),
             'NIR': img.select('NIR'), 'Blue': img.select('Blue')}).rename('BSI')
        # Indices extras (uniao com o notebook).
        nbr = img.normalizedDifference(['NIR', 'SWIR2']).rename('NBR')
        nbr2 = img.normalizedDifference(['SWIR1', 'SWIR2']).rename('NBR2')
        msi = img.select('SWIR1').divide(img.select('NIR')).rename('MSI')
        gcvi = img.select('NIR').divide(img.select('Green')).subtract(1).rename('GCVI')
        # NDWI (Gao): (NIR - SWIR2) / (NIR + SWIR2).
        ndwi = img.normalizedDifference(['NIR', 'SWIR2']).rename('NDWI')
        # NDDI: (NDVI - NDWI) / (NDVI + NDWI).
        nddi = img.expression(
            "float((NDVI - NDWI) / (NDVI + NDWI))",
            {'NDVI': ndvi, 'NDWI': ndwi}).rename('NDDI')
        return img.addBands([ndvi, evi, ndmi, bai, savi, bsi,
                             nbr, nbr2, msi, gcvi, ndwi, nddi])

    def percentileComposite(self, col, bands):
        pc = col.select(bands).reduce(ee.Reducer.percentile([10, 50, 90]))
        p10 = [b + '_p10' for b in bands]
        p90 = [b + '_p90' for b in bands]
        amp = [b + '_amp' for b in bands]
        ampImg = pc.select(p90).subtract(pc.select(p10)).rename(amp)
        return pc.addBands(ampImg)

    def buildHlsCollection(self, aoi):
        dStart = f'{self.year}-01-01'
        dEnd = f'{self.year + 1}-01-01'
        hlsL = (ee.ImageCollection(self.options['hls_l30'])
                .filterBounds(aoi).filterDate(dStart, dEnd)
                .select(self.BAND_L, self.BAND_NAME)
                .map(self.maskHlsClouds).map(self.addSpectralIndices))
        hlsS = (ee.ImageCollection(self.options['hls_s30'])
                .filterBounds(aoi).filterDate(dStart, dEnd)
                .select(self.BAND_S, self.BAND_NAME)
                .map(self.maskHlsClouds).map(self.addSpectralIndices))
        return hlsL.merge(hlsS)

    def buildHlsStack(self, aoi):
        col = self.buildHlsCollection(aoi)
        bands = list(self.IDX_CORE)
        if self.options['INCLUDE_HLS_EXTRA']:
            bands += list(self.IDX_EXTRA)
        stack = self.percentileComposite(col, bands)
        if self.options['INCLUDE_HLS_RAW']:
            raw = (col.select(self.RAW_BANDS)
                   .reduce(ee.Reducer.percentile([10, 50, 90])))
            stack = stack.addBands(raw)
        if self.options['INCLUDE_TEXTURES']:
            stack = stack.addBands(self.buildTextures(col))
        return stack

    def buildTextures(self, col):
        """Heterogeneidade espacial + GLCM sobre o p50 das bandas-chave.
        Por fonte: spatial_mean/sd/cv/p10/p90/range + glcm_contrast/ent/idm/var
        (espelha HLS_TEXTURE_SOURCES do .md)."""
        p50 = col.select(self.TEXTURE_BANDS).reduce(ee.Reducer.percentile([50]))
        k = ee.Kernel.square(3)
        out = None
        for b in self.TEXTURE_BANDS:
            src = p50.select(b + '_p50')
            mean = src.reduceNeighborhood(ee.Reducer.mean(), k).rename(b + '_spatial_mean')
            sd = src.reduceNeighborhood(ee.Reducer.stdDev(), k).rename(b + '_spatial_sd')
            cv = sd.divide(mean.abs().add(1e-6)).rename(b + '_spatial_cv')
            pmm = src.reduceNeighborhood(ee.Reducer.percentile([10, 90]), k)
            p10 = pmm.select(0).rename(b + '_spatial_p10')
            p90 = pmm.select(1).rename(b + '_spatial_p90')
            rng = p90.subtract(p10).rename(b + '_spatial_range')
            # Escalona p/ inteiro (GLCM exige integer) e calcula texturas por banda.
            base = src.multiply(1000).toInt32().rename(b)
            glcm = base.glcmTexture(size=3).select(
                [b + '_contrast', b + '_ent', b + '_idm', b + '_var'],
                [b + '_glcm_contrast', b + '_glcm_ent', b + '_glcm_idm', b + '_glcm_var'])
            fam = ee.Image.cat([mean, sd, cv, p10, p90, rng, glcm])
            out = fam if out is None else out.addBands(fam)
        return out

    # ========================================================================
    # SMA / NDFI (espelha GET_NDFIA do coletor legado, sobre o p50 HLS)
    # ========================================================================
    def buildSmaNdfi(self, aoi):
        col = self.buildHlsCollection(aoi)
        refl = col.select(self.RAW_BANDS).reduce(ee.Reducer.percentile([50])) \
            .rename(self.RAW_BANDS)
        endmembers = [
            [0.05, 0.09, 0.04, 0.61, 0.30, 0.10],  # gv
            [0.14, 0.17, 0.22, 0.30, 0.55, 0.30],  # npv
            [0.20, 0.30, 0.34, 0.58, 0.60, 0.58],  # soil
            [0.0,  0.0,  0.0,  0.0,  0.0,  0.0],   # shade
            [0.90, 0.96, 0.80, 0.78, 0.72, 0.65],  # cloud
        ]
        frac = (refl.unmix(endmembers, sumToOne=True, nonNegative=True).float()
                .rename(['gv', 'npv', 'soil', 'shade', 'cloud']))
        # NDFI classico: (gv - npv - soil) / (gv + npv + soil).
        ndfi = frac.expression(
            "float((b('gv') - b('npv') - b('soil')) / "
            "(b('gv') + b('npv') + b('soil')))"
        ).rename('ndfi')
        # NDFIa (ajustado por sombra): GVshade = gv / (1 - shade). Reaproveita
        # as mesmas fracoes do NDFI (espelha GET_NDFIA do coletor legado).
        ndfia = frac.expression(
            "float(((b('gv') / (1 - b('shade'))) - b('soil')) / "
            "((b('gv') / (1 - b('shade'))) + b('npv') + b('soil')))"
        ).rename('ndfia').toFloat()
        return frac.select(['gv', 'npv', 'soil', 'shade']).addBands([ndfi, ndfia])

    # ========================================================================
    # PALSAR-2
    # ========================================================================
    def buildPalsar(self, aoi):
        comp = (ee.ImageCollection(self.options['palsar'])
                .filterBounds(aoi)
                .filter(ee.Filter.calendarRange(self.year, self.year, 'year'))
                .select(['HH', 'HV'])
                .map(lambda img: img.updateMask(img.gt(0)))
                .median())
        hhDb = comp.select('HH').pow(2).log10().multiply(10).subtract(83.0).rename('HH_db')
        hvDb = comp.select('HV').pow(2).log10().multiply(10).subtract(83.0).rename('HV_db')
        hhLin = hhDb.multiply(0.1).pow(ee.Image(10))
        hvLin = hvDb.multiply(0.1).pow(ee.Image(10))
        ratio = hvLin.divide(hhLin).log10().multiply(10).rename('HV_HH_ratio')
        rvi = hvLin.multiply(4).divide(hhLin.add(hvLin)).rename('RVI_palsar')
        out = ee.Image.cat([hhDb, hvDb, ratio, rvi]).focal_mean(3, 'square', 'pixels')
        return out.clip(aoi)

    # ========================================================================
    # Sentinel-1
    # ========================================================================
    def buildSentinel1(self, aoi):
        dStart = f'{self.year}-01-01'
        dEnd = f'{self.year + 1}-01-01'
        col = (ee.ImageCollection(self.options['sentinel1'])
               .filterBounds(aoi).filterDate(dStart, dEnd)
               .filter(ee.Filter.eq('instrumentMode', 'IW'))
               .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
               .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
               .select(['VV', 'VH']))  # ,'HV', 'HH'

        def _prep(img):
            vv = img.select('VV')
            vh = img.select('VH')
            edges = vv.gt(-30).And(vh.gt(-35))
            vvvh = vv.subtract(vh).rename('VV_VH')
            rvi = (vh.multiply(4)).divide(vv.add(vh)).rename('RVI_s1')
            return img.addBands([vvvh, rvi]).updateMask(edges)

        col = col.map(_prep)
        stack = (col.select(['VV', 'VH', 'VV_VH', 'RVI_s1']) # , 'HV', 'HH'
                        .reduce(ee.Reducer.percentile([10, 50, 90])))
        # Textura simples (desvio de vizinhanca) sobre o VV/VH p50.
        p50 = col.select(['VV', 'VH']).reduce(ee.Reducer.percentile([50]))    # , 'HV', 'HH'
        tex = (p50.reduceNeighborhood(ee.Reducer.stdDev(), ee.Kernel.square(3))
               .rename(['VV_nbstd', 'VH_nbstd']))
        stack = stack.addBands(tex).clip(aoi)
        # Prefixo 's1_' server-side (sem getInfo): rapido e assincrono.
        new_bands = stack.bandNames().map(lambda b: ee.String('s1_').cat(ee.String(b)))
        return stack.rename(new_bands)

    # ========================================================================
    # HAND / geomorfologia / topografia
    # ========================================================================
    def buildHand(self):
        handCont = ee.ImageCollection(self.options['hand']).mosaic().rename('HAND_m')
        handClass = (ee.Image(0)
                     .where(handCont.lt(5), 1)
                     .where(handCont.gte(5).And(handCont.lt(15)), 2)
                     .where(handCont.gte(15).And(handCont.lt(45)), 3)
                     .where(handCont.gte(45), 4)
                     .rename('geomorph_class'))
        return handCont.addBands(handClass)

    def buildTopoAdv(self):
        # SRTM 30 m. slope e hillshade no estilo do coletor legado (escala /500);
        # TPI (elevacao - media local) e roughness (desvio local) complementam.
        dem = ee.Image(self.options['dem']).select('elevation')
        slope = ee.Terrain.slope(dem).divide(500).toFloat().rename('slope')
        hillshade = (ee.Terrain.products(dem).select('hillshade')
                     .divide(500).toFloat().rename('hillshade'))
        mean = dem.reduceNeighborhood(ee.Reducer.mean(), ee.Kernel.square(5))
        tpi = dem.subtract(mean).rename('TPI')
        rough = (dem.reduceNeighborhood(ee.Reducer.stdDev(), ee.Kernel.square(5))
                 .rename('roughness'))
        # Laplaciano do terreno (curvatura) por convolucao.
        lap = dem.convolve(ee.Kernel.laplacian8()).rename('Terrain_laplacian')
        # MERIT Hydro: area de contribuicao a montante (upa, km2) -> TWI e log10.
        merit = ee.Image(self.options['merit'])
        upa = merit.select('upa')
        upaLog = upa.add(1).log10().rename('UPA_log10_km2')
        slopeRad = ee.Terrain.slope(dem).multiply(3.141592653589793 / 180.0)
        tanSlope = slopeRad.tan().max(0.001)
        twi = upa.multiply(1e6).divide(tanSlope).add(1).log().rename('TWI')
        return dem.rename('elevation').addBands(
            [slope, hillshade, tpi, rough, lap, upaLog, twi])

    # ========================================================================
    # Clima (ERA5)
    # ========================================================================
    def _annualCWD(self, era5, year):
        months = ee.List.sequence(1, 12)

        def monthly(m):
            mm = ee.Number(m)
            img = (era5.filter(ee.Filter.calendarRange(year, year, 'year'))
                   .filter(ee.Filter.calendarRange(mm, mm, 'month')).first())
            prec = img.select('total_precipitation_sum').multiply(1000)
            etp = img.select('potential_evaporation_sum').abs().multiply(1000)
            return etp.subtract(prec).max(ee.Image(0)).rename('CWD_m')
        return ee.ImageCollection(months.map(monthly)).sum()

    def buildClimate(self, aoi):
        era5 = ee.ImageCollection(self.options['era5']).filterBounds(aoi)
        year = self.year
        cwdCurr = self._annualCWD(era5, year).rename('CWD_current')
        cwdClim = ee.ImageCollection(
            ee.List.sequence(2010, 2020).map(lambda y: self._annualCWD(era5, ee.Number(y)))
        ).mean().rename('CWD_clim')
        cwd3yr = ee.ImageCollection(
            ee.List.sequence(year - 3, year - 1).map(lambda y: self._annualCWD(era5, ee.Number(y)))
        ).sum().rename('CWD_3yr')
        yearCol = era5.filter(ee.Filter.calendarRange(year, year, 'year'))
        tMean = yearCol.select('temperature_2m').mean().subtract(273.15).rename('Tmean_C')
        precAnn = yearCol.select('total_precipitation_sum').sum().multiply(1000).rename('Prec_mm')
        stack = cwdCurr.addBands([cwdClim, cwd3yr, tMean, precAnn])

        if self.options['INCLUDE_CLIMATE_ADV']:
            # PET anual e aridez (extras uteis, mantidos).
            pet = yearCol.select('potential_evaporation_sum').sum().abs() \
                .multiply(1000).rename('PET_mm')
            aridity = precAnn.divide(pet.add(1e-6)).rename('aridity')
            months = ee.List.sequence(1, 12)

            # --- VPD mensal (kPa) a partir de temp e ponto de orvalho -------
            def _vpdMonth(m):
                mm = ee.Number(m)
                mi = (yearCol.filter(ee.Filter.calendarRange(mm, mm, 'month')).first())
                tt = mi.select('temperature_2m').subtract(273.15)
                tdd = mi.select('dewpoint_temperature_2m').subtract(273.15)
                es_ = tt.expression('0.6108 * exp(17.27 * T / (T + 237.3))', {'T': tt})
                ea_ = tdd.expression('0.6108 * exp(17.27 * TD / (TD + 237.3))', {'TD': tdd})
                return es_.subtract(ea_).rename('vpd')
            vpdCol = ee.ImageCollection(months.map(_vpdMonth))
            vpdMean = vpdCol.mean().rename('VPD_mean_kPa')
            vpdMax = vpdCol.max().rename('VPD_max_month_kPa')
            vpdP90 = vpdCol.reduce(ee.Reducer.percentile([90])).rename('VPD_p90_month_kPa')

            # VPD da estacao seca: media do VPD nos meses com precip < 100 mm.
            def _vpdDry(m):
                mm = ee.Number(m)
                mi = (yearCol.filter(ee.Filter.calendarRange(mm, mm, 'month')).first())
                p = mi.select('total_precipitation_sum').multiply(1000)
                tt = mi.select('temperature_2m').subtract(273.15)
                tdd = mi.select('dewpoint_temperature_2m').subtract(273.15)
                es_ = tt.expression('0.6108 * exp(17.27 * T / (T + 237.3))', {'T': tt})
                ea_ = tdd.expression('0.6108 * exp(17.27 * TD / (TD + 237.3))', {'TD': tdd})
                return es_.subtract(ea_).updateMask(p.lt(100)).rename('vpd')
            vpdDry = ee.ImageCollection(months.map(_vpdDry)).mean() \
                .rename('VPD_dryseason_kPa')

            # --- Precipitacao mensal: sazonalidade, min/max, meses secos ----
            def _precMonth(m):
                mm = ee.Number(m)
                return (yearCol.filter(ee.Filter.calendarRange(mm, mm, 'month'))
                        .select('total_precipitation_sum').first()
                        .multiply(1000).rename('p'))
            precCol = ee.ImageCollection(months.map(_precMonth))
            precMean = precCol.mean()
            precSD = precCol.reduce(ee.Reducer.stdDev())
            precCV = precSD.divide(precMean.add(1e-6)).multiply(100) \
                .rename('Prec_seasonality_CV_pct')
            precMin = precCol.min().rename('Prec_month_min_mm')
            precMax = precCol.max().rename('Prec_month_max_mm')
            dry100 = precCol.map(lambda i: i.lt(100)).sum() \
                .rename('Dry_months_lt100mm')

            stack = stack.addBands([
                vpdMean, vpdMax, vpdP90, vpdDry, pet, precCV,
                dry100, precMin, precMax, aridity])
        return stack

    # ========================================================================
    # Fogo (MapBiomas Fogo)
    # ========================================================================
    def buildFire(self, aoi):
        fire = ee.Image(self.options['fire_asset'])
        year = self.year

        def burnedWindow(nyears):
            bands = ['burned_coverage_' + str(y)
                     for y in range(year - nyears + 1, year + 1)]
            col = fire.select(bands).gt(0)
            freq = col.reduce(ee.Reducer.sum()).rename(f'fire_freq_{nyears}yr')
            pct = freq.divide(nyears).rename(f'fire_pct_{nyears}yr')
            return freq.addBands(pct)

        out = None
        for w in [3, 5, 10, 20]:
            fam = burnedWindow(w)
            out = fam if out is None else out.addBands(fam)

        # Anos desde o ultimo fogo (0 = queimou no ano-alvo; grande = sem fogo).
        yearsList = list(range(1985, year + 1))
        last = ee.Image(0)
        for y in yearsList:
            b = fire.select('burned_coverage_' + str(y)).gt(0)
            last = last.where(b, y)
        yearsSince = (ee.Image(year).subtract(last)
                      .where(last.eq(0), 99)
                      .rename('years_since_fire'))
        return out.addBands(yearsSince).clip(aoi)

    # ========================================================================
    # LULC / fitofisionomia
    # ========================================================================
    def buildLulc(self):
        return (self.lulc_img.select('classification_' + str(self.year))
                .rename('mapbiomas_lulc').toInt16())

    def buildFito(self):
        # O asset e uma tabela vetorial: rasteriza a classe 'leg1_id'.
        fc = ee.FeatureCollection(self.options['fito_asset'])
        return (fc.reduceToImage(['leg1_id'], ee.Reducer.first())
                .rename('fitofisionomia').toInt16())

    def _hist_year(self):
        # Classificacao existe ate HIST_END; limita o ano-alvo a essa janela.
        return min(self.year, self.options['HIST_END'])

    def buildMapbiomasProps(self):
        """Proporcao de vizinhanca (~150 m) por classe nativa, % nativo total
        e pureza (maior proporcao entre as nativas). Espelha MAPBIOMAS +
        MB_NATIVE_PCT do .md."""
        cls = self.lulc_img.select('classification_' + str(self._hist_year()))
        k = ee.Kernel.square(radius=5, units='pixels')  # ~150 m (11x11 @ 30 m)
        nativeSum = ee.Image(0)
        fam = None
        for cid, bname in zip(self.MB_NATIVE_IDS, self.MB_NATIVE_BANDS):
            frac = (cls.eq(cid).reduceNeighborhood(ee.Reducer.mean(), k)
                    .rename(bname).toFloat())
            nativeSum = nativeSum.add(frac)
            fam = frac if fam is None else fam.addBands(frac)
        nativePct = nativeSum.rename('mb_native_pct')
        purity = fam.reduce(ee.Reducer.max()).rename('mb_purity')
        # 'mapbiomas_lulc' ja vem de buildLulc; aqui so proporcoes/pureza.
        return nativePct.addBands([purity]).addBands(fam)

    def buildLulcHistory(self):
        """Historico de cobertura MapBiomas C11 (HIST_START..HIST_END).
        Espelha LULC_HISTORY do .md."""
        y0 = self.options['HIST_START']
        y1 = self.options['HIST_END']
        years = list(range(y0, y1 + 1))
        n = len(years)
        classImgs = [self.lulc_img.select('classification_' + str(y)) for y in years]

        # Mascara nativa por ano.
        nativeMasks = []
        for img in classImgs:
            m = ee.Image(0)
            for cid in self.MB_NATIVE_IDS:
                m = m.Or(img.eq(cid))
            nativeMasks.append(m)

        nativeYears = (ee.ImageCollection(nativeMasks).sum()
                       .rename('Native_years_1985_2020'))
        nativePers = nativeYears.divide(n).rename('Native_persistence_frac')
        # Idade continua nativa terminando no ultimo ano (conta sequencia do fim).
        age = ee.Image(0)
        run = ee.Image(1)
        for m in reversed(nativeMasks):
            run = run.And(m)
            age = age.add(run)
        nativeAge = age.rename('Native_continuous_age_2020')

        # Classe atual (ano-alvo) e seu historico.
        current = self.lulc_img.select('classification_' + str(self._hist_year()))
        curYears = ee.Image(0)
        for img in classImgs:
            curYears = curYears.add(img.eq(current))
        curYears = curYears.rename('Current_class_years_1985_2020')
        curPers = curYears.divide(n).rename('Current_class_persistence_frac')
        ageCur = ee.Image(0)
        runCur = ee.Image(1)
        for img in reversed(classImgs):
            runCur = runCur.And(img.eq(current))
            ageCur = ageCur.add(runCur)
        curAge = ageCur.rename('Current_class_continuous_age_2020')

        # Numero de transicoes de classe ao longo da serie.
        changes = ee.Image(0)
        for i in range(1, len(classImgs)):
            changes = changes.add(classImgs[i].neq(classImgs[i - 1]))
        changes = changes.rename('LULC_changes_1985_2020')

        return nativeYears.addBands(
            [nativePers, nativeAge, curYears, curPers, curAge, changes]).toFloat()

    # ========================================================================
    # STACK completo de covariaveis
    # ========================================================================
    def buildStack(self, aoi):
        stack = self.buildHlsStack(aoi)
        if self.options['INCLUDE_SMA_NDFI']:
            stack = stack.addBands(self.buildSmaNdfi(aoi))
        stack = stack.addBands(self.buildPalsar(aoi))
        if self.options['INCLUDE_SENTINEL1']:
            stack = stack.addBands(self.buildSentinel1(aoi))
        stack = stack.addBands(self.buildHand())
        if self.options['INCLUDE_TOPO_ADV']:
            stack = stack.addBands(self.buildTopoAdv())
        stack = stack.addBands(self.buildClimate(aoi))
        if self.options['INCLUDE_FIRE']:
            stack = stack.addBands(self.buildFire(aoi))
        stack = stack.addBands(self.buildLulc())
        if self.options['INCLUDE_MB_PROPS']:
            stack = stack.addBands(self.buildMapbiomasProps())
        if self.options['INCLUDE_LULC_HISTORY']:
            stack = stack.addBands(self.buildLulcHistory())
        if self.options['INCLUDE_FITO']:
            stack = stack.addBands(self.buildFito())
        return stack.clip(aoi)

    # ========================================================================
    # GEDI L4A - alvo (faixas de pixels validos)
    # ========================================================================
    def buildGediTarget(self, aoi):
        dStart = f'{self.year}-01-01'
        dEnd = f'{self.year + 1}-01-01'
        col = (ee.ImageCollection(self.options['gedi_col'])
               .filterBounds(aoi).filterDate(dStart, dEnd))

        def qc(img):
            valid = img.select('l4_quality_flag').eq(1)
            valid = valid.And(img.select('degrade_flag').eq(0))
            valid = valid.And(img.select('agbd').gt(0))
            rel = img.select('agbd_se').divide(img.select('agbd'))
            valid = valid.And(rel.lt(self.options['GEDI_MAX_REL_ERROR']))
            valid = valid.And(img.select('sensitivity').gte(self.options['GEDI_MIN_SENSITIVITY']))
            valid = valid.And(img.select('solar_elevation').lt(0))
            beam = img.select('beam')
            beamOk = ee.Image(0)
            for b in self.options['GEDI_VALID_BEAMS']:
                beamOk = beamOk.Or(beam.eq(b))
            valid = valid.And(beamOk)
            return (img.select(['agbd', 'agbd_se', 'pft_class'])
                    .updateMask(valid))

        col = col.map(qc)
        # Mosaico das faixas validas do ano; media quando ha sobreposicao.
        agbd = col.select('agbd').mean().rename('agbd')
        agbd_se = col.select('agbd_se').mean().rename('agbd_se')
        pft = col.select('pft_class').mode().rename('pft_class')
        n_gedi = col.select('agbd').count().rename('n_gedi')
        return (agbd.addBands([agbd_se, pft, n_gedi])
                .updateMask(n_gedi.gte(1)))

    # ========================================================================
    # Iteracao por grade
    # ========================================================================
    def iterate_by_grid(self, idGrade, bioma_nome):
        # Pontos GEDI ja salvos desta grade (agbd, agbd_se, pft_class, classe...).
        points_id = (self.options['points_input'] + '/'
                     + self.options['points_prefix'] + str(idGrade)
                     + '_' + str(self.year))
        points_fc = ee.FeatureCollection(points_id)

        oneGrade = (self.grid_fc
                    .filter(ee.Filter.eq(self.options['grid_id_field'], int(idGrade)))
                    .geometry())

        # Covariaveis na extensao da grade e amostragem NOS pontos GEDI. O
        # sampleRegions preserva as propriedades das features de entrada e
        # adiciona os valores das bandas de covariavel.
        stack = self.buildStack(oneGrade)
        pts = stack.sampleRegions(
            collection=points_fc,
            scale=self.options['SCALE'],
            tileScale=self.options['TILE_SCALE'],
            geometries=True,
        )

        # longitude/latitude a partir da geometria de cada ponto.
        def _lonlat(ft):
            coords = ft.geometry().coordinates()
            return ft.set('longitude', coords.get(0), 'latitude', coords.get(1),
                          'hls_versao', self.HLS_VERSAO)
        pts = pts.map(_lonlat)

        # Anexa 'regiao' via join espacial (bioma/grid_id/year ja vem dos pontos).
        pts = self._attach_region(pts)

        name_exp = f'covars_grid_{idGrade}_{self.year}'

        # Sem getInfo(): submete a task direto (assincrono, rapido). Grades com
        # asset de pontos inexistente falham no start e sao ignoradas por
        # save_toAsset. Tabela vazia vira task que finaliza sem features.
        self.save_toAsset(pts, name_exp)

    def _attach_region(self, pts):
        prop = self.options['regions_prop']
        spatialFilter = ee.Filter.intersects(leftField='.geo', rightField='.geo')
        joinSave = ee.Join.saveFirst(matchKey='regiao_match')
        joined = joinSave.apply(pts, self.regions_fc, spatialFilter)

        def _set(ft):
            match = ee.Feature(ft.get('regiao_match'))
            return ft.set('regiao', match.get(prop)).set('regiao_match', None)
        return ee.FeatureCollection(joined).map(_set)

    def save_toAsset(self, collection, name):
        task = ee.batch.Export.table.toAsset(
            collection=collection,
            description=name,
            assetId=self.options['asset_output'] + '/' + name,
        )
        try:
            task.start()
            print(f"exportando ROIs GEDI da grade => {name} ...!")
        except ee.EEException as e:
            # Retry apos timeout do start() reusa o request_id ("already started"):
            # task ja submetida. Asset de pontos ausente/vazio tambem cai aqui:
            # apenas avisa e segue, sem matar o loop.
            print(f"  [aviso] grade {name} nao submetida ({e}); seguindo.")

    def inspecionar_regioes(self):
        """Utilitario: imprime as propriedades do asset de regioes, para
        confirmar o valor de options['regions_prop']."""
        print("propriedades regioes:",
              ee.Feature(self.regions_fc.first()).propertyNames().getInfo())


# ============================================================================
# Retomada: quais grades ja foram salvas
# ============================================================================
def ask_byGrid_saved(asset_output, year=None):
    """Lista os idGrade ja salvos na pasta. Como a pasta e compartilhada entre
    anos e os nomes terminam em _<idGrade>_<ano> (ex.: covars_grid_123_2023),
    o ano e o ULTIMO token e o idGrade o PENULTIMO. Se `year` for passado,
    conta so as amostras daquele ano.

    Usa ee.data.listAssets PAGINADO: getList trunca listagens grandes (~179),
    perdendo assets e fazendo grades validas serem puladas."""
    salvos = []
    try:
        tok = None
        while True:
            params = {'parent': asset_output}
            if tok:
                params['pageToken'] = tok
            resp = ee.data.listAssets(params)
            for a in resp.get('assets', []):
                name = a['name'].split('/')[-1]
                parts = name.split('_')
                try:
                    ano_item = int(parts[-1])
                    idGrade = int(parts[-2])
                except (ValueError, IndexError):
                    continue
                if year is not None and ano_item != int(year):
                    continue
                if idGrade not in salvos:
                    salvos.append(idGrade)
            tok = resp.get('nextPageToken')
            if not tok:
                break
    except ee.EEException:
        print("saida ainda nao existe (nenhuma grade salva).")
        return []
    return salvos


# ============================================================================
# MAIN
# ============================================================================
GRIDS_JSON = os.path.join(_DADOS, 'grids_by_biome.json')

searchFeatSaved = True


def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def _bioma_samples_dir(name_bioma):
    """.../COLLECTION_00/{BIOMA}_FOREST/SAMPLES para o bioma selecionado."""
    biomaU = normalize_bioma(name_bioma)
    return (f"projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
            f"{biomaU}_FOREST/SAMPLES")


def points_gedi_asset(name_bioma):
    """Entrada: pasta de pontos GEDI ja salvos (build_points_GEDI_fromGrade.py).
    A pasta e por bioma (sem ano); o ano vai no NOME de cada amostra
    (points_grid_<id>_<ano>)."""
    return _bioma_samples_dir(name_bioma) + '/points_gedi'


def covar_gedi_asset(name_bioma):
    """Saida: pasta de covariaveis amostradas nos pontos GEDI, por bioma.
    A pasta e por bioma (sem ano); o ano vai no NOME de cada amostra
    (covars_grid_<id>_<ano>)."""
    return _bioma_samples_dir(name_bioma) + '/covar_gedi'


def ask_params(gj):
    """Pergunta bioma, mostra o total e entao pergunta index inicial e final."""
    biomas_disp = list(gj['grids_by_biome'].keys())
    print("Biomas disponiveis:")
    for i, b in enumerate(biomas_disp):
        print(f"  [{i}] {b}  ({len(gj['grids_by_biome'][b])} grades)")
    while True:
        esc = input("escolha o bioma (nome ou index): ").strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas_disp):
            bioma = biomas_disp[int(esc)]
            break
        # aceita nome exato ou normalizado (CERRADO, cerrado, etc.)
        match = [b for b in biomas_disp
                 if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            bioma = match[0]
            break
        print("  bioma invalido; tente de novo.")

    # Ano GEDI: processamos 2019..2023 (2023 ja coletado). Deve casar com o ano
    # usado em build_points_GEDI_fromGrade.py (le points_grid_<id>_<ano>).
    while True:
        ano = input("ano GEDI a processar (2019-2023) [2023]: ").strip() or "2023"
        if ano.isdigit() and 2019 <= int(ano) <= 2023:
            ano = int(ano)
            break
        print("  ano invalido; use 2019..2023.")

    total = len(gj['grids_by_biome'][bioma])
    print("=" * 60)
    print(f"BIOMA          : {bioma}  ({normalize_bioma(bioma)})")
    print(f"ANO GEDI       : {ano}")
    print(f"TOTAL de grades: {total} grades no JSON  (index 0..{total - 1})")
    print("=" * 60)

    inic = int(input("index INICIAL (INIC_P): ").strip())
    end = int(input("index FINAL (END_P): ").strip())
    print(f"FAIXA processo : [{inic}:{end}] => "
          f"{len(range(*slice(inic, end).indices(total)))} grades")
    print("=" * 60)
    return bioma, ano, inic, end


def main():
    with open(GRIDS_JSON, encoding='utf-8') as fp:
        gj = json.load(fp)

    bioma_alvo, ano_alvo, inic_p, end_p = ask_params(gj)

    lstIdCode = gj['grids_by_biome'][bioma_alvo]

    obj = ClassCollectGEDICovars(bioma_alvo, ano_alvo)
    print("entrada (pontos) ==> ", obj.options['points_input'])
    print("saida (covars)   ==> ", obj.options['asset_output'])

    # Retomada barata: 1 listagem da saida (ja salvas) e 1 dos pontos (existem).
    salvos = set(ask_byGrid_saved(obj.options['asset_output'], ano_alvo)) if searchFeatSaved else set()
    pontos = set(ask_byGrid_saved(obj.options['points_input'], ano_alvo))
    print("grades ja salvas (saida):", len(salvos), "| grades com pontos:", len(pontos))

    recorte = lstIdCode[inic_p:end_p]
    print(f"processando {len(recorte)} grades [{inic_p}:{end_p}]")
    for cc, item in enumerate(recorte):
        print(f"# {cc + 1 + inic_p} grade {item}")
        # 1) ja salvou a saida -> pula (nao refaz).
        if item in salvos:
            print(f"  grade {item}: saida ja existe; pulando.")
            continue
        # 2) so roda se os pontos (samples) dessa grade estiverem salvos.
        if item not in pontos:
            print(f"  grade {item}: sem pontos salvos; pulando.")
            continue
        obj.iterate_by_grid(item, bioma_alvo)


if __name__ == "__main__":
    main()
