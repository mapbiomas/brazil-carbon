# Integration code: MapBiomas Carbon, Collection 1 (beta)

> This is the previous release. The [current release](../v3/) starts from these maps and changes only the Pantanal biome. The official asset IDs
> hold the current release, so `step5_check.py` shows differences in its Pantanal window. The maps of the previous release were kept, in `v2_ate_20261214/`.
> The terms first, previous and current release are explained in the [collection README](../../../README.md#releases).

Annual maps of aboveground biomass carbon for Brazil, 2013 to 2025, 30 m, t C/ha. These scripts join the carbon sources, fill the
gaps and write the ten final maps. They run on Google Earth Engine (Python API, `earthengine-api`).

The check against the published maps, with what was not tested, is in [`VALIDATION.md`](VALIDATION.md).

## Order

Set `PROJECT` and `WORK` in `config.py` (`WORK` is an existing folder that you own). Wait for each row's exports to finish before running the next row.

| Step | Command | Output (in `WORK`) | Unit | Tasks |
|---|---|---|---|---|
| 1 | `python step1_pasture.py` | `ugpp_aboveground_carbon_tha` | t C/ha, float32 | 1 |
| 2 | `python step2_integration.py` | `integration_base` | t C/ha, float32 + source, int16 | 1 |
| 3 | `python step3_filters.py ft01` | `integration_ft01` | t C/ha, float32 + source | 1 |
| | `python step3_filters.py ft02` | `integration_ft02`, one image per map sheet | kg C/ha, int32 + source | 558 |
| | `python step3_filters.py means` | `integration_ft03_means_1km`, one image per year | t C/ha, float32 | 13 |
| | `python step3_filters.py fill` | `integration_ft03_fill_1km`, one image per year | kg C/ha, int32 + source | 13 |
| | `python step3_filters.py ft03` | `integration_ft03`, one image per map sheet | kg C/ha, int32 + source | 558 |
| 4 | `python step4_final_assets.py` | the ten final maps | see below | 10 |
| 5 | `python step5_check.py` | printed comparison with the published maps | | 0 |

Grid of every 30 m product: MapBiomas Collection 11, EPSG:4326, scale 0.00026949458523585647 degrees.

## Inputs

In each pixel and year, the Collection 11 class and the IBGE 2026 biome choose one source. All addresses are in `config.py`.

| Classes | Source | Unit of the input | Source code |
|---|---|---|---|
| Forest: 3, 4, 5, 6, 49 | forest map of the biome: Amazônia, Cerrado, Caatinga, Mata Atlântica, Pampa | t C/ha | 1, 2, 3, 4, 5 |
| Native herbaceous: 7, 11, 12, 29, 50, 77, 84 | recalibrated Jong (coefficients per biome fitted to field points) in Amazônia, Cerrado and Caatinga | t C/ha | 20 |
| | original Jong (coefficients of Fonseca, 2004, calibrated in Bagé) in Mata Atlântica and Pampa | t C/ha | 21 |
| Forest and herbaceous inside the Bacia do Alto Paraguai (BAP) | Pantanal team, forest + herbaceous | t C/ha | 10 |
| Pasture: 15 | LAPIG v5; converted uGPP where LAPIG v5 is empty | 0.01 t C/ha | 31; 30 |
| Mosaic of uses: 21 | uGPP of Global Pasture Watch, converted; LAPIG v5 would have priority, but it does not cover this class | gC/m2/year | 30 |
| Agriculture: 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa | t C/ha | 40 |
| No vegetation: 23, 24, 25, 30, 31, 32, 33, 75, 91 | zero | | 90 |

uGPP to carbon: `0.01 * 0.50 * 2.30 * 0.43 * 0.25 = 0.00123625 * uGPP`, the formula of LAPIG v5.

### Access (checked on 2026-12-13)

- Not public yet, so step 2 only runs for accounts with access: the four herbaceous collections (`HERBACEAS/BRASIL_v5/jong_cd`,
  `jong_cd_f`, `jong_bage`, `jong_bage_f`) and the two boundary tables (`biomas_ibge_2026`, `bap_pantanal_planalto`).
- The uGPP images are stored in Cloud Storage by Global Pasture Watch. Some service accounts cannot read them: run step 1 with a
  personal account. The later steps only read the copy written by step 1.

## Gap filters

They only fill empty pixels of classes that should have carbon, and only with values of the same class or class group.

| Filter | Rule | Source code |
|---|---|---|
| FT01 | same pixel, nearest year in the same class group, past first | source + 200 (past), + 300 (future) |
| FT02 | median of the neighbors of the same class, 3x3 to 33x33 pixels | 400 + most common source of the neighbors |
| FT03 | mean of the same class within about 5, 25, 100, 250 km | 510, 520, 530, 540 |

In pasture and mosaic, the filters run on the converted uGPP, which covers both classes, and LAPIG v5 is overlaid afterwards (step 4).
Filled pasture pixels therefore come from uGPP and carry codes such as 230 or 430. Source 0 = still empty; it only appears in the
intermediate products, because the final source map has no data where there is no carbon.

## Final maps

Prefix `mapbiomas_brazil_collection1_aboveground_biomass_carbon`, then the suffix, then `_v1`. One band per year. The name always ends in
`_v1`; the property `version` gives the version of the content (2 for these maps).

| Suffix | Value | Type | Pyramid |
|---|---|---|---|
| (none) | t C/ha | float32 | mean |
| `_tha_int` | round(t C/ha) | uint16 | mean |
| `_kgha` | round(kg C/ha) | int32 | mean |
| `_tha_coverage` | class * 10000 + round(t C/ha) | int32 | mode |
| `_kgha_coverage` | class * 1000000 + round(kg C/ha) | int32 | mode |
| `_tha_coverage_mean` | round(t C/ha) * 100 + class | int32 | mean |
| `_kgha_coverage_mean` | round(kg C/ha) * 100 + class | int32 | mean |
| `_source` | source code | int16 | mode |
| `_tha_classes` | carbon class, 1 to 14 | uint8 | mode |
| `_tha_classes_coverage` | class * 100 + carbon class | uint16 | mode |

`class` is the Collection 11 class of the same year. Carbon classes, in t C/ha, upper limit included: 1 = exactly 0; then up to 0.25; 0.5; 1; 1.5; 2; 5; 10; 20; 30; 50; 80; 120; and 14 = more than 120.

## History

- Previous release: pasture (class 15) updated to LAPIG v5 and mosaic of uses (class 21) to the uGPP of Global Pasture Watch, converted with the same formula.
  The other classes did not change.
- First release.
