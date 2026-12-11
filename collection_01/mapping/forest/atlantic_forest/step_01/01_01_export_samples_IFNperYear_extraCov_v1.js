// =====================================================================
// GT Carbono — Amostras do IFN (base v3_1) com covariáveis NO ANO DE COLETA — v2
// UAs da Mata Atlântica + Pampa (campo "bioma" do próprio IFN)
//
// v2 = v1 + as variáveis da planilha "Variáveis preditoras — RF AGB IFN/EBA/GEDI v1_21a"
// (mesmas fórmulas do notebook do Celso) + ESA CCI Biomass:
//   HLS (orig e _L30) : bandas Blue..SWIR2 e índices NBR, NBR2, MSI, GCVI, NDWI (p10/p50/p90/amp)
//                       textura espacial de NIR, SWIR1, SWIR2, NDVI, NDMI (sd/cv/range em 1 ha)
//   Sentinel-1 (banda C): VV, VH, VV−VH, RVI (p10/p50/p90/amp) + textura de VV e VH (sd/cv em 1 ha)
//                       só existe com ano inteiro a partir de 2015 -> 2013–2014 = -999 (s1_orig = 0)
//                       *_prox = Sentinel-1 do ano mais próximo (2013–2014 -> 2015; 2015+ = o próprio ano)
//   Terreno           : SRTM (Elevation, Slope, Roughness, TPI_300m, Terrain_laplacian) + MERIT (TWI, UPA)
//   Altura GPW        : altura da vegetação do ANO DE COLETA (2000–2024), 14 métricas em 1 ha.
//                       Atenção: o GPW é "short vegetation height" (máx. 10 m): satura em floresta.
//   Altura ETH 2020   : estática (um ano só, como o PALSAR fixo). Ligue/desligue em PARAM.grupos.eth
//   ESA CCI Biomass v6: AGB e desvio-padrão (100 m). Anos 2007, 2010, 2015–2022.
//                       cci_agb / cci_agb_sd       = do ano de coleta (-999 em 2013–2014 e 2023–2024)
//                       cci_agb_prox / ..._sd_prox = do ano disponível mais próximo
//                       Atenção: o CCI é feito com ALOS-2 (mesmo radar do PALSAR) + Sentinel-1.
//
// Extração (igual à v1, mais as variáveis "de janela"):
//   30 m : valor do pixel no centro da subunidade
//   100 m: média no quadrado de 100 x 100 m (geomorph_class: moda)
//   Variáveis de janela (texturas, altura GPW e ETH) já são estatísticas numa janela de 1 ha:
//   nas duas escalas são lidas no ponto (centro da subunidade / centro da cruz).
//
// Covariável sem dado no local ou no ano -> -999 (PARAM.noData).
//
// Colunas de controle:
//   ano, hls_s30, palsar_orig, palsar_ano_prox, cov_orig_ok (como na v1),
//   s1_orig (1 = Sentinel-1 no ano), s1_ano_prox, cci_orig (1 = CCI no ano), cci_ano_prox, coord_prec
//
// Saídas (SAMPLES/points_ifn), um asset por ANO DE COLETA: PARAM.nomes.ifn30_AAAA e ifn100_AAAA
//
// PARAM.soNovas = true (padrão): exporta SÓ as variáveis novas (HLS extra e texturas, S1, terreno SRTM/MERIT,
//   GPW, ETH, CCI), com id_amostra, ua, ano e as colunas de controle, nos assets PARAM.nomesExtra.
//   As variáveis da v1 continuam nos assets IFN_030m_v2 / IFN_100m_v2; o script 06 v3 junta as duas
//   partes por id_amostra. Tarefas mais leves e a v2 não é recalculada.
// PARAM.soNovas = false: exporta tudo (v1 + novas) num asset só, em PARAM.nomes.
// =====================================================================


// ---------------------------------------------------------------------
// PARÂMETROS
// ---------------------------------------------------------------------
var PARAM = {
  // ---- IFN (base v3_1) ----
  ifnSubunidades: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset/ifn_subunidades_cruz_malta_v3_1',
  ifnCentros:     'projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset/ifn_centroids_cruz_malta_v3_1',
  campoAGB: 'agb_Mgha',
  ladoParcela: 100,                // lado do quadrado central (m)
  classesVegetacao: [3, 4, 5, 49], // classes MapBiomas consideradas vegetação

  // ---- Quais UAs entram (campo do IFN) ----
  campoBioma: 'bioma',
  biomasIFN: ['Mata Atlântica', 'Pampa'],

  // ---- MapBiomas ----
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',

  // ---- Grupos de covariáveis novos (v2) ----
  grupos: {
    hlsExtra: true,     // bandas Blue..SWIR2 + NBR, NBR2, MSI, GCVI, NDWI
    texturaHLS: true,   // textura espacial (1 ha) de NIR, SWIR1, SWIR2, NDVI, NDMI
    s1: true,           // Sentinel-1 (métricas + textura)
    terreno: true,      // SRTM + MERIT Hydro
    gpw: true,          // altura GPW do ano de coleta
    eth: true,          // altura ETH 2020 (estática)
    cci: true           // ESA CCI Biomass v6
  },

  // ---- Covariáveis ----
  extrairCovariaveis: true,
  mosaicoBandas: ['shade', 'gvs', 'ndfi', 'sefi', 'wefi', 'fns'],
  anoRefMosaico: 2018,             // ano usado só para descobrir os nomes das bandas do mosaico
  soloBase: 'projects/mapbiomas-public/assets/brazil/soil/collection3/',
  incluirSolo: true,
  dem: 'COPERNICUS/DEM/GLO30',     // DEM de 30 m para aspect, curvatura e TPI
  demSuavizar: 1,                  // raio (pixels) da média antes do aspect e do TPI: 1 = janela 3x3
  relevoEscalas: [3, 9],           // curvatura: janela de suavização (px); TPI: raio (px)
  palsar: 'JAXA/ALOS/PALSAR/YEARLY/SAR_EPOCH',
  palsarFixo: [2015, 2016, 2017],  // anos da mediana do PALSAR fixo (*_fix)
  hlsInicio: 2013,                 // L30 começa em abr/2013
  s30Completo: 2016,               // primeiro ano inteiro com S30
  s1Inicio: 2015,                  // primeiro ano inteiro com Sentinel-1 (S1A: out/2014)
  gpw: 'projects/global-pasture-watch/assets/gsvh-30m/v1/short-veg-height_m',
  gpwJanela: 0,                    // 0 = só o ano de coleta; 2 = mediana de ano±2 (como no notebook)
  eth: 'users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1',
  ethSD: 'users/nlang/ETH_GlobalCanopyHeightSD_2020_10m_v1',
  cci: 'ESA/CCI/Above_Ground_Biomass/V6_0',
  janela_m: 100,                   // lado da janela das variáveis de janela (1 ha)
  noData: -999,

  // ---- Exportação ----
  pastaAsset: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/SAMPLES/',
  subpasta: 'points_ifn',
  soNovas: true,                   // true = só as variáveis novas (2ª parte, junta com a v2 no Python)
  nomesExtra: { ifn30: 'IFN_030m_v2_extra', ifn100: 'IFN_100m_v2_extra' },   // usados com soNovas = true
  nomes: { ifn30: 'IFN_030m_v3', ifn100: 'IFN_100m_v3' },                    // usados com soNovas = false
  anosExportar: [],                // ex.: [2016, 2017]; [] = todos os anos de coleta
  sobrescrever: true,              // true = substitui o asset se ele já existir
  conferir: false,                 // true = imprime um exemplo de amostra no Console (pesa no Run)
  exportar30: true,
  exportar100: true,
  exportarDrive: false,
  pastaDrive: 'GT_Carbono'
};
var G = PARAM.grupos;


// ---------------------------------------------------------------------
// MAPBIOMAS
// ---------------------------------------------------------------------
var mb = ee.Image(PARAM.mapbiomas);
var mbProj = mb.projection().getInfo();   // grade nativa (30 m): usada em todas as extrações

// Caixa do leste do Brasil (MA + Pampa): só para filtrar as coleções de imagens (filterBounds).
var CAIXA_LESTE = [-58.5, -34.5, -34.5, -3.0];
var aoiLeste = ee.Geometry.Rectangle(CAIXA_LESTE);
var areaMA = aoiLeste;                    // área passada ao módulo do mosaico


// ---------------------------------------------------------------------
// FUNÇÕES AUXILIARES
// ---------------------------------------------------------------------
function reduzir(img, fc, reducer) {
  return img.reduceRegions({
    collection: fc, reducer: reducer,
    crs: mbProj.crs, crsTransform: mbProj.transform, tileScale: 16
  });
}

function classePonto(img, fc) {
  return reduzir(img, fc, ee.Reducer.first().setOutputs(['mb_classe']));
}

function classePoligono(img, fc) {
  var red = ee.Reducer.mode().setOutputs(['mb_classe'])
    .combine(ee.Reducer.frequencyHistogram().setOutputs(['mb_hist']), null, true);
  return reduzir(img, fc, red).map(function (f) {
    var h = ee.Dictionary(f.get('mb_hist'));
    var pureza = ee.Algorithms.If(h.size().gt(0),
      ee.Number(h.values().reduce(ee.Reducer.max())).divide(ee.Number(h.values().reduce(ee.Reducer.sum()))),
      null);
    return f.set('mb_pureza', pureza).set('mb_hist', null);
  });
}

// Imagem com as bandas pedidas, toda mascarada (vira -999 na extração)
function vazio(nomes) {
  return ee.Image.constant(nomes.map(function () { return 0; })).rename(nomes)
    .toFloat().updateMask(ee.Image(0));
}

// Garante o mesmo conjunto de bandas em todos os anos: banda que não existir vira vazia
function selecionarOuVazio(img, nomes) {
  var bn = img.bandNames();
  return ee.Image.cat(nomes.map(function (n) {
    return ee.Image(ee.Algorithms.If(bn.contains(n), img.select([n]), vazio([n])));
  }));
}

function sufixo(bands, suf) { return bands.map(function (x) { return x + suf; }); }
function estat(vars) {             // v -> v_p10, v_p50, v_p90, v_amp
  return [].concat(sufixo(vars, '_p10'), sufixo(vars, '_p50'), sufixo(vars, '_p90'), sufixo(vars, '_amp'));
}
function anoMaisProximo(anos, ano) {
  var melhor = anos[0];
  anos.forEach(function (a) { if (Math.abs(a - ano) < Math.abs(melhor - ano)) melhor = a; });
  return melhor;
}

// Janela de 1 ha (variáveis de janela)
var K1HA = ee.Kernel.square(PARAM.janela_m / 2, 'meters');


// =====================================================================
// COVARIÁVEIS
// =====================================================================

// ---- HLS ----
var SO_NOVAS = PARAM.soNovas;
var RAW = G.hlsExtra ? ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2'] : [];
var IDX_V1 = ['NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI'];
var IDX_NOVOS = G.hlsExtra ? ['NBR', 'NBR2', 'MSI', 'GCVI', 'NDWI'] : [];
var TEX_HLS = G.texturaHLS ? ['NIR', 'SWIR1', 'SWIR2', 'NDVI', 'NDMI'] : [];
// variáveis que saem com p10/p50/p90/amp
var VARS_HLS = SO_NOVAS ? RAW.concat(IDX_NOVOS) : RAW.concat(IDX_V1, IDX_NOVOS);
// variáveis calculadas (as texturas de NDVI/NDMI precisam do p50 deles mesmo no modo soNovas)
var VARS_CALC = VARS_HLS.concat(TEX_HLS.filter(function (v) { return VARS_HLS.indexOf(v) < 0; }));
var IDX_SECA = SO_NOVAS ? [] : ['NDVI', 'EVI', 'NDMI'];
var BAND_L = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'Fmask'];
var BAND_S = ['B2', 'B3', 'B4', 'B8A', 'B11', 'B12', 'Fmask'];
var BAND_N = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', 'Fmask'];
var NOMES_HLS = estat(VARS_HLS).concat(sufixo(IDX_SECA, '_seca'));
var NOMES_HLS_TEX = [];
TEX_HLS.forEach(function (v) { NOMES_HLS_TEX.push(v + '_spatial_sd', v + '_spatial_cv', v + '_spatial_range'); });

function hlsMask(img) {
  var qa = img.select('Fmask');
  var ok = qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 2).eq(0)).and(qa.bitwiseAnd(1 << 3).eq(0));
  return img.updateMask(ok).copyProperties(img, ['system:time_start']);
}

// HLS v002 no GEE já vem em reflectância (0–1): sem fator de escala
function hlsIndices(img) {
  var b = {Blue: img.select('Blue'), Green: img.select('Green'), Red: img.select('Red'), NIR: img.select('NIR'),
           SWIR1: img.select('SWIR1'), SWIR2: img.select('SWIR2')};
  var ind = [
    img.normalizedDifference(['NIR', 'Red']).rename('NDVI'),
    img.expression('2.5 * ((NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1))', b).rename('EVI'),
    img.normalizedDifference(['NIR', 'SWIR1']).rename('NDMI'),
    img.expression('1.0 / ((0.1 - Red) ** 2 + (0.06 - NIR) ** 2)', b).rename('BAI'),
    img.expression('1.5 * (NIR - Red) / (NIR + Red + 0.5)', b).rename('SAVI'),
    img.expression('(SWIR1 + Red - NIR - Blue) / (SWIR1 + Red + NIR + Blue)', b).rename('BSI')
  ];
  if (G.hlsExtra) {
    ind = ind.concat([
      img.normalizedDifference(['NIR', 'SWIR2']).rename('NBR'),
      img.normalizedDifference(['SWIR1', 'SWIR2']).rename('NBR2'),
      b.SWIR1.divide(b.NIR.max(1e-6)).rename('MSI'),
      b.NIR.divide(b.Green.max(1e-6)).subtract(1).rename('GCVI'),
      img.normalizedDifference(['Green', 'NIR']).rename('NDWI')
    ]);
  }
  return img.addBands(ind);
}

function hlsColecao(aoi, ini, fim, comS30) {
  var col = ee.ImageCollection('NASA/HLS/HLSL30/v002').filterBounds(aoi).filterDate(ini, fim)
    .select(BAND_L, BAND_N);
  if (comS30) {
    col = col.merge(ee.ImageCollection('NASA/HLS/HLSS30/v002').filterBounds(aoi).filterDate(ini, fim)
      .select(BAND_S, BAND_N));
  }
  return col.map(hlsMask).map(hlsIndices);
}

// Textura espacial na janela de 1 ha sobre a mediana anual (como no notebook)
function texturas(p50, vars) {
  return ee.Image.cat(vars.map(function (v) {
    var b = p50.select(v + '_p50');
    var sd = b.reduceNeighborhood(ee.Reducer.stdDev(), K1HA).rename(v + '_spatial_sd');
    var mn = b.reduceNeighborhood(ee.Reducer.mean(), K1HA);
    var cv = sd.divide(mn.abs().max(1e-6)).rename(v + '_spatial_cv');
    var pp = b.reduceNeighborhood(ee.Reducer.percentile([10, 90]), K1HA);
    var rng = pp.select(1).subtract(pp.select(0)).rename(v + '_spatial_range');
    return ee.Image.cat([sd, cv, rng]);
  }));
}

// comS30 = true: composição original (L30 + S30); false: só L30. Ano sem imagem -> vazio
function stackHLS(aoi, ano, comS30, suf) {
  var col = hlsColecao(aoi, ano + '-01-01', (ano + 1) + '-01-01', comS30).select(VARS_CALC);
  var nomesAnual = estat(VARS_HLS).concat(NOMES_HLS_TEX);
  var anual = ee.Image(ee.Algorithms.If(col.size().gt(0), (function () {
    var p = col.reduce(ee.Reducer.percentile([10, 50, 90]));
    var p10 = p.select(sufixo(VARS_HLS, '_p10'));
    var p90 = p.select(sufixo(VARS_HLS, '_p90'));
    var out = ee.Image.cat([p10, p.select(sufixo(VARS_HLS, '_p50')), p90,
                            p90.subtract(p10).rename(sufixo(VARS_HLS, '_amp'))]);
    return TEX_HLS.length ? out.addBands(texturas(p.select(sufixo(VARS_CALC, '_p50')), TEX_HLS)) : out;
  })(), vazio(nomesAnual)));
  var nomes = nomesAnual;
  if (IDX_SECA.length) {
    var seca = hlsColecao(aoi, ano + '-07-01', ano + '-10-01', comS30).select(IDX_SECA);
    anual = anual.addBands(ee.Image(ee.Algorithms.If(seca.size().gt(0),
      seca.median().rename(sufixo(IDX_SECA, '_seca')), vazio(sufixo(IDX_SECA, '_seca')))));
    nomes = nomesAnual.concat(sufixo(IDX_SECA, '_seca'));
  }
  return anual.select(nomes).rename(sufixo(nomes, suf));
}

// ---- ALOS PALSAR ----
var NOMES_PAL = ['HH_db', 'HV_db', 'HV_HH_ratio', 'RVI'];
var palCol = ee.ImageCollection(PARAM.palsar).filterBounds(aoiLeste);
var PALSAR_ANOS = palCol.aggregate_array('system:time_start')
  .map(function (t) { return ee.Date(t).get('year'); }).distinct().sort().getInfo();
print('PALSAR | anos disponíveis:', PALSAR_ANOS);

function anoPalsarProximo(ano) { return anoMaisProximo(PALSAR_ANOS, ano); }

function stackPALSAR(aoi, anos, suf) {
  var filtros = anos.map(function (a) { return ee.Filter.calendarRange(a, a, 'year'); });
  var col = palCol.filterBounds(aoi)
    .filter(filtros.length === 1 ? filtros[0] : ee.Filter.or.apply(null, filtros));
  var img = ee.Image(ee.Algorithms.If(col.size().gt(0), (function () {
    var med = col.select(['HH', 'HV']).map(function (im) { return im.updateMask(im.gt(0)); }).median();
    var hh = med.select('HH').pow(2).log10().multiply(10).subtract(83).rename('HH_db');
    var hv = med.select('HV').pow(2).log10().multiply(10).subtract(83).rename('HV_db');
    var hhL = ee.Image(10).pow(hh.divide(10));
    var hvL = ee.Image(10).pow(hv.divide(10));
    return ee.Image.cat([hh, hv,
      hvL.divide(hhL).log10().multiply(10).rename('HV_HH_ratio'),
      hvL.multiply(4).divide(hhL.add(hvL)).rename('RVI')]).focal_mean(3, 'square', 'pixels');
  })(), vazio(NOMES_PAL)));
  return img.rename(sufixo(NOMES_PAL, suf));
}

// ---- Sentinel-1 (banda C) ----
var S1MS = ['S1_VV_dB', 'S1_VH_dB', 'S1_VVminusVH_dB', 'S1_RVI'];
var S1TEX = ['S1_VV_dB', 'S1_VH_dB'];
var NOMES_S1 = G.s1 ? estat(S1MS) : [];
var NOMES_S1_TEX = [];
if (G.s1) S1TEX.forEach(function (v) { NOMES_S1_TEX.push(v + '_spatial_sd', v + '_spatial_cv'); });

function anoS1Proximo(ano) { return Math.max(ano, PARAM.s1Inicio); }

// suf = '' (ano de coleta) ou '_prox' (ano mais próximo com Sentinel-1)
function stackS1(aoi, ano, suf) {
  var nomes = NOMES_S1.concat(NOMES_S1_TEX);
  if (ano < PARAM.s1Inicio) return vazio(sufixo(nomes, suf));
  var col = ee.ImageCollection('COPERNICUS/S1_GRD').filterBounds(aoi)
    .filterDate(ano + '-01-01', (ano + 1) + '-01-01')
    .filter(ee.Filter.eq('instrumentMode', 'IW'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
    .map(function (im) {
      var vv = im.select('VV'), vh = im.select('VH');      // já em dB
      var ok = vv.gt(-30).and(vh.gt(-35));
      var vvL = ee.Image(10).pow(vv.divide(10)), vhL = ee.Image(10).pow(vh.divide(10));
      return ee.Image.cat([vv, vh, vv.subtract(vh), vhL.multiply(4).divide(vvL.add(vhL).max(1e-8))])
        .rename(S1MS).updateMask(ok).copyProperties(im, ['system:time_start']);
    });
  return ee.Image(ee.Algorithms.If(col.size().gt(0), (function () {
    var p = col.reduce(ee.Reducer.percentile([10, 50, 90]));
    var p10 = p.select(sufixo(S1MS, '_p10')), p50 = p.select(sufixo(S1MS, '_p50')), p90 = p.select(sufixo(S1MS, '_p90'));
    var tex = ee.Image.cat(S1TEX.map(function (v) {
      var b = p50.select(v + '_p50');
      var sd = b.reduceNeighborhood(ee.Reducer.stdDev(), K1HA).rename(v + '_spatial_sd');
      var mn = b.reduceNeighborhood(ee.Reducer.mean(), K1HA);
      return ee.Image.cat([sd, sd.divide(mn.abs().max(1e-6)).rename(v + '_spatial_cv')]);
    }));
    return ee.Image.cat([p10, p50, p90, p90.subtract(p10).rename(sufixo(S1MS, '_amp')), tex]).select(nomes);
  })(), vazio(nomes))).rename(sufixo(nomes, suf));
}

// ---- HAND ----
function stackHAND() {
  var h = ee.ImageCollection('users/gena/global-hand/hand-100').mosaic().rename('HAND_m');
  var cl = ee.Image(0).where(h.lt(5), 1).where(h.gte(5).and(h.lt(15)), 2)
    .where(h.gte(15).and(h.lt(45)), 3).where(h.gte(45), 4).rename('geomorph_class');
  return h.addBands(cl);
}

// ---- Relevo da v1: aspect, curvatura e TPI (Copernicus GLO-30 suavizado) ----
var NOMES_REL = ['aspect_sin', 'aspect_cos']
  .concat(PARAM.relevoEscalas.map(function (k) { return 'curv_' + k; }))
  .concat(PARAM.relevoEscalas.map(function (k) { return 'tpi_' + k; }));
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

// ---- Terreno da planilha: SRTM + MERIT Hydro (estático) ----
var NOMES_TOPO = G.terreno ? ['Elevation_m', 'Slope_deg', 'Roughness_3x3_m', 'TPI_300m', 'Terrain_laplacian',
                              'TWI', 'UPA_log10_km2'] : [];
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

// ---- Altura GPW (anual, 30 m; banda em 0,1 m) ----
var NOMES_GPW = G.gpw ? ['height_m_mean', 'height_m_stdDev', 'height_m_variance', 'height_m_min', 'height_m_max',
  'height_m_median', 'height_m_p10', 'height_m_p90', 'height_m_count', 'height_frac_gt2m', 'height_frac_gt5m',
  'height_cv', 'height_p90_menos_p10', 'height_amplitude'] : [];
var gpwCol = ee.ImageCollection(PARAM.gpw);
var gpwProj = gpwCol.first().projection();
function stackGPW(ano) {
  var col = gpwCol.filterDate((ano - PARAM.gpwJanela) + '-01-01', (ano + PARAM.gpwJanela + 1) + '-01-01');
  return ee.Image(ee.Algorithms.If(col.size().gt(0), (function () {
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
    return ee.Image.cat([agg, f2, f5, cv, d9010, ampl]).toFloat().reproject(gpwProj);   // calcula na grade nativa
  })(), vazio(NOMES_GPW)));
}

// ---- Altura ETH 2020 (estática, 10 m) ----
var NOMES_ETH = G.eth ? ['height_eth_mean', 'height_eth_min', 'height_eth_max', 'height_eth_p10',
                         'height_eth_p90', 'height_eth_sd', 'height_eth_unc'] : [];
function stackETH() {
  var h = ee.Image(PARAM.eth).select([0]);
  var u = ee.Image(PARAM.ethSD).select([0]);
  var proj = h.projection();
  h = h.updateMask(h.gte(0).and(h.lte(100)));
  u = u.updateMask(u.gte(0).and(u.lte(100)));
  var red = ee.Reducer.mean().combine(ee.Reducer.minMax(), null, true)
    .combine(ee.Reducer.percentile([10, 90]), null, true).combine(ee.Reducer.stdDev(), null, true);
  var st = h.reduceNeighborhood(red, K1HA).rename(NOMES_ETH.slice(0, 6));
  var un = u.reduceNeighborhood(ee.Reducer.mean(), K1HA).rename('height_eth_unc');
  return ee.Image.cat([st, un]).toFloat().reproject(proj);   // calcula na grade nativa de 10 m
}

// ---- ESA CCI Biomass v6 (100 m) ----
var NOMES_CCI = G.cci ? ['cci_agb', 'cci_agb_sd'] : [];
var cciCol = ee.ImageCollection(PARAM.cci);
var CCI_ANOS = G.cci ? cciCol.aggregate_array('system:time_start')
  .map(function (t) { return ee.Date(t).get('year'); }).distinct().sort().getInfo() : [];
if (G.cci) print('ESA CCI | anos disponíveis:', CCI_ANOS);
function stackCCI(anoCCI, suf) {
  var col = cciCol.filter(ee.Filter.calendarRange(anoCCI, anoCCI, 'year'));
  return ee.Image(ee.Algorithms.If(col.size().gt(0),
    ee.Image(col.first()).select(['agb', 'agb_sd']).toFloat(), vazio(['agb', 'agb_sd'])))
    .rename(sufixo(NOMES_CCI, suf));
}

// ---- ERA5-Land ----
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

// ---- MapBiomas Solo (Col. 3) ----
var SOLO = { carbono: 'mapbiomas_brazil_collection3_soil_carbon_v1',
             pedreg: 'mapbiomas_brazil_collection3_soil_stoniness_v2' };
var TIPO_SOLO = {};
function soloBanda(asset, banda) {
  var id = PARAM.soloBase + asset;
  if (!TIPO_SOLO[id]) TIPO_SOLO[id] = /collection/i.test(String(ee.data.getAsset(id).type)) ? 'COL' : 'IMG';
  if (TIPO_SOLO[id] === 'COL') {
    return ee.ImageCollection(id).filter(ee.Filter.listContains('system:band_names', banda)).select(banda).mosaic();
  }
  return ee.Image(id).select(banda);
}
function stackSolo(ano) {
  return ee.Image.cat([
    soloBanda(SOLO.carbono, 'carbon_' + ano).rename('SOC_0_30_tha'),
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_50_v2')
      .select('soil_depth_stoniness').rename('stoniness50_cm'),
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_90_v2')
      .select('soil_depth_stoniness').rename('stoniness90_cm')
  ]);
}

// ---- Mosaico Landsat da Mata Atlântica ----
var cloudMos = require('users/yasmingelli-arcplan/MapBiomas_LANDSATcol11_MA:Mata_Atlantica_LANDSAT/passo00/00-01_Mosaicos_mensais_do_Google_v3');
var CACHE_MOS = {};
function stackMosaico(ano) {
  if (CACHE_MOS[ano]) return CACHE_MOS[ano];
  var m = cloudMos.getMosaic(ano, areaMA);
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  CACHE_MOS[ano] = img.select('.*(' + PARAM.mosaicoBandas.join('|') + ').*');
  return CACHE_MOS[ano];
}
var NOMES_MOS = SO_NOVAS ? [] : (function () {
  var m = cloudMos.getMosaic(PARAM.anoRefMosaico, ee.Geometry.Rectangle([-47.1, -22.1, -47.0, -22.0]));
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  return img.select('.*(' + PARAM.mosaicoBandas.join('|') + ').*').bandNames().getInfo();
})();

// ---- Estáticas: calculadas uma vez ----
var RELEVO = SO_NOVAS ? null : stackRelevo();
var TERRENO = G.terreno ? stackTerreno() : null;
var ETH = G.eth ? stackETH() : null;

// ---- Lista fixa de covariáveis (mesma ordem e mesmo conjunto em todos os anos) ----
// Variáveis da v1 que não são HLS (ficam de fora com soNovas = true)
var NOMES_V1_RESTO = SO_NOVAS ? [] : [].concat(NOMES_PAL, ['HAND_m', 'geomorph_class'], NOMES_REL,
  ['CWD_current', 'CWD_clim', 'CWD_3yr', 'Tmean_C', 'Prec_mm'],
  PARAM.incluirSolo ? ['SOC_0_30_tha', 'stoniness50_cm', 'stoniness90_cm'] : [], NOMES_MOS);
var NOMES_ORIG = [].concat(NOMES_HLS, NOMES_HLS_TEX, NOMES_V1_RESTO, NOMES_TOPO,
  NOMES_S1, NOMES_S1_TEX, NOMES_GPW, NOMES_ETH, NOMES_CCI);
var NOMES_SUBST = [].concat(sufixo(NOMES_HLS, '_L30'), sufixo(NOMES_HLS_TEX, '_L30'),
  SO_NOVAS ? [] : sufixo(NOMES_PAL, '_prox'), SO_NOVAS ? [] : sufixo(NOMES_PAL, '_fix'),
  sufixo(NOMES_CCI, '_prox'), sufixo(NOMES_S1, '_prox'), sufixo(NOMES_S1_TEX, '_prox'));
print('Modo:', SO_NOVAS ? 'só variáveis novas (2ª parte)' : 'tudo (v1 + novas)');
var NOMES_COV = NOMES_ORIG.concat(NOMES_SUBST);
// Variáveis de janela (já são estatísticas em 1 ha): lidas no ponto também no 100 m
var NOMES_JAN = [].concat(NOMES_HLS_TEX, sufixo(NOMES_HLS_TEX, '_L30'), NOMES_S1_TEX, sufixo(NOMES_S1_TEX, '_prox'),
  NOMES_GPW, NOMES_ETH);
var NOMES_PIX = NOMES_COV.filter(function (n) { return NOMES_JAN.indexOf(n) < 0; });
print('Covariáveis | originais (' + NOMES_ORIG.length + '):', NOMES_ORIG);
print('Covariáveis | substitutas (' + NOMES_SUBST.length + '):', NOMES_SUBST);
print('Covariáveis | de janela 1 ha (' + NOMES_JAN.length + '):', NOMES_JAN);

// Stack de um ano de coleta
function stackAno(ano, aoi) {
  var s = stackHLS(aoi, ano, true, '').addBands(stackHLS(aoi, ano, false, '_L30'));
  if (!SO_NOVAS) {
    s = s.addBands(stackPALSAR(aoi, [ano], ''))
      .addBands(stackPALSAR(aoi, [anoPalsarProximo(ano)], '_prox'))
      .addBands(stackPALSAR(aoi, PARAM.palsarFixo, '_fix'))
      .addBands(stackHAND())
      .addBands(RELEVO)
      .addBands(stackERA5(aoi, ano));
    if (PARAM.incluirSolo) s = s.addBands(stackSolo(ano));
    s = s.addBands(stackMosaico(ano));
  }
  if (G.terreno) s = s.addBands(TERRENO);
  if (G.s1) {
    var s1 = stackS1(aoi, ano, '');
    var nS1 = NOMES_S1.concat(NOMES_S1_TEX);
    // 2015+: o _prox é o próprio ano -> reaproveita a mesma imagem (não calcula duas vezes)
    var s1p = anoS1Proximo(ano) === ano ? s1.select(nS1, sufixo(nS1, '_prox'))
                                        : stackS1(aoi, anoS1Proximo(ano), '_prox');
    s = s.addBands(s1).addBands(s1p);
  }
  if (G.gpw) s = s.addBands(stackGPW(ano));
  if (G.eth) s = s.addBands(ETH);
  if (G.cci) {
    var cciOrig = CCI_ANOS.indexOf(ano) >= 0 ? stackCCI(ano, '') : vazio(NOMES_CCI);
    s = s.addBands(cciOrig).addBands(stackCCI(anoMaisProximo(CCI_ANOS, ano), '_prox'));
  }
  return selecionarOuVazio(s, NOMES_COV).toFloat();
}

// Sem dado -> -999, com o mesmo conjunto de colunas em todos os anos
function preencherNoData(fc) {
  var nomes = ee.List(NOMES_COV);
  return fc.map(function (f) {
    var vals = nomes.map(function (n) {
      var v = f.get(n);
      return ee.Algorithms.If(ee.Algorithms.IsEqual(v, null), PARAM.noData, v);
    });
    return f.set(ee.Dictionary.fromLists(nomes, vals));
  });
}

// 30 m: tudo no ponto
function extrairPontos(fc, stack) {
  if (!PARAM.extrairCovariaveis) return fc;
  return preencherNoData(reduzir(stack, fc, ee.Reducer.first()));
}

// 100 m: média no quadrado (moda para geomorph_class); o -999 é posto depois das variáveis de janela
function extrairPoligonos(fc, stack) {
  if (!PARAM.extrairCovariaveis) return fc;
  var cont = NOMES_PIX.filter(function (n) { return n !== 'geomorph_class'; });
  var comMedia = reduzir(stack.select(cont), fc, ee.Reducer.mean());
  if (NOMES_PIX.indexOf('geomorph_class') < 0) return comMedia;
  return reduzir(stack.select('geomorph_class'), comMedia, ee.Reducer.mode().setOutputs(['geomorph_class']));
}


// =====================================================================
// IFN v3_1 — subunidades da MA e do Pampa
// =====================================================================
var subsRaw = ee.FeatureCollection(PARAM.ifnSubunidades);
print('IFN | subunidades (asset):', subsRaw.size());
print('IFN | UAs por bioma (asset inteiro):', subsRaw.distinct('ua').aggregate_histogram(PARAM.campoBioma));

var subs = subsRaw.filter(ee.Filter.notNull(['ano']))
  .filter(ee.Filter.inList(PARAM.campoBioma, PARAM.biomasIFN));
print('IFN | UAs selecionadas, por ano de coleta:', subs.distinct('ua').aggregate_histogram('ano'));

function subsDoAno(ano) { return subs.filter(ee.Filter.eq('ano', ano)); }


// ---------------------------------------------------------------------
// Amostras de UM ano de coleta
// ---------------------------------------------------------------------
function resumoVeg(subsUA) {
  var comDado = subsUA.filter(ee.Filter.notNull(['frac_veg_sub']));
  var chaves = comDado.aggregate_array('subunid').map(function (n) {
    return ee.String('frac_veg_S').cat(ee.Number(n).format('%d'));
  });
  return ee.Dictionary.fromLists(chaves, comDado.aggregate_array('frac_veg_sub')).combine({
    frac_veg_parcela: comDado.aggregate_mean('frac_veg_sub'),
    frac_veg_min: comDado.aggregate_min('frac_veg_sub')
  });
}

// Colunas de controle do ano (calculadas no cliente)
function controleAno(ano) {
  var palOrig = PALSAR_ANOS.indexOf(ano) >= 0 ? 1 : 0;
  var c = {
    hls_s30: ano >= PARAM.s30Completo ? 1 : 0,
    palsar_orig: palOrig,
    palsar_ano_prox: anoPalsarProximo(ano),
    cov_orig_ok: (ano >= PARAM.hlsInicio && palOrig) ? 1 : 0
  };
  if (G.s1) {
    c.s1_orig = ano >= PARAM.s1Inicio ? 1 : 0;
    c.s1_ano_prox = anoS1Proximo(ano);
  }
  if (G.cci) {
    c.cci_orig = CCI_ANOS.indexOf(ano) >= 0 ? 1 : 0;
    c.cci_ano_prox = anoMaisProximo(CCI_ANOS, ano);
  }
  return c;
}

function amostrasDoAno(subsAno, ano, aoi) {
  var mbAno = mb.select('classification_' + ano).rename('mb_classe');
  var veg = mbAno.remap(PARAM.classesVegetacao, PARAM.classesVegetacao.map(function () { return 1; }), 0)
    .rename('veg');
  var stack = stackAno(ano, aoi);
  var ctrl = controleAno(ano);

  var sub = reduzir(veg, subsAno, ee.Reducer.mean().setOutputs(['frac_veg_sub']));

  var porUA = ee.Join.saveAll({matchesKey: 'subs'}).apply({
    primary: sub.distinct('ua').select(['ua']),
    secondary: sub,
    condition: ee.Filter.equals({leftField: 'ua', rightField: 'ua'})
  });
  var vegUA = porUA.map(function (u) {
    return ee.Feature(null, resumoVeg(ee.FeatureCollection(ee.List(u.get('subs'))))).set('ua', u.get('ua'));
  });

  // ---- 30 m: ponto no centro da subunidade ----
  var p30 = ee.Join.saveFirst({matchKey: 'veg_ua'}).apply({
    primary: sub, secondary: vegUA,
    condition: ee.Filter.equals({leftField: 'ua', rightField: 'ua'})
  }).map(function (f) {
    var lon = f.get('lon_cent'), lat = f.get('lat_cent');
    return f.setGeometry(ee.Geometry.Point([lon, lat]))
      .copyProperties(ee.Feature(f.get('veg_ua')), ['frac_veg_parcela', 'frac_veg_min'])
      .set('veg_ua', null)
      .set({
        id_amostra: f.get('id_sub'),
        agb_Mg_ha: f.get(PARAM.campoAGB),
        lon: lon, lat: lat,
        metodologia: '30m_subunidade', escala_m: 30
      }).set(ctrl);
  });
  p30 = extrairPontos(classePonto(mbAno, p30), stack);

  // ---- 100 m: centro da cruz, média das subunidades, covariáveis no quadrado ----
  var c100 = porUA.map(function (u) {
    var s = ee.FeatureCollection(ee.List(u.get('subs')));
    var f1 = ee.Feature(s.first());
    var lon = f1.get('lon_pc'), lat = f1.get('lat_pc');
    return ee.Feature(ee.Geometry.Point([lon, lat]), {
      id_amostra: ee.String(u.get('ua')).cat('_C'),
      ua: u.get('ua'), uf: f1.get('uf'), bioma: f1.get('bioma'), ano: f1.get('ano'),
      coord_prec: f1.get('coord_prec'),
      n_sub: s.size(),
      agb_Mg_ha: s.aggregate_mean(PARAM.campoAGB),
      agb_Mg_ha_sd: s.aggregate_total_sd(PARAM.campoAGB),
      agb_Mg_ha_min: s.aggregate_min(PARAM.campoAGB),
      agb_Mg_ha_max: s.aggregate_max(PARAM.campoAGB),
      n_ind: s.aggregate_sum('n_ind'),
      n_sub_com_arv: s.aggregate_sum('tem_arv'),
      lon: lon, lat: lat,
      metodologia: '100m_parcela', escala_m: 100
    }).set(resumoVeg(s)).set(ctrl);
  });
  var q100 = c100.map(function (f) {
    return f.setGeometry(f.geometry().buffer(PARAM.ladoParcela / 2, 1).bounds(1));
  });
  q100 = extrairPoligonos(classePoligono(mbAno, q100), stack);
  var p100 = q100.map(function (f) {
    return f.setGeometry(ee.Geometry.Point([f.get('lon'), f.get('lat')]));
  });
  if (PARAM.extrairCovariaveis) {
    if (NOMES_JAN.length) p100 = reduzir(stack.select(NOMES_JAN), p100, ee.Reducer.first());
    p100 = preencherNoData(p100);
  }

  return {p30: p30, p100: p100};
}

// =====================================================================
// MAPA
// =====================================================================
Map.setCenter(-47, -22, 5);
Map.addLayer(ee.FeatureCollection(PARAM.ifnCentros), {color: 'yellow'}, 'IFN centros (asset)');


// =====================================================================
// EXPORTAÇÃO
// =====================================================================
function exportar(fc, nome) {
  Export.table.toAsset({collection: fc, description: nome, assetId: PARAM.pastaAsset + PARAM.subpasta + '/' + nome,
                        overwrite: PARAM.sobrescrever});
  if (PARAM.exportarDrive) {
    Export.table.toDrive({collection: fc, description: nome + '_drive', folder: PARAM.pastaDrive,
                          fileNamePrefix: nome, fileFormat: 'CSV'});
  }
}

print('Levantando anos de coleta... (as tarefas aparecem em seguida)');
subs.aggregate_array('ano').distinct().sort().evaluate(function (anos, erro) {
  if (erro) { print('Erro ao levantar os anos:', erro); return; }
  if (PARAM.anosExportar.length) {
    anos = anos.filter(function (a) { return PARAM.anosExportar.indexOf(a) >= 0; });
  }
  anos.forEach(function (ano) { print('Controle do ano ' + ano + ':', controleAno(ano)); });

  if (PARAM.conferir && anos.length) {
    print('Exemplo 30 m (' + anos[0] + '):', amostrasDoAno(subsDoAno(anos[0]).limit(8), anos[0], aoiLeste).p30.limit(1));
  }

  anos.forEach(function (ano) {
    var r = amostrasDoAno(subsDoAno(ano), ano, aoiLeste);
    var nm = SO_NOVAS ? PARAM.nomesExtra : PARAM.nomes;
    if (PARAM.exportar30) exportar(r.p30, nm.ifn30 + '_' + ano);
    if (PARAM.exportar100) exportar(r.p100, nm.ifn100 + '_' + ano);
  });
  print('Tarefas criadas (anos):', anos);
});