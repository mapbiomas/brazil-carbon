// =====================================================================
// GT Carbono — Mapas de biomassa IFN v3 (T2_semPAL), 100 m e 30 m, por carta e por ano
//
// Modelo: T2_semPAL global, treinado com TODAS as UAs do IFN v3_1 (MA + Pampa, 2013–2024),
// covariáveis do ano de coleta, HLS só L30, sem radar. Um modelo por resolução.
//
// Bandas e hiperparâmetros vêm do script 06 (python 06_rf_IFN_v3_testes.py bandas_mapa):
// com USAR_COLIN = True, só as variáveis representantes da colinearidade. O script monta APENAS
// os grupos de covariáveis que essas bandas pedem (e, no HLS, só os índices necessários):
// menos processamento por carta.
//
// Amostras: assets IFN_x_v2_AAAA (variáveis da v1) + IFN_x_v2_extra_AAAA (variáveis novas),
// juntados por id_amostra.
//
// Mapa:
//   30 m : covariáveis no pixel de 30 m (grade do MapBiomas); variáveis de janela = janela de 1 ha no pixel
//   100 m: covariáveis de pixel = média dos pixels de 30 m no pixel de 100 m (como a média do quadrado
//          no treino); variáveis de janela (texturas, altura GPW) = janela de 1 ha calculada a 30 m e
//          lida no centro do pixel de 100 m (como no treino, lidas no centro da cruz)
//   Anos sem algum dado usam o ano mais próximo disponível (ex.: GPW só até 2024 -> 2025 usa 2024);
//   o ano usado fica nas propriedades da imagem.
// Uma imagem por carta, por bioma, por ano e por resolução: carta na divisa MA/Pampa sai em duas imagens,
// cada uma só com os pixels do seu bioma. Propriedades: ano, carta, bioma ('Mata Atlântica' ou 'Pampa'),
//   resolucao, versao, modelo, gpw_ano, soc_ano, mapbiomas_ano. Ex.: .filter(ee.Filter.eq('bioma', 'Pampa'))
// Máscaras: MA + Pampa (biomas) e vegetação MapBiomas do ano (30 m: pixel; 100 m: fração >= fracVegMin100).
// =====================================================================

var PARAM = {
  versao: 'v2',
  anos: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
  resolucoes: [30,100],

  // ---- COLE AQUI o conteúdo de exp_ifn_v3/bandas_mapa.js (bandas e rf) ----
// Gerado por 06_rf_IFN_v3_testes.py bandas_mapa — cole no PARAM do 07_mapa_IFN_v3_cartas.js
// teste: T2_semPAL | colinearidade: sim, |rho| >= 0.9
  bandas: {
    100: ['NDVI_seca_L30', 'HAND_m', 'shade_median_dry', 'SAVI_p90_L30', 'SAVI_amp_L30', 'shade_median', 'SOC_0_30_tha', 'aspect_sin', 'stoniness50_cm', 'CWD_current', 'shade_median_wet', 'aspect_cos', 'shade_amp', 'tpi_9', 'tpi_3', 'shade_max', 'shade_min', 'wefi_min', 'SAVI_p10_L30', 'wefi_max', 'EVI_seca_L30', 'ndfi_min', 'wefi_stdDev', 'Prec_mm', 'ndfi_median', 'BSI_p10_L30', 'SAVI_p50_L30', 'Tmean_C', 'stoniness90_cm', 'curv_9', 'wefi_median', 'ndfi_median_wet', 'GCVI_p50_L30', 'TWI', 'height_m_mean', 'GCVI_p10_L30', 'NBR2_amp_L30', 'SWIR1_spatial_cv_L30', 'NDMI_spatial_range_L30', 'Elevation_m', 'height_m_p10', 'GCVI_amp_L30', 'Slope_deg', 'NIR_spatial_cv_L30', 'NIR_amp_L30', 'GCVI_p90_L30', 'Green_p90_L30', 'height_amplitude', 'NDVI_spatial_cv_L30', 'NIR_p50_L30', 'Terrain_laplacian', 'NIR_p90_L30', 'NDMI_spatial_cv_L30', 'height_cv', 'SWIR2_p10_L30', 'Green_p10_L30', 'SWIR1_amp_L30', 'Green_amp_L30', 'height_frac_gt2m', 'height_m_count', 'Green_p50_L30', 'MSI_amp_L30', 'SWIR2_spatial_range_L30', 'SWIR2_amp_L30', 'UPA_log10_km2', 'NBR2_p90_L30', 'NIR_p10_L30'],
    30: ['NDVI_seca_L30', 'HAND_m', 'shade_median_dry', 'SAVI_amp_L30', 'wefi_amp', 'shade_median', 'SOC_0_30_tha', 'aspect_sin', 'stoniness50_cm', 'wefi_median_dry', 'CWD_clim', 'shade_median_wet', 'aspect_cos', 'EVI_p90_L30', 'shade_amp', 'BSI_p90_L30', 'tpi_9', 'tpi_3', 'shade_max', 'shade_min', 'wefi_min', 'SAVI_p10_L30', 'ndfi_max', 'wefi_max', 'EVI_seca_L30', 'ndfi_min', 'Prec_mm', 'ndfi_median', 'SAVI_p50_L30', 'Tmean_C', 'stoniness90_cm', 'curv_9', 'wefi_median', 'ndfi_median_wet', 'TWI', 'height_m_mean', 'NBR2_amp_L30', 'SWIR1_spatial_cv_L30', 'NDMI_spatial_range_L30', 'Elevation_m', 'height_m_p10', 'GCVI_amp_L30', 'NIR_spatial_cv_L30', 'NIR_amp_L30', 'height_p90_menos_p10', 'NDWI_p10_L30', 'Green_p90_L30', 'Blue_amp_L30', 'NDVI_spatial_cv_L30', 'NBR_p90_L30', 'NIR_p50_L30', 'Terrain_laplacian', 'NIR_p90_L30', 'NDMI_spatial_cv_L30', 'height_cv', 'SWIR2_p10_L30', 'Green_p10_L30', 'SWIR1_amp_L30', 'Green_amp_L30', 'height_frac_gt2m', 'height_m_count', 'Green_p50_L30', 'MSI_amp_L30', 'SWIR2_spatial_range_L30', 'SWIR2_amp_L30', 'UPA_log10_km2', 'NDWI_p50_L30', 'NBR2_p90_L30', 'NIR_p10_L30', 'Roughness_3x3_m'],
  },
  rf: {
    100: {trees: 300, minLeaf: 10, bag: 0.7, variablesPerSplit: 13, seed: 42},
    30: {trees: 300, minLeaf: 20, bag: 0.7, variablesPerSplit: 8, seed: 42},
  },
  // -------------------------------------------------------------------------

  // ---- Amostras ----
  pastaAmostras: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/SAMPLES/points_ifn/',
  nomesBase: {100: 'IFN_100m_v2', 30: 'IFN_030m_v2'},
  nomesExtra: {100: 'IFN_100m_v2_extra', 30: 'IFN_030m_v2_extra'},
  anosAmostras: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024],   // ano sem asset é pulado
  alvo: 'agb_Mg_ha',
  noData: -999,

  // ---- Área e máscaras ----
  biomas: 'projects/mapbiomas-workspace/AUXILIAR/biome_2025_buf5k_10m',
  biomasClasses: [4, 5],                 // 4 = Mata Atlântica, 5 = Pampa
  biomasNomes: {4: 'Mata Atlântica', 5: 'Pampa'},
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',
  classesVegetacao: [3, 4, 5, 49],
  mascaraVegetacao: true,
  fracVegMin100: 0.5,                    // 100 m: fração mínima de vegetação (30 m) dentro do pixel

  // ---- Cartas ----
  cartasAsset: 'projects/mapbiomas-workspace/AUXILIAR/cartas',
  cartasProp: 'grid_name',
  regioesMA: 'projects/mapbiomas-workspace/AUXILIAR/Mata_Atlantica_Regioes2025',
  caixaPampa: [-58.5, -34.5, -49.0, -27.0],   // cartas do Pampa = as que tocam esta caixa
  cartasExportar: [],                    // [] = todas as que tocam MA + Pampa; ou ex.: ['SF-23-Y-C']
  subdividir: 1,                         // 1 = carta inteira; 2 = 4 pedaços; 3 = 9 pedaços (para cartas que falham)
  anosExportar: [],                      // [] = PARAM.anos; ex.: [2020] para exportar um ano por vez

  // ---- Covariáveis (iguais ao 01_exporta_amostras_IFNporAno_v2.js) ----
  mosaicoBandas: ['shade', 'gvs', 'ndfi', 'sefi', 'wefi', 'fns'],
  soloBase: 'projects/mapbiomas-public/assets/brazil/soil/collection3/',
  dem: 'COPERNICUS/DEM/GLO30', demSuavizar: 1, relevoEscalas: [3, 9],
  gpw: 'projects/global-pasture-watch/assets/gsvh-30m/v1/short-veg-height_m',
  gpwJanela: 0,                          // igual ao treino
  janela_m: 100,

  // ---- Saída ----
  exportar: true,                       // false: só treina, confere e mostra o preview
  cartasPreview: ['SF-23-Y-C'],
  anoPreview: 2020,
  colecao: {                             // ImageCollections por bioma (classe) e resolução (crie antes, vazias)
    4: {   // Mata Atlântica
      100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2',
      30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2'
    },
    5: {   // Pampa
      100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2',
      30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2'
    }
  },
  shardSize: 64,
  VMIN: 0, VMAX: 250,
  paleta: ['#ffffe5', '#d9f0a3', '#78c679', '#238443', '#004529']
};


// =====================================================================
// BASE
// =====================================================================
var mb = ee.Image(PARAM.mapbiomas);
var mbProj = mb.projection().getInfo();
var P30 = ee.Projection(mbProj.crs, mbProj.transform);          // grade de 30 m do MapBiomas
var P100 = ee.Projection('EPSG:4326').atScale(100);
var MB_ANOS = mb.bandNames().getInfo().map(function (b) { return parseInt(b.replace('classification_', ''), 10); });
var mascaraBioma = (function () {
  var b = ee.Image(PARAM.biomas).select(0);
  var m = ee.Image(0);
  PARAM.biomasClasses.forEach(function (c) { m = m.or(b.eq(c)); });
  return m;
})();
var cartasFC = ee.FeatureCollection(PARAM.cartasAsset);
var K1HA = ee.Kernel.square(PARAM.janela_m / 2, 'meters');

function sufixo(bands, suf) { return bands.map(function (x) { return x + suf; }); }
function anoMaisProximo(anos, ano) {
  var melhor = anos[0];
  anos.forEach(function (a) { if (Math.abs(a - ano) < Math.abs(melhor - ano)) melhor = a; });
  return melhor;
}
function unicos(l) { return l.filter(function (x, i, a) { return a.indexOf(x) === i; }); }
function vazio(nomes) {
  return ee.Image.constant(nomes.map(function () { return 0; })).rename(nomes).toFloat().updateMask(ee.Image(0));
}


// =====================================================================
// O QUE AS BANDAS PEDEM (cada grupo só é montado se alguma banda dele for usada)
// =====================================================================
var HLS_V = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', 'NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI',
             'NBR', 'NBR2', 'MSI', 'GCVI', 'NDWI'];
var RE_HLS = /^(Blue|Green|Red|NIR|SWIR1|SWIR2|NDVI|EVI|NDMI|BAI|SAVI|BSI|NBR2|NBR|MSI|GCVI|NDWI)_(p10|p50|p90|amp|seca|spatial_sd|spatial_cv|spatial_range)_L30$/;
var RE_MOS = new RegExp('(' + PARAM.mosaicoBandas.join('|') + ')');
var NOMES_REL = ['aspect_sin', 'aspect_cos']
  .concat(PARAM.relevoEscalas.map(function (k) { return 'curv_' + k; }))
  .concat(PARAM.relevoEscalas.map(function (k) { return 'tpi_' + k; }));
var NOMES_TOPO = ['Elevation_m', 'Slope_deg', 'Roughness_3x3_m', 'TPI_300m', 'Terrain_laplacian', 'TWI', 'UPA_log10_km2'];
var NOMES_ERA = ['CWD_current', 'CWD_clim', 'CWD_3yr', 'Tmean_C', 'Prec_mm'];
var NOMES_SOLO = ['SOC_0_30_tha', 'stoniness50_cm', 'stoniness90_cm'];
var NOMES_GPW = ['height_m_mean', 'height_m_stdDev', 'height_m_variance', 'height_m_min', 'height_m_max',
  'height_m_median', 'height_m_p10', 'height_m_p90', 'height_m_count', 'height_frac_gt2m', 'height_frac_gt5m',
  'height_cv', 'height_p90_menos_p10', 'height_amplitude'];

function plano(bandas) {
  var p = {pct: [], seca: [], tex: [], mos: [], hand: false, rel: false, topo: false, era: false, solo: false,
           gpw: false, janela: [], desconhecidas: []};
  bandas.forEach(function (b) {
    var h = b.match(RE_HLS);
    if (h) {
      var v = h[1], e = h[2];
      if (e === 'seca') p.seca.push(v);
      else if (e.indexOf('spatial') === 0) { p.tex.push(v); p.janela.push(b); }
      else p.pct.push(v);
      return;
    }
    if (b === 'HAND_m' || b === 'geomorph_class') { p.hand = true; return; }
    if (NOMES_REL.indexOf(b) >= 0) { p.rel = true; return; }
    if (NOMES_TOPO.indexOf(b) >= 0) { p.topo = true; return; }
    if (NOMES_ERA.indexOf(b) >= 0) { p.era = true; return; }
    if (NOMES_SOLO.indexOf(b) >= 0) { p.solo = true; return; }
    if (NOMES_GPW.indexOf(b) >= 0) { p.gpw = true; p.janela.push(b); return; }
    if (RE_MOS.test(b)) { p.mos.push(b); return; }
    p.desconhecidas.push(b);
  });
  p.pct = unicos(p.pct); p.seca = unicos(p.seca); p.tex = unicos(p.tex);
  return p;
}


// =====================================================================
// COVARIÁVEIS (mesmas fórmulas do 01_exporta_amostras_IFNporAno_v2.js)
// =====================================================================
var BAND_L = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'Fmask'];
var BAND_N = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', 'Fmask'];

function hlsMask(img) {
  var qa = img.select('Fmask');
  var ok = qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 2).eq(0)).and(qa.bitwiseAnd(1 << 3).eq(0));
  return img.updateMask(ok).copyProperties(img, ['system:time_start']);
}
function hlsIndices(img) {
  var b = {Blue: img.select('Blue'), Green: img.select('Green'), Red: img.select('Red'), NIR: img.select('NIR'),
           SWIR1: img.select('SWIR1'), SWIR2: img.select('SWIR2')};
  return img.addBands([
    img.normalizedDifference(['NIR', 'Red']).rename('NDVI'),
    img.expression('2.5 * ((NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1))', b).rename('EVI'),
    img.normalizedDifference(['NIR', 'SWIR1']).rename('NDMI'),
    img.expression('1.0 / ((0.1 - Red) ** 2 + (0.06 - NIR) ** 2)', b).rename('BAI'),
    img.expression('1.5 * (NIR - Red) / (NIR + Red + 0.5)', b).rename('SAVI'),
    img.expression('(SWIR1 + Red - NIR - Blue) / (SWIR1 + Red + NIR + Blue)', b).rename('BSI'),
    img.normalizedDifference(['NIR', 'SWIR2']).rename('NBR'),
    img.normalizedDifference(['SWIR1', 'SWIR2']).rename('NBR2'),
    b.SWIR1.divide(b.NIR.max(1e-6)).rename('MSI'),
    b.NIR.divide(b.Green.max(1e-6)).subtract(1).rename('GCVI'),
    img.normalizedDifference(['Green', 'NIR']).rename('NDWI')
  ]);
}
function hlsL30(aoi, ini, fim) {
  return ee.ImageCollection('NASA/HLS/HLSL30/v002').filterBounds(aoi).filterDate(ini, fim)
    .select(BAND_L, BAND_N).map(hlsMask).map(hlsIndices);
}

// HLS só L30, só as variáveis pedidas (sufixo _L30 como no treino)
function stackHLS(p, aoi, ano) {
  var out = [];
  var calc = unicos(p.pct.concat(p.tex));
  if (calc.length) {
    var pc = hlsL30(aoi, ano + '-01-01', (ano + 1) + '-01-01').select(calc).reduce(ee.Reducer.percentile([10, 50, 90]));
    p.pct.forEach(function (v) {
      var p10 = pc.select(v + '_p10'), p90 = pc.select(v + '_p90');
      out.push(p10.rename(v + '_p10_L30'), pc.select(v + '_p50').rename(v + '_p50_L30'),
               p90.rename(v + '_p90_L30'), p90.subtract(p10).rename(v + '_amp_L30'));
    });
    p.tex.forEach(function (v) {
      var b = pc.select(v + '_p50');
      var sd = b.reduceNeighborhood(ee.Reducer.stdDev(), K1HA);
      var mn = b.reduceNeighborhood(ee.Reducer.mean(), K1HA);
      var pp = b.reduceNeighborhood(ee.Reducer.percentile([10, 90]), K1HA);
      out.push(sd.rename(v + '_spatial_sd_L30'), sd.divide(mn.abs().max(1e-6)).rename(v + '_spatial_cv_L30'),
               pp.select(1).subtract(pp.select(0)).rename(v + '_spatial_range_L30'));
    });
  }
  if (p.seca.length) {
    out.push(hlsL30(aoi, ano + '-07-01', ano + '-10-01').select(p.seca).median().rename(sufixo(p.seca, '_seca_L30')));
  }
  return out.length ? ee.Image.cat(out) : null;
}

function stackHAND() {
  var h = ee.ImageCollection('users/gena/global-hand/hand-100').mosaic().rename('HAND_m');
  var cl = ee.Image(0).where(h.lt(5), 1).where(h.gte(5).and(h.lt(15)), 2)
    .where(h.gte(15).and(h.lt(45)), 3).where(h.gte(45), 4).rename('geomorph_class');
  return h.addBands(cl);
}
function stackRelevo() {
  var col = ee.ImageCollection(PARAM.dem).select('DEM');
  var dem = col.mosaic().setDefaultProjection(col.first().projection());
  var demS = PARAM.demSuavizar > 0 ? dem.focal_mean(PARAM.demSuavizar, 'square', 'pixels') : dem;
  var asp = ee.Terrain.aspect(demS).multiply(Math.PI / 180);
  var bandas = [asp.sin().rename('aspect_sin'), asp.cos().rename('aspect_cos')];
  var lap = ee.Kernel.laplacian8(1, false), h = 30;
  PARAM.relevoEscalas.forEach(function (k) {
    var dk = k > 1 ? dem.focal_mean((k - 1) / 2, 'square', 'pixels') : dem;
    bandas.push(dk.convolve(lap).divide(3 * h * h).multiply(100).rename('curv_' + k));
  });
  PARAM.relevoEscalas.forEach(function (k) {
    bandas.push(demS.subtract(dem.focal_mean(k, 'circle', 'pixels')).rename('tpi_' + k));
  });
  return ee.Image.cat(bandas);
}
function stackTerreno() {
  var dem = ee.Image('USGS/SRTMGL1_003').select('elevation').rename('Elevation_m');
  var slope = ee.Terrain.slope(dem).rename('Slope_deg');
  var rough = dem.focalMax(1, 'square', 'pixels').subtract(dem.focalMin(1, 'square', 'pixels')).rename('Roughness_3x3_m');
  var tpi = dem.subtract(dem.focalMean(5, 'square', 'pixels')).rename('TPI_300m');
  var lap = dem.convolve(ee.Kernel.fixed(3, 3, [[0, 1, 0], [1, -4, 1], [0, 1, 0]], 1, 1, false)).rename('Terrain_laplacian');
  var mh = ee.Image('MERIT/Hydro/v1_0_1');
  var upa = mh.select('upa').max(0);
  var tan = ee.Terrain.slope(mh.select('elv')).multiply(Math.PI / 180).tan().max(0.001);
  var twi = upa.multiply(1e6).divide(92.77).add(1).divide(tan).log().rename('TWI');
  var upal = upa.add(0.001).log10().rename('UPA_log10_km2');
  return ee.Image.cat([dem.toFloat(), slope, rough.toFloat(), tpi.toFloat(), lap.toFloat(), twi, upal]);
}
function stackERA5(aoi, ano) {
  var era = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR').filterBounds(aoi);
  function cwd(y) {
    return era.filter(ee.Filter.calendarRange(y, y, 'year')).map(function (im) {
      var p = im.select('total_precipitation_sum').multiply(1000);
      var e = im.select('potential_evaporation_sum').abs().multiply(1000);
      return e.subtract(p).max(0);
    }).sum();
  }
  var anual = era.filter(ee.Filter.calendarRange(ano, ano, 'year'));
  return ee.Image.cat([
    cwd(ano).rename('CWD_current'),
    ee.ImageCollection(ee.List.sequence(2010, 2020).map(function (y) { return cwd(y); })).mean().rename('CWD_clim'),
    ee.ImageCollection(ee.List.sequence(ano - 3, ano - 1).map(function (y) { return cwd(y); })).sum().rename('CWD_3yr'),
    anual.select('temperature_2m').mean().subtract(273.15).rename('Tmean_C'),
    anual.select('total_precipitation_sum').sum().multiply(1000).rename('Prec_mm')
  ]);
}

// Solo: carbono anual (ano mais próximo disponível) + pedregosidade
var SOLO = { carbono: 'mapbiomas_brazil_collection3_soil_carbon_v1',
             pedreg: 'mapbiomas_brazil_collection3_soil_stoniness_v2' };
var SOC_ID = PARAM.soloBase + SOLO.carbono;
var SOC_COL = /collection/i.test(String(ee.data.getAsset(SOC_ID).type));
var SOC_ANOS = (SOC_COL ? ee.ImageCollection(SOC_ID).aggregate_array('system:band_names').flatten().distinct()
                        : ee.Image(SOC_ID).bandNames()).getInfo()
  .filter(function (b) { return /^carbon_\d{4}$/.test(b); })
  .map(function (b) { return parseInt(b.slice(7), 10); }).sort();
function stackSolo(anoSOC) {
  var banda = 'carbon_' + anoSOC;
  var soc = SOC_COL ? ee.ImageCollection(SOC_ID).filter(ee.Filter.listContains('system:band_names', banda)).select(banda).mosaic()
                    : ee.Image(SOC_ID).select(banda);
  return ee.Image.cat([
    soc.rename('SOC_0_30_tha'),
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_50_v2').select('soil_depth_stoniness').rename('stoniness50_cm'),
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_90_v2').select('soil_depth_stoniness').rename('stoniness90_cm')
  ]);
}

// Mosaico Landsat da MA
var cloudMos = require('users/yasmingelli-arcplan/MapBiomas_LANDSATcol11_MA:Mata_Atlantica_LANDSAT/passo00/00-01_Mosaicos_mensais_do_Google_v3');
function stackMosaico(p, ano, aoi) {
  var m = cloudMos.getMosaic(ano, aoi);
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  return img.select(p.mos);
}

// Altura GPW (ano mais próximo disponível; janela igual ao treino)
var gpwCol = ee.ImageCollection(PARAM.gpw);
var gpwProj = gpwCol.first().projection();
var GPW_ANOS = gpwCol.aggregate_array('system:time_start')
  .map(function (t) { return ee.Date(t).get('year'); }).distinct().sort().getInfo();
function stackGPW(anoGPW) {
  var col = gpwCol.filterDate((anoGPW - PARAM.gpwJanela) + '-01-01', (anoGPW + PARAM.gpwJanela + 1) + '-01-01');
  var h = col.median().select([0]);
  h = h.updateMask(h.gte(0)).multiply(0.1).rename('h').setDefaultProjection(gpwProj);
  var red = ee.Reducer.mean().combine(ee.Reducer.stdDev(), null, true).combine(ee.Reducer.variance(), null, true)
    .combine(ee.Reducer.minMax(), null, true).combine(ee.Reducer.median(), null, true)
    .combine(ee.Reducer.percentile([10, 90]), null, true).combine(ee.Reducer.count(), null, true);
  var agg = h.reduceNeighborhood(red, K1HA).rename(NOMES_GPW.slice(0, 9));
  var f2 = h.gt(2).reduceNeighborhood(ee.Reducer.mean(), K1HA).rename('height_frac_gt2m');
  var f5 = h.gt(5).reduceNeighborhood(ee.Reducer.mean(), K1HA).rename('height_frac_gt5m');
  var cv = agg.select('height_m_stdDev').divide(agg.select('height_m_mean').max(0.05)).rename('height_cv');
  var d9010 = agg.select('height_m_p90').subtract(agg.select('height_m_p10')).rename('height_p90_menos_p10');
  var ampl = agg.select('height_m_max').subtract(agg.select('height_m_min')).rename('height_amplitude');
  return ee.Image.cat([agg, f2, f5, cv, d9010, ampl]).toFloat().reproject(gpwProj);
}

var RELEVO = stackRelevo();
var TERRENO = stackTerreno();

// Anos de fato usados para cada fonte que não cobre todos os anos do mapa
function anosUsados(ano) {
  return {
    gpw: anoMaisProximo(GPW_ANOS, ano),
    soc: anoMaisProximo(SOC_ANOS, ano),
    mapbiomas: anoMaisProximo(MB_ANOS, ano)
  };
}

// Pilha só com as bandas pedidas
function pilhaCovariaveis(p, bandas, ano, aoi) {
  var au = anosUsados(ano);
  var partes = [];
  var hls = stackHLS(p, aoi, ano); if (hls) partes.push(hls);
  if (p.mos.length) partes.push(stackMosaico(p, ano, aoi));
  if (p.hand) partes.push(stackHAND());
  if (p.rel) partes.push(RELEVO);
  if (p.topo) partes.push(TERRENO);
  if (p.era) partes.push(stackERA5(aoi, ano));
  if (p.solo) partes.push(stackSolo(au.soc));
  if (p.gpw) partes.push(stackGPW(au.gpw));
  return ee.Image.cat(partes).select(bandas).toFloat();
}


// =====================================================================
// TREINO (no Earth Engine, com todas as UAs; parte base + parte extra por id_amostra)
// =====================================================================
function existe(id) { try { ee.data.getAsset(id); return true; } catch (e) { return false; } }

function amostras(res) {
  var partes = [];
  PARAM.anosAmostras.forEach(function (ano) {
    var idB = PARAM.pastaAmostras + PARAM.nomesBase[res] + '_' + ano;
    var idE = PARAM.pastaAmostras + PARAM.nomesExtra[res] + '_' + ano;
    if (!existe(idB)) return;
    var base = ee.FeatureCollection(idB);
    if (!existe(idE)) { print('[' + res + ' m] ' + ano + ': sem a parte extra (ano fica de fora do treino)'); return; }
    var extra = ee.FeatureCollection(idE);
    var j = ee.Join.inner('b', 'e').apply(base, extra, ee.Filter.equals({leftField: 'id_amostra', rightField: 'id_amostra'}));
    partes.push(j.map(function (f) {
      return ee.Feature(f.get('b')).copyProperties(ee.Feature(f.get('e')));
    }));
  });
  return ee.FeatureCollection(partes).flatten();
}

function treinar(res) {
  var bandas = PARAM.bandas[res];
  var fc = amostras(res);
  var filtros = bandas.map(function (b) { return ee.Filter.neq(b, PARAM.noData); });
  var limpa = fc.filter(ee.Filter.notNull(bandas.concat([PARAM.alvo]))).filter(ee.Filter.and.apply(null, filtros));
  print('[' + res + ' m] amostras:', fc.size(), '| usadas no treino (sem -999):', limpa.size(),
        '| UAs:', limpa.aggregate_array('ua').distinct().size());
  var r = PARAM.rf[res];
  var rf = ee.Classifier.smileRandomForest({
    numberOfTrees: r.trees, minLeafPopulation: r.minLeaf, bagFraction: r.bag,
    variablesPerSplit: Math.min(r.variablesPerSplit, bandas.length), seed: r.seed
  }).setOutputMode('REGRESSION').train({features: limpa, classProperty: PARAM.alvo, inputProperties: bandas});
  return rf;
}


// =====================================================================
// MAPA DE UMA CARTA
// =====================================================================
function mascaraVeg(anoMB, res) {
  var veg = mb.select('classification_' + anoMB)
    .remap(PARAM.classesVegetacao, PARAM.classesVegetacao.map(function () { return 1; }), 0);
  if (res === 30) return veg.eq(1);
  return veg.reproject(P30).reduceResolution(ee.Reducer.mean(), false, 256).reproject(P100).gte(PARAM.fracVegMin100);
}

// 100 m: bandas de pixel = média dos 30 m; bandas de janela = janela de 1 ha a 30 m lida no centro do pixel
function paraResolucao(cov, p, bandas, res) {
  if (res === 30) return cov;
  var pix = bandas.filter(function (b) { return p.janela.indexOf(b) < 0 && b !== 'geomorph_class'; });
  var partes = [];
  if (pix.length) partes.push(cov.select(pix).reproject(P30).reduceResolution(ee.Reducer.mean(), false, 256).reproject(P100));
  if (bandas.indexOf('geomorph_class') >= 0) {
    partes.push(cov.select('geomorph_class').reproject(P30).reduceResolution(ee.Reducer.mode(), false, 256).reproject(P100));
  }
  var jan = bandas.filter(function (b) { return p.janela.indexOf(b) >= 0; });
  if (jan.length) partes.push(cov.select(jan).reproject(P30).reproject(P100));
  return ee.Image.cat(partes).select(bandas);
}

// classeBioma: 4, 5... = só esse bioma (propriedade 'bioma' = nome dele); null = todos os biomas de PARAM
function mapa(res, rf, p, ano, geom, classeBioma) {
  var bandas = PARAM.bandas[res];
  var au = anosUsados(ano);
  var cov = pilhaCovariaveis(p, bandas, ano, geom.buffer(1000));
  var mBio = classeBioma ? ee.Image(PARAM.biomas).select(0).eq(classeBioma) : mascaraBioma;
  var img = paraResolucao(cov, p, bandas, res).classify(rf).rename('agb_Mg_ha').max(0)
    .updateMask(mBio);
  if (PARAM.mascaraVegetacao) img = img.updateMask(mascaraVeg(au.mapbiomas, res));
  return img.clip(geom).toFloat().set({
    ano: ano, resolucao: res, versao: PARAM.versao, modelo: 'T2_semPAL',
    gpw_ano: au.gpw, soc_ano: au.soc, mapbiomas_ano: au.mapbiomas,
    bioma: classeBioma ? PARAM.biomasNomes[classeBioma] : 'todos'
  });
}

function pedacos(geom, n) {
  if (n <= 1) return [geom];
  var b = ee.List(geom.bounds().coordinates().get(0)).getInfo();
  var xs = b.map(function (c) { return c[0]; }), ys = b.map(function (c) { return c[1]; });
  var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
  var dx = (x1 - x0) / n, dy = (y1 - y0) / n, out = [];
  for (var i = 0; i < n; i++) for (var j = 0; j < n; j++) {
    out.push(ee.Geometry.Rectangle([x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy]).intersection(geom, 1));
  }
  return out;
}


// =====================================================================
// CONFERÊNCIA
// =====================================================================
var PLANOS = {};
PARAM.resolucoes.forEach(function (res) {
  if (!PARAM.bandas[res].length) throw new Error('PARAM.bandas[' + res + '] vazio: cole a saída do bandas_mapa');
  PLANOS[res] = plano(PARAM.bandas[res]);
  var p = PLANOS[res];
  print('[' + res + ' m] ' + PARAM.bandas[res].length + ' bandas | HLS: ' + p.pct.length + ' índices, ' + p.tex.length +
        ' texturas, ' + p.seca.length + ' seca | mosaico: ' + p.mos.length + ' | GPW: ' + p.gpw +
        ' | ERA5: ' + p.era + ' | solo: ' + p.solo + ' | relevo: ' + p.rel + ' | terreno: ' + p.topo + ' | HAND: ' + p.hand);
  if (p.desconhecidas.length) print('ATENÇÃO, bandas que o script não sabe calcular:', p.desconhecidas);
});
var anosMapa = PARAM.anosExportar.length ? PARAM.anosExportar : PARAM.anos;
print('Anos do mapa e ano de fato usado por fonte:',
      anosMapa.map(function (a) { var u = anosUsados(a); return a + ': GPW ' + u.gpw + ', SOC ' + u.soc + ', MapBiomas ' + u.mapbiomas; }));

// Cartas: as que tocam a MA (regiões) ou a caixa do Pampa
var areaCartas = ee.FeatureCollection(PARAM.regioesMA).geometry().union(ee.Geometry.Rectangle(PARAM.caixaPampa), 1000);
var nomesCartas = cartasFC.filterBounds(areaCartas).aggregate_array(PARAM.cartasProp).distinct().sort().getInfo();
if (PARAM.cartasExportar.length) nomesCartas = nomesCartas.filter(function (c) { return PARAM.cartasExportar.indexOf(c) >= 0; });
print('Cartas:', nomesCartas.length, nomesCartas);

// Biomas de cada carta (uma consulta só): carta na divisa vira uma tarefa por bioma
var BIOMAS_CARTA = (function () {
  var fc = ee.Image(PARAM.biomas).select(0).rename('b').reduceRegions({
    collection: cartasFC.filter(ee.Filter.inList(PARAM.cartasProp, nomesCartas)),
    reducer: ee.Reducer.frequencyHistogram(), scale: 1000, tileScale: 4
  });
  var nomes = fc.aggregate_array(PARAM.cartasProp).getInfo();
  var hists = fc.aggregate_array('histogram').getInfo();
  var out = {};
  nomes.forEach(function (c, i) {
    out[c] = PARAM.biomasClasses.filter(function (k) { return hists[i] && hists[i][String(k)] > 0; });
  });
  return out;
})();
var nTarefasCarta = 0;
nomesCartas.forEach(function (c) { nTarefasCarta += (BIOMAS_CARTA[c] || []).length; });
print('Cartas na divisa (uma tarefa por bioma):',
      nomesCartas.filter(function (c) { return (BIOMAS_CARTA[c] || []).length > 1; }));
print('Cartas sem nenhum bioma da máscara (puladas):',
      nomesCartas.filter(function (c) { return !(BIOMAS_CARTA[c] || []).length; }));


// =====================================================================
// TREINO, PREVIEW E EXPORTAÇÃO
// =====================================================================
var MODELOS = {};
PARAM.resolucoes.forEach(function (res) { MODELOS[res] = treinar(res); });

var vis = {min: PARAM.VMIN, max: PARAM.VMAX, palette: PARAM.paleta};
var geomPrev = cartasFC.filter(ee.Filter.inList(PARAM.cartasProp, PARAM.cartasPreview)).geometry();
PARAM.resolucoes.forEach(function (res, i) {
  Map.addLayer(mapa(res, MODELOS[res], PLANOS[res], PARAM.anoPreview, geomPrev, null), vis,
               'AGB ' + res + ' m · ' + PARAM.anoPreview, i === 0);
});
Map.centerObject(geomPrev, 9);

function idCarta(n) { return String(n).replace(/[^A-Za-z0-9]+/g, '_'); }
var SIGLA_BIOMA = {4: 'MA', 5: 'PAMPA'};
if (PARAM.exportar) {
  var n = 0;
  anosMapa.forEach(function (ano) {
    nomesCartas.forEach(function (carta) {
      var geomC = cartasFC.filter(ee.Filter.eq(PARAM.cartasProp, carta)).geometry();
      (BIOMAS_CARTA[carta] || []).forEach(function (classe) {
       pedacos(geomC, PARAM.subdividir).forEach(function (g, k) {
        PARAM.resolucoes.forEach(function (res) {
          var suf = PARAM.subdividir > 1 ? '_p' + k : '';
          var nome = 'AGB_IFN_' + PARAM.versao + '_' + (res === 30 ? '030m' : '100m') + '_' + idCarta(carta) +
                     '_' + SIGLA_BIOMA[classe] + suf + '_' + ano;
          var cfg = {
            image: mapa(res, MODELOS[res], PLANOS[res], ano, g, classe).set('carta', carta),
            description: nome, assetId: PARAM.colecao[classe][res] + '/' + nome, region: g,
            maxPixels: 1e13, shardSize: PARAM.shardSize, pyramidingPolicy: {'.default': 'mean'}
          };
          if (res === 30) { cfg.crs = mbProj.crs; cfg.crsTransform = mbProj.transform; }
          else { cfg.crs = 'EPSG:4326'; cfg.scale = 100; }
          Export.image.toAsset(cfg);
          n++;
        });
       });
      });
    });
  });
  print('Tarefas criadas: ' + n + ' (aba Tasks).');
} else {
  print('PARAM.exportar = false: só treino e preview. Mude para true para criar as tarefas.');
}