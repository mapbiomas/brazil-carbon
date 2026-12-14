# Pasture and mosaic of uses: live aboveground carbon

Annual maps for Brazil, 2013 to 2025, 30 m, t C/ha, used in MapBiomas Carbon, Collection 1 (beta).

Code: [`pasture_mosaic_carbon.py`](pasture_mosaic_carbon.py). It works on its own (Python, `earthengine-api`).

## Which source in each class

| Collection 11 class | Source | Source code in the national map |
|---|---|---|
| Pasture (15) | LAPIG v5, band `c_stock_aboveground` × 0.01 | 31 |
| Pasture (15) where LAPIG v5 is empty | uGPP of Global Pasture Watch v1-1, converted | 30 |
| Mosaic of uses (21) | uGPP of Global Pasture Watch v1-1, converted. LAPIG v5 has no value in this class | 30 |

Only the aboveground band of LAPIG v5 is used. The belowground band is not.

## Conversion of uGPP

```
aboveground carbon (t C/ha) = uGPP × 0.01 × 0.50 × 2.30 × 0.43 × 0.25 = 0.00123625 × uGPP
```

| Factor | Meaning |
|---|---|
| 0.01 | gC/m² to t C/ha |
| 0.50 | light use efficiency |
| 2.30 | carbon to dry matter |
| 0.43 | dry matter to carbon |
| 0.25 year | time that the aboveground part stays standing under grazing (`tau_ab`) |

The parameters are those of the LAPIG v5 script. Their use in class 21 is an extrapolation, since part of this class is cropland.

## Where it enters the national map

1. The converted uGPP, for both classes, enters the integration: [`step1_pasture.py`](../integration/v2/step1_pasture.py) and [`step2_integration.py`](../integration/v2/step2_integration.py).
2. The gap filters fill the pixels without uGPP, using only values of these two classes: [`step3_filters.py`](../integration/v2/step3_filters.py).
3. LAPIG v5 is laid on top, in class 15: [`step4_final_assets.py`](../integration/v2/step4_final_assets.py).

`pasture_mosaic_carbon.py` gives the values of sources 30 and 31 directly, without the gap filters.

## Check

`python pasture_mosaic_carbon.py --check` compares the script with the published national map (version 2) in every 30 m pixel of five windows of 0.1
degree (Amazônia, Cerrado, Caatinga, Mata Atlântica and Pampa), in 2013, 2020 and 2025. On 2026-12-14, the 539,834 pasture pixels and the 233,882 mosaic
pixels compared were equal, in carbon (tolerance of 0.002 t C/ha) and in source code. The windows are a sample, and `--export` was not run.

## Access and changes

- The script reads the LAPIG v5 collection and an IBGE 2026 biome boundary that may not be open to every account. The addresses are at the top of the file.
- An update of the Pantanal biome is under way. Inside that biome, classes 15 and 21 will come from the map of the Pantanal team.
- The first version of this code, with another factor, is kept as history in [`pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/).
