# Integration code, V3: the Pantanal biome

V3 is V2 with one change, and only inside the **Pantanal biome** (IBGE 2026), not in the whole Upper Paraguay Basin. These scripts take the V2
maps, apply the new rule and write the eleven final maps. Everything that did not change runs from [`../v2/`](../v2/) and is not repeated here.

**The official addresses hold V3 since 2026-12-14.** They kept the same names, ending in `_v1`, and `_gm2` is new. The property `version` of each map
tells which version it holds. The V2 maps were kept in the folder `v2_ate_20261214/`.

## The rule

The Pantanal team delivers two annual maps, woody and herbaceous. Their sum has values in almost every class, not only in native vegetation.

| Classes, inside the Pantanal biome | V2 | V3 |
|---|---|---|
| Native forest and herbaceous: 3, 4, 5, 6, 7, 11, 12, 29, 49, 50, 77, 84 | Pantanal team | Pantanal team (no change) |
| Agriculture: 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa | Embrapa (no change) |
| Pasture: 15 | LAPIG v5; uGPP where it is empty | **Pantanal team** |
| Mosaic of uses: 21 | uGPP, converted | **Pantanal team** |
| Water and areas without vegetation: 23, 24, 25, 30, 31, 32, 33, 75, 91 | zero | **Pantanal team** where it has a value; zero elsewhere |

Outside the biome nothing changes: pasture follows LAPIG v5, with the uGPP of Global Pasture Watch where it is empty, and mosaic of uses follows
the uGPP. This includes the plateau of the Upper Paraguay Basin, where the Pantanal team is still used only in native vegetation.

Pixels where the Pantanal team has no value:

| Case | Value | Source code |
|---|---|---|
| Pasture and mosaic, FT01 | Pantanal team, same pixel, nearest year in pasture or mosaic, past first | 210 (past), 310 (future) |
| Pasture and mosaic, FT02 | median of the neighbours of the same class, 3x3 to 33x33 pixels | 400 + most common source of the neighbours |
| Pasture and mosaic, FT03 | mean of the same class and year in the biome (`PANTANAL_MEAN` in `config.py`) | 510 |
| Water and areas without vegetation | zero, with no gap filter | 90 |

FT03 differs from V2, which uses means within 5 to 250 km. In 2025 the filters fill about 46,000 of the 36 million changed pixels of the biome:
42,295 by FT01, 3,323 by FT02 and 692 by FT03. Values taken directly from the Pantanal team have source code 10.

## Order

Set `PROJECT` and `WORK` in [`../v2/config.py`](../v2/config.py). The V2 steps do not have to be run: the finished V2 maps are the input.

| Step | Command | Output (in `WORK`) | Tasks |
|---|---|---|---|
| 1 | `python step1_pantanal.py` | `pantanal_biome_v3`, one image per year, only the changed pixels: t C/ha, float32 + source, int16 | 13 |
| 2 | `python step2_final_assets.py` | the eleven final maps, ending in `_v3` | 11 |
| 3 | `python step3_check.py` | printed comparison with the finished V3 maps; needs no export | 0 |

`python step1_pantanal.py means` computes the means of `PANTANAL_MEAN` again.

## Final maps

Ten maps are those of V2, with the same names, bands and types (table in [`../v2/README.md`](../v2/README.md#final-maps)). V3 adds one:

| Suffix | Value | Type | Pyramid |
|---|---|---|---|
| `_gm2` | round(g C/m²); t C/ha = value / 100 | int16 | mean |

The bands are `aboveground_biomass_carbon_gm2_2013` to `aboveground_biomass_carbon_gm2_2025`. The type holds up to 327.67 t C/ha, and the
largest value of the main map is 267.96 t C/ha, in 2013.

## Access (checked on 2026-12-14)

The eleven V3 maps and the two maps of the Pantanal team are public. The biome boundary (`biomas_ibge_2026`) and the stored V2 maps, which these
scripts read, are not, so the code only runs for accounts with access. Each version is found by the property `version`, in the addresses listed in
`config.py`.

The check, with what was not tested, is in [`VALIDATION.md`](VALIDATION.md).
