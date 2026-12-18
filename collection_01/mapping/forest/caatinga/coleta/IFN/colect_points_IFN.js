/**
 * IFN — Pontos anotados com BIOMA, ESTADO e CLASSE de uso/cobertura (2018)
 *
 * Pontos: projects/ee-ipam/assets/IFN/IFN_2026_BR_Field_plots  (nacionais, ano 2018)
 * Recortes (IBGE):
 *   - Biomas: projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026
 *   - UFs:    projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_ufs_IBGE_2025
 * Cobertura: MapBiomas Col.11 (banda classification_2018).
 *
 * Saída: NÍVEL PONTO. Cada ponto ganha 3 colunas — bioma, estado, classe — e
 * é exportado UM CSV por bioma. Para não sobrecarregar, o processamento é
 * fatiado por estado dentro do bioma (loop client-side com forEach), as fatias
 * são unidas e vira um único export por bioma.
 *
 * Iteração client-side sempre via .evaluate(...) + Array.forEach (nunca `for`),
 * porque Export.* precisa ser chamado no cliente.
 */

// ── Assets ────────────────────────────────────────────────────

var lst_coord = [

]
var ASSET_PONTOS    = 'projects/ee-ipam/assets/IFN/IFN_2026_BR_Field_plots';
var ASSET_PARCELAS = 'projects/ee-ipam/assets/IFN/IFN_2026_BR_PLOTS-v13';
var  EXPORT_DRIVE = false;
var ASSET_BIOMAS    = 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026';
var ASSET_UFS       = 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_ufs_IBGE_2025';
var ASSET_COVERTURA = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3';
var ASSET_OUTPUT = "projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset"
// ── CONFIG — ajuste conforme o schema real (ver bloco 0 no Console) ──
var BIOMA_PROP = 'Bioma';     // <-- AJUSTE: campo do nome do bioma em limite_biomas
var UF_PROP    = 'NM_UF';     // <-- campo do nome da UF em limite_ufs
var UF_SIGLA   = 'SIGLA_UF';  // <-- AJUSTE: campo da SIGLA da UF (ex.: BA, PE)
var BANDA_LULC = 'classification_2018';
var SCALE      = 30;   // escala nativa do MapBiomas
var LULC_SCALE = 10;   // amostragem da classe: < nativa p/ garantir centro de
                       // pixel dentro da parcela (~44 m); evita classe nula
var DRIVE_FOLDER = 'IFN_biomas';
var OUT_PREFIX   = 'IFN_2018_pontos';
// Colunas do ponto a manter no CSV (além de bioma/estado/classe).
// Deixe [] para exportar TODAS as colunas do ponto.
var KEEP_COLS  = [];
// ──────────────────────────────────────────────────────────────

var pontos  = ee.FeatureCollection(ASSET_PONTOS);
var agb_INFO = ee.FeatureCollection(ASSET_PARCELAS);
var biomas  = ee.FeatureCollection(ASSET_BIOMAS);
var ufs     = ee.FeatureCollection(ASSET_UFS);
var lulc    = ee.Image(ASSET_COVERTURA).select(BANDA_LULC);
print("saber número de parcelas ", agb_INFO.size());
print("saber metadados ", agb_INFO.limit(10));
print(agb_INFO.aggregate_histogram('fid'));

// HLS Sentinel-2 (HLSS30 v002) — composto mediano 2018 para visualização.
var hlss30  = ee.ImageCollection("NASA/HLS/HLSS30/v002")
                .filterDate('2018-01-01', '2019-01-01')
                .select(['B4', 'B3', 'B2'])
                .filter(ee.Filter.lt('CLOUD_COVERAGE', 70))
                .filterBounds(limite);
                
                
print( " HLS Sentinel-2 (HLSS30 v002)" , hlss30.limit(5));
print("size image Collection ", hlss30.size());
hlss30 = hlss30.median();
// ── 0. SCHEMA: confira os nomes de campo e ajuste o CONFIG ─────
print('Colunas dos PONTOS (IFN):', agb_INFO.first().propertyNames());
print('1o ponto (exemplo):', agb_INFO.first());
print('N pontos:', agb_INFO.size());
print('Colunas dos BIOMAS:', biomas.first().propertyNames());
print('Colunas das UFs:', ufs.first().propertyNames());


// ── Helpers ───────────────────────────────────────────────────
// String segura para nome de task/arquivo (só [A-Za-z0-9_]).
function slug(s) {
  return String(s).replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
}

// Anota os pontos de um estado: fixa bioma/estado (já conhecidos no loop) e
// amostra a classe do LULC NA POSIÇÃO de cada ponto.
// Os pontos IFN têm geometria de PONTO (área zero). reduceRegions rasteriza a
// região do ponto e, sem centro de pixel dentro, devolve classe NULA -> era por
// isso que a classe não saía no export. sampleRegions amostra o pixel sob o
// ponto (não depende de área), preserva as propriedades e a geometria, e cada
// ponto vira exatamente 1 feição. tileScale alto ajuda em interseções pequenas.
function anotarPontos(pts, nomeBioma, sigla) {
    var amostrado = lulc.rename('classe').sampleRegions({
        collection: pts,
        scale: LULC_SCALE,
        geometries: true,
        tileScale: 16
    });
    return amostrado.map(function (f) {
        return f.set('bioma', nomeBioma).set('estado', sigla);
    });
}

// ── 1. Export FATIADO (evita 1 task gigante que dá timeout) ────────────
// Um export unico com o Brasil inteiro monta um grafo enorme (~130 fatias
// sampleRegions aninhadas) numa so task -> "computation timed out".
// Aqui exportamos POR BIOMA (6 tasks, rodam em paralelo no servidor). Se algum
// bioma grande ainda estourar, ligue EXPORT_POR_ESTADO para 1 task por
// bioma_estado (~130 tasks, cada uma minuscula).
var EXPORT_POR_ESTADO = false;

function exportar(fc, nome) {
    if (EXPORT_DRIVE) {
        Export.table.toDrive({
            collection: fc,
            description: nome,
            folder: DRIVE_FOLDER,
            fileFormat: 'CSV',
            selectors: KEEP_COLS.length ? KEEP_COLS.concat(['bioma', 'estado', 'classe']) : null
        });
    }
    Export.table.toAsset({
        collection: fc,
        description: nome,
        assetId: ASSET_OUTPUT + '/' + nome
    });
    print('export agendado ->', ASSET_OUTPUT + '/' + nome);
}

biomas.aggregate_array(BIOMA_PROP).distinct().evaluate(function (listaBiomas, erroB) {
    if (erroB) { print('Erro ao listar biomas:', erroB); return; }
    print('Biomas encontrados:', listaBiomas);

    listaBiomas.forEach(function (nomeBioma) {
        var biomaGeom = biomas.filter(ee.Filter.eq(BIOMA_PROP, nomeBioma)).geometry();
        var ptsBioma  = agb_INFO.filterBounds(biomaGeom);
        var ufsBioma  = ufs.filterBounds(biomaGeom);
        var slugBioma = slug(nomeBioma);

        // siglas dos estados que tocam este bioma (client-side)
        ufsBioma.aggregate_array(UF_SIGLA).distinct().evaluate(function (listaSiglas, erroU) {
            if (erroU) { print('Erro ao listar UFs de ' + nomeBioma + ':', erroU); return; }

            var fatias = [];
            listaSiglas.forEach(function (sigla) {
                var ufGeom = ufs.filter(ee.Filter.eq(UF_SIGLA, sigla)).geometry();
                var pts = anotarPontos(ptsBioma.filterBounds(ufGeom), nomeBioma, sigla);
                if (EXPORT_POR_ESTADO) {
                    // 1 task por bioma_estado (menor grafo possivel).
                    exportar(pts, OUT_PREFIX + '_agb_' + slugBioma + '_' + slug(sigla));
                } else {
                    fatias.push(pts);
                }
            });

            if (!EXPORT_POR_ESTADO) {
                // 1 task por bioma.
                var fcBioma = ee.FeatureCollection(fatias).flatten();
                exportar(fcBioma, OUT_PREFIX + '_agb_' + slugBioma);
            }
        });
    });
});

// ── 2. Visualização ────────────────────────────────────────────
// Paleta oficial MapBiomas (indexada por codigo de classe).
var Palette = require('users/mapbiomas-global/LULC:LULC_palette.js');
var vis_LULC = Palette.get('vis_LULC');
print("parametros de visualização ", vis_LULC);
vis_LULC.palette[77] = vis_LULC.palette[13];

// HLS Sentinel-2 cor verdadeira (B4=R, B3=G, B2=B); refletancia escalada 1e-4.
Map.addLayer(
  hlss30,
  { bands: ['B4', 'B3', 'B2'], min: 0.02, max: 0.28},
  'HLSS30 2018 (RGB)',
  false
);
Map.addLayer(lulc, vis_LULC, 'MapBiomas LULC 2018', true);
Map.addLayer(biomas, { color: 'gray' }, 'Biomas IBGE', false);
Map.addLayer(ufs,    { color: 'black' }, 'UFs IBGE', false);
Map.addLayer(agb_INFO, { color: 'red' },  'Pontos AGB IFN');
// Map.centerObject(pontos, 4);
