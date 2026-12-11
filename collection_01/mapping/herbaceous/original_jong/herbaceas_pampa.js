
//Calculo da biomassa aérea para vegetação campestre natural do bioma pampa
//https://doi.org/10.13140/RG.2.2.27192.30723
//eliana.fonseca@ufrgs.br

Map.setCenter(-53.5953, -30.5429, 12);

// =====================================================================
// ESTAÇÃO E ANO
//   estacao = 'quente' -> outubro a março (cruza 2 anos)
//   estacao = 'fria'   -> abril a setembro
// =====================================================================
var estacao   = 'quente';
var anoInicio = 2024;

var dataIni, dataFim;
if (estacao === 'quente') {
  dataIni = anoInicio + '-10-01';
  dataFim = (anoInicio + 1) + '-04-01';
} else {
  dataIni = anoInicio + '-04-01;
  dataFim = anoInicio + '-10-01';
}
var anoMascara = (estacao === 'quente') ? (anoInicio + 1) : anoInicio;
print('Período:', dataIni, 'até', dataFim, '| máscara: classification_' + anoMascara);

// =====================================================================
// MÁSCARA DE CAMPO DO PAMPA
// =====================================================================
var biomas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old')
  .filterMetadata('Bioma', 'equals', 'Pampa');

var bioma_raster = ee.Image().uint32().paint({
  featureCollection: biomas,
  color: 'CD_Bioma'
}).rename('Bioma');

var dirCol = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3';
var colecao_In = ee.Image(dirCol)
  .updateMask(bioma_raster)
  .select('classification_' + anoMascara);

// 12 (formação campestre) e 50 (restinga herbácea)
var campo_Pampa = colecao_In.eq(12).or(colecao_In.eq(50)).selfMask();

// =====================================================================
// FUNÇÕES COMUNS
// =====================================================================
var aoi   = biomas.geometry();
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

// Preparo TM / ETM+ (L5, L7): máscara + escala + nomes padrão (já é ETM+)
function prep_tm_etm(image) {
  image = mascara_nuvem(image);
  var refl = image.select(['SR_B1','SR_B2','SR_B3','SR_B4','SR_B5','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2);
  return refl.copyProperties(image, image.propertyNames());
}

// Preparo OLI (L8, L9): máscara + escala + harmonização OLI->ETM+ + nomes padrão
function prep_oli(image) {
  image = mascara_nuvem(image);
  var refl = image.select(['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2);
  var etm = refl.subtract(itcps).divide(slopes);   // OLI -> ETM+
  return etm.copyProperties(image, image.propertyNames());
}

// Filtro comum (área do Pampa, estação, < 80% nuvem)
function filtra(col) {
  return col.filterBounds(aoi).filterDate(dataIni, dataFim)
            .filter(ee.Filter.lt('CLOUD_COVER', 80));
}

// =====================================================================
// CADA COLEÇÃO PROCESSADA SEPARADAMENTE
// =====================================================================
var l5 = filtra(ee.ImageCollection('LANDSAT/LT05/C02/T1_L2')).map(prep_tm_etm);
var l7 = filtra(ee.ImageCollection('LANDSAT/LE07/C02/T1_L2')).map(prep_tm_etm);
var l8 = filtra(ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')).map(prep_oli);
var l9 = filtra(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')).map(prep_oli);

print('Nº de cenas por sensor:', 'L5', l5.size(), 'L7', l7.size(), 'L8', l8.size(), 'L9', l9.size());

// =====================================================================
// COLEÇÃO ÚNICA HARMONIZADA
// =====================================================================
var col_tese = l5.merge(l7).merge(l8).merge(l9);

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
//  .clamp(0, 4000)
  .rename('biomassa');
  return image.addBands(biomassa)
              .copyProperties(image, image.propertyNames());
}
col_tese = col_tese.map(add_biomassa);

// Recorta a biomassa ao campo do Pampa
col_tese = col_tese.map(function(image) {
  var biomassa_campo = image.select('biomassa')
    .updateMask(campo_Pampa)
    .rename('biomassa_campo');
  return image.addBands(biomassa_campo);
});

// =====================================================================
// IMAGEM DE MÁXIMO DA ESTAÇÃO - BIOMASSA
// =====================================================================
var biomassa_max = col_tese.select('biomassa_campo').max();

var biomassaVis = {
  min: 400,
  max: 1800,
  palette: ['ffffcc', 'f7e77a', 'e5d21e', 'c4d92e', '9bcb3c', '6cba3d', '41ab5d', '238443', '005a32']
};


//Map.addLayer(biomassa_max, biomassaVis, 'Biomassa máxima - ' + estacao + ' ' + anoInicio);

// =====================================================================
// ESTOQUE DE CARBONO - MÁXIMO DA ESTAÇÃO
//   C = biomassa (kg MS/ha) × 0,47 / 1000  →  Mg C/ha (t C/ha)
// conforme ipcc
// =====================================================================
var fatorCarbono = 0.47;

var carbono_max = biomassa_max.multiply(fatorCarbono).divide(1000).rename('carbono_campo');   // Mg C/ha

var carbonoVis = {
  min: biomassaVis.min * fatorCarbono / 1000,   // 0.2
  max: biomassaVis.max * fatorCarbono / 1000,   // 0.9
  palette: ['ffffcc', 'f7e77a', 'e5d21e', 'c4d92e', '9bcb3c', '6cba3d', '41ab5d', '238443', '005a32']
};

Map.addLayer(carbono_max, carbonoVis, 'Carbono máximo - ' + estacao + ' ' + anoInicio);

// =====================================================================
// LEGENDA - BIOMASSA E CARBONO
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

//Map.add(barraLegenda('Biomassa (KgMS/ha)', biomassaVis, '', 'bottom-right'));
Map.add(barraLegenda('Carbono (Mg C/ha)', carbonoVis, '', 'bottom-left'));

// =====================================================================
// EXPORTAÇÃO - MAPA DE CARBONO COMO ASSET
//   Ajuste 'pastaAsset' para uma pasta sua no GEE antes de rodar.
//   Depois clique em "Run" na aba Tasks.
// =====================================================================
var pastaAsset = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/Pampa';   // <-- ALTERAR

//https://code.earthengine.google.com/?asset=projects/mapbiomas-brazil/assets/CARBON/MAPPING/Pampa

var nomeAsset = 'pampa_carbono_max_' + estacao + '_' + anoInicio;

var carbono_export = carbono_max
  .toFloat()
  .set({
    'estacao':           estacao,
    'ano_inicio':        anoInicio,
    'data_ini':          dataIni,
    'data_fim':          dataFim,
    'mascara_mapbiomas': 'col11 classification_' + anoMascara + ' (classes 12 e 50)',
    'fator_carbono':     fatorCarbono,
    'unidade':           'Mg C/ha',
    'system:time_start': ee.Date(dataIni).millis(),
    'system:time_end':   ee.Date(dataFim).millis()
  });

Export.image.toAsset({
  image:           carbono_export,
  description:     nomeAsset,
  assetId:         pastaAsset + '/' + nomeAsset,
  region:          aoi.bounds(),
  scale:           30,
  crs:             'EPSG:4326',
  maxPixels:       1e13,
  pyramidingPolicy: {'.default': 'mean'}
});

