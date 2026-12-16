# Integration: aboveground carbon of MapBiomas Carbon Collection 1

In each pixel and year, the Collection 11 class and the IBGE 2026 biome determine which source map is used, and the sources are joined into a single map of aboveground biomass carbon (t C/ha, 30 m, 2013–2025). The code for the current maps is in [`v3/`](v3/), which starts from the maps of [`v2/`](v2/); both folders explain the rule, the order of the steps and what was checked. The scripts in this folder produced the first release and are kept as history.

## Sources and credits

| Theme | Source | Code |
|---|---|---|
| Native forest and savanna | forest map of each biome, produced by its MapBiomas Carbon working group (Amazônia, Caatinga, Cerrado, Mata Atlântica, Pampa) | [`../forest/`](../forest/) |
| Native herbaceous vegetation | Jong model (Fonseca, 2004), in two versions by the MapBiomas Carbon team | [`../herbaceous/`](../herbaceous/) |
| Pantanal | woody and herbaceous maps of the Pantanal team | [`../forest/pantanal_bap/`](../forest/pantanal_bap/), [`../../docs/pantanal_bap/`](../../docs/pantanal_bap/) |
| Pasture | LAPIG pasture biomass (version 5); where it is empty, Global Pasture Watch uGPP converted with the LAPIG formula | [`../pasture/`](../pasture/), [`../pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/) |
| Mosaic of uses | Global Pasture Watch uGPP, converted with the LAPIG formula | [`../pasture/`](../pasture/), [`../pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/) |
| Agriculture | Embrapa municipal data for sugarcane and forest plantation; IPCC 2019 Tier 1 values for temporary and perennial crops | [`../agriculture/`](../agriculture/) |

## Scripts of the first release

| File | What it does |
|---|---|
| `integ_01_beta_v1_0.py` | base map without filters; `--faltando` lists missing inputs |
| `integ_00_teste_memoria.py` | in-memory test of the base map and of `_ft01` in small windows |
| `integ_02_ft01_gapfill.py` | temporal gap filling within the same class group, first from the past and then from the future (`_ft01`) |
| `integ_08_ft02_espacial.py` | spatial gap filling from neighbors of the same class (`_ft02`) |
| `integ_03_exportar_encadeado.py` | chained export: base, check of the saved asset, `_ft01`, check |
| `integ_16_plataforma_kg.py` | integer versions for the MapBiomas platform |
| `integ_12_preliminar_2013_2025.py`, `integ_12b_sem_municipio.py`, `integ_12c_municipio_por_uf.py`, `integ_13_rapida_bioma_classe.py`, `integ_18_estatisticas_ft02.py` | statistics by biome, state, municipality, class and source |
| `integ_19_explorador_fontes.py`, `integ_20_explorador_thumbs.py`, `integ_22_pagina_integracao_v1.py`, `integ_24_paginas_entradas.py` | statistics, thumbnails and pages of the explorer |
| `integ_23_validacao_florestas.py`, `integ_23b_metricas_florestas.py`, `integ_23c_pagina_florestas.py` | comparison of forest and savanna maps with GEDI L4A and the National Forest Inventory, and the Forests page of the explorer; only aggregates are published |
| `integ_04_figuras_algebra.py`, `integ_05_camadas_explodidas.py`, `integ_06_slide_sintese.py`, `integ_09c_slide_filtros_v3.py`, `integ_10_exemplo_ft02.py`, `integ_11_slides_herbaceas.py`, `integ_14_mapas_municipio_uf.py` | figures for presentations |

Script names and comments are in Portuguese. The scripts run in Google Earth Engine (project `mapbiomas-brazil`); some send exports through MapBiomas Super Accounts (`mbsa`), an internal client, and read inputs that are not in this repository. Exports are float32 or scaled integers.

## Note on AI use

Part of the code and documentation in this folder was written with the help of an AI assistant (Claude, by Anthropic), used for programming, organizing and revising text. Method decisions, checking of results and responsibility for the content rest with the MapBiomas Carbon team.
