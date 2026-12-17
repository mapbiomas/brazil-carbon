# Collection 1 export: from the inputs to the published maps

These eight scripts make the annual maps of aboveground biomass carbon of Collection 1, 2013 to 2025, 30 m, t C/ha. They run on Google Earth Engine with the Python API (`earthengine-api`).

We made the maps in two passes, and the code keeps that order. Steps 1 to 5 join the sources for the whole country, fill the gaps and write ten maps. Steps 6 to 8 then take the Pantanal team's maps into every class of the Pantanal biome except agriculture and write the eleven published maps.

## How to run

Set `PROJECT` and `WORK` in `config.py`. `WORK` is an Earth Engine folder of yours that receives everything the steps export. Wait for each step's exports to finish before running the next one.

| Step | Command | What it writes in `WORK` | Tasks |
|---|---|---|---|
| 1 | `python step1_pasture.py` | carbon of pasture and mosaic of uses from the uGPP, t C/ha | 1 |
| 2 | `python step2_integration.py` | `integration_base`: one source per pixel, nothing filled yet | 1 |
| 3 | `python step3_filters.py ft01`, then `ft02`, `means`, `fill`, `ft03` | the three gap filters, one stage per command | 1 to 558 each |
| 4 | `python step4_maps_before_pantanal.py` | ten maps of the whole country, ending in `_before_pantanal` | 10 |
| 5 | `python step5_check_before_pantanal.py` | nothing; prints the comparison of step 4 with the maps we stored at that stage | 0 |
| 6 | `python step6_pantanal.py` | `pantanal_biome`: the pixels of the Pantanal biome whose rule changes | 13 |
| 7 | `python step7_final_maps.py` | the eleven maps, with the same names as the published ones | 11 |
| 8 | `python step8_check.py` | nothing; reruns steps 6 and 7 in memory in small windows and compares them with the published maps | 0 |

Every 30 m product is on the MapBiomas Collection 11 grid (EPSG:4326, 0.00026949458523585647 degrees).

Some inputs are not public yet, so steps 2 and 6 only run for accounts with access: the four herbaceous collections in `HERBACEAS/BRASIL_v5/`, the biome boundary `biomas_ibge_2026` and the BAP limit `bap_pantanal_planalto`. The uGPP images are in Cloud Storage and some service accounts cannot read them; run step 1 with a personal account. Steps 5 to 8 also read the maps we stored, which are not public either. All addresses are in `config.py`.

## Which source in each class

| Classes (Collection 11) | Source | Source code |
|---|---|---|
| Forest: 3, 4, 5, 6, 49 | forest map of the biome: Amazônia, Cerrado, Caatinga, Mata Atlântica, Pampa | 1, 2, 3, 4, 5 |
| Native herbaceous: 7, 11, 12, 29, 50, 77, 84 | recalibrated Jong in Amazônia, Cerrado and Caatinga | 20 |
| | original Jong in Mata Atlântica and Pampa | 21 |
| Forest and herbaceous inside the Bacia do Alto Paraguai (BAP) | Pantanal team, woody + herbaceous | 10 |
| Pasture: 15 | LAPIG v5; converted uGPP where LAPIG v5 is empty | 31; 30 |
| Mosaic of uses: 21 | uGPP of Global Pasture Watch, converted (LAPIG v5 has no value in this class) | 30 |
| Agriculture: 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa | 40 |
| No vegetation: 23, 24, 25, 30, 31, 32, 33, 75, 91 | zero | 90 |

uGPP becomes carbon with the LAPIG v5 formula: `0.01 * 0.50 * 2.30 * 0.43 * 0.25 = 0.00123625 * uGPP`.

Step 6 changes this inside the Pantanal biome only (not in the BAP plateau). There, pasture, mosaic of uses, water and areas without vegetation also take the sum of the Pantanal team's woody and herbaceous maps (source 10). Agriculture stays with Embrapa.

## Gap filters

The filters only fill empty pixels of classes that should have carbon, and only with values of the same class or class group. They never change a value that exists.

| Filter | Rule | Source code |
|---|---|---|
| FT01 | same pixel, nearest year in the same class group, past first | source + 200 (past), + 300 (future) |
| FT02 | median of the neighbors of the same class, 3x3 to 33x33 pixels | 400 + most common source of the neighbors |
| FT03 | mean of the same class within about 5, 25, 100 or 250 km | 510, 520, 530, 540 |

In pasture and mosaic, the filters run on the converted uGPP, which covers both classes, and LAPIG v5 is laid over it in step 4. So filled pasture pixels come from uGPP and carry codes such as 230 or 430. In the Pantanal biome, step 6 fills the pasture and mosaic pixels that the team leaves empty with the same FT01 and FT02, and uses the mean of the class in the biome (code 510) for the few that remain. Water and areas without vegetation are not filled: they stay at zero (code 90).

## Published maps

Prefix `mapbiomas_brazil_collection1_aboveground_biomass_carbon`, then the suffix, then `_v1`. One band per year. The property `version` of each map says which stage it holds; the published maps have `version` = 3.

| Suffix | Value | Type | Pyramid |
|---|---|---|---|
| (none) | t C/ha | float32 | mean |
| `_tha_int` | round(t C/ha) | uint16 | mean |
| `_kgha` | round(kg C/ha) | int32 | mean |
| `_gm2` | round(g C/m²); t C/ha = value / 100 | int16 | mean |
| `_tha_coverage` | class * 10000 + round(t C/ha) | int32 | mode |
| `_kgha_coverage` | class * 1000000 + round(kg C/ha) | int32 | mode |
| `_tha_coverage_mean` | round(t C/ha) * 100 + class | int32 | mean |
| `_kgha_coverage_mean` | round(kg C/ha) * 100 + class | int32 | mean |
| `_source` | source code | int16 | mode |
| `_tha_classes` | carbon class, 1 to 14 | uint8 | mode |
| `_tha_classes_coverage` | class * 100 + carbon class | uint16 | mode |

`class` is the Collection 11 class of the same year. Carbon classes, in t C/ha, upper limit included: 1 = exactly 0; then up to 0.25; 0.5; 1; 1.5; 2; 5; 10; 20; 30; 50; 80; 120; and 14 = more than 120. `_gm2` holds up to 327.67 t C/ha; the largest value of the main map is about 268 t C/ha.

## Checks

The code reproduces the maps we published, apart from a few pixels on biome limits. [`VALIDATION.md`](VALIDATION.md) covers steps 1 to 5 and [`VALIDATION_pantanal.md`](VALIDATION_pantanal.md) covers steps 6 to 8, each with what was not tested.
