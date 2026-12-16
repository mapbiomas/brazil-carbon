# Pasture and mosaic of uses: aboveground biomass carbon

Annual maps for Brazil, 2013 to 2025, 30 m, t C/ha, used in MapBiomas Carbon, Collection 1 (beta).

Code: [`pasture_mosaic_carbon.py`](pasture_mosaic_carbon.py). It works on its own (Python, `earthengine-api`).

In the previous release these values applied to the whole country. In the current release they apply to every biome except the Pantanal, where
classes 15 and 21 come from the maps of the Pantanal team (see [Pantanal biome](#pantanal-biome)). The official asset IDs hold the current release. The terms first, previous and current release are explained in the [collection README](../../README.md#releases).

## Which source in each class

| Collection 11 class | Source | Source code in the national map |
|---|---|---|
| Pasture (15) | LAPIG pasture carbon stock, version 5, band `c_stock_aboveground` × 0.01 | 31 |
| Pasture (15) where LAPIG v5 is empty | uGPP of Global Pasture Watch v1-1, converted | 30 |
| Mosaic of uses (21) | uGPP of Global Pasture Watch v1-1, converted. LAPIG v5 has no value in this class | 30 |

LAPIG v5 is the pasture carbon stock map of the Laboratório de Processamento de Imagens e Geoprocessamento (LAPIG, Universidade Federal de Goiás),
produced for MapBiomas Collection 11. Only its aboveground band is used; the belowground band is not.

## References

Global Pasture Watch: the uGPP used here is described in Isik et al. (2025); the annual grassland maps of the same initiative are described in Parente et al. (2024).

- LAPIG pasture carbon stock, version 5 (MapBiomas Collection 11): Laboratório de Processamento de Imagens e Geoprocessamento (LAPIG), Universidade Federal de Goiás, <https://lapig.iesa.ufg.br/>.
- Isik, M. S., Parente, L., Consoli, D., Sloat, L., Mesquita, V. V., Ferreira, L. G., Sabbatini, S., Stanimirova, R., Teles, N. M., Robinson, N., Costa Junior, C., Hengl, T. (2025). Light use efficiency (LUE) based bimonthly gross primary productivity (GPP) for global grasslands at 30 m spatial resolution (2000–2022). PeerJ 13, e19774. <https://doi.org/10.7717/peerj.19774>
- Parente, L., Sloat, L., Mesquita, V., Consoli, D., Stanimirova, R., Hengl, T., et al. (2024). Annual 30-m maps of global grassland class and extent (2000–2022) based on spatiotemporal Machine Learning. Scientific Data 11, 1303. <https://doi.org/10.1038/s41597-024-04139-6>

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

The factors, including the two conversions between carbon and dry matter, are applied as in the LAPIG v5 script. Their use in class 21 is an extrapolation, since part of this class is cropland.

## Where it enters the national map

1. The converted uGPP, for both classes, enters the integration: [`step1_pasture.py`](../integration/v2/step1_pasture.py) and [`step2_integration.py`](../integration/v2/step2_integration.py).
2. The gap filters fill the pixels without uGPP, using only values of these two classes: [`step3_filters.py`](../integration/v2/step3_filters.py).
3. LAPIG v5 is overlaid in class 15: [`step4_final_assets.py`](../integration/v2/step4_final_assets.py).

`pasture_mosaic_carbon.py` gives the values of sources 30 and 31 directly, without the gap filters.

## Pantanal biome

Inside the Pantanal biome (IBGE 2026), and not in the whole Bacia do Alto Paraguai (BAP), the current release uses the sum of the woody and herbaceous maps of the Pantanal
team in pasture and mosaic (source code 10), and LAPIG v5 and uGPP are no longer used there. The team's maps also enter in water and areas without
vegetation, where they have a value; agriculture stays with Embrapa. Pixels of classes 15 and 21 without a value from the team are filled by the gap
filters. The code and its check are in [`../integration/v3/`](../integration/v3/).

`pasture_mosaic_carbon.py` has no biome filter: for the current release, do not use its values inside the Pantanal biome.

## Check

`python pasture_mosaic_carbon.py --check` compares the script with the published national map in every 30 m pixel of five windows of 0.1
degree (Amazônia, Cerrado, Caatinga, Mata Atlântica and Pampa), in 2013, 2020 and 2025. On 14 December 2026, with the previous and the current release, the 539,834 pasture pixels and the 233,882 mosaic
pixels compared were equal, in carbon (tolerance of 0.002 t C/ha) and in source code. The windows are a sample, and `--export` was not run.

## Access and changes

- The script reads the LAPIG v5 collection and an IBGE 2026 biome boundary that may not be open to every account. The addresses are at the top of the file.
- The first version of this code, with another factor, is kept as history in [`pasture_mosaic_ugpp/`](../pasture_mosaic_ugpp/).
