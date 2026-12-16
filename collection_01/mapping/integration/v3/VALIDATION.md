# Reproducibility check: code versus the published maps of the current release

Checked on 2026-12-14. The code reproduces the published maps. Of the 30,428,307 pixel-years compared, 30 differ, in three pixels at the limit of the
Pantanal biome.

## How

- `python step3_check.py`, in the 13 years: 17 windows of 0.1 degree, every 30 m pixel, on the official grid. Eleven windows are in the Pantanal
  biome, one is in the BAP plateau, outside the biome, and five are in the other biomes.
- Six of the Pantanal windows were chosen because they have many pixels filled by the gap filters.
- Steps 1 and 2 ran in memory from the maps of the Pantanal team and the maps of the previous release. Nothing was exported.
- Compared with the eleven exported maps of the current release (property `version` = 3), which were exported with the production script. The code in this folder is the version organized for publication.
- "Differ" = more than 0.002 t C/ha in the main map, any difference in the integer maps, or a pixel with value in only one of the maps.

## Main map

| Pixels | Compared | Differ |
|---|---|---|
| Changed area, value of the Pantanal team (source 10) | 2,879,502 | 0 |
| Changed area, zero (90) | 173,760 | 0 |
| Changed area, filled by FT01 (210, 310) | 16,257 | 0 |
| Changed area, filled by FT02 (4xx) | 12,557 | 17 |
| Changed area, filled by FT03 (510) | 3,124 | 0 |
| Everything else (no change) | 27,343,107 | 13 |

The changed area is pasture, mosaic, water and areas without vegetation inside the biome. The groups follow the source code given by the code.

## The eleven maps

The same 30 pixel-years differ in `_tha_int`, `_kgha`, `_tha_coverage`, `_kgha_coverage`, `_tha_coverage_mean`, `_kgha_coverage_mean` and `_gm2`.
In `_source`, `_tha_classes` and `_tha_classes_coverage`, 24 differ. No other pixel differs in any map.

## The pixels that differ

They are in one window, at the border with Bolivia (-57.65, -17.95). Two pixels are crossed by the limit of the biome, and the third is
a neighbor filled by FT02. For a pixel crossed by the limit, Earth Engine decides inside or outside differently depending on the size of the window it
is computing; one of the two gives 1 in the window of the check and 0 in a window of one pixel. The same effect is described in
[`../v2/VALIDATION.md`](../v2/VALIDATION.md). A new export may differ from the current release in isolated pixels like these.

## Other checks

- `PANTANAL_MEAN`: computed again over the whole biome for the 13 years and the two classes. The 26 means agree to six decimals.
- Exported maps of the current release, whole country, 30 m, 13 years: the total of the main map is 0.017% to 0.019% above the table used in the biomass explorer, which
  only counts pixels inside a state. In the Pantanal biome the difference is at most 0.003%.
- `_gm2`, whole country: the largest difference from the main map is 0.005 t C/ha, which is the rounding; no value is negative or above the limit of the type.

## Not tested

- The exports of steps 1 and 2 were not run. Two images of step 1 were built but not submitted.
- The windows are a sample, not the whole country. Nine of the eleven exported maps were compared by windows only.
- The check starts from the finished maps of the previous release. The check of the previous release itself is in [`../v2/VALIDATION.md`](../v2/VALIDATION.md).
