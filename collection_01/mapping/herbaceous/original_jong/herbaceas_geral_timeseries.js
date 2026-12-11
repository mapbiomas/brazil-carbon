//Calculo da biomassa aérea para vegetação campestre natural
//originalmente para o Pampa
//modificado para qualquer bioma
//https://doi.org/10.13140/RG.2.2.27192.30723
//eliana.fonseca@ufrgs.br

// VERSÃO EM LOTE: repete o mesmo cálculo para uma série de 10 anos
// Nada do modelo, máscaras ou coeficientes foi alterado.


// =====================================================================
// ESTAÇÃO E SÉRIE DE ANOS
//   estacao = 'quente' -> outubro a março (cruza 2 anos)
//   estacao = 'anual'   -> 12 meses do ano
// =====================================================================
var estacao   = 'QUENTE';
// quente, ou umida, ou anual
//serve apenas para identificação

// Série de 10 anos (anoInicio de cada safra)
var anoPrimeiro = 2016;
var anoUltimo   = 2025;

//meses
// pode ser de 1 a 12, no ano ou de 10 a 3, entre anos
var mesInicial = 10;
var mesFinal   = 3;

// Bioma          | Estação de crescimento
// ---------------|------------------------
// Amazônia       | out – abr
// Cerrado        | out – abr
// Mata Atlântica | out – mar
// Caatinga       | fev – abr
// Pampa          | set – mar
// Pantanal       | out – mar

function pad2(n) { return n < 10 ? '0' + n : '' + n; }


// =====================================================================
// ESCOLHA DO BIOMA
//   Opções: 'Pampa', 'Cerrado', 'Caatinga',
//           'Mata Atlântica', 'Amazônia', 'Pantanal'
// =====================================================================


var nomeBioma = 'Mata Atlântica';


var biomas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old')
  .filterMetadata('Bioma', 'equals', nomeBioma);

var bioma_raster = ee.Image().uint32().paint({
  featureCollection: biomas,
  color: 'CD_Bioma'
}).rename('Bioma');

var aoi = biomas.geometry();
Map.centerObject(biomas, 7);


// =====================================================================
// FUNÇÕES COMUNS
// =====================================================================

var nomes = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2'];

// Coeficientes Roy et al. (2016) invertidos: OLI -> ETM+
var slopes = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(nomes);
var itcps  = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(nomes);

// Máscara de nuvem / cirrus / sombra (QA_PIXEL, igual p/ TM, ETM+ e OLI)
function mascara_nuvem(image) {
  var qa = image.select('QA_PIXEL');
  var mask = qa.bitwiseAnd(1 << 1).eq(0)   // nuvem dilatada
    .and(qa.bitwiseAnd(1 << 2).eq(0))       // cirrus
    .and(qa.bitwiseAnd(1 << 3).eq(0))       // nuvem
    .and(qa.bitwiseAnd(1 << 4).eq(0));      // sombra de nuvem
  return image.updateMask(mask);
}

// Harmoniza TM / ETM+ (L5, L7): máscara nuvens + escala + nomes padrão (já é ETM+)
function prep_tm_etm(image) {
  image = mascara_nuvem(image);
  var refl = image.select(['SR_B1','SR_B2','SR_B3','SR_B4','SR_B5','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2);
  return refl.copyProperties(image, image.propertyNames());
}

// Harmoniza OLI (L8, L9): máscara nuvens + escala + harmonização OLI->ETM+ + nomes padrão
function prep_oli(image) {
  image = mascara_nuvem(image);
  var refl = image.select(['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2);
  var etm = refl.subtract(itcps).divide(slopes);   // OLI -> ETM+
  return etm.copyProperties(image, image.propertyNames());
}

// =====================================================================
// CÁLCULO DA BIOMASSA (modelo log-linear em SR, bandas com nome padrão)
// =====================================================================
function add_biomassa(image) {
  var biomassa = image.expression(
    'exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
    {
      'red':   image.select('red'),
      'swir1': image.select('swir1'),
      'swir2': image.select('swir2')
    }
  )
 .clamp(0, 3000)
  .rename('biomassa');
  return image.addBands(biomassa)
              .copyProperties(image, image.propertyNames());
}

var fatorCarbono = 0.5;

var biomassaVis = {
  min: 400,
  max: 1800,
  palette: ['ffffcc', 'f7e77a', 'e5d21e', 'c4d92e', '9bcb3c', '6cba3d', '41ab5d', '238443', '005a32']
};

var carbonoVis = {
  min: 0.40,
  max: 1,
  palette: ['ffffcc','f7e77a','e5d21e','c4d92e','9bcb3c','6cba3d','41ab5d','238443','005a32']
};

var mapaNomeAsset = {
  'Pampa':          'Pampa',
  'Cerrado':        'Cerrado',
  'Caatinga':       'Caatinga',
  'Mata Atlântica': 'MataAtlantica',
  'Amazônia':       'Amazonia',
  'Pantanal':       'Pantanal'
};

var nome = mapaNomeAsset[nomeBioma];

var pastaAsset = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS';

var dirCol = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3';


// =====================================================================
// PROCESSAMENTO DE UM ANO (idêntico ao script original)
// =====================================================================
function processaAno(anoInicio) {

  // ---------------- Datas e ano de referência ----------------
  var anoCruz    = (mesFinal < mesInicial) ? (anoInicio + 1) : anoInicio;
  var anoMascara = anoInicio;

  var dataIni = anoInicio + '-' + pad2(mesInicial) + '-01';
  var proxMes = (mesFinal < 12) ? (mesFinal + 1) : 1;
  var proxAno = (mesFinal < 12) ? anoCruz : (anoCruz + 1);
  var dataFim = proxAno + '-' + pad2(proxMes) + '-01';

  print('Período:', dataIni, 'até', dataFim,
        '| Ano da Máscara MapBiomas: ' + anoMascara);

  // =====================================================================
  // MÁSCARA DE HERBACEAS
  //   Classe  7 — Formação Savânica
  //   Classe 11 — Campo Alagado e Área Pantanosa
  //   Classe 12 — Formação Campestre
  //   Classe 50 — Restinga Herbácea
  // =====================================================================
  var colecao_In = ee.Image(dirCol)
    .updateMask(bioma_raster)
    .select('classification_' + anoMascara);

  var MASK_herbaceas = colecao_In.eq(11).or(colecao_In.eq(12))
    .or(colecao_In.eq(50)).or(colecao_In.eq(7)).selfMask();

  // =====================================================================
  // CADA COLEÇÃO PROCESSADA SEPARADAMENTE
  // =====================================================================

  // Filtro comum (bioma, estação, < 80% nuvem)
  function filtra(col) {
    return col.filterBounds(aoi).filterDate(dataIni, dataFim)
              .filter(ee.Filter.lt('CLOUD_COVER', 80));
  }

  // Harmoniza e filtra
  var l5 = filtra(ee.ImageCollection('LANDSAT/LT05/C02/T1_L2')).map(prep_tm_etm);
  var l7 = filtra(ee.ImageCollection('LANDSAT/LE07/C02/T1_L2')).map(prep_tm_etm);
  var l8 = filtra(ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')).map(prep_oli);
  var l9 = filtra(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')).map(prep_oli);

  // =====================================================================
  // COLEÇÃO ÚNICA HARMONIZADA
  // =====================================================================
  var col_HARMONIZED = l5.merge(l7).merge(l8).merge(l9);

  col_HARMONIZED = col_HARMONIZED.map(add_biomassa);

  // Recorta a biomassa para a mascara de herbaceas
  col_HARMONIZED = col_HARMONIZED.map(function(image) {
    var biomassa_herbaceas = image.select('biomassa')
      .updateMask(MASK_herbaceas)
      .rename('biomassa_herbaceas');
    return image.addBands(biomassa_herbaceas);
  });

  // =====================================================================
  // REDUCER - BIOMASSA (REDUCER mean)
  // =====================================================================
  var biomassa_mean = col_HARMONIZED.select('biomassa_herbaceas').mean();

  // =====================================================================
  // ESTOQUE DE CARBONO
  //   C = biomassa (kg MS/ha) × 0,5 / 1000  →  Mg C/ha (t C/ha)
  // =====================================================================
  var carbono_mean = biomassa_mean.multiply(fatorCarbono).divide(1000).rename('carbono_campo');   // Mg C/ha

  Map.addLayer(carbono_mean, carbonoVis, 'Carbono mean - ' + estacao + ' ' + anoInicio, false);

  // =====================================================================
  // EXPORTAÇÃO - MAPA DE CARBONO COMO ASSET
  // =====================================================================
  var nomeAsset = nome.toLowerCase() + '_carbono_' + estacao + '_' + anoInicio;

  var carbono_export = carbono_mean
    .toFloat()
    .set({
      'bioma':             nomeBioma,
      'estacao':           estacao,
      'ano_inicio':        anoInicio,
      'data_ini':          dataIni,
      'data_fim':          dataFim,
      'mascara_mapbiomas': 'col11 classification_' + anoMascara + ' (classes 7, 11, 12 e 50)',
      'fator_carbono':     fatorCarbono,
      'unidade':           'Mg C/ha',
      'system:time_start': ee.Date(dataIni).millis(),
      'system:time_end':   ee.Date(dataFim).millis()
    });

  Export.image.toAsset({
    image:           carbono_export,
    description:     'herbaceas_' + nomeAsset,
    assetId:         pastaAsset + '/' + nomeAsset,
    region:          aoi.bounds(),
    scale:           30,
    crs:             'EPSG:4326',
    maxPixels:       1e13,
    pyramidingPolicy: {'.default': 'mean'}
  });
}


// =====================================================================
// LOOP DOS 10 ANOS
// =====================================================================
for (var ano = anoPrimeiro; ano <= anoUltimo; ano++) {
  processaAno(ano);
}


// =====================================================================
// LEGENDA - CARBONO
// =====================================================================
function barraLegenda(titulo, vis, unidade, posicao) {
  var painel = ui.Panel({style: {position: posicao, padding: '8px 12px'}});
  painel.add(ui.Label({
    value: titulo,
    style: {fontWeight: 'bold', fontSize: '14px', margin: '0 0 4px 0', padding: '0'}
  }));
  var lon = ee.Image.pixelLonLat().select('latitude');
  var gradient = lon.multiply((vis.max - vis.min) / 100.0).add(vis.min);
  var legendImage = gradient.visualize({min: vis.min, max: vis.max, palette: vis.palette});
  painel.add(ui.Panel({widgets: [ui.Label(vis.max + ' ' + unidade)]}));
  painel.add(ui.Thumbnail({
    image: legendImage,
    params: {bbox: '0,0,10,100', dimensions: '30x200'},
    style: {padding: '1px', position: 'bottom-center'}
  }));
  painel.add(ui.Panel({widgets: [ui.Label(vis.min + ' ' + unidade)]}));
  return painel;
}

Map.add(barraLegenda('Carbono (Mg C/ha)', carbonoVis, '', 'bottom-left'));
