# ATBD: integration of aboveground carbon (MapBiomas Carbon, Collection 0, v1)

Draft of 10/12/2026. This document covers only the **integration**. The methods of each input are in the ATBDs
of the working groups (GTs) and teams; the herbaceous one is in `herbaceous_validation/` and `PLANO_V5_HERBACEAS.md`.

---

## 1. Product

| Item | Value |
|---|---|
| Variable | carbon in live aboveground biomass (AGC) |
| Unit | t C/ha (= Mg C/ha) |
| Period | 2013 to 2025, one band per year |
| Grid | MapBiomas Collection 11 grid (EPSG:4326, about 30 m) |
| Type | float32 (`agb_YYYY`) + source code in uint8 (`fonte_YYYY`) |
| Versions | `carbono_agb_integrado_beta_v1_0` (no filter) and `_ft01`, `_ft02`, … (each filter on top of the previous one) |

The central idea: **there is no single carbon model.** In each pixel and year, the Col. 11 cover class and the
IBGE biome select the delivery of the team that mapped that theme. The integrated map is a mosaic of specialized
sources, with the origin of each pixel recorded in the `fonte_YYYY` band.

## 2. Inputs

All are frozen in `public_final_assets/entregas/` and `auxiliares/` before the final run. All are in
float32 and t C/ha. The paths below are relative to `projects/mapbiomas-brazil/assets/CARBON/MAPPING/`.

| Theme | Source | Origin asset | Transformation in the integration |
|---|---|---|---|
| Forest, Amazon | Amazon GT (EBA, RF sd_arvores v1, temporal interpolation) | `public_final_assets/entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp` | none (already AGB × 0.47) |
| Forest, Cerrado | Cerrado GT (IFN, RF sd_arvores v1) | `public_final_assets/entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1` | none (already AGB × 0.47) |
| Forest, Caatinga | Caatinga GT (IFN, px30, adjusted) | `COLLECTION_00/CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado` | AGB (Mg/ha × 100, int32) ÷ 100 × 0.47; mosaic of the 49 basins per year |
| Forest, Atlantic Forest | Atlantic Forest GT (IFN v3, v3 with the coast filled) | `COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono` | none (already × 0.47) |
| Forest, Pampa | Pampa GT (IFN v3, v3 with the coast filled) | `COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono` | none (already × 0.47) |
| Herbaceous, Amazon, Cerrado and Caatinga | Jong (Carbon Data), step 2 of the ladder | `HERBACEAS/BRASIL_v5/jong_cd` (to be produced) | none (0.47) |
| Herbaceous, Atlantic Forest and Pampa | Jong (Bagé), step 1 of the ladder | `HERBACEAS/BRASIL_v5/jong_bage` (to be produced) | none (0.47) |
| BAP (Pantanal and plateau), native classes | Pantanal team | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1` + `BAP_carbono_herbaceo_v1` | sum of both at the pixel |
| Pasture (15) and mosaic of uses (21) | LAPIG, recomputed from GPW uGPP | `public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1` | already in t C/ha (see 4.2) |
| Agriculture | Embrapa | `public_final_assets/entregas/agricultura_brasil_embrapa_v1` | double → float32, values unchanged |
| Biome boundaries | IBGE 2026 | `public_final_assets/auxiliares/biomas_ibge_2026` | — |
| BAP boundary | Upper Paraguay Basin (FEATURE_ID 3 = Pantanal + Plateau) | `public_final_assets/auxiliares/bap_pantanal_planalto` | — |
| Land cover | MapBiomas Col. 11 v3 | `projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3` | class 13 already comes as 77 |

## 3. Integration rule

### 3.1 Class → source

| Group | Col. 11 classes | Source |
|---|---|---|
| Forest | 3 forest, 4 savanna, 5 mangrove, 6 floodable forest, 49 wooded sandbank vegetation (restinga) | biome GT |
| Native herbaceous | 7 flooded savanna, 11 wetland, 12 grassland, 29 rocky outcrop, 50 herbaceous sandbank vegetation, 77 herbaceous-shrubby, 84 salt marsh | Jong (CD) in the Amazon, Cerrado and Caatinga; Jong (Bagé) in the Atlantic Forest and Pampa |
| Pasture and mosaic | 15, 21 | LAPIG / uGPP |
| Agriculture | 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa |
| No vegetation | 23, 24, 25, 30, 31, 32, 33, 75 | 0 |

- **Savanna (4)** and **mangrove (5)** count as forest.
- **Rocky outcrop (29)** receives the herbaceous value. It stopped being zeroed on 10/12/2026.

**Summary figure:** `figuras/slide_integracao_2020.png` (`../mapping/integration/integ_06_slide_sintese.py`): aboveground carbon of Brazil
(coarse, 0.04°) with the IBGE biome boundaries, the exploded view of an area in southern Mato Grosso (one cover group
per layer) and the five groups with the MapBiomas classes of each.

**Figure (exploded view, static):** `figuras/camadas_<window>_2020.png`, produced by `../mapping/integration/integ_05_camadas_explodidas.py`.
The animation (`.gif`) is for presentations only; it is not part of the ATBD.
The integrated map opens into layers, one per source: each layer only has a value where the rule chooses that source, and the
sum of the layers is the integrated map. Windows: edge of the BAP in the Cerrado (MT), Campos Gerais (PR) and Novo Progresso (PA).
The side-by-side panel version is `figuras/algebra_*.png` (`integ_04`). Until v5, the herbaceous layer appears with Jong (CD) v4.

### 3.2 Upper Paraguay Basin

Inside the BAP boundary, **and only for native classes** (forest and herbaceous), the Pantanal team's delivery applies,
in any biome: Pantanal with 150 thousand km², Cerrado with 178 thousand km² and Amazon with 35 thousand km². The pixel value is the sum
of the BAP forest and herbaceous layers. Anthropic classes inside the BAP follow the national rule.

Where the BAP has no value for a native class, the pixel has no data in the base version. **There is no fallback to the biome
GT.** In 2020, on a point grid only inside the BAP, 99% of the native pixels on the plateau and 100% of those in the Pantanal
have a value.

### 3.3 Order and precedence

Each pixel falls into exactly one group, by class, and one source, by biome and BAP. There is no chain of backup
sources: where the chosen source has no value, the pixel has no data and the `fonte_YYYY` code = 0. It is a design
decision, so that each pixel has a single traceable origin.

## 4. Conversions and standardization

### 4.1 Carbon factor

**C = 0.47 × dry biomass**, for all sources, including herbaceous. Eliana uses 0.5 in the original script; the integration
standardizes on 0.47.

### 4.2 Pasture and mosaic from uGPP

The LAPIG asset (`LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock`, v4) covers 100% of class 15, but
has **0% coverage of class 21 in every biome** (checked at 30 m, about 35 thousand points × year, 2013–2025): it is masked exactly to Col. 11 class 15. The LAPIG formula was rebuilt and applied to the Global Pasture Watch uGPP
(`projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m`, band `gc_m2`, gC/m²/year, 2000–2025):

```
ANPP_C (t C/ha)            = 0.00495 × uGPP
aboveground C (t C/ha)     = 0.35 × ANPP_C  =  0.0017325 × uGPP
```

- The constant 0.00495 is the observed ratio between LAPIG's `anpp_c` band and uGPP. The asset declares the source
  parameters (LUE 0.5, C fraction 0.43, root partition 0.45, DM conversion 2.3), but their exact composition was not
  reconstructed. The factor 0.35 is `tau_ab` (aboveground stock / ANPP).
- uGPP is read by nearest neighbour; with bilinear, agreement with LAPIG drops to 39% of the pixels.
- Mask per year: class 15 or 21 of Col. 11 in that year, inside the IBGE 2026 biomes. No scaling (LAPIG stores uint16 × 0.01).
- Script: `../mapping/pasture_mosaic_ugpp/ugpp_02_export_pastagem_mosaico.py` (sha1 `a498904b…`).
- **Post-export check** (`03_saidas/ugpp_03_conferencia_LEIAME.md`), about 35 thousand points × year:
  - class 15: export/LAPIG ratio between 0.998 and 1.002 by biome and between 0.997 and 1.006 by year;
  - class 21, mean in t C/ha: Amazon 3.17; Caatinga 1.43; Cerrado 2.17; Atlantic Forest 2.47; Pampa 2.04; Pantanal 2.22;
  - 8 points without a value (0.02%), due to gaps in uGPP itself.
- **Check** on 2,970 class 15 pixels, in 2013, 2020 and 2025 and in 5 biomes: the median k is between 0.0017296 and 0.0017318,
  and the error in the total is below 0.9%.
- On LAPIG's native grid, 100% of the pixels match within the 0.01 rounding, with a mean error of 0.11%.
- LAPIG's grid is shifted 0.8 px relative to Col. 11. Because of that, per pixel the export differs by about 3% from LAPIG, and the
  totals differ by less than 1%.

### 4.3 Format

- Every input and output is float32 or scaled integer, **never double**. Agriculture came in double and was converted.
- Bands renamed to `b2013`–`b2025`.
- Mandatory properties in each delivery: `origem`, `responsavel`, `data_copia`, `script`, `sha1`, `transformacao`,
  `unidade`.

## 5. Versions and filters

| Version | What it does |
|---|---|
| `beta_v1_0` (base name) | applies the rule in section 3, without filling anything |
| `beta_v1_0_ft01` | **temporal gap filling:** a pixel without a value in a year inherits the value of the nearest previous year with a value; if there is none, that of the next year with a value. The `fonte_YYYY` band flags the fill (code + 200 = inherited from the past, + 300 = inherited from the future) |
| `_ft02`, … | following filters, each on top of the previous one (the spatial `_ft02` is a proposal) |

- **Gap filling only inherits within the same class group** (forest, herbaceous, pasture and mosaic, agriculture, no vegetation), a user decision on 10/12/2026. The pixel looks for the nearest year **in which it was in the same group and had a value**: first in the past, then in the future. This way, forest carbon is not passed to pasture in the year of deforestation. If the pixel never had a value in that group, it stays without data.
- **`_ft01` does not fix spatial gaps:** a pixel that the source never covered, in any year, remains without data.

**Alternative for the Atlantic Forest and Pampa herbaceous layer (DECISION PENDING, user request on 10/12/2026).**
Two base versions are produced, identical in everything except the herbaceous layer (classes 7, 11, 12, 29, 50, 77, 84) of those two biomes,
outside the BAP:

| Property `herb_ma_pampa` | Atlantic Forest and Pampa herbaceous | Code in `fonte_YYYY` |
|---|---|---|
| `jong_bage` | Jong (Bagé) v5, which is the rule in section 3 | 21 |
| `jong_cd` | Jong (CD) v5, the same model as in the Amazon, Cerrado and Caatinga | 20 |

Each one has its own `_ft01`. Names (decided by the user on 10/12/2026): `carbono_agb_integrado_beta_v1_0` for the
current rule (Jong Bagé) and `carbono_agb_integrado_beta_v1_0_alt_jongcd` for the alternative, each with `_ft01`.
The export is chained (`integ_03_exportar_encadeado.py`): base → check of the saved asset (26 bands, types, no
negatives or values > 1000 t C/ha, coverage by biome × group on a 30 m sample ≥ 90%) → `_ft01` read from the saved asset;
if the check fails, `_ft01` is not produced. To support the decision,
the check compares the two side by side: Σ t C by biome × year, in the Atlantic Forest and Pampa, with the difference in %.
The v4 validation (context only, v5 has not been validated yet) gave a lower MAD for Jong (CD) in every biome:

| Biome | Jong (CD) MAD | Jong (Bagé) MAD | Note |
|---|---|---|---|
| Pampa | 0.27 | 0.39 | |
| Atlantic Forest | 4.31 | 5.25 | only 14 points, from a single group |

In the code, the choice is the `herb_ma_pampa` argument of `montar()`/`montar_ano()` (`integ_01`), and `_ft01` copies the
property.

### 5.1 `fonte_YYYY` codes

| Code | Source |
|---|---|
| 0 | no data |
| 1, 2, 3, 4, 5 | forest: Amazon, Cerrado, Caatinga, Atlantic Forest, Pampa GT |
| 10 | BAP (Pantanal team) |
| 20 | herbaceous Jong (Carbon Data) |
| 21 | herbaceous Jong (Bagé) |
| 30 | pasture and mosaic LAPIG / uGPP |
| 40 | agriculture Embrapa |
| 90 | no vegetation, value 0 on purpose |
| +200 / +300 | filled by `_ft01` from the past / from the future |
| +400 | filled by `_ft02` with neighbours of the same class (PROPOSAL); the remainder is the code of the neighbours' dominant source |

### 5.2 Post-integration filters

**Order:** base version → `_ft01` (in time) → `_ft02` (in space, **PROPOSAL**: neither approved nor chained in the
export). Each filter reads the previous one. No filter changes an existing value: both only fill pixels without a value in a
class that should have carbon (forest, herbaceous, pasture and mosaic, agriculture). "No vegetation" classes already
come out of the base with 0.

Figures: `figuras/slide_filtros.png` (diagram of the two filters) and `figuras/exemplo_ft02_2020.png` (real example in
the mangroves of Paranaguá and Jaguaribe).

**`_ft01`, in time** (`integ_02_ft01_gapfill.py`). A pixel without a value in a year looks for the nearest year in which it was
**in the same class group** and had a value: first in the past, then in the future. A forest that became pasture does not
inherit the forest carbon: it looks for a pasture value in the following years. Flag: source + 200 (past) or + 300
(future).

**`_ft02`, in space** (`integ_08_ft02_espacial.py`, PROPOSAL of 10/12/2026). A pixel that is still without a value receives the
**median of the neighbours of the same Col. 11 class in that year**, in growing windows 3×3 → 5×5 → 9×9 → 17×17 →
33×33 pixels (≈ 1 km). The first window with a neighbour of the same class with a value is used. Flag: 400 + the
neighbours' dominant source. Whatever remains stays without data.
- **Last resort, not recommended:** the class median in the biome × year would fill everything, but in the test what remains
  after the neighbourhood is mostly **missing in the input itself** (below), and filling it with a regional median
  would hide the problem. Proposal: stop at the 1 km neighbourhood and fix the input.

**Quality band:** `fonte_YYYY` itself states the origin of each pixel: < 100 = original value; 2xx and 3xx = `_ft01`;
4xx = `_ft02`; 0 = still without data.

**In-memory test (2020, herbaceous v4 as a substitute)**, in % of the pixels of the classes that should have carbon, in
windows of about 0.1° × 0.1°:

| Window | No data in the base | Filled by `_ft01` | Filled by `_ft02` | Still no data |
|---|---|---|---|---|
| Amazon / Novo Progresso | 0.02% | 0.02% | 0.004% | 0 |
| Cerrado / BAP edge (MT) | 0.08% | 0.02% | 0.06% | 0 |
| Caatinga / sertão of Bahia | 0.001% | 0 | 0.001% | 0 |
| Caatinga / Jaguaribe mangrove (CE) | 29.7% | 0 | 6.7% | **23.0%** |
| Atlantic Forest / Campos Gerais | 0 | 0 | 0 | 0 |
| Atlantic Forest / Paranaguá mangrove (PR) | 6.0% | 0 | 5.9% | 0.14% |
| Pampa / Campanha | 0.53% | 0.41% | 0.12% | 0 |
| Pantanal / Nhecolândia | 0.18% | 0.08% | 0.10% | 0 |

- Outside the mangroves, the base already covers more than 99.4% and the two filters close the rest.
- In the Paranaguá mangrove, `_ft02` solves almost everything: they are thin edges of mangrove (5) and wooded restinga (49),
  almost always within the 3×3 window.
- In Jaguaribe 23% remains, almost all forest (class 3). It is not an edge: the Caatinga GT forest layer
  (`entregas/florestal_caatinga_gt_v1`) has no value in a block with a straight cut at −4.45° latitude. The forest
  between −37.8° and −37.6° longitude, north of −4.45°, has 0% values, against 93–100% around it (measured at 30 m).
  A map sheet seems to be missing from the GT mosaic. The fix is in the input, not in the filter.

**Limitations:**
1. The neighbourhood median smooths the value (loses variation within the patch).
2. Windows of up to 1 km may pick neighbours from another patch of the same class.
3. The test uses herbaceous v4 and only eight windows; the fraction filled across Brazil will come from the statistics per
   stage (explorer panel, `preenchido` column).

## 6. Quality control

1. **Copy of each input:** the carbon Σ by biome must match between origin and copy within 0.1%.
2. **Coverage of each source in its classes**, measured **at 30 m** and **only inside the subset** (biome or BAP).
   - Two pitfalls found on 10/12/2026:
     - at a coarse scale, the GEE mean pyramid "leaks" values into neighbouring classes and invents coverage. Class 21 showed up to 97% LAPIG coverage, while the real figure is 0%;
     - a rectangular window that includes area outside the subset counts pixels outside the delivery as gaps. The BAP plateau showed 3% of savanna covered, while the real figure is 99%.
3. **Statistics of the final version** by biome × class × year: Σ carbon, Σ area and mean, for `v1_0` and `_ft01`,
   plus the fraction of pixels filled by gap filling.
4. Comparison with `alfa_v0_2_pre` (section 8) by biome, to explain level changes.

## 7. Known limitations

- **Spatial gaps** that temporal gap filling does not fill. Measured in windows not yet clipped by biome, so they are
  provisional:
  - mangrove (5): Caatinga 37–46%, Atlantic Forest 61–86%;
  - forest (3): Caatinga 77–84% in some windows.
  - Left for after the integration, to be measured within each biome's boundary.
- **Pixels outside the IBGE boundary**, for example mangrove on the coastline, do not receive a forest source. The rule for them is to be defined.
- **Herbaceous:**
  - no satellite model beats the biome median with significance;
  - Jong (Bagé) has a validated level only in the Pampa and does not discriminate pixel by pixel (Eliana's validation in the Ibirapuitã);
  - the Atlantic Forest has a single group of field points.
  - See the ladder in the herbaceous ATBD.
- **BAP:** the woody/herbaceous split is by an AGB threshold (30 Mg/ha), not by the Col. 11 class.
- **Pasture and mosaic:**
  - the LAPIG formula is a fixed factor on uGPP, without local field calibration in this integration;
  - the model was parameterized for pasture; in class 21 it is applied by extension;
  - LAPIG declares the Amazon, Cerrado, Atlantic Forest and Pantanal as valid; in the Caatinga and Pampa it is extrapolation;
  - the value comes from productivity (ANPP × `tau_ab`), not from a measurement of standing biomass.
- **Factor 0.47** fixed for all vegetation types.

## 8. Differences from `alfa_v0_2_pre` (02/12/2026)

| Item | alfa v0_2_pre | beta v1_0 |
|---|---|---|
| Backup sources | chain (ESA CCI, IFN+EBA, GPP) where the delivery was missing | none: a pixel without a source has no data |
| Forests | ESA/IFN+EBA in the Amazon, Atlantic Forest and Pampa (deliveries pending); Cerrado with LT | each GT's delivery, **without LandTrendr** |
| Herbaceous | GPP (campo_gpp) and Pampa QUENTE | Jong (CD) / Jong (Bagé) v5 |
| Class 21 | provisional GPP (code 107) | LAPIG / uGPP |
| Pasture | LAPIG v3 (Col. 11 collection) | LAPIG / uGPP on the Col. 11 grid |
| Class 29 | zeroed (code 98) | herbaceous value |
| BAP | Pantanal priority in all classes | only in native classes, without fallback |

## 9. Code

`../mapping/integration/`. The index of the input scripts is in the `README.md` of that folder.
