// =====================================================================
// GT Carbono — Amostras do IFN (base v3_1) com covariáveis NO ANO DE COLETA
// UAs da Mata Atlântica + Pampa (campo "bioma" do próprio IFN)
//
// Cada UA recebe as covariáveis do ano em que foi medida (campo "ano", 2013–2024 na MA).
// Tudo sai num export só, para testar depois filtrando as linhas:
//   Teste 1 (covariáveis atuais): use só as linhas com cov_orig_ok = 1
//            (ou descarte as linhas com -999 nas covariáveis originais)
//   Teste 2 (substitutas): use todas as linhas e as colunas *_L30 / *_prox / *_fix
//            no lugar das originais
//
// Covariáveis originais (nomes de antes):
//   HLS L30 + S30 (27), PALSAR SAR_EPOCH do ano (4), HAND (2), ERA5-Land (5),
//   MapBiomas Solo (3), bandas do mosaico Landsat MA
// Substitutas (para todas as amostras):
//   <índice>_<estat>_L30      HLS só Landsat 8/9 (L30), sem o Sentinel-2 (S30 só existe a partir de
//                             nov/2015, então antes de 2016 a composição original muda de sensor)
//   <banda>_prox              PALSAR do ano disponível mais próximo do ano de coleta
//                             (2013–2014 -> 2015; depois do último mosaico -> o último)
//   <banda>_fix               PALSAR fixo: mediana de PARAM.palsarFixo para todas as amostras
// HAND, ERA5, Solo e mosaico existem em todos os anos de coleta (2013+): sem substituta.
// Relevo (novo, estático, entra nos dois testes):
//   aspect_sin (leste +1 / oeste -1) e aspect_cos (norte +1 / sul -1): orientação da vertente
//   do Copernicus GLO-30 suavizado. Seno e cosseno porque o ângulo é circular (359° ≈ 1°).
//   curv_3, curv_9: curvatura (laplaciano, 1/100 m) do DEM suavizado em janela de 3 e 9 px
//                   (~90 e ~270 m). Positivo = côncavo (fundo de vale), negativo = convexo (topo)
//   tpi_3, tpi_9:   TPI = altitude - média num raio de 3 e 9 px (janelas de ~210 e ~570 m), em m.
//                   Positivo = topo/crista, negativo = vale
// Covariável sem dado no local ou no ano -> -999 (PARAM.noData).
//
// Colunas de controle (para filtrar o espaço amostral):
//   ano, hls_s30 (1 = ano >= 2016, composição original com S30 no ano todo),
//   palsar_orig (1 = existe PALSAR no ano de coleta), palsar_ano_prox (ano usado no *_prox),
//   cov_orig_ok (1 = ano >= 2013 e PALSAR no ano: todas as originais existem),
//   coord_prec ('precisa' / 'arredondada 0,01 grau': ~1 km de erro, BA/PI/SE)
//
// Saídas (SAMPLES/points_ifn), um asset por ANO DE COLETA:
//   IFN_030m_v2_AAAA  ponto no centro de cada subunidade (lon_cent, lat_cent): valor do pixel
//   IFN_100m_v2_AAAA  ponto no centro da cruz (lon_pc, lat_pc); covariáveis = média no
//                     quadrado de 100 x 100 m (geomorph_class: moda)
// Quais UAs entram: campo "bioma" do IFN em PARAM.biomasIFN (filtro por atributo, sem geometria).
// Vegetação (MapBiomas do ANO DE COLETA, classes PARAM.classesVegetacao):
//   30 m : frac_veg_sub + frac_veg_parcela, frac_veg_min
//   100 m: frac_veg_S1..S4, frac_veg_parcela, frac_veg_min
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
  biomasIFN: ['Mata Atlântica', 'Pampa'],   // confira a grafia no print "UAs por bioma" do Console

  // ---- MapBiomas ----
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',

  // ---- Covariáveis ----
  extrairCovariaveis: true,
  mosaicoBandas: ['shade', 'gvs', 'ndfi', 'sefi', 'wefi', 'fns'],
  anoRefMosaico: 2018,             // ano usado só para descobrir os nomes das bandas do mosaico
  soloBase: 'projects/mapbiomas-public/assets/brazil/soil/collection3/',
  incluirSolo: true,
  dem: 'COPERNICUS/DEM/GLO30',     // DEM de 30 m para o aspect
  demSuavizar: 1,                  // raio (pixels) da média antes do aspect e do TPI: 1 = janela 3x3
  relevoEscalas: [3, 9],           // curvatura: janela de suavização (px); TPI: raio (px)
  palsar: 'JAXA/ALOS/PALSAR/YEARLY/SAR_EPOCH',
  palsarFixo: [2015, 2016, 2017],  // anos da mediana do PALSAR fixo (*_fix)
  hlsInicio: 2013,                 // L30 começa em abr/2013
  s30Completo: 2016,               // primeiro ano inteiro com S30
  noData: -999,

  // ---- Exportação ----
  pastaAsset: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/SAMPLES/',
  subpasta: 'points_ifn',
  nomes: { ifn30: 'IFN_030m_v2', ifn100: 'IFN_100m_v2' },
  anosExportar: [],                // ex.: [2016, 2017]; [] = todos os anos de coleta
  sobrescrever: true,              // true = substitui o asset se ele já existir
  conferir: false,                 // true = imprime um exemplo de amostra no Console (pesa no Run)
  exportar30: true,
  exportar100: true,
  exportarDrive: false,
  pastaDrive: 'GT_Carbono'
};


// ---------------------------------------------------------------------
// MAPBIOMAS
// ---------------------------------------------------------------------
var mb = ee.Image(PARAM.mapbiomas);
var mbProj = mb.projection().getInfo();   // grade nativa (30 m): usada em todas as extrações

// Caixa do leste do Brasil (MA + Pampa): só para filtrar as coleções de imagens (filterBounds).
// As covariáveis são calculadas apenas nos pontos/quadrados, então não há clip.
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


// =====================================================================
// COVARIÁVEIS
// =====================================================================

// ---- HLS ----
var IDX = ['NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI'];
var IDX_SECA = ['NDVI', 'EVI', 'NDMI'];
var BAND_L = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'Fmask'];
var BAND_S = ['B2', 'B3', 'B4', 'B8A', 'B11', 'B12', 'Fmask'];
var BAND_N = ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', 'Fmask'];
var NOMES_HLS = [].concat(sufixo(IDX, '_p10'), sufixo(IDX, '_p50'), sufixo(IDX, '_p90'),
                          sufixo(IDX, '_amp'), sufixo(IDX_SECA, '_seca'));

function hlsMask(img) {
  var qa = img.select('Fmask');
  var ok = qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 2).eq(0)).and(qa.bitwiseAnd(1 << 3).eq(0));
  return img.updateMask(ok).copyProperties(img, ['system:time_start']);
}

function hlsIndices(img) {
  var b = {Blue: img.select('Blue'), Red: img.select('Red'), NIR: img.select('NIR'), SWIR1: img.select('SWIR1')};
  return img.addBands([
    img.normalizedDifference(['NIR', 'Red']).rename('NDVI'),
    img.expression('2.5 * ((NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1))', b).rename('EVI'),
    img.normalizedDifference(['NIR', 'SWIR1']).rename('NDMI'),
    img.expression('1.0 / ((0.1 - Red) ** 2 + (0.06 - NIR) ** 2)', b).rename('BAI'),
    img.expression('1.5 * (NIR - Red) / (NIR + Red + 0.5)', b).rename('SAVI'),
    img.expression('(SWIR1 + Red - NIR - Blue) / (SWIR1 + Red + NIR + Blue)', b).rename('BSI')
  ]);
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

// comS30 = true: composição original (L30 + S30); false: só L30. Ano sem imagem -> vazio
function stackHLS(aoi, ano, comS30, suf) {
  var col = hlsColecao(aoi, ano + '-01-01', (ano + 1) + '-01-01', comS30).select(IDX);
  var seca = hlsColecao(aoi, ano + '-07-01', ano + '-10-01', comS30).select(IDX_SECA);
  var anual = ee.Image(ee.Algorithms.If(col.size().gt(0), (function () {
    var p = col.reduce(ee.Reducer.percentile([10, 50, 90]));
    var p10 = p.select(sufixo(IDX, '_p10'));
    var p90 = p.select(sufixo(IDX, '_p90'));
    return ee.Image.cat([p10, p.select(sufixo(IDX, '_p50')), p90,
                         p90.subtract(p10).rename(sufixo(IDX, '_amp'))]);
  })(), vazio([].concat(sufixo(IDX, '_p10'), sufixo(IDX, '_p50'), sufixo(IDX, '_p90'), sufixo(IDX, '_amp')))));
  var sec = ee.Image(ee.Algorithms.If(seca.size().gt(0),
    seca.median().rename(sufixo(IDX_SECA, '_seca')), vazio(sufixo(IDX_SECA, '_seca'))));
  return anual.addBands(sec).rename(sufixo(NOMES_HLS, suf));
}

// ---- ALOS PALSAR ----
var NOMES_PAL = ['HH_db', 'HV_db', 'HV_HH_ratio', 'RVI'];
var palCol = ee.ImageCollection(PARAM.palsar)
  .filterBounds(ee.Geometry.Rectangle([-58.5, -34.5, -34.5, -3.0]));   // leste do Brasil (MA + Pampa)
var PALSAR_ANOS = palCol.aggregate_array('system:time_start')
  .map(function (t) { return ee.Date(t).get('year'); }).distinct().sort().getInfo();
print('PALSAR | anos disponíveis:', PALSAR_ANOS);

function anoPalsarProximo(ano) {
  var melhor = PALSAR_ANOS[0];
  PALSAR_ANOS.forEach(function (a) { if (Math.abs(a - ano) < Math.abs(melhor - ano)) melhor = a; });
  return melhor;
}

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

// ---- HAND ----
function stackHAND() {
  var h = ee.ImageCollection('users/gena/global-hand/hand-100').mosaic().rename('HAND_m');
  var cl = ee.Image(0).where(h.lt(5), 1).where(h.gte(5).and(h.lt(15)), 2)
    .where(h.gte(15).and(h.lt(45)), 3).where(h.gte(45), 4).rename('geomorph_class');
  return h.addBands(cl);
}

// ---- Relevo: aspect, curvatura e TPI (Copernicus GLO-30) ----
// O GLO-30 é modelo de superfície: em floresta a 30 m ele pega a textura do dossel.
// Por isso tudo é calculado sobre o DEM suavizado.
var NOMES_REL = ['aspect_sin', 'aspect_cos']
  .concat(PARAM.relevoEscalas.map(function (k) { return 'curv_' + k; }))
  .concat(PARAM.relevoEscalas.map(function (k) { return 'tpi_' + k; }));
function stackRelevo() {
  var col = ee.ImageCollection(PARAM.dem).select('DEM');
  var proj = col.first().projection();
  var dem = col.mosaic().setDefaultProjection(proj);
  var demS = PARAM.demSuavizar > 0 ? dem.focal_mean(PARAM.demSuavizar, 'square', 'pixels') : dem;

  // aspect em seno/cosseno
  var asp = ee.Terrain.aspect(demS).multiply(Math.PI / 180);
  var bandas = [asp.sin().rename('aspect_sin'), asp.cos().rename('aspect_cos')];

  // curvatura: laplaciano 3x3 (vizinhança de 8) do DEM suavizado na janela k
  // lap ≈ soma(vizinhos - centro) / (3 h²), h ≈ 30 m; x100 -> 1/100 m
  var lap = ee.Kernel.laplacian8(1, false);
  var h = 30;
  PARAM.relevoEscalas.forEach(function (k) {
    var dk = k > 1 ? dem.focal_mean((k - 1) / 2, 'square', 'pixels') : dem;
    bandas.push(dk.convolve(lap).divide(3 * h * h).multiply(100).rename('curv_' + k));
  });

  // TPI: altitude (suavizada 3x3) menos a média no círculo de raio k
  PARAM.relevoEscalas.forEach(function (k) {
    bandas.push(demS.subtract(dem.focal_mean(k, 'circle', 'pixels')).rename('tpi_' + k));
  });
  return ee.Image.cat(bandas);
}
var RELEVO = stackRelevo();      // estático: calculado uma vez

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
    // pedregosidade: uma imagem por profundidade, banda única "soil_depth_stoniness"
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_50_v2')
      .select('soil_depth_stoniness').rename('stoniness50_cm'),
    ee.Image(PARAM.soloBase + SOLO.pedreg + '/soil_depth_stoniness_90_v2')
      .select('soil_depth_stoniness').rename('stoniness90_cm')
  ]);
}

// ---- Mosaico Landsat da Mata Atlântica ----
var cloudMos = require('users/yasmingelli-arcplan/MapBiomas_LANDSATcol11_MA:Mata_Atlantica_LANDSAT/passo00/00-01_Mosaicos_mensais_do_Google_v3');
var CACHE_MOS = {};                // um mosaico por ano, reaproveitado por todas as regiões
function stackMosaico(ano) {
  if (CACHE_MOS[ano]) return CACHE_MOS[ano];
  var m = cloudMos.getMosaic(ano, areaMA);
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  CACHE_MOS[ano] = img.select('.*(' + PARAM.mosaicoBandas.join('|') + ').*');
  return CACHE_MOS[ano];
}
// Nomes das bandas: não dependem da área, então pergunta com um retângulo pequeno
// (com a área inteira o getInfo estoura a memória do Code Editor)
var NOMES_MOS = (function () {
  var m = cloudMos.getMosaic(PARAM.anoRefMosaico, ee.Geometry.Rectangle([-47.1, -22.1, -47.0, -22.0]));
  var img = (m instanceof ee.ImageCollection) ? ee.ImageCollection(m).median() : ee.Image(m);
  return img.select('.*(' + PARAM.mosaicoBandas.join('|') + ').*').bandNames().getInfo();
})();

// ---- Lista fixa de covariáveis (mesma ordem e mesmo conjunto em todos os anos) ----
var NOMES_ORIG = [].concat(NOMES_HLS, NOMES_PAL, ['HAND_m', 'geomorph_class'], NOMES_REL,
  ['CWD_current', 'CWD_clim', 'CWD_3yr', 'Tmean_C', 'Prec_mm'],
  PARAM.incluirSolo ? ['SOC_0_30_tha', 'stoniness50_cm', 'stoniness90_cm'] : [], NOMES_MOS);
var NOMES_SUBST = [].concat(sufixo(NOMES_HLS, '_L30'), sufixo(NOMES_PAL, '_prox'), sufixo(NOMES_PAL, '_fix'));
var NOMES_COV = NOMES_ORIG.concat(NOMES_SUBST);
print('Covariáveis | originais (' + NOMES_ORIG.length + '):', NOMES_ORIG);
print('Covariáveis | substitutas (' + NOMES_SUBST.length + '):', NOMES_SUBST);

// Stack de um ano de coleta
function stackAno(ano, aoi) {
  var s = stackHLS(aoi, ano, true, '')
    .addBands(stackHLS(aoi, ano, false, '_L30'))
    .addBands(stackPALSAR(aoi, [ano], ''))
    .addBands(stackPALSAR(aoi, [anoPalsarProximo(ano)], '_prox'))
    .addBands(stackPALSAR(aoi, PARAM.palsarFixo, '_fix'))
    .addBands(stackHAND())
    .addBands(RELEVO)
    .addBands(stackERA5(aoi, ano));
  if (PARAM.incluirSolo) s = s.addBands(stackSolo(ano));
  s = s.addBands(stackMosaico(ano));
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

function extrairPontos(fc, stack) {
  if (!PARAM.extrairCovariaveis) return fc;
  return preencherNoData(reduzir(stack, fc, ee.Reducer.first()));
}

function extrairPoligonos(fc, stack) {
  if (!PARAM.extrairCovariaveis) return fc;
  var cont = NOMES_COV.filter(function (n) { return n !== 'geomorph_class'; });
  var comMedia = reduzir(stack.select(cont), fc, ee.Reducer.mean());
  var comModa = reduzir(stack.select('geomorph_class'), comMedia,
                        ee.Reducer.mode().setOutputs(['geomorph_class']));
  return preencherNoData(comModa);
}


// =====================================================================
// IFN v3_1 — subunidades da MA e do Pampa
// =====================================================================
var subsRaw = ee.FeatureCollection(PARAM.ifnSubunidades);
print('IFN | subunidades (asset):', subsRaw.size());
print('IFN | exemplo de subunidade:', subsRaw.first());
print('IFN | exemplo do asset de centros (referência):', ee.FeatureCollection(PARAM.ifnCentros).first());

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
  return {
    hls_s30: ano >= PARAM.s30Completo ? 1 : 0,
    palsar_orig: palOrig,
    palsar_ano_prox: anoPalsarProximo(ano),
    cov_orig_ok: (ano >= PARAM.hlsInicio && palOrig) ? 1 : 0
  };
}

function amostrasDoAno(subsAno, ano, aoi) {
  var mbAno = mb.select('classification_' + ano).rename('mb_classe');
  var veg = mbAno.remap(PARAM.classesVegetacao, PARAM.classesVegetacao.map(function () { return 1; }), 0)
    .rename('veg');
  var stack = stackAno(ano, aoi);
  var ctrl = controleAno(ano);

  // fração de vegetação de cada subunidade (MapBiomas do ano de coleta)
  var sub = reduzir(veg, subsAno, ee.Reducer.mean().setOutputs(['frac_veg_sub']));

  // agrupa por UA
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
    // mantém todos os atributos da subunidade (campos vazios no IFN, ex. dap_max, ficam de fora)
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

  return {p30: p30, p100: p100};
}

// =====================================================================
// MAPA
// =====================================================================
Map.setCenter(-47, -22, 5);
// Só visualização: o asset de centros cru (leve)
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

// Só a lista de anos (filtro por atributo, leve); as tarefas são criadas quando ela volta.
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
    if (PARAM.exportar30) exportar(r.p30, PARAM.nomes.ifn30 + '_' + ano);
    if (PARAM.exportar100) exportar(r.p100, PARAM.nomes.ifn100 + '_' + ano);
  });
  print('Tarefas criadas (anos):', anos);
});