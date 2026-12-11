// =====================================================================
// GT Carbono — 07b: remendo da costa (buracos do ERA5-Land) nos mapas IFN v3 (T2_semPAL)
//
// O ERA5-Land mascara as células de ~11 km com mais água que terra. Pixel da MA/Pampa que cai numa
// dessas células fica sem ERA5 e o mapa do 07 sai com buraco (ilhas, baías, lagoas do RS).
//
// Este script NÃO refaz os mapas do 07. Ele:
//   1. treina o mesmo RF do 07 (mesmas amostras base + extra, mesmos hiperparâmetros) SEM as bandas
//      do ERA5 (CWD_*, Tmean_C, Prec_mm). O filtro de -999 deixa de olhar o ERA5, então as UAs
//      costeiras que tinham -999 no ERA5 voltam para o treino;
//   2. só nas cartas que tocam células ERA5 mascaradas, prevê SÓ nos pixels onde o ERA5 do mapa do 07
//      é nulo (30 m: pixel em célula mascarada; 100 m: todos os pixels de 30 m do pixel em célula mascarada);
//   3. exporta o remendo JÁ EM CARBONO (agb_Mg_ha × 0,47), no formato do 09_carbono_IFN_v3_anual.js:
//      uma imagem por resolução × bioma, uma banda por ano (agb_carbon_2013, ...). Não se sobrepõe ao 09.
//
// Uso (carbono final = 09 + remendo; mesmas bandas, pixels sem sobreposição):
//   var final = ee.ImageCollection([ee.Image(carbono09), ee.Image(carbonoCosta)]).mosaic();
// Se o modo 'carbono' estourar (memória/tempo), use 'anual': uma imagem por ano × resolução × bioma,
// com a banda agb_carbon_AAAA daquele ano, numa coleção. Aí, por ano:
//   final_b = ee.Image(carbono09).select(b).unmask(ee.ImageCollection(colCosta).select(b).mosaic())
// Bandas, hiperparâmetros, máscaras e covariáveis: iguais ao 07_mapa_IFN_v3_cartas.js.
// =====================================================================

var PARAM = {
  versao: 'v2',
  anos: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
  resolucoes: [30, 100],

  // ---- MESMO conteúdo do PARAM do 07 (bandas e rf); as bandas do ERA5 são tiradas abaixo ----
  bandas: {
    100: ['NDVI_seca_L30', 'HAND_m', 'shade_median_dry', 'SAVI_p90_L30', 'SAVI_amp_L30', 'shade_median', 'SOC_0_30_tha', 'aspect_sin', 'stoniness50_cm', 'CWD_current', 'shade_median_wet', 'aspect_cos', 'shade_amp', 'tpi_9', 'tpi_3', 'shade_max', 'shade_min', 'wefi_min', 'SAVI_p10_L30', 'wefi_max', 'EVI_seca_L30', 'ndfi_min', 'wefi_stdDev', 'Prec_mm', 'ndfi_median', 'BSI_p10_L30', 'SAVI_p50_L30', 'Tmean_C', 'stoniness90_cm', 'curv_9', 'wefi_median', 'ndfi_median_wet', 'GCVI_p50_L30', 'TWI', 'height_m_mean', 'GCVI_p10_L30', 'NBR2_amp_L30', 'SWIR1_spatial_cv_L30', 'NDMI_spatial_range_L30', 'Elevation_m', 'height_m_p10', 'GCVI_amp_L30', 'Slope_deg', 'NIR_spatial_cv_L30', 'NIR_amp_L30', 'GCVI_p90_L30', 'Green_p90_L30', 'height_amplitude', 'NDVI_spatial_cv_L30', 'NIR_p50_L30', 'Terrain_laplacian', 'NIR_p90_L30', 'NDMI_spatial_cv_L30', 'height_cv', 'SWIR2_p10_L30', 'Green_p10_L30', 'SWIR1_amp_L30', 'Green_amp_L30', 'height_frac_gt2m', 'height_m_count', 'Green_p50_L30', 'MSI_amp_L30', 'SWIR2_spatial_range_L30', 'SWIR2_amp_L30', 'UPA_log10_km2', 'NBR2_p90_L30', 'NIR_p10_L30'],
    30: ['NDVI_seca_L30', 'HAND_m', 'shade_median_dry', 'SAVI_amp_L30', 'wefi_amp', 'shade_median', 'SOC_0_30_tha', 'aspect_sin', 'stoniness50_cm', 'wefi_median_dry', 'CWD_clim', 'shade_median_wet', 'aspect_cos', 'EVI_p90_L30', 'shade_amp', 'BSI_p90_L30', 'tpi_9', 'tpi_3', 'shade_max', 'shade_min', 'wefi_min', 'SAVI_p10_L30', 'ndfi_max', 'wefi_max', 'EVI_seca_L30', 'ndfi_min', 'Prec_mm', 'ndfi_median', 'SAVI_p50_L30', 'Tmean_C', 'stoniness90_cm', 'curv_9', 'wefi_median', 'ndfi_median_wet', 'TWI', 'height_m_mean', 'NBR2_amp_L30', 'SWIR1_spatial_cv_L30', 'NDMI_spatial_range_L30', 'Elevation_m', 'height_m_p10', 'GCVI_amp_L30', 'NIR_spatial_cv_L30', 'NIR_amp_L30', 'height_p90_menos_p10', 'NDWI_p10_L30', 'Green_p90_L30', 'Blue_amp_L30', 'NDVI_spatial_cv_L30', 'NBR_p90_L30', 'NIR_p50_L30', 'Terrain_laplacian', 'NIR_p90_L30', 'NDMI_spatial_cv_L30', 'height_cv', 'SWIR2_p10_L30', 'Green_p10_L30', 'SWIR1_amp_L30', 'Green_amp_L30', 'height_frac_gt2m', 'height_m_count', 'Green_p50_L30', 'MSI_amp_L30', 'SWIR2_spatial_range_L30', 'SWIR2_amp_L30', 'UPA_log10_km2', 'NDWI_p50_L30', 'NBR2_p90_L30', 'NIR_p10_L30', 'Roughness_3x3_m'],
  },
  rf: {
    100: {trees: 300, minLeaf: 10, bag: 0.7, variablesPerSplit: 13, seed: 42},
    30: {trees: 300, minLeaf: 20, bag: 0.7, variablesPerSplit: 8, seed: 42},
  },
  // -------------------------------------------------------------------------

  // ---- Amostras (iguais ao 07) ----
  pastaAmostras: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/SAMPLES/points_ifn/',
  nomesBase: {100: 'IFN_100m_v2', 30: 'IFN_030m_v2'},
  nomesExtra: {100: 'IFN_100m_v2_extra', 30: 'IFN_030m_v2_extra'},
  anosAmostras: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024],
  alvo: 'agb_Mg_ha',
  noData: -999,

  // ---- Área e máscaras (iguais ao 07) ----
  biomas: 'projects/mapbiomas-workspace/AUXILIAR/biome_2025_buf5k_10m',
  biomasClasses: [4, 5],
  biomasNomes: {4: 'Mata Atlântica', 5: 'Pampa'},
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',
  classesVegetacao: [3, 4, 5, 49],
  mascaraVegetacao: true,
  fracVegMin100: 0.5,

  // ---- Cartas ----
  cartasAsset: 'projects/mapbiomas-workspace/AUXILIAR/cartas',
  cartasProp: 'grid_name',
  regioesMA: 'projects/mapbiomas-workspace/AUXILIAR/Mata_Atlantica_Regioes2025',
  caixaPampa: [-58.5, -34.5, -49.0, -27.0],
  cartasExportar: [],                    // [] = todas as cartas com buraco do ERA5; ou ex.: ['SG-22-Z-D']
  anosExportar: [],                      // [] = PARAM.anos
  bufferBuraco_m: 300,                   // folga em volta das células ERA5 mascaradas (região calculada)

  // ---- Covariáveis (iguais ao 07) ----
  mosaicoBandas: ['shade', 'gvs', 'ndfi', 'sefi', 'wefi', 'fns'],
  soloBase: 'projects/mapbiomas-public/assets/brazil/soil/collection3/',
  dem: 'COPERNICUS/DEM/GLO30', demSuavizar: 1, relevoEscalas: [3, 9],
  gpw: 'projects/global-pasture-watch/assets/gsvh-30m/v1/short-veg-height_m',
  gpwJanela: 0,
  janela_m: 100,

  // ---- Saída ----
  exportar: true,                       // false: só treina, lista as cartas com buraco e mostra o preview
  // 'carbono': 4 tarefas, uma imagem por resolução × bioma, uma banda por ano (formato do 09). Tente primeiro.
  // 'anual'  : uma imagem por ano × resolução × bioma (banda agb_carbon_AAAA), na coleção PARAM.colecao
  modoExportar: 'carbono',
  fracaoC: 0.47,                         // igual ao 09
  prefixoBanda: 'agb_carbon_',           // igual ao 09
  saidaCarbono: {                        // modo 'carbono': assets de IMAGEM (fora das coleções)
    4: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2_carbono_costa',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2_carbono_costa'},
    5: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2_carbono_costa',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2_carbono_costa'}
  },
  cartasPreview: ['SG-22-Z-D'],          // carta do preview (ilha de Santa Catarina); troque se não for essa
  anoPreview: 2020,
  colecaoMapa07: {                       // só para o preview (mapa do 07 por baixo do remendo)
    4: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2'},
    5: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2'}
  },
  colecao: {                             // modo 'anual': coleções dos remendos (crie antes, vazias)
    4: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2_costa',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2_costa'},
    5: {100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2_costa',
        30: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2_costa'}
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
var P30 = ee.Projection(mbProj.crs, mbProj.transform);
var P100 = ee.Projection('EPSG:4326').atScale(100);
var MB_ANOS = mb.bandNames().getInfo().map(function (b) { return parseInt(b.replace('classification_', ''), 10); });
var cartasFC = ee.FeatureCollection(PARAM.cartasAsset);
var K1HA = ee.Kernel.square(PARAM.janela_m / 2, 'meters');

function sufixo(bands, suf) { return bands.map(function (x) { return x + suf; }); }
function anoMaisProximo(anos, ano) {
  var melhor = anos[0];
  anos.forEach(function (a) { if (Math.abs(a - ano) < Math.abs(melhor - ano)) melhor = a; });
  return melhor;
}
function unicos(l) { return l.filter(function (x, i, a) { return a.indexOf(x) === i; }); }
function existe(id) { try { ee.data.getAsset(id); return true; } catch (e) { return false; } }

// Bandas: as do 07 (BANDAS_07, só para achar os buracos) e as do remendo (sem ERA5)
var NOMES_ERA = ['CWD_current', 'CWD_clim', 'CWD_3yr', 'Tmean_C', 'Prec_mm'];
var BANDAS_07 = PARAM.bandas;
var BANDAS = {}, ERA_USADAS = {};
PARAM.resolucoes.forEach(function (res) {
  BANDAS[res] = BANDAS_07[res].filter(function (b) { return NOMES_ERA.indexOf(b) < 0; });
  ERA_USADAS[res] = BANDAS_07[res].filter(function (b) { return NOMES_ERA.indexOf(b) >= 0; });
  print('[' + res + ' m] bandas do 07: ' + BANDAS_07[res].length + ' | sem ERA5: ' + BANDAS[res].length +
        ' | ERA5 tiradas:', ERA_USADAS[res]);
});


// =====================================================================
// O QUE AS BANDAS PEDEM (igual ao 07)
// =====================================================================
var RE_HLS = /^(Blue|Green|Red|NIR|SWIR1|SWIR2|NDVI|EVI|NDMI|BAI|SAVI|BSI|NBR2|NBR|MSI|GCVI|NDWI)_(p10|p50|p90|amp|seca|spatial_sd|spatial_cv|spatial_range)_L30$/;
var RE_MOS = new RegExp('(' + PARAM.mosaicoBandas.join('|') + ')');
var NOMES_REL = ['aspect_sin', 'aspect_cos']
  .concat(PARAM.relevoEscalas.map(function (k) { return 'curv_' + k; }))
  .concat(PARAM.relevoEscalas.map(function (k) { return 'tpi_' + k; }));
var NOMES_TOPO = ['Elevation_m', 'Slope_deg', 'Roughness_3x3_m', 'TPI_300m', 'Terrain_laplacian', 'TWI', 'UPA_log10_km2'];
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
// COVARIÁVEIS (iguais ao 07)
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
function hlsL30(aoi, ini, fim, porDia, satelite) {
  var col = ee.ImageCollection('NASA/HLS/HLSL30/v002').filterBounds(aoi).filterDate(ini, fim);
  if (satelite) col = col.filter(ee.Filter.stringStartsWith('LANDSAT_PRODUCT_ID', satelite));
  col = col.select(BAND_L, BAND_N).map(hlsMask).map(hlsIndices);
  if (!porDia) return col;
  var dias = col.aggregate_array('system:time_start')
    .map(function (t) { return ee.Date(t).format('YYYY-MM-dd'); }).distinct();
  return ee.ImageCollection(dias.map(function (d) {
    var d0 = ee.Date.parse('YYYY-MM-dd', d);
    return col.filterDate(d0, d0.advance(1, 'day')).mosaic().set('system:time_start', d0.millis());
  }));
}
function stackHLS(p, aoi, ano, porDia, satelite) {
  var out = [];
  var calc = unicos(p.pct.concat(p.tex));
  if (calc.length) {
    var pc = hlsL30(aoi, ano + '-01-01', (ano + 1) + '-01-01', porDia, satelite).select(calc).reduce(ee.Reducer.percentile([10, 50, 90]));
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
    out.push(hlsL30(aoi, ano + '-07-01', ano + '-10-01', porDia, satelite).select(p.seca).median().rename(sufixo(p.seca, '_seca_L30')));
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
// ERA5: aqui só serve para achar os buracos (mesma conta do 07)
var ERA_COL = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR');
function stackERA5(aoi, ano) {
  var era = ERA_COL.filterBounds(aoi);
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
var cloudMos = require('users/yasmingelli-arcplan/MapBiomas_LANDSATcol11_MA:Mata_Atlantica_LANDSAT/passo00/00-01_Mosaicos_mensais_do_Google_v3');
function stackMosaico(p, ano, aoi) {
  var m = cloudMos.getMosaic(ano, aoi);
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  return img.select(p.mos);
}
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

function anosUsados(ano) {
  return {gpw: anoMaisProximo(GPW_ANOS, ano), soc: anoMaisProximo(SOC_ANOS, ano), mapbiomas: anoMaisProximo(MB_ANOS, ano)};
}
function pilhaCovariaveis(p, bandas, ano, aoi, porDia, satelite) {
  var au = anosUsados(ano);
  var partes = [];
  var hls = stackHLS(p, aoi, ano, porDia, satelite); if (hls) partes.push(hls);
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
// TREINO: mesmas amostras do 07 (base + extra), SEM as colunas do ERA5
// =====================================================================
function amostras(res) {
  var partes = [];
  PARAM.anosAmostras.forEach(function (ano) {
    var idB = PARAM.pastaAmostras + PARAM.nomesBase[res] + '_' + ano;
    var idE = PARAM.pastaAmostras + PARAM.nomesExtra[res] + '_' + ano;
    if (!existe(idB)) return;
    if (!existe(idE)) { print('[' + res + ' m] ' + ano + ': sem a parte extra (ano fica de fora do treino)'); return; }
    var j = ee.Join.inner('b', 'e').apply(ee.FeatureCollection(idB), ee.FeatureCollection(idE),
      ee.Filter.equals({leftField: 'id_amostra', rightField: 'id_amostra'}));
    partes.push(j.map(function (f) { return ee.Feature(f.get('b')).copyProperties(ee.Feature(f.get('e'))); }));
  });
  return ee.FeatureCollection(partes).flatten();
}
function limpar(fc, bandas) {
  var filtros = bandas.map(function (b) { return ee.Filter.neq(b, PARAM.noData); });
  return fc.filter(ee.Filter.notNull(bandas.concat([PARAM.alvo]))).filter(ee.Filter.and.apply(null, filtros));
}
function treinar(res) {
  var bandas = BANDAS[res];
  var fc = amostras(res);
  var limpa = limpar(fc, bandas);
  print('[' + res + ' m] amostras: ' + '(total | treino do 07, com ERA5 | treino sem ERA5)',
        fc.size(), limpar(fc, BANDAS_07[res]).size(), limpa.size());
  var r = PARAM.rf[res];
  return ee.Classifier.smileRandomForest({
    numberOfTrees: r.trees, minLeafPopulation: r.minLeaf, bagFraction: r.bag,
    variablesPerSplit: Math.min(r.variablesPerSplit, bandas.length), seed: r.seed
  }).setOutputMode('REGRESSION').train({features: limpa, classProperty: PARAM.alvo, inputProperties: bandas});
}


// =====================================================================
// BURACOS DO ERA5
// =====================================================================
// Grade nativa do ERA5-Land e células sem dado (máscara de terra fixa)
var ERA_IMG = ERA_COL.first().select('temperature_2m');
var ERA_INFO = ERA_IMG.projection().getInfo();
var ERA_SEM = ERA_IMG.mask().unmask(0).eq(0);              // 1 = célula mascarada

// Pixels do mapa do 07 sem ERA5 (mesma conta e mesma reamostragem do 07):
//   30 m : alguma banda ERA5 do modelo nula no pixel
//   100 m: no 07 a banda é a média dos 30 m válidos -> buraco só se TODOS os 30 m do pixel forem nulos
function buracoERA(res, ano, aoi) {
  var valido = stackERA5(aoi, ano).select(ERA_USADAS[res]).mask().reduce(ee.Reducer.min()).unmask(0);
  if (res === 30) return valido.reproject(P30).eq(0);
  return valido.reproject(P30).reduceResolution(ee.Reducer.max(), false, 256).reproject(P100).eq(0);
}

// Área da carta coberta por células mascaradas (+ folga): só ela é calculada
function geomBuracos(geomC) {
  return ERA_SEM.selfMask().reduceToVectors({
    geometry: geomC.buffer(15000), crs: ERA_INFO.crs, crsTransform: ERA_INFO.transform,
    geometryType: 'polygon', eightConnected: true, maxPixels: 1e9
  }).geometry().buffer(PARAM.bufferBuraco_m, 100).intersection(geomC, 100);
}


// =====================================================================
// REMENDO DE UMA CARTA
// =====================================================================
function mascaraVeg(anoMB, res) {
  var veg = mb.select('classification_' + anoMB)
    .remap(PARAM.classesVegetacao, PARAM.classesVegetacao.map(function () { return 1; }), 0);
  if (res === 30) return veg.eq(1);
  return veg.reproject(P30).reduceResolution(ee.Reducer.mean(), false, 256).reproject(P100).gte(PARAM.fracVegMin100);
}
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
function remendo(res, rf, p, ano, geom, classeBioma, porDia, satelite) {
  var bandas = BANDAS[res];
  var au = anosUsados(ano);
  var aoi = geom.buffer(1000);
  var cov = pilhaCovariaveis(p, bandas, ano, aoi, porDia, satelite);
  var img = paraResolucao(cov, p, bandas, res).classify(rf).rename('agb_Mg_ha').max(0)
    .updateMask(buracoERA(res, ano, aoi))
    .updateMask(ee.Image(PARAM.biomas).select(0).eq(classeBioma));
  if (PARAM.mascaraVegetacao) img = img.updateMask(mascaraVeg(au.mapbiomas, res));
  return img.clip(geom).toFloat().set({
    ano: ano, resolucao: res, versao: PARAM.versao, modelo: 'T2_semPAL_semERA5', remendo: 'costa_semERA5',
    gpw_ano: au.gpw, soc_ano: au.soc, mapbiomas_ano: au.mapbiomas, hls_por_dia: porDia ? 1 : 0,
    hls_satelite: satelite || 'todos', bioma: PARAM.biomasNomes[classeBioma]
  });
}


// =====================================================================
// CARTAS COM BURACO DO ERA5 (por bioma)
// =====================================================================
var PLANOS = {};
PARAM.resolucoes.forEach(function (res) {
  PLANOS[res] = plano(BANDAS[res]);
  if (PLANOS[res].desconhecidas.length) print('ATENÇÃO, bandas que o script não sabe calcular:', PLANOS[res].desconhecidas);
});

var areaCartas = ee.FeatureCollection(PARAM.regioesMA).geometry().union(ee.Geometry.Rectangle(PARAM.caixaPampa), 1000);
var nomesCartas = cartasFC.filterBounds(areaCartas).aggregate_array(PARAM.cartasProp).distinct().sort().getInfo();
if (PARAM.cartasExportar.length) nomesCartas = nomesCartas.filter(function (c) { return PARAM.cartasExportar.indexOf(c) >= 0; });

// bioma (4/5) onde a célula ERA5 é mascarada, 0 no resto -> histograma por carta
var BIOMAS_BURACO = (function () {
  var img = ee.Image(PARAM.biomas).select(0).multiply(ERA_SEM).rename('b');
  var fc = img.reduceRegions({
    collection: cartasFC.filter(ee.Filter.inList(PARAM.cartasProp, nomesCartas)),
    reducer: ee.Reducer.frequencyHistogram(), scale: 1000, tileScale: 4
  });
  var nomes = fc.aggregate_array(PARAM.cartasProp).getInfo();
  var hists = fc.aggregate_array('histogram').getInfo();
  var out = {};
  nomes.forEach(function (c, i) {
    var cls = PARAM.biomasClasses.filter(function (k) { return hists[i] && hists[i][String(k)] > 0; });
    if (cls.length) out[c] = cls;
  });
  return out;
})();
var cartasBuraco = Object.keys(BIOMAS_BURACO).sort();
print('Cartas com buraco do ERA5 (' + cartasBuraco.length + '):', cartasBuraco.map(function (c) {
  return c + (BIOMAS_BURACO[c].length > 1 ? ' (MA + Pampa)' : BIOMAS_BURACO[c][0] === 5 ? ' (Pampa)' : '');
}));


// =====================================================================
// TREINO E PREVIEW
// =====================================================================
var MODELOS = {};
PARAM.resolucoes.forEach(function (res) { MODELOS[res] = treinar(res); });

var vis = {min: PARAM.VMIN, max: PARAM.VMAX, palette: PARAM.paleta};
var geomPrev = cartasFC.filter(ee.Filter.inList(PARAM.cartasProp, PARAM.cartasPreview)).geometry();
var gPrev = geomBuracos(geomPrev);
PARAM.resolucoes.forEach(function (res, i) {
  var orig = ee.ImageCollection([]);
  PARAM.biomasClasses.forEach(function (k) {
    if (existe(PARAM.colecaoMapa07[k][res])) orig = orig.merge(ee.ImageCollection(PARAM.colecaoMapa07[k][res]));
  });
  orig = orig.filter(ee.Filter.eq('versao', PARAM.versao)).filter(ee.Filter.eq('ano', PARAM.anoPreview))
    .filterBounds(geomPrev).mosaic();
  Map.addLayer(orig, vis, 'Mapa 07 · ' + res + ' m · ' + PARAM.anoPreview, i === 0);
  PARAM.biomasClasses.forEach(function (k) {
    Map.addLayer(remendo(res, MODELOS[res], PLANOS[res], PARAM.anoPreview, gPrev, k), vis,
                 'Remendo sem ERA5 · ' + PARAM.biomasNomes[k] + ' · ' + res + ' m', i === 0);
  });
});
Map.addLayer(ERA_SEM.selfMask(), {palette: ['ff0000'], opacity: 0.3}, 'Células ERA5 mascaradas', false);
Map.centerObject(geomPrev, 10);


// =====================================================================
// EXPORTAÇÃO (pula o que já existe nas coleções de remendo)
// =====================================================================
function idCarta(n) { return String(n).replace(/[^A-Za-z0-9]+/g, '_'); }
var SIGLA_BIOMA = {4: 'MA', 5: 'PAMPA'};
var anosMapa = PARAM.anosExportar.length ? PARAM.anosExportar : PARAM.anos;

var FEITOS = {};
PARAM.resolucoes.forEach(function (res) {
  PARAM.biomasClasses.forEach(function (k) {
    var id = PARAM.colecao[k][res];
    if (!existe(id)) { if (PARAM.modoExportar === 'anual') print('ATENÇÃO: crie a coleção ' + id); return; }
    ee.ImageCollection(id).aggregate_array('system:index').getInfo().forEach(function (n) { FEITOS[n] = true; });
  });
});

function exportar(img, nome, assetId, res, g) {
  var cfg = {image: img, description: nome, assetId: assetId, region: g,
             maxPixels: 1e13, shardSize: PARAM.shardSize, pyramidingPolicy: {'.default': 'mean'}};
  if (res === 30) { cfg.crs = mbProj.crs; cfg.crsTransform = mbProj.transform; }
  else { cfg.crs = 'EPSG:4326'; cfg.scale = 100; }
  Export.image.toAsset(cfg);
}
// remendo de um ano em carbono, banda agb_carbon_AAAA
function carbonoAno(res, ano, g, classe) {
  return remendo(res, MODELOS[res], PLANOS[res], ano, g, classe, false, null)
    .multiply(PARAM.fracaoC).toFloat().rename(PARAM.prefixoBanda + ano);
}

if (PARAM.exportar) {
  // região: células mascaradas (+ folga) dentro das cartas com buraco, todas juntas
  var gTudo = geomBuracos(cartasFC.filter(ee.Filter.inList(PARAM.cartasProp, cartasBuraco)).geometry());
  var classes = PARAM.biomasClasses.filter(function (k) {
    return cartasBuraco.some(function (c) { return BIOMAS_BURACO[c].indexOf(k) >= 0; });
  });
  var n = 0, pulados = 0;
  classes.forEach(function (classe) {
    PARAM.resolucoes.forEach(function (res) {
      var rotulo = 'IFN' + (res === 30 ? '030m' : '100m') + '_' + SIGLA_BIOMA[classe] + '_' + PARAM.versao;
      var props = {resolucao: res, bioma: PARAM.biomasNomes[classe], versao: PARAM.versao,
                   fracao_carbono: PARAM.fracaoC, unidade: 't C/ha', modelo: 'T2_semPAL_semERA5',
                   remendo: 'costa_semERA5', fonte: '07b (pixels sem ERA5-Land), agb_Mg_ha x ' + PARAM.fracaoC};
      if (PARAM.modoExportar === 'carbono') {
        var id = PARAM.saidaCarbono[classe][res];
        if (existe(id)) { pulados++; return; }
        // mesmas bandas do 09 (PARAM.anos); só os anos de anosMapa são calculados, os outros ficam vazios
        var img = ee.Image.cat(PARAM.anos.map(function (ano) {
          return anosMapa.indexOf(ano) >= 0 ? carbonoAno(res, ano, gTudo, classe)
            : ee.Image.constant(0).toFloat().updateMask(ee.Image(0)).rename(PARAM.prefixoBanda + ano);
        })).set(props);
        exportar(img, rotulo + '_carbono_costa', id, res, gTudo);
        n++;
      } else {
        anosMapa.forEach(function (ano) {
          var nome = rotulo + '_carbono_costa_' + ano;
          if (FEITOS[nome]) { pulados++; return; }
          exportar(carbonoAno(res, ano, gTudo, classe).set(props).set('ano', ano),
                   nome, PARAM.colecao[classe][res] + '/' + nome, res, gTudo);
          n++;
        });
      }
    });
  });
  print('Modo ' + PARAM.modoExportar + ': ' + n + ' tarefas criadas (aba Tasks); ' + pulados + ' já existiam (puladas).');
} else {
  print('PARAM.exportar = false: só treino, cartas com buraco e preview. Mude para true para criar as tarefas.');
}