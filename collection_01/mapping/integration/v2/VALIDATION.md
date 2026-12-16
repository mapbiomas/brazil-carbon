# Reproducibility check: code versus the published maps of the previous release

Checked on 2026-12-13. The code reproduces the published maps. Outside pasture every pixel compared is equal, in carbon and in source code. In pasture, the
only differences are rounding (below 0.001 t C/ha) and 34 pixels around two pixels on the coastal limit of the biomes.

## How

- 11 windows of 0.1 degree (372 x 372 pixels) in 2013, 2020 and 2025, every 30 m pixel, on the official grid: 4,566,672 pixel-years, of which
  4,365,807 have land cover and 200,865 are sea.
- Steps 1 to 4 ran in memory, chained, from the original inputs (all 13 years enter FT01). Nothing was exported.
- Compared with the published maps (property `version` = 2) and with the intermediate products stored during production.
- "Differ" = more than 0.002 t C/ha, or a pixel with value in only one of the maps.

## Final map and source code

| Pixels | Compared | Carbon differs | Largest difference (t C/ha) | Source code differs |
|---|---|---|---|---|
| Outside pasture, original value (includes sea, empty in both) | 3,315,124 | 0 | 0.000000 | 0 |
| Outside pasture, filled by FT01, FT02 or FT03 | 284,017 | 0 | 0.000000 | 0 |
| Pasture and mosaic, LAPIG v5 | 621,695 | 0 | 0.000000 | 0 |
| Pasture and mosaic, converted uGPP | 338,268 | 3 | 0.278932 | 3 |
| Pasture and mosaic, filled | 7,568 | 31 | 0.877200 | 3 |

The groups follow the published source code. Filled pixels outside pasture: 74,957 by FT01, 31,467 by FT02, 177,593 by FT03.

## By window, three years together

| Window (center: longitude, latitude) | Pixels with land cover | Pasture, original | Pasture, filled | Differ | Largest (t C/ha) |
|---|---|---|---|---|---|
| Amazônia (-55, -5) | 415,152 | 0 | 0 | 0 | 0.0000 |
| Cerrado (-50, -15) | 415,152 | 234,238 | 0 | 0 | 0.0000 |
| Caatinga (-39, -9) | 415,152 | 144,126 | 0 | 0 | 0.0000 |
| Mata Atlântica (-47, -22) | 415,152 | 85,995 | 52 | 0 | 0.0008 |
| Pampa (-54, -30) | 415,152 | 69,821 | 69 | 0 | 0.0007 |
| Pantanal (-57, -18) | 415,152 | 22,518 | 0 | 0 | 0.0000 |
| Coast, Paraná (-48.5, -25.5) | 415,152 | 4,389 | 51 | 0 | 0.0008 |
| Many filled pixels, São Paulo/Minas Gerais (-47.55, -20.15) | 415,152 | 110,532 | 12 | 0 | 0.0008 |
| Many filled pixels and coast, Ceará (-37.75, -4.45) | 249,618 | 5,847 | 9 | 0 | 0.0006 |
| Filled pasture pixels, Tocantins/Pará (-48.35, -6.15) | 415,152 | 244,248 | 5,530 | 0 | 0.0008 |
| Filled pasture pixels and coast, Florianópolis (-48.45, -27.55) | 379,821 | 38,249 | 1,845 | 34 | 0.8772 |

## By step

| Step | Outside pasture: compared | Differ | Pasture: compared | Differ | Reason |
|---|---|---|---|---|---|
| Integration | 3,599,141 | 2,882 | 967,531 | 6 | (a), (b) |
| FT01 | 3,599,141 | 2,882 | 967,531 | 6 | (a), (b) |
| FT02 | 3,599,141 | 2,882 | 967,531 | 34 | (a), (b) |
| FT03 | 3,599,141 | 2,882 | 967,531 | 34 | (a), (b) |
| FT03, means of ~1 km | 76,032 cell values | 0 | | | |
| FT03, filling on the ~1 km grid | 467,500 cell values | 0 | | | |

- (a) Class 91 (wind farms): the stored intermediate products left it empty, and production set it to 0 only in the final map. The code sets
  it to 0 from the start. The final maps are equal.
- (b) The two pixels on the coastal limit, explained below.
- The stored products have pasture in the factor of the first release; for this table it was multiplied by 0.71356 (0.00123625 / 0.0017325).

## Pasture pixels filled by the filters

In production, the previous release took the filled pasture pixels of the first release and multiplied them by 0.71356. The code runs the filters again, on the uGPP converted with the factor of
this release. Mean, median and choice of year are proportional to the factor, so both ways must give the same value. Of the 7,568 filled pixels:

- 7,537 agree, with a largest difference of 0.00083 t C/ha. FT02 and FT03 store whole kg C/ha: the previous release rounded before multiplying, the code rounds after.
- 31 differ, up to 0.8772 t C/ha, all in Florianópolis, next to the two pixels of (b).

Why (b): in step 1 the uGPP is cut by the IBGE biome limit. For a pixel crossed by the limit, Earth Engine decides inside or outside differently
depending on the size of the window it is computing (tested: the same pixel gives 0 in a window of 1 pixel and 1 in a window of 64). One
pixel entered and another left; FT02 then spread the change to the neighbors. A new export may differ from the previous release in isolated pixels like these
along the coastal limit, and no change in the code removes it.

None of the windows has pasture filled by FT01, and only 3 pasture pixels were filled by FT03. Those two cases are covered mostly by the other classes.

### Why LAPIG v5 enters after the filters

With LAPIG v5 already in the base, before the filters, the result is not the previous release: of the 7,565 pasture pixels filled by FT02, 724 (9.6%) change by more than
0.002 t C/ha (mean -0.006, mean absolute 0.020, largest 1.75, for a mean of 1.18 t C/ha) and 437 change source code (for example 431 instead of 430).
The previous release fills pasture from uGPP, so the code does the same.

## The ten products

| Product | Outside pasture and original pasture: differ (of 4,559,104) | Filled pasture: differ (of 7,568) |
|---|---|---|
| main map, t C/ha | 3 | 31 |
| `_source` | 3 | 3 |
| `_tha_int`, `_tha_coverage`, `_tha_coverage_mean` | 0 | 2 |
| `_kgha`, `_kgha_coverage_mean` | 55 | 1,357 |
| `_tha_classes`, `_tha_classes_coverage` | 3 | 32 |

`_kgha_coverage` was published after this check, so it was checked separately: in the same 11 windows and 3 years, the published map is equal to
class * 1000000 + published `_kgha` in all 4,543,266 pixels compared (4,343,844 with a value).

For the integer products any difference counts. Away from the two limit pixels, `_kgha` never differs by more than 1 kg C/ha (1,378 pixels), and 21 pixels
fall in the neighboring carbon class because they sit on a class limit. Band names and data types were compared for the ten products,
and are equal.

The ranges of the carbon classes were revised after this check, so the counts of the last row refer to the earlier ranges. The current ranges are in the README.

## Not tested

- The full chain of exports (about 1,150 tasks) was not run. The exports of every step were built but not submitted (for
  FT02 and FT03, two sheets).
- For FT03, the chained test used the stored ~1 km filling, with pasture multiplied by the factor, because distances up to 250 km do not fit in a small
  query. The functions that produce it were checked separately (table by step).
- The windows are a sample, not the whole country.
