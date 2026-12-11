// =====================================================================
// GT Carbono — Carbono final v3 = carbono do 09 (v2) + remendo da costa do 07b (pixels sem ERA5-Land)
//
// Gera 4 imagens multibanda (30 m MA, 100 m MA, 30 m Pampa, 100 m Pampa), uma banda por ano
// (agb_carbon_2013 ... agb_carbon_2025), em t C/ha, no mesmo esquema do 09:
//   - base   : IFN0xxm_<BIOMA>_v2_carbono (asset de imagem do 09, uma banda por ano)
//   - remendo: coleção IFN0xxm_<BIOMA>_v2_costa do 07b (modo 'anual': uma imagem por ano, banda agb_carbon_AAAA,
//              propriedade 'ano')
//   - final  : por banda, remendo por baixo e base por cima (os pixels não se sobrepõem; onde a base tem valor,
//              vale a base)
// Grade igual à do 07/09: 30 m na grade do MapBiomas; 100 m em EPSG:4326, escala 100.
// =====================================================================

var PARAM = {
  versaoSaida: 'v3',
  anos: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
  resolucoes: [30, 100],
  biomas: ['Mata Atlântica', 'Pampa'],
  prefixoBanda: 'agb_carbon_',
  pasta: {
    'Mata Atlântica': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/',
    'Pampa': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/'
  },
  sigla: {'Mata Atlântica': 'MA', 'Pampa': 'PAMPA'},
  exportar: true,               // false: só checagem e camadas no mapa
  anoPreview: 2020,
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3'
};

var mbProj = ee.Image(PARAM.mapbiomas).projection().getInfo();
function existe(id) { try { return !!ee.data.getAsset(id); } catch (e) { return false; } }
function resTxt(res) { return res === 30 ? '030m' : '100m'; }
function ids(res, bioma) {
  var p = PARAM.pasta[bioma] + 'IFN' + resTxt(res) + '_' + PARAM.sigla[bioma] + '_';
  return {base: p + 'v2_carbono', costa: p + 'v2_costa', saida: p + PARAM.versaoSaida + '_carbono'};
}
var BANDAS = PARAM.anos.map(function (a) { return PARAM.prefixoBanda + a; });
function vazia(b) { return ee.Image.constant(0).toFloat().updateMask(ee.Image(0)).rename(b); }


// =====================================================================
// MONTAGEM + CHECAGEM
// =====================================================================
var CONJ = [];   // {res, bioma, base, costa, final, anosCosta, regiao, id}
PARAM.resolucoes.forEach(function (res) {
  PARAM.biomas.forEach(function (bioma) {
    var id = ids(res, bioma);
    var rot = resTxt(res) + ' ' + PARAM.sigla[bioma];
    if (!existe(id.base)) { print('ATENÇÃO ' + rot + ': base do 09 não existe (pulado): ' + id.base); return; }
    var base = ee.Image(id.base);
    var bandasBase = base.bandNames().getInfo();
    var faltamBase = BANDAS.filter(function (b) { return bandasBase.indexOf(b) < 0; });

    var temCosta = existe(id.costa);
    var col = temCosta ? ee.ImageCollection(id.costa) : ee.ImageCollection([]);
    var anosCosta = temCosta ? col.aggregate_array('ano').getInfo().map(Number) : [];
    var nCosta = anosCosta.length;
    var repetidos = anosCosta.filter(function (a, i, l) { return l.indexOf(a) !== i; });
    anosCosta = anosCosta.filter(function (a, i, l) { return l.indexOf(a) === i; }).sort();
    var semCosta = PARAM.anos.filter(function (a) { return anosCosta.indexOf(a) < 0; });

    var final = ee.Image.cat(PARAM.anos.map(function (ano) {
      var b = PARAM.prefixoBanda + ano;
      var bBase = bandasBase.indexOf(b) >= 0 ? base.select(b) : vazia(b);
      if (anosCosta.indexOf(ano) < 0) return bBase.toFloat();
      var bCosta = col.filter(ee.Filter.eq('ano', ano)).select(b).mosaic();
      return ee.ImageCollection([bCosta.toFloat(), bBase.toFloat()]).mosaic().rename(b);   // base por cima
    })).set({
      resolucao: res, bioma: bioma, versao: PARAM.versaoSaida, fracao_carbono: 0.47, unidade: 't C/ha',
      fonte: '09 (v2_carbono) + 07b (v2_costa, pixels sem ERA5-Land, modelo T2_semPAL_semERA5)'
    });

    // região: caixa da base + caixa do remendo (calculada aqui, fixa na tarefa)
    var geo = base.geometry();
    if (nCosta) geo = geo.union(col.geometry(1000), 1000);
    var regiao = ee.Geometry(geo.bounds(1000).getInfo());

    print('===== ' + rot + ' =====',
          'base: ' + id.base + ' | ' + bandasBase.length + ' bandas' +
            (faltamBase.length ? ' | FALTAM: ' + faltamBase.join(', ') : ' | todas as bandas ok'),
          'remendo: ' + (temCosta ? id.costa + ' | ' + nCosta + ' imagens' : 'coleção NÃO existe'),
          'anos com remendo: ' + (anosCosta.length ? anosCosta.join(', ') : 'nenhum'),
          'anos SEM remendo: ' + (semCosta.length ? semCosta.join(', ') : 'nenhum'),
          repetidos.length ? 'ATENÇÃO, anos com mais de uma imagem de remendo (entram em mosaico): ' + repetidos.join(', ') : 'sem anos repetidos',
          'saída: ' + id.saida + (existe(id.saida) ? ' (JÁ EXISTE: não exporta)' : ''));

    // checagem do ano de preview: pixels (a 1 km) e média na área do remendo — base, remendo e final
    if (anosCosta.indexOf(PARAM.anoPreview) >= 0) {
      var b = PARAM.prefixoBanda + PARAM.anoPreview;
      var area = col.filter(ee.Filter.eq('ano', PARAM.anoPreview)).geometry(1000);
      var red = ee.Reducer.count().combine(ee.Reducer.mean(), null, true);
      var st = ee.Image.cat([
        base.select(b).rename('base'),
        col.filter(ee.Filter.eq('ano', PARAM.anoPreview)).select(b).mosaic().rename('remendo'),
        final.select(b).rename('final')
      ]).reduceRegion({reducer: red, geometry: area, scale: 1000, maxPixels: 1e9, bestEffort: true, tileScale: 4});
      print(rot + ' · ' + PARAM.anoPreview + ' na área do remendo (pixels a 1 km e média t C/ha). ' +
            'Esperado: final_count ≈ base_count + remendo_count', st);
    }

    CONJ.push({res: res, bioma: bioma, rot: rot, base: base, costa: col, final: final,
               anosCosta: anosCosta, regiao: regiao, id: id});
  });
});


// =====================================================================
// MAPA: todas as camadas (base, remendo, final) das 4 combinações, com seletor de ano
// =====================================================================
var vis = {min: 0, max: 150, palette: ['#ffffcc', '#a6d96a', '#1a9641', '#00441b', '#7b3294']};
var visRem = {min: 0, max: 150, palette: ['#fee5d9', '#fb6a4a', '#a50f15']};

function camadas(ano) {
  Map.layers().reset();
  var b = PARAM.prefixoBanda + ano;
  CONJ.forEach(function (c) {
    var ligada = c.res === 30;
    Map.addLayer(c.base.select(b), vis, c.rot + ' · base v2 (09) · ' + ano, false);
    Map.addLayer(c.costa.filter(ee.Filter.eq('ano', ano)).select(b).mosaic(), visRem,
                 c.rot + ' · remendo costa (vermelho) · ' + ano, ligada);
    Map.addLayer(c.final.select(b), vis, c.rot + ' · FINAL v3 · ' + ano, ligada);
  });
  CONJ.forEach(function (c) {
    Map.addLayer(c.costa.filter(ee.Filter.eq('ano', ano)).geometry(1000), {color: 'ff0000'},
                 c.rot + ' · área do remendo · ' + ano, false);
  });
}
var seletor = ui.Select({
  items: PARAM.anos.map(String), value: String(PARAM.anoPreview),
  onChange: function (v) { camadas(parseInt(v, 10)); }
});
Map.add(ui.Panel([ui.Label('Ano'), seletor], ui.Panel.Layout.flow('horizontal'), {position: 'top-left'}));
camadas(PARAM.anoPreview);
Map.setCenter(-48.5, -27.7, 10);   // ilha de Santa Catarina


// =====================================================================
// EXPORTAÇÃO: 4 imagens multibanda v3
// =====================================================================
var n = 0;
if (PARAM.exportar) {
  CONJ.forEach(function (c) {
    if (existe(c.id.saida)) { print('Já existe (pulada): ' + c.id.saida); return; }
    var cfg = {
      image: c.final, description: 'IFN' + resTxt(c.res) + '_' + PARAM.sigla[c.bioma] + '_' + PARAM.versaoSaida + '_carbono',
      assetId: c.id.saida, region: c.regiao, maxPixels: 1e13, pyramidingPolicy: {'.default': 'mean'}
    };
    if (c.res === 30) { cfg.crs = mbProj.crs; cfg.crsTransform = mbProj.transform; }
    else { cfg.crs = 'EPSG:4326'; cfg.scale = 100; }
    Export.image.toAsset(cfg);
    n++;
  });
}
print('Bandas de cada imagem:', BANDAS);
print(PARAM.exportar ? n + ' tarefas criadas (aba Tasks).' : 'PARAM.exportar = false: só checagem e camadas no mapa.');