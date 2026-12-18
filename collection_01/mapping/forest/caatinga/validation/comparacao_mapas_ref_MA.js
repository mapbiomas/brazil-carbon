// =====================================================================
// GT Carbono — Coleção 1 Beta × mapas de referência na VEGETAÇÃO NATIVA (Mata Atlântica)
//              + validação de todos os mapas nos pontos centrais das parcelas do IFN
//
// PARTE A — Estoques na vegetação nativa, em pares de mesmo ano:
//   Coleção 1 Beta 2013 × Spawn 2010      (nativa em 2010 E 2013)
//   Coleção 1 Beta 2020 × ESA CCI 2020    (nativa em 2020)
//   Coleção 1 Beta 2024 × Ferreira 2024   (nativa em 2024)
//   Coleção 1 Beta 2020 × QCN             (nativa em 2020; a QCN é vegetação pretérita)
//   Máscara = área comum (todos os 5 mapas têm valor, como no script png_comparacao_mapas_referencia_MA)
//             E vegetação nativa na Coleção 11 nos anos do par.
//   Nativa = florestal (3, 4, 5, 49) + herbácea/não florestal (11, 12, 29, 32 apicum, 50, 84 marisma).
//   Saída por par: área (total, floresta, herbácea), estoque (GtC) e média (t C/ha) de cada mapa,
//   e a diferença % da referência em relação à Coleção 1 Beta.
//   PNG: todos os mapas (Coleção 1 Beta 2020, Ferreira, ESA, Spawn, QCN) na MESMA máscara,
//   nativa 2020 ∩ área comum (cinza = resto da MA): tira + um PNG por mapa + PNG da máscara.
//
// PARTE B — IFN: ponto central de cada parcela (média dos centros das 4 subunidades),
//   carbono da parcela = média do agb_Mgha das subunidades × 0,47.
//   Extrai, no ponto: Coleção 1 Beta de TODOS os anos (2013–2025), Spawn, ESA CCI, Ferreira, QCN,
//   a classe da Coleção 11 e se o ponto cai na área comum.
//   Métricas por mapa (todas as parcelas, sem casar ano): n, médias, viés, RMSE (e em %),
//   R² 1:1 (1 − SQres/SQtot), r² de Pearson, inclinação e intercepto (mapa = a + b·IFN).
//   Grupos: 'todas' e 'nativa' (ponto em vegetação nativa no ano do mapa).
//   ATENÇÃO: a Coleção 1 Beta foi treinada nessas parcelas → métricas dela são otimistas.
//   Mapas grossos (ESA 100 m, Spawn ~300 m, QCN) comparam a parcela com a média de uma área maior.
//
// Custo: PNGs, histograma e estimativa de 1 km levam segundos. Parte A: 4 tarefas (uma por par),
//   cada uma UMA passada pela MA a 30 m com 6 bandas — dezenas de minutos cada, rodam em paralelo.
//   Parte B: ~1.000 pontos × ~35 bandas com sampleRegions — poucos minutos (2 tarefas: pontos e métricas).
// =====================================================================

var PARAM = {
  biomas: 'projects/mapbiomas-workspace/AUXILIAR/biome_2025_buf5k_10m',
  classeMA: 4,
  caixaMA: [-56.0, -33.8, -34.7, -3.0],
  mapbiomas: 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',
  classesFloresta: [3, 4, 5, 49],
  classesHerb: [11, 12, 29, 32, 50, 84],   // 32 apicum, 84 marisma (beta) — confira no histograma do Console

  c1: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1',
  prefixoC1: 'aboveground_biomass_carbon_',
  anosC1: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],

  ifnSubunidades: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset/ifn_subunidades_cruz_malta_v3_1',
  campoAGB: 'agb_Mgha',
  campoBioma: 'bioma',
  biomaIFN: 'Mata Atlântica',
  fatorC: 0.47,
  noData: -999,

  larguraMapa: 900,
  vmax: 50,
  paleta: ['#ffffe5', '#f7fcb9', '#d9f0a3', '#addd8e', '#78c679', '#41ab5d', '#238443', '#006837', '#004529'],
  corFora: 'd9d9d9',
  tileScale: 16,
  pastaDrive: 'GT_Carbono',
  nome: 'comparacao_referencias_nativa_ifn_MA'
};

// ---------- Ferreira et al. 2026 (AGDC 30 m, 2024): inteiro × 10, no-data 65535 ----------
var MATHEUS = {id: 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/MATHEUS_2026/AGDCnoMask_30m',
               ano: 2024, fator: 0.1, nodata: 65535};
function carregaMatheus() {
  var tipo = String(ee.data.getAsset(MATHEUS.id).type).toUpperCase().replace(/_/g, '');
  var img = (tipo === 'IMAGECOLLECTION') ? ee.ImageCollection(MATHEUS.id).mosaic() : ee.Image(MATHEUS.id);
  var bandas = img.bandNames().getInfo();
  var b = bandas.filter(function (x) { return x.indexOf(String(MATHEUS.ano)) >= 0; })[0] || bandas[0];
  img = img.select(b);
  return img.updateMask(img.neq(MATHEUS.nodata)).multiply(MATHEUS.fator);
}

// ---------- Mapas ----------
var C1 = ee.Image(PARAM.c1);
function c1(ano) { return C1.select(PARAM.prefixoC1 + ano); }
var REF = {
  spawn:    {rotulo: 'Spawn et al. 2020 (2010)', anoNat: [2010],
             img: ee.Image('projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/SPAWN_2020/spawn2020_carbono_agb_2010').select('carbono_agb')},
  esacci:   {rotulo: 'ESA CCI v6 (2020)', anoNat: [2020],
             img: ee.Image('projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/ESA_CCI_V6/esa_cci_carbono_tCha').select('carbono_agb_2020')},
  ferreira: {rotulo: 'Ferreira et al. 2026 (2024)', anoNat: [2024], img: carregaMatheus()},
  qcn:      {rotulo: '4ª Comunicação (QCN)', anoNat: [2020],
             img: ee.Image('projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/QUARTA_COMUNICACAO/mataatlantica').select('b1')}
};
var PARES = [
  {ref: 'spawn',    anoC1: 2013, anosNat: [2010, 2013]},
  {ref: 'esacci',   anoC1: 2020, anosNat: [2020]},
  {ref: 'ferreira', anoC1: 2024, anosNat: [2024]},
  {ref: 'qcn',      anoC1: 2020, anosNat: [2020]}
];

// ---------- Base ----------
var caixa = ee.Geometry.Rectangle(PARAM.caixaMA, null, false);
var maMask = ee.Image(PARAM.biomas).eq(PARAM.classeMA).selfMask();
var AREA = ee.Image.pixelArea().divide(1e4);   // ha
var VIS = {min: 0, max: PARAM.vmax, palette: PARAM.paleta};
var MB = ee.Image(PARAM.mapbiomas);
var proj30 = MB.projection().getInfo();
var anosMB = MB.bandNames().getInfo().map(function (b) { return parseInt(b.replace('classification_', ''), 10); });
var ultimoMB = Math.max.apply(null, anosMB);
function anoMB(a) { return Math.min(a, ultimoMB); }   // Coleção 11 sem o ano → usa o último disponível
var NATIVAS = PARAM.classesFloresta.concat(PARAM.classesHerb);
function emClasses(ano, classes) {
  return MB.select('classification_' + anoMB(ano)).remap(classes, classes.map(function () { return 1; }), 0);
}
function nativa(anos) { return anos.reduce(function (acc, a) { return acc.and(emClasses(a, NATIVAS)); }, ee.Image(1)); }

// área comum: todos os 5 mapas com valor, dentro da MA (mesma regra do script anterior)
function temValor(img) { return img.mask().reduce(ee.Reducer.min()).gt(0).unmask(0); }
var comum = [c1(2020), REF.ferreira.img, REF.esacci.img, REF.spawn.img, REF.qcn.img]
  .reduce(function (acc, img) { return acc.and(temValor(img)); }, ee.Image(1)).updateMask(maMask).rename('comum');

// classes presentes na MA em 2020 (conferir os códigos de herbácea, inclusive 84 = marisma)
print('Classes da Coleção 11 na MA em 2020 (contagem de pixels a 2 km):',
  MB.select('classification_2020').updateMask(maMask)
    .reduceRegion({reducer: ee.Reducer.frequencyHistogram(), geometry: caixa, scale: 2000, maxPixels: 1e9}));
print('Último ano da Coleção 11: ' + ultimoMB);

// =====================================================================
// PARTE A — estoques na vegetação nativa, por par
// =====================================================================
var nat2020 = comum.and(nativa([2020])).selfMask();
var fundo = ee.Image(1).updateMask(maMask).visualize({palette: [PARAM.corFora]});
// PNGs de todos os mapas com a MESMA máscara (nativa 2020 ∩ área comum), para mostrar a mesma área
var MAPAS_PNG = [{rotulo: 'Coleção 1 Beta (2020)', img: c1(2020)}].concat(
  ['ferreira', 'esacci', 'spawn', 'qcn'].map(function (k) { return {rotulo: REF[k].rotulo, img: REF[k].img}; }));
function visualNat(m) { return ee.ImageCollection([fundo, m.img.toFloat().updateMask(nat2020).visualize(VIS)]).mosaic(); }
print('Tira — vegetação nativa 2020 na área comum (ordem: ' + MAPAS_PNG.map(function (m) { return m.rotulo; }).join(' | ') + '):',
  ee.ImageCollection(MAPAS_PNG.map(visualNat))
    .getFilmstripThumbURL({dimensions: 3000 / MAPAS_PNG.length, region: caixa, crs: 'EPSG:4326', format: 'png'}));
MAPAS_PNG.forEach(function (m) {
  print(m.rotulo + ' — nativa 2020 na área comum (cinza = resto da MA):',
    visualNat(m).getThumbURL({dimensions: PARAM.larguraMapa, region: caixa, crs: 'EPSG:4326', format: 'png'}));
});
print('Máscara 2020 (verde = nativa na área comum; cinza = resto da MA):',
  ee.ImageCollection([fundo, nat2020.visualize({palette: ['1f8d49']})]).mosaic()
    .getThumbURL({dimensions: PARAM.larguraMapa, region: caixa, crs: 'EPSG:4326', format: 'png'}));
print('Barra de cores (0 → >' + PARAM.vmax + ' t C/ha):',
  ee.Image.pixelLonLat().select('longitude').multiply(PARAM.vmax / 10).visualize(VIS)
    .getThumbURL({dimensions: '600x30', region: ee.Geometry.Rectangle([0, 0, 10, 0.5], null, false), crs: 'EPSG:4326', format: 'png'}));

function estatPar(p, grade) {
  var ref = REF[p.ref];
  var nat = comum.and(nativa(p.anosNat)).selfMask();
  var flo = nat.updateMask(emClasses(p.anoC1, PARAM.classesFloresta));
  var mC1 = c1(p.anoC1).toFloat().multiply(AREA), mRef = ref.img.toFloat().multiply(AREA);
  var img = ee.Image.cat([
    AREA.updateMask(nat).rename('a_tot'), AREA.updateMask(flo).rename('a_flo'),
    mC1.updateMask(nat).rename('c_tot'), mC1.updateMask(flo).rename('c_flo'),
    mRef.updateMask(nat).rename('r_tot'), mRef.updateMask(flo).rename('r_flo')]);
  var args = {reducer: ee.Reducer.sum(), geometry: caixa, maxPixels: 1e13, tileScale: PARAM.tileScale};
  for (var k in grade) args[k] = grade[k];
  var r = ee.Dictionary(img.reduceRegion(args));
  function n(b) { return ee.Number(r.get(b)); }
  var a = {tot: n('a_tot'), flo: n('a_flo')}; a.herb = a.tot.subtract(a.flo);
  var c = {tot: n('c_tot'), flo: n('c_flo')}; c.herb = c.tot.subtract(c.flo);
  var f = {tot: n('r_tot'), flo: n('r_flo')}; f.herb = f.tot.subtract(f.flo);
  var out = ee.Dictionary({par: 'C1Beta_' + p.anoC1 + 'x' + p.ref, referencia: ref.rotulo,
                           ano_c1: p.anoC1, anos_nativa: p.anosNat.join('+')});
  ['tot', 'flo', 'herb'].forEach(function (g) {
    out = out.combine(ee.Dictionary.fromLists(
      ['area_Mha_' + g, 'estoque_GtC_c1_' + g, 'estoque_GtC_ref_' + g, 'media_tC_ha_c1_' + g, 'media_tC_ha_ref_' + g, 'dif_ref_pct_' + g],
      [a[g].divide(1e6), c[g].divide(1e9), f[g].divide(1e9), c[g].divide(a[g]), f[g].divide(a[g]),
       f[g].subtract(c[g]).divide(c[g]).multiply(100)]));
  });
  return out;
}
var COLS_A = ['par', 'referencia', 'ano_c1', 'anos_nativa'];
['tot', 'flo', 'herb'].forEach(function (g) {
  COLS_A = COLS_A.concat(['area_Mha_' + g, 'estoque_GtC_c1_' + g, 'estoque_GtC_ref_' + g,
                          'media_tC_ha_c1_' + g, 'media_tC_ha_ref_' + g, 'dif_ref_pct_' + g]);
});

// estimativa rápida (1 km)
print('Estimativa a 1 km — vegetação nativa na área comum (tot = nativa; flo = florestal; herb = não florestal):',
  ee.FeatureCollection(PARES.map(function (p) { return ee.Feature(null, estatPar(p, {scale: 1000})); })));

// valor final (30 m): uma tarefa por par
PARES.forEach(function (p) {
  var d = PARAM.nome + 'nativa_C1Beta' + p.anoC1 + '_x' + p.ref;
  Export.table.toDrive({collection: ee.FeatureCollection([ee.Feature(null, estatPar(p, {crs: proj30.crs, crsTransform: proj30.transform}))]),
                        description: d, folder: PARAM.pastaDrive, fileNamePrefix: d, fileFormat: 'CSV', selectors: COLS_A});
});

// =====================================================================
// PARTE B — IFN: ponto central de cada parcela
// =====================================================================
var subs = ee.FeatureCollection(PARAM.ifnSubunidades)
  .filter(ee.Filter.eq(PARAM.campoBioma, PARAM.biomaIFN))
  .filter(ee.Filter.notNull(['ano', PARAM.campoAGB, 'lon_cent', 'lat_cent']));

// média de AGB, lon e lat por parcela (ua) e nº de subunidades com AGB
function porUA(reducer, selectors, campo) {
  var grupos = ee.List(subs.reduceColumns({reducer: reducer.group({groupField: selectors.length - 1, groupName: 'ua'}),
                                           selectors: selectors}).get('groups'));
  return ee.Dictionary(grupos.iterate(function (x, acc) {
    x = ee.Dictionary(x);
    return ee.Dictionary(acc).set(ee.String(x.get('ua')), x.get(campo));
  }, ee.Dictionary({})));
}
var medias = porUA(ee.Reducer.mean().repeat(3), [PARAM.campoAGB, 'lon_cent', 'lat_cent', 'ua'], 'mean');
var contagem = porUA(ee.Reducer.count(), [PARAM.campoAGB, 'ua'], 'count');

var parcelas = subs.distinct('ua').map(function (f) {
  var m = ee.List(medias.get(f.get('ua')));
  return ee.Feature(ee.Geometry.Point([m.get(1), m.get(2)]), {
    ua: f.get('ua'), uf: f.get('uf'), ano: ee.Number(f.get('ano')).int(), coord_prec: f.get('coord_prec'),
    n_sub: contagem.get(f.get('ua')), lon: m.get(1), lat: m.get(2),
    agb_Mg_ha: m.get(0), ifn_tC_ha: ee.Number(m.get(0)).multiply(PARAM.fatorC)});
});
print('Parcelas do IFN na MA (ponto central):', parcelas.size());

// pilha: C1 Beta todos os anos + referências + Coleção 11 nos anos usados + área comum
var anosNatIFN = PARAM.anosC1.concat([2010]);
var pilha = C1.select(PARAM.anosC1.map(function (a) { return PARAM.prefixoC1 + a; }),
                      PARAM.anosC1.map(function (a) { return 'c1_' + a; }));
Object.keys(REF).forEach(function (k) { pilha = pilha.addBands(REF[k].img.toFloat().rename(k)); });
anosNatIFN.forEach(function (a) { pilha = pilha.addBands(MB.select('classification_' + anoMB(a)).rename('mb_' + a)); });
pilha = pilha.addBands(comum.unmask(0).rename('comum')).unmask(PARAM.noData);

var natList = ee.List(NATIVAS);
var pontos = pilha.sampleRegions({collection: parcelas, projection: MB.projection(), scale: 30, tileScale: 4, geometries: false})
  .map(function (f) {
    var extra = {};
    anosNatIFN.forEach(function (a) {
      extra['nat_' + a] = natList.indexOf(ee.Number(f.get('mb_' + a)).int()).gte(0).int();
    });
    return f.set(extra);
  });

// mapas avaliados: Coleção 1 Beta em todos os anos + as 4 referências
var AVAL = PARAM.anosC1.map(function (a) { return {col: 'c1_' + a, rotulo: 'Coleção 1 Beta ' + a, anoNat: a}; })
  .concat(Object.keys(REF).map(function (k) { return {col: k, rotulo: REF[k].rotulo, anoNat: REF[k].anoNat[0]}; }));

function metricas(fc, col, rotulo, grupo) {
  var v = fc.filter(ee.Filter.neq(col, PARAM.noData)).filter(ee.Filter.neq('ifn_tC_ha', PARAM.noData));
  var mo = ee.Number(v.aggregate_mean('ifn_tC_ha'));
  var w = v.map(function (f) {
    var o = ee.Number(f.get('ifn_tC_ha')), d = ee.Number(f.get(col)).subtract(o);
    return f.set({d_: d, d2_: d.pow(2), o2_: o.subtract(mo).pow(2)});
  });
  var bias = ee.Number(w.aggregate_mean('d_')), mse = ee.Number(w.aggregate_mean('d2_'));
  var rmse = mse.sqrt(), vo = ee.Number(w.aggregate_mean('o2_'));
  var r = ee.Number(v.reduceColumns(ee.Reducer.pearsonsCorrelation(), ['ifn_tC_ha', col]).get('correlation'));
  var fit = v.reduceColumns(ee.Reducer.linearFit(), ['ifn_tC_ha', col]);
  return ee.Feature(null, {
    mapa: col, rotulo: rotulo, grupo: grupo, n: v.size(),
    media_ifn: mo, media_mapa: v.aggregate_mean(col),
    vies: bias, vies_pct: bias.divide(mo).multiply(100),
    rmse: rmse, rmse_pct: rmse.divide(mo).multiply(100),
    r2_11: ee.Number(1).subtract(mse.divide(vo)), r2_pearson: r.pow(2),
    inclinacao: fit.get('scale'), intercepto: fit.get('offset')});
}
var tabMetr = ee.FeatureCollection(AVAL.map(function (m) {
  return metricas(pontos, m.col, m.rotulo, 'todas');
}).concat(AVAL.map(function (m) {
  return metricas(pontos.filter(ee.Filter.eq('nat_' + m.anoNat, 1)), m.col, m.rotulo, 'nativa');
})));

var COLS_M = ['mapa', 'rotulo', 'grupo', 'n', 'media_ifn', 'media_mapa', 'vies', 'vies_pct',
              'rmse', 'rmse_pct', 'r2_11', 'r2_pearson', 'inclinacao', 'intercepto'];
var COLS_P = ['ua', 'uf', 'ano', 'coord_prec', 'n_sub', 'lon', 'lat', 'agb_Mg_ha', 'ifn_tC_ha']
  .concat(PARAM.anosC1.map(function (a) { return 'c1_' + a; }))
  .concat(Object.keys(REF)).concat(['comum'])
  .concat(anosNatIFN.map(function (a) { return 'mb_' + a; }))
  .concat(anosNatIFN.map(function (a) { return 'nat_' + a; }));

print('Métricas vs IFN (se o Console estourar o tempo, use a tarefa *_ifn_metricas):', tabMetr);

Export.table.toDrive({collection: tabMetr, description: PARAM.nome + '_ifn_metricas', folder: PARAM.pastaDrive,
                      fileNamePrefix: PARAM.nome + '_ifn_metricas', fileFormat: 'CSV', selectors: COLS_M});
Export.table.toDrive({collection: pontos, description: PARAM.nome + '_ifn_pontos', folder: PARAM.pastaDrive,
                      fileNamePrefix: PARAM.nome + '_ifn_pontos', fileFormat: 'CSV', selectors: COLS_P});

// ---------- Mapa ----------
Map.centerObject(caixa, 5);
Map.addLayer(nat2020, {palette: ['1f8d49']}, 'Nativa 2020 na área comum', false);
Map.addLayer(c1(2020).updateMask(nat2020), VIS, 'Coleção 1 Beta 2020 (nativa)');
Map.addLayer(parcelas, {color: 'e0761f'}, 'IFN — ponto central das parcelas');