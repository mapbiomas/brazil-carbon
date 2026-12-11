// =========================================================================
// Recalibração Eliana — extração MENSAL nos pontos de campo
// Reproduz o pré-processamento do original (brazil-carbon v00
// anpp_grasland_pampa.js): Landsat 5/7/8/9 C02 L2, máscara QA, OLI
// harmonizado (Roy 2016), CLOUD_COVER < 40, biomassa por CENA e média
// do mês (biomassaMensal). SEM teto, SEM clip.
//
// Por ponto (pixel-mês) exporta:
//   bio_eliana      média das biomassas por cena no mês da coleta (kg/ha)
//   red, swir1, swir2  média das reflectâncias harmonizadas do mês (para recalibrar)
//   n_cenas         nº de cenas válidas no pixel no mês
//   janela          0 = mês da coleta; 1 = usou ±1 mês (sinalizado, não misturar)
//   pureza          fração da janela 3×3 em classes 11/12/50 (filtro: ≥ 8/9)
//   pureza_c4       idem incluindo savana (4) — análise de sensibilidade
//   gsyn            rótulo "grassyn" do mapa de ecossistemas campestres (Vélez)
//   (fogo_12m: pendente — falta o ID do asset de fogo mensal)
// =========================================================================

// ---------- 1. CONFIGURAÇÃO (confira os IDs) ----------
var PONTOS  = ee.FeatureCollection('users/SEU_USUARIO/herbaceas/pontos_gee_86');   // subir 01_dados/restrito/pontos_gee_86.csv (colunas uid, sitio_id, bioma, ano, mes, lat, lon)
var GSYN    = ee.FeatureCollection('users/SEU_USUARIO/herbaceas/gsyn_major_grassy_ecosystems'); // subir o shapefile 20220601_gsyn_major_grassy_ecosystems
var CAMPO_GSYN = 'grasssyn';  // nome real da coluna no shapefile (3 s)  // rótulo indicado pelo Eduardo Vélez — confira o nome exato da coluna no asset
var COBERTURA = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection10_1/mapbiomas_brazil_collection10_1_coverage_v1');
var PASTA_DRIVE = 'herbaceas_eliana_recal';

// ---------- 2. Landsat como no original ----------
var nomes  = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2'];
var slopes = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(nomes);
var itcps  = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(nomes);
function mascara_nuvem(img) {
  var qa = img.select('QA_PIXEL');
  return img.updateMask(qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 2).eq(0))
    .and(qa.bitwiseAnd(1 << 3).eq(0)).and(qa.bitwiseAnd(1 << 4).eq(0)));
}
function prep_tm_etm(img) {
  return mascara_nuvem(img).select(['SR_B1','SR_B2','SR_B3','SR_B4','SR_B5','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2).toFloat().copyProperties(img, img.propertyNames());
}
function prep_oli(img) {
  return mascara_nuvem(img).select(['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7'], nomes)
    .multiply(0.0000275).add(-0.2).subtract(itcps).divide(slopes).toFloat()
    .copyProperties(img, img.propertyNames());
}
function add_biomassa(img) {
  var bio = img.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
    {red: img.select('red'), swir1: img.select('swir1'), swir2: img.select('swir2')}).rename('bio_eliana');
  return img.addBands(bio);
}
function landsat(geom, ini, fim) {
  function f(id) { return ee.ImageCollection(id).filterBounds(geom).filterDate(ini, fim)
                     .filter(ee.Filter.lt('CLOUD_COVER', 40)); }
  return f('LANDSAT/LT05/C02/T1_L2').map(prep_tm_etm)
    .merge(f('LANDSAT/LE07/C02/T1_L2').map(prep_tm_etm))
    .merge(f('LANDSAT/LC08/C02/T1_L2').map(prep_oli))
    .merge(f('LANDSAT/LC09/C02/T1_L2').map(prep_oli))
    .map(add_biomassa);
}

// ---------- 3. Extração por ponto ----------
var BANDAS = ['bio_eliana', 'red', 'swir1', 'swir2'];
function composto(geom, ano, mes, folga) {
  var ini = ee.Date.fromYMD(ano, mes, 1).advance(-folga, 'month');
  var fim = ee.Date.fromYMD(ano, mes, 1).advance(1 + folga, 'month');
  var col = landsat(geom, ini, fim).select(BANDAS);
  return col.mean().addBands(col.select('red').count().rename('n_cenas'));
}
function extrai(ft) {
  var g = ft.geometry();
  var ano = ee.Number(ft.get('ano')).int();
  var mes = ee.Number(ft.get('mes')).int();
  var vazio = ee.Dictionary({bio_eliana: null, red: null, swir1: null, swir2: null, n_cenas: 0});
  var r0 = composto(g, ano, mes, 0).reduceRegion(ee.Reducer.first(), g, 30);
  var r1 = composto(g, ano, mes, 1).reduceRegion(ee.Reducer.first(), g, 30);
  var usa0 = ee.Number(ee.Algorithms.If(r0.get('n_cenas'), r0.get('n_cenas'), 0)).gt(0);
  var r = ee.Dictionary(ee.Algorithms.If(usa0, r0, vazio.combine(r1, true)));

  // pureza 3×3 (ano da coleta; MapBiomas cobre 1985–2024)
  var anoMB = ano.max(1985).min(2024);
  var cls = COBERTURA.select(ee.String('classification_').cat(anoMB.format()));
  var campo = cls.eq(11).or(cls.eq(12)).or(cls.eq(50));
  var campo4 = campo.or(cls.eq(4));
  var k = ee.Kernel.square(1, 'pixels');
  var pur = campo.reduceNeighborhood(ee.Reducer.mean(), k).rename('pureza')
    .addBands(campo4.reduceNeighborhood(ee.Reducer.mean(), k).rename('pureza_c4'))
    .reduceRegion(ee.Reducer.first(), g, 30);

  // gsyn
  var poli = GSYN.filterBounds(g);
  var gs = ee.Algorithms.If(poli.size().gt(0), poli.first().get(CAMPO_GSYN), 'fora_do_mapa');

  return ft.set(r).set(pur).set({janela: ee.Algorithms.If(usa0, 0, 1), gsyn: gs});
}

var res = PONTOS.map(function (ft) {
  return extrai(ft.setGeometry(ee.Geometry.Point([ee.Number(ft.get('lon')), ee.Number(ft.get('lat'))])));
});
print('primeiros 5', res.limit(5));

Export.table.toDrive({collection: res, description: 'WS_IPAM_herbaceas_extracao_mensal_86', fileNamePrefix: 'extracao_mensal_86', folder: PASTA_DRIVE,
  fileFormat: 'CSV', selectors: ['uid','sitio_id','bioma','ano','mes','bio_eliana','red','swir1','swir2',
  'n_cenas','janela','pureza','pureza_c4','gsyn']});

// ---------- 4. Checagem antes de tudo: Bagé (tese da Eliana) ----------
// Esperado se a reprodução estiver certa: subir de out→mar
// (campo: 0,62–0,94 t/ha em out–jan; 1,84–3,0 t/ha em mar).
var bage = res.filter(ee.Filter.stringStartsWith('sitio_id', 'FONSECA_2004_TESE'));
print('Bagé — bio_eliana por mês (kg/ha)', bage.select(['sitio_id','ano','mes','bio_eliana','n_cenas','janela']));
