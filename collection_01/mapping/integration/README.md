# Integration: aboveground carbon of MapBiomas Carbon Collection 1

In each pixel and year, the Collection 11 class and the IBGE 2026 biome determine which source map is used, and the sources are joined into a single map of aboveground biomass carbon (t C/ha, 30 m, 2013–2025). The code for the current maps is in [`v3/`](v3/), which starts from the maps of [`v2/`](v2/); both folders explain the rule, the order of the steps and what was checked. The scripts in this folder produced the first release and are kept as history. The terms first, previous and current release are explained in the [collection README](../../README.md#releases).

## Integrated map

Earth Engine address: `projects/mapbiomas-public/assets/brazil/carbon/collection1/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1` (bands `aboveground_biomass_carbon_2013` to `aboveground_biomass_carbon_2025`, t C/ha).

```javascript
var carbon = ee.Image('projects/mapbiomas-public/assets/brazil/carbon/collection1/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1');
var c2025 = carbon.select('aboveground_biomass_carbon_2025');  // t C/ha
Map.addLayer(c2025, {min: 0, max: 150}, 'Aboveground carbon 2025');
```

Collection 1 is a beta release, suited to a single year: do not use the time series to estimate emissions, and do not use it to make decisions; see the [collection README](../../README.md#integrated-map).

## Sources and credits

| Theme | Source | Code |
|---|---|---|
| Native forest and savanna | forest map of each biome, produced by its MapBiomas Carbon working group (Amazônia, Caatinga, Cerrado, Mata Atlântica, Pampa) | [`../forest/`](../forest/) |
| Native herbaceous vegetation | Jong model (Fonseca, 2004), in two versions by the MapBiomas Carbon team: original Jong (coefficients of Fonseca, 2004, calibrated in Bagé) in Mata Atlântica and Pampa, and recalibrated Jong (coefficients per biome fitted to field points) in Amazônia, Cerrado and Caatinga | [`../herbaceous/`](../herbaceous/) |
| Pantanal | woody and herbaceous maps of the Pantanal team | [`../forest/pantanal_bap/`](../forest/pantanal_bap/), [`../../docs/pantanal_bap/`](../../docs/pantanal_bap/) |
| Pasture | LAPIG pasture biomass (version 5); where it is empty, Global Pasture Watch uGPP converted with the LAPIG formula | [`../pasture/`](../pasture/), [`../pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/) |
| Mosaic of uses | Global Pasture Watch uGPP, converted with the LAPIG formula | [`../pasture/`](../pasture/), [`../pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/) |
| Agriculture | Embrapa municipal data for sugarcane and forest plantation; IPCC 2019 Tier 1 values for temporary and perennial crops | [`../agriculture/`](../agriculture/) |

References for pasture and mosaic of uses (full list in [`../pasture/`](../pasture/README.md#references)):

- LAPIG pasture carbon stock, version 5 (MapBiomas Collection 11): Laboratório de Processamento de Imagens e Geoprocessamento (LAPIG), Universidade Federal de Goiás, <https://lapig.iesa.ufg.br/>.
- Isik, M. S., Parente, L., Consoli, D., Sloat, L., Mesquita, V. V., Ferreira, L. G., Sabbatini, S., Stanimirova, R., Teles, N. M., Robinson, N., Costa Junior, C., Hengl, T. (2025). Light use efficiency (LUE) based bimonthly gross primary productivity (GPP) for global grasslands at 30 m spatial resolution (2000–2022). PeerJ 13, e19774. <https://doi.org/10.7717/peerj.19774>
- Parente, L., Sloat, L., Mesquita, V., Consoli, D., Stanimirova, R., Hengl, T., et al. (2024). Annual 30-m maps of global grassland class and extent (2000–2022) based on spatiotemporal Machine Learning. Scientific Data 11, 1303. <https://doi.org/10.1038/s41597-024-04139-6>

## Scripts of the first release

Some of these scripts read assets in the Earth Engine project `ee-ipam`, which is not open to every account. The addresses are at the top of each file.

| File | What it does |
|---|---|
| `integ_01_beta_v1_0.py` | base map without filters; `--faltando` lists missing inputs |
| `integ_00_teste_memoria.py` | in-memory test of the base map and of `_ft01` in small windows |
| `integ_02_ft01_gapfill.py` | temporal gap filling within the same class group, first from the past and then from the future (`_ft01`) |
| `integ_08_ft02_espacial.py` | spatial gap filling from neighbors of the same class (`_ft02`) |
| `integ_03_exportar_encadeado.py` | export in three steps, each one run after the previous asset is ready: base, `_ft01`, `_ft02` |
| `integ_16_plataforma_kg.py` | integer versions for the MapBiomas platform |
| `integ_12_preliminar_2013_2025.py`, `integ_12b_sem_municipio.py`, `integ_12c_municipio_por_uf.py`, `integ_18_estatisticas_ft02.py` | statistics by biome, state, municipality, class and source |
| `integ_19_explorador_fontes.py`, `integ_20_explorador_thumbs.py` | statistics by source and map thumbnails of the explorer |
| `integ_23_validacao_florestas.py`, `integ_23b_metricas_florestas.py`, `integ_23c_pagina_florestas.py` | comparison of forest and savanna maps with GEDI L4A and the National Forest Inventory, and the Forests page of the explorer; only aggregates are published |
| `integ_14_mapas_municipio_uf.py` | maps by municipality and state |

Script names and comments are in Portuguese. The scripts run in Google Earth Engine (project `mapbiomas-brazil`) and some read inputs that are not in this repository. Exports are float32 or scaled integers.

## Note on AI use

Part of the code and documentation in this folder was written with the help of an AI assistant (Claude, by Anthropic), used for programming, organizing and revising text. Method decisions, checking of results and responsibility for the content rest with the MapBiomas Carbon team.
