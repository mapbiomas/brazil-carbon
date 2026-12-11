// =====================================================================
// GT Carbono — Carbono acima do solo (IFN v3), uma imagem por resolução × bioma, uma banda por ano
//
// Junta todas as cartas exportadas pelo 03_00_classifyIFN_30-100_v1.js e gera 4 imagens:
//   30 m MA, 100 m MA, 30 m Pampa, 100 m Pampa
// Cada imagem tem uma banda por ano (agb_carbon_2013, agb_carbon_2014, ...), com
//   carbono (t C/ha) = agb_Mg_ha × FRACAO_C (0,47)   (1 Mg = 1 t)
//
// - Lê as coleções das duas biomas de cada resolução e separa pela propriedade 'bioma' das imagens
//   (assim entram também as cartas do Pampa que saíram na coleção da MA antes de separar os destinos).
// - Ano sem nenhuma carta exportada vira banda vazia (mascarada): as 4 imagens têm sempre as mesmas bandas.
// - Grade igual à do 07: 30 m na grade do MapBiomas; 100 m em EPSG:4326, escala 100.
// =====================================================================

var PARAM = {
  versao: 'v2',
  anos: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
  resolucoes: [30, 100],
  biomas: ['Mata Atlântica'],
  fracaoC: 0.47,                 // fração de carbono da biomassa seca
  banda: 'agb_Mg_ha',
  prefixoBanda: 'agb_carbon_',

  // mesmas coleções do PARAM.colecao do 07 (todas as de cada resolução são lidas)
  colecoes: {
    30:  ['projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2',
          'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2'],
    100: ['projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2',
          'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2']
  },

  // destino de cada imagem (asset de imagem, fora das ImageCollections das cartas)
  saida: {
    'Mata Atlântica': {
      30:  'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v2_carbono',
      100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN100m_MA_v2_carbono'
    },
    'Pampa': {
      30:  'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v2_carbono',
      100: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/PAMPA_FOREST/GENERAL/IFN100m_PAMPA_v2_carbono'
    }
  },

  exportar: true,                // false: só confere e mostra no mapa
  anoPreview: 2020,
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3'
};

var SIGLA = {'Mata Atlântica': 'MA', 'Pampa': 'PAMPA'};
var mbProj = ee.Image(PARAM.mapbiomas).projection().getInfo();

// getAsset pode devolver null (em vez de dar erro) quando o asset não existe
function existe(id) { try { return !!ee.data.getAsset(id); } catch (e) { return false; } }

// cartas de uma resolução (todas as coleções que existem), só da versão
function colRes(res) {
  var ids = PARAM.colecoes[res].filter(existe);
  if (!ids.length) throw new Error('Nenhuma coleção de ' + res + ' m encontrada');
  var col = ee.ImageCollection(ids[0]);
  for (var i = 1; i < ids.length; i++) col = col.merge(ee.ImageCollection(ids[i]));
  return col.filter(ee.Filter.eq('versao', PARAM.versao));
}

// uma imagem com uma banda de carbono por ano
function carbonoAnual(res, bioma) {
  var col = colRes(res).filter(ee.Filter.eq('bioma', bioma));
  // anos que têm carta (lido antes, no cliente: evita ee.Algorithms.If com coleção vazia)
  var anosComDado = col.aggregate_array('ano').distinct().getInfo().map(Number);
  var bandas = PARAM.anos.map(function (ano) {
    var agb = anosComDado.indexOf(ano) >= 0
      ? col.filter(ee.Filter.eq('ano', ano)).select(PARAM.banda).mosaic()
      : ee.Image.constant(0).toFloat().updateMask(ee.Image(0));          // ano sem carta: banda vazia
    return agb.multiply(PARAM.fracaoC).toFloat().rename(PARAM.prefixoBanda + ano);
  });
  return {
    anosComDado: anosComDado,
    imagem: ee.Image.cat(bandas).set({
      resolucao: res, bioma: bioma, versao: PARAM.versao, fracao_carbono: PARAM.fracaoC,
      unidade: 't C/ha', fonte: 'IFN v3 (07_mapa_IFN_v3_cartas.js), agb_Mg_ha x ' + PARAM.fracaoC
    }),
    col: col
  };
}


// =====================================================================
// CONFERÊNCIA, PREVIEW E EXPORTAÇÃO
// =====================================================================
var vis = {min: 0, max: 150, palette: ['#ffffcc', '#a6d96a', '#1a9641', '#00441b', '#7b3294']};
var n = 0;

PARAM.resolucoes.forEach(function (res) {
  PARAM.biomas.forEach(function (bioma) {
    var r = carbonoAnual(res, bioma);
    var nome = 'IFN' + (res === 30 ? '030m' : '100m') + '_' + SIGLA[bioma] + '_' + PARAM.versao + '_carbono';

    // cartas por ano (para conferir antes de exportar)
    var porAno = ee.Dictionary(r.col.aggregate_histogram('ano'));
    print(res + ' m · ' + bioma + ': cartas por ano', porAno);

    Map.addLayer(r.imagem.select(PARAM.prefixoBanda + PARAM.anoPreview), vis,
                 'Carbono ' + res + ' m ' + SIGLA[bioma] + ' ' + PARAM.anoPreview, res === 100);

    if (!r.anosComDado.length) { print('  sem nenhuma carta: não exporta'); return; }
    if (!PARAM.exportar) return;
    // região: caixa das cartas, calculada antes (geometria fixa na tarefa)
    var caixa = ee.Geometry(r.col.geometry(1000).bounds(1000).getInfo());
    var cfg = {
      image: r.imagem, description: nome, assetId: PARAM.saida[bioma][res],
      region: caixa, maxPixels: 1e13,
      pyramidingPolicy: {'.default': 'mean'}
    };
    if (res === 30) { cfg.crs = mbProj.crs; cfg.crsTransform = mbProj.transform; }
    else { cfg.crs = 'EPSG:4326'; cfg.scale = 100; }
    Export.image.toAsset(cfg);
    n++;
  });
});

print('Bandas de cada imagem:', PARAM.anos.map(function (a) { return PARAM.prefixoBanda + a; }));
print(PARAM.exportar ? n + ' tarefas criadas (aba Tasks).' : 'PARAM.exportar = false: só conferência e preview.');

var grids = ['SG-22-V-C']
var cartas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas').filter(ee.Filter.inList('grid_name', grids))
Map.addLayer(cartas, {}, 'Cartas', false)
