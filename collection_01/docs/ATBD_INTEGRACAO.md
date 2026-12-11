# ATBD: integration of aboveground carbon (MapBiomas Carbon, Collection 1, integration v1)

Version of 11/12/2026 (replaces the draft of 10/12). This document covers only the **integration**. The methods of
each input are in the ATBDs of the working groups (GTs) and teams. This folder also holds:

- `ATBD_herbaceous_v5.md`: native herbaceous vegetation, Jong (Bagé) and Jong (Carbon Data) v5;
- `ATBD_pasture_ugpp.md`: pasture and mosaic of uses from uGPP;
- `ATBD_agricultura_v2.md`: agriculture (Embrapa v2).

The code is in `../mapping/integration/` (scripts `integ_*`; the index of the input scripts is in its `README.md`).
Figures and logs mentioned below (`figuras/`, `logs/`) belong to the original working folder and are not in the
repository.

---

## 1. Product

| Item | Value |
|---|---|
| Variable | carbon in live aboveground biomass (AGC) |
| Unit | t C/ha |
| Period | 2013 to 2025, one band per year |
| Grid | MapBiomas Collection 11 grid (EPSG:4326, about 30 m) |
| Type | float32 (`agb_YYYY`) + source code as integer (`fonte_YYYY`) |
| Final version | **`carbono_agb_integrado_beta_v1_0_ft02`** (base → `_ft01` → `_ft02`) |

The central idea: **there is no single carbon model.** In each pixel and year, the Col. 11 cover class and the
IBGE biome select the delivery of the team that mapped that theme. The integrated map is a mosaic of specialized
sources, with the origin of each pixel recorded in the `fonte_YYYY` band.

### 1.1 Assets

Folder: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/integrado/`. All assets below are
publicly readable.

| Asset | What it is |
|---|---|
| `carbono_agb_integrado_beta_v1_0` | base version, no filter (rule of section 3) |
| `carbono_agb_integrado_beta_v1_0_ft01` | base + temporal gap filling (section 5) |
| `carbono_agb_integrado_beta_v1_0_ft02` | `_ft01` + spatial filling: **final version** |
| `carbono_agb_integrado_beta_v1_0_ft02_kg`, `_ft02_kg_classe`, `_ft02_t_int`, `_ft02_t_classe` | versions for the platform (section 6) |

## 2. Inputs

All are in float32 and t C/ha before the integration. The paths below are relative to
`projects/mapbiomas-brazil/assets/CARBON/MAPPING/`.

| Theme | Source | Origin asset | Transformation in the integration |
|---|---|---|---|
| Forest, Amazon | Amazon GT (EBA, RF sd_arvores v1, temporal interpolation) | `public_final_assets/entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp` | none (already AGB × 0.47) |
| Forest, Cerrado | Cerrado GT (IFN, RF sd_arvores v1) | `public_final_assets/entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1` | none (already AGB × 0.47) |
| Forest, Caatinga | Caatinga GT (IFN, px30, adjusted) | `public_final_assets/entregas/florestal_caatinga_gt_v1` | none. In the copy of the delivery (`../mapping/forest/caatinga/`), the GT's AGB (t/ha × 100, int32) was divided by 100, multiplied by 0.47 and mosaicked over the 49 basins per year |
| Forest, Atlantic Forest | Atlantic Forest GT (IFN v3, with the coast filled) | `COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono` | none (already × 0.47) |
| Forest, Pampa | Pampa GT (IFN v3, with the coast filled) | `COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono` | none (already × 0.47) |
| Herbaceous, Amazon, Cerrado and Caatinga | Jong (Carbon Data) v5, step 2 of the ladder | tiles of `HERBACEAS/BRASIL_v5/jong_cd` (and `jong_cd_f`, redone with the scene filter) | none (C factor 0.47) |
| Herbaceous, Atlantic Forest and Pampa | Jong (Bagé) v5, step 1 of the ladder | tiles of `HERBACEAS/BRASIL_v5/jong_bage` (and `jong_bage_f`) | none (C factor 0.5) |
| BAP (Pantanal and plateau), native classes | Pantanal team | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1` + `BAP_carbono_herbaceo_v1` | sum of both in the pixel |
| Pasture (15) and mosaic of uses (21) | LAPIG, recomputed from the GPW uGPP | `public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1` | none (see 4.3 and `ATBD_pasture_ugpp.md`) |
| Agriculture | Embrapa v2 (AGB only) | `public_final_assets/entregas/agricultura_brasil_embrapa_v2` | none (see 4.4 and `ATBD_agricultura_v2.md`) |
| Biome boundaries | IBGE 2026 | `public_final_assets/auxiliares/biomas_ibge_2026` | — |
| BAP boundary | Upper Paraguay Basin (FEATURE_ID 3 = Pantanal + plateau) | `public_final_assets/auxiliares/bap_pantanal_planalto` | — |
| Land cover | MapBiomas Col. 11 v3 | `projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3` | class 13 already comes as 77 |

- The herbaceous layers enter **directly from the tiles** (user decision on 11/12): in each tile the version redone
  with the scene filter (`_f`) is used where it exists, and the original otherwise. The national mosaics
  (`jong_cd_brasil`, `jong_bage_ma_pampa`) are not read by the integration.
- Agriculture v1 (`agricultura_brasil_embrapa_v1`) is kept only for comparison.

## 3. Integration rule

### 3.1 Class → source

| Group | Col. 11 classes | Source |
|---|---|---|
| Forest | 3 forest, 4 savanna, 5 mangrove, 6 floodable forest, 49 wooded sandbank vegetation | GT of the biome |
| Native herbaceous | 7 flooded savanna, 11 wetland, 12 grassland, 29 rocky outcrop, 50 herbaceous sandbank vegetation, 77 herbaceous-shrubby, 84 salt marsh | Jong (CD) v5 in the Amazon, Cerrado and Caatinga; Jong (Bagé) v5 in the Atlantic Forest and Pampa |
| Pasture and mosaic | 15, 21 | LAPIG / uGPP |
| Agriculture | 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa v2 |
| No vegetation | 23, 24, 25, 30, 31, 32, 33, 75 | 0 |

- **Savanna (4)** and **mangrove (5)** count as forest.
- **Rocky outcrop (29)** receives the herbaceous value. It stopped being set to zero on 10/12/2026.
- **Herbaceous vegetation in the Atlantic Forest and Pampa: Jong (Bagé) v5 is kept (code 21), and only in these two
  biomes** (decision of 11/12/2026). See the historical note in section 5.3.

**Summary figure:** `figuras/slide_integracao_2020.png` (`integ_06_slide_sintese.py`): aboveground carbon of Brazil
(coarse, 0.04°) with the IBGE biome boundaries, the exploded view of an area in southern Mato Grosso (one cover group
per layer) and the five groups with the MapBiomas classes of each.

**Figure (exploded view, static):** `figuras/camadas_<window>_2020.png`, made by `integ_05_camadas_explodidas.py`.
The animation (`.gif`) is only for presentations; it is not part of the ATBD.
The integrated map opens into layers, one per source: each layer only has a value where the rule chooses that
source, and the sum of the layers is the integrated map. Windows: BAP border in the Cerrado (MT), Campos Gerais (PR)
and Novo Progresso (PA). The side-by-side panel version is `figuras/algebra_*.png` (`integ_04`). These figures were
made with herbaceous v4 (Jong CD) as a stand-in and must be redone with v5 [TO FILL: redo figures with _ft02].

### 3.2 Upper Paraguay Basin (BAP)

Inside the BAP boundary, **and only in the native classes** (forest and herbaceous), the delivery of the Pantanal team
is used, in any biome: Pantanal with 150 thousand km², Cerrado with 178 thousand km² and Amazon with 35 thousand km².
The pixel value is the sum of the BAP forest and herbaceous layers. The anthropic classes inside the BAP follow the
national rule.

Where the BAP has no value in a native class, the pixel has no data in the base version. **There is no fallback to
the biome GT.** In 2020, on a point grid only inside the BAP, 99% of the native pixels of the plateau and 100% of
those of the Pantanal have a value.

### 3.3 Order and precedence

Each pixel falls into exactly one group, by class, and into one source, by biome and BAP. There is no chain of backup
sources: where the chosen source has no value, the pixel has no data and the code `fonte_YYYY` = 0. This is a design
decision, so that each pixel has a single traceable origin. The remaining gaps are handled by the `_ft01` and
`_ft02` filters (section 5), which only fill from values of the map itself.

## 4. Conversions and standardization

### 4.1 Carbon factor

| Source | C factor (t C per t of dry biomass) |
|---|---|
| GT forests, BAP | 0.47 (applied in each team's delivery) |
| Herbaceous, Jong (Carbon Data) v5 | 0.47 |
| Herbaceous, Jong (Bagé) v5 | **0.5**, Eliana's factor in the original script (user decision on 10/12/2026) |
| Pasture and mosaic (uGPP) | carbon comes directly from productivity in carbon (see `ATBD_pasture_ugpp.md`) |
| Agriculture v2 | 0.47, including in the Pampa |

### 4.2 Herbaceous v5 (summary; full method in `ATBD_herbaceous_v5.md`)

- **Imagery:** HLS L30 + S30 v002, Fmask bits 0–3 = 0, inverse Roy 2016 harmonization (OLI → ETM+).
- **E0:** Eliana's equation per scene, exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2), in kg of dry
  biomass per ha.
- **Growing season per biome:** Amazon and Cerrado Oct–Apr; Atlantic Forest and Pantanal Oct–Mar; Pampa Sep–Mar;
  Caatinga Feb–Apr. The band carries the start year of the season.
- **Jong (Bagé):** cloud < 80%, clamp(0, 3000) kg per scene, mean of the scenes of the season, × 0.5.
- **Jong (Carbon Data):** cloud < 40%, cap of 20,000 kg per scene on E0, ln B = a′ + β·ln E0 per stratum (biome +
  Wet) with Duan correction, applied month by month and averaged over the months of the season, × 0.47.
- **Scene filter:** the whole HLS scene is discarded when more than 10% of its valid pixels, in the tile, have raw E0
  above 20,000 kg of dry biomass per ha. This is an Fmask failure (e.g., the L30 scene of 18/10/2025 over Campos
  Gerais).
- **Mask:** Col. 11 classes 7, 11, 12, 29, 50, 77 and 84 (classes 4 and 15 are used only in comparisons).

### 4.3 Pasture and mosaic (summary; full method in `ATBD_pasture_ugpp.md`)

- Aboveground C (t C/ha) ≈ 0.001732 × uGPP (gC/m²/year, Global Pasture Watch v1-1), reconstructed from the LAPIG
  formula.
- Classes 15 and 21. The LAPIG asset has **0% coverage in class 21**, so uGPP is recomputed for both.
- In class 15, the export/LAPIG ratio is between 0.997 and 1.006 per year and biome.

### 4.4 Agriculture v2 (summary; full method in `ATBD_agricultura_v2.md`)

- **Live aboveground biomass (AGB) only**, C factor 0.47 for all agriculture.
- Sugarcane (20): municipal stock of Hernandes et al. (2026) × 0.676 (aboveground fraction recomputed with 0.47).
  Silviculture (9): municipal stock of Batista et al. (2025), without the root:shoot term. Other crops: see the
  specific ATBD.
- 13 bands `b2013`–`b2025`, float32, t C/ha, checked on 11/12/2026. Code in `../mapping/agriculture/v2/`.

### 4.5 Format

- Every input and output is float32 or scaled integer, **never double**. Agriculture v1 came as double and was
  converted.
- Delivery bands renamed to `b2013`–`b2025`.
- Mandatory properties in each delivery: `origem`, `responsavel`, `data_copia`, `script`, `sha1`, `transformacao`,
  `unidade`.

## 5. Versions and filters

| Version | What it does |
|---|---|
| `beta_v1_0` (base name) | applies the rule of section 3, fills nothing |
| `beta_v1_0_ft01` | **temporal gap filling** within the same class group |
| `beta_v1_0_ft02` | **spatial neighbourhood** within the same class, on top of `_ft01`. **Final version** (entered the export chain on 11/12/2026) |

**Order:** base version → `_ft01` → `_ft02`. Each filter reads the saved asset of the previous one. No filter changes
an existing value: both only fill pixels without value in a class that should have carbon (forest, herbaceous,
pasture and mosaic, agriculture). The "no vegetation" classes already come out of the base with 0.

The export is chained (`integ_03_exportar_encadeado.py`): base → check of the saved asset (26 bands, types, no
negative value nor value > 1000 t C/ha, coverage per biome × group in a 30 m sample ≥ 90%) → `_ft01` → check →
`_ft02` → check → platform versions. If a check fails, the next step is not exported.

Figures: `figuras/slide_filtros.png` (scheme of the two filters) and `figuras/exemplo_ft02_2020.png` (real example in
the mangroves of Paranaguá and Jaguaribe).

### 5.1 `_ft01`, in time (`integ_02_ft01_gapfill.py`)

- A pixel without value in a year looks for the nearest year in which it was **in the same class group** (forest,
  herbaceous, pasture and mosaic, agriculture, no vegetation) and had a value: first in the past, then in the future
  (user decision on 10/12/2026).
- So forest carbon does not pass to pasture in the year of deforestation: the pasture looks for a pasture value in
  the following years.
- If the pixel never had a value in that group, it stays without data. `_ft01` does not solve spatial gaps.
- Mark in `fonte_YYYY`: source code + 200 (inherited from the past) or + 300 (inherited from the future).

### 5.2 `_ft02`, in space (`integ_08_ft02_espacial.py`)

Approved and chained into the export on 11/12/2026 (it was a proposal before).

- A pixel still without value after `_ft01` receives the **median of the neighbours of the same Col. 11 class in that
  year**, in growing windows 3×3 → 5×5 → 9×9 → 17×17 → 33×33 pixels (about 1 km). The first window that has a
  neighbour of the same class with a value is used.
- **Same-class neighbourhood only. There is no stratum median** (class × biome × year) as a last resort: in the test,
  what remains after the neighbourhood is mostly missing data in the input itself, and filling it with a regional
  median would hide the problem. What remains stays without data.
- Mark in `fonte_YYYY`: **400 + code of the dominant source** (mode) of the neighbours used, with the origin code
  taken from `_ft01` (remainder of the division by 100). E.g.: 401 = neighbours from the Amazon GT; 420 = neighbours
  from Jong (CD).
- Asset pyramid: mean for `agb_YYYY` and mode for `fonte_YYYY`.

**In-memory test (2020, herbaceous v4 as stand-in)**, in % of the pixels of the classes that should have carbon, in
windows of about 0.1° × 0.1°:

| Window | No data in the base | Filled by `_ft01` | Filled by `_ft02` | Still without data |
|---|---|---|---|---|
| Amazon / Novo Progresso | 0.02% | 0.02% | 0.004% | 0 |
| Cerrado / BAP border (MT) | 0.08% | 0.02% | 0.06% | 0 |
| Caatinga / Bahia backlands | 0.001% | 0 | 0.001% | 0 |
| Caatinga / Jaguaribe mangrove (CE) | 29.7% | 0 | 6.7% | **23.0%** |
| Atlantic Forest / Campos Gerais | 0 | 0 | 0 | 0 |
| Atlantic Forest / Paranaguá mangrove (PR) | 6.0% | 0 | 5.9% | 0.14% |
| Pampa / Campanha | 0.53% | 0.41% | 0.12% | 0 |
| Pantanal / Nhecolândia | 0.18% | 0.08% | 0.10% | 0 |

- Outside the mangroves, the base already covers more than 99.4% and the two filters close the rest.
- In the Paranaguá mangrove, `_ft02` solves almost everything: these are thin edges of mangrove (5) and wooded
  sandbank vegetation (49), almost always in the 3×3 window.
- In the Jaguaribe, 23% remain, almost all forest (class 3). It is not an edge: the Caatinga GT forest layer has no
  value in a block with a straight latitude cut, with 0% of values against 93–100% around it (measured at 30 m). A
  tile seems to be missing in the GT mosaic. The fix is in the input, not in the filter.
- Filled fraction for the whole of Brazil, per step: [TO FILL: _ft02 numbers — % of area filled by _ft01 and by
  _ft02 and % still without data, per biome × group, from `integ_19` (source 2xx, 3xx, 4xx, 0)].

**Limitations of `_ft02`:**
1. The neighbourhood median smooths the value (loses the variation inside the patch).
2. Windows of up to 1 km may take neighbours from another patch of the same class.
3. The test above uses herbaceous v4 and only eight windows.

### 5.3 Historical note: the `_alt_jongcd` alternative (cancelled)

On 10/12/2026 an alternative base version was prepared, `carbono_agb_integrado_beta_v1_0_alt_jongcd`, which used
Jong (CD) v5 also for the herbaceous vegetation of the Atlantic Forest and Pampa (code 20). On 11/12/2026 the
alternative was **cancelled**: Jong (Bagé) v5 is kept in these two biomes. The `_alt_jongcd` asset is not public,
has no `_ft01` or `_ft02` and is not part of the product. In the code, the `herb_ma_pampa` argument of `montar()`
(`integ_01`) still exists, with default `jong_bage`.

### 5.4 Codes of `fonte_YYYY`

| Code | Source |
|---|---|
| 0 | no data |
| 1, 2, 3, 4, 5 | forest: Amazon, Cerrado, Caatinga, Atlantic Forest, Pampa GT |
| 10 | BAP (Pantanal team) |
| 20 | herbaceous Jong (Carbon Data) v5 |
| 21 | herbaceous Jong (Bagé) v5 |
| 30 | pasture and mosaic LAPIG / uGPP |
| 40 | agriculture Embrapa v2 |
| 90 | no vegetation, value 0 on purpose |
| 2xx / 3xx | filled by `_ft01` from the past / from the future (xx = source code) |
| 4xx | filled by `_ft02` with neighbours of the same class (xx = dominant source of the neighbours) |

`fonte_YYYY` itself is the quality band: < 100 = original value; 2xx and 3xx = `_ft01`; 4xx = `_ft02`; 0 = still
without data.

## 6. Versions for the platform

Made from the saved `_ft02` by `integ_16_plataforma_kg.py` (functions `kg`, `kg_classe`, `t_int` and `t_classe`), on
the same grid and in the same folder `public_final_assets/integrado/`, with bands `agb_2013`–`agb_2025`. Pixels
without carbon in `_ft02` remain masked in all of them.

| Asset | Encoding | Type | Decode | Pyramid |
|---|---|---|---|---|
| `_ft02` | t C/ha | float32 | — | mean |
| `_ft02_kg` | round(t C/ha × 1000) = kg C/ha | int32 | t C/ha = v / 1000 | mean |
| `_ft02_kg_classe` | round(t C/ha × 1000) × 100 + Col. 11 class of the same year | int32 | class = v % 100; kg C/ha = v // 100 | `sample` |
| `_ft02_t_int` | round(t C/ha), no clamping | uint16 | t C/ha = v | mean |
| `_ft02_t_classe` | round(t C/ha) × 100 + Col. 11 class of the same year | int32 | class = v % 100; t C/ha = v // 100 | [TO FILL: confirm the pyramid policy of `_t_classe`; `sample` is expected] |

- **Carbon 0** (classes without vegetation) stores only the class: v = 0 × 100 + class.
- **Why int32:** int16 does not fit (32,767 kg = 32.8 t C/ha, and the mean of the Amazon forest exceeds 80 t C/ha).
  The int32 of `_kg_classe` fits up to 21,474 t C/ha (2³¹ / 100,000); GEE's `toInt32` saturates, it does not wrap.
- **Why uint16 in `_t_int`:** the code chooses uint8 only if the rounded maximum fits in 255; the exported version is
  uint16.
- **Decoding check:** in a 30 m sample, **1,999 of 1,999 pixels with carbon decode correctly**
  (kg = round(t × 1000); kg_classe // 100 = kg; kg_classe % 100 = Col. 11 class).
- Regional means and sums should be computed on `_ft02` (float32) or `_ft02_kg`. `_ft02_t_int` loses up to
  0.5 t C/ha per pixel: [TO FILL: difference of the Brazil and per-biome totals between `_ft02` and `_ft02_t_int`,
  table `_arredondamento_30m`, only if exported].

## 7. Quality control and validation

### 7.1 Process checks

1. **Copy of each input:** the Σ of carbon per biome must match between origin and copy within 0.1%.
2. **Coverage of each source in its classes**, measured **at 30 m** and **only inside the cut** (biome or BAP).
   - Two pitfalls found on 10/12/2026:
     - at coarse scale, GEE's mean pyramid "leaks" values into neighbouring classes and invents coverage. Class 21 appeared with up to 97% LAPIG, and the real value is 0%;
     - a rectangular window that takes area outside the cut counts pixels outside the delivery as gaps. The BAP plateau appeared with 3% of savanna covered, and the real value is 99%.
3. **Check of each saved asset** in the export chain (bands, types, value range, coverage ≥ 90% per biome × group),
   before the next step is exported.

### 7.2 Statistics of `_ft02` (`integ_18_estatisticas_ft02.py`)

Two tables per year (2013–2025), at 30 m on the Col. 11 grid:

- **A:** state (UF) × biome × BAP × Col. 11 class;
- **B:** municipality × state × biome × BAP × Col. 11 class.

Columns: total area, area without value in `_ft02`, carbon (Σ t C/ha × ha) and mean density (t C/ha) over the area
with value. State, biome (IBGE 2026) and municipality boundaries from IBGE.

| Cut | 2013 | 2025 | Change |
|---|---|---|---|
| Brazil (Gt C) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Amazon | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Caatinga | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Cerrado | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Atlantic Forest | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Pampa | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Pantanal | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |

| Class group | Area with value (million ha) | Carbon 2025 | Mean density (t C/ha) |
|---|---|---|---|
| Forest | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Native herbaceous | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Pasture and mosaic | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Agriculture | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |

### 7.3 Tables by source (`integ_19_explorador_fontes.py`)

One table per year, on each saved step (base, `_ft01`, `_ft02`), grouped by state × biome × BAP × Col. 11 class ×
**source** (`fonte_YYYY`). The same table gives the integrated map (summing the sources), each input as it entered the
integration (filtering by code) and the area filled by each filter (2xx, 3xx, 4xx). The tables feed the biomass
explorer (`../tools/biomass_explorer/`).

| Source | Area with value 2025 (million ha) | Carbon 2025 | Mean density (t C/ha) |
|---|---|---|---|
| Forest GTs (1–5) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| BAP (10) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Jong (CD) v5 (20) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Jong (Bagé) v5 (21) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| LAPIG / uGPP (30) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Embrapa v2 (40) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Filled by `_ft01` (2xx, 3xx) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| Filled by `_ft02` (4xx) | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] | [TO FILL: _ft02 numbers] |
| No data (0) | [TO FILL: _ft02 numbers] | — | — |

### 7.4 Forest validation (`integ_23_validacao_florestas.py`, `integ_23b`, `integ_23c`)

Validation of the forest classes (forest and savanna) of the integrated map against two references independent of
the integration. The extracted tables carry no coordinates, only identifiers of cells of about 55, 110 and 150 km.

- **IFN:** subplots of the National Forest Inventory (polygons), mean of each product in the year of measurement (or
  the nearest year), read at 10 m and weighted by the area of the native pixel, with the Col. 11 forest and savanna
  fraction. The GT products of the Cerrado, Atlantic Forest, Pampa and Caatinga were trained or adjusted with the IFN,
  and the comparison with the IFN is "in-sample" for them (marked with *).
- **GEDI L4A:** 100 m pixels (2020–2022, good quality) with ≥ 60% forest and savanna in Col. 11 in the year and in
  2016, up to 1,500 per biome and year; products aggregated to 100 m.

Metrics per product × biome (and × physiognomy, for the IFN), with p = product and o = observed:

- error factor = exp(RMSE(ln(p + 1) − ln(o + 1)));
- bias % = (mean p − mean o) / mean o;
- Spearman r;
- MD = mean(p − o) and MAD = mean|p − o|, with MAD split into **quantity** = |MD| and **allocation** = MAD − |MD|
  (Pontius and Millones 2011; Pontius and Si 2014);
- benchmark: the mean of the biome (and of the physiognomy, for the IFN) without the ~150 km block of the point.

| Biome | Reference | n | Error factor | Bias % | r | MD (t C/ha) | MAD (t C/ha) | Quantity / allocation |
|---|---|---|---|---|---|---|---|---|
| Amazon | IFN | [TO FILL: _ft02 numbers] | | | | | | |
| Amazon | GEDI | [TO FILL: _ft02 numbers] | | | | | | |
| Cerrado | IFN* | [TO FILL: _ft02 numbers] | | | | | | |
| Cerrado | GEDI | [TO FILL: _ft02 numbers] | | | | | | |
| Caatinga | IFN* | [TO FILL: _ft02 numbers] | | | | | | |
| Caatinga | GEDI | [TO FILL: _ft02 numbers] | | | | | | |
| Atlantic Forest | IFN* | [TO FILL: _ft02 numbers] | | | | | | |
| Atlantic Forest | GEDI | [TO FILL: _ft02 numbers] | | | | | | |
| Pampa | IFN* | [TO FILL: _ft02 numbers] | | | | | | |
| Pampa | GEDI | [TO FILL: _ft02 numbers] | | | | | | |
| Pantanal (BAP) | IFN | [TO FILL: _ft02 numbers] | | | | | | |
| Pantanal (BAP) | GEDI | [TO FILL: _ft02 numbers] | | | | | | |

Figures: `figuras/validacao_florestas/*.png` (error factor per biome and Pontius decomposition)
[TO FILL: _ft02 figures].

### 7.5 Herbaceous validation

Done at model level, on the field database (LOGO of 150 km): see `ATBD_herbaceous_v5.md`. Pasture and mosaic have no
field validation in this integration (see `ATBD_pasture_ugpp.md`).

### 7.6 Units when presenting numbers

- Totals: Gt C from 0.1 Gt C upwards; "million t C", written out, between that and 1 million t C; t C below that.
- Density: t C/ha.

## 8. Known limitations

- **Spatial gaps** in the inputs that no filter solves (e.g., the Caatinga GT block without value in the Jaguaribe).
  The fix is in the input. The area still without data in `_ft02` comes from the tables in section 7.3.
- **Pixels outside the IBGE boundary**, for example mangrove on the coastline, receive no forest source. The rule for
  them is still to be defined.
- **Herbaceous** (details in `ATBD_herbaceous_v5.md`):
  - no satellite model beats the biome median with significance;
  - Jong (Bagé) falls below the field values outside the Pampa and has a validated level only in the Pampa (Eliana's
    validation in Ibirapuitã), without discriminating pixel by pixel;
  - the Atlantic Forest has a single group of field points.
- **BAP:** the woody/herbaceous split is by a threshold of woody aboveground biomass (30 t of dry biomass per ha,
  before conversion to carbon), not by the Col. 11 class.
- **Pasture and mosaic:** fixed factor on uGPP, without field calibration; in class 21 and in the Caatinga and Pampa it
  is an extrapolation (see `ATBD_pasture_ugpp.md`).
- **C factor** fixed per source (0.47, or 0.5 in Jong (Bagé)) for all physiognomies.

## 9. History

- `alfa_v0_2_pre` (02/12/2026): previous version, with a chain of backup sources. It is no longer a quality-control
  reference; validation is now against field data (section 7).
- `beta_v1_0` (10/12/2026): rule by class and biome, without backup sources.
- `_ft01` (10/12/2026) and `_ft02` (approved on 11/12/2026).
- `_alt_jongcd`: cancelled on 11/12/2026 (section 5.3).

## 10. Code

`../mapping/integration/`. Main scripts:

| Script | What it does |
|---|---|
| `integ_01_beta_v1_0.py` | integration rule (base version) |
| `integ_02_ft01_gapfill.py` | `_ft01` |
| `integ_08_ft02_espacial.py` | `_ft02` |
| `integ_03_exportar_encadeado.py` | chained export with checks |
| `integ_16_plataforma_kg.py` | versions for the platform |
| `integ_18_estatisticas_ft02.py` | statistics by state and municipality |
| `integ_19_explorador_fontes.py` | tables by source |
| `integ_23_validacao_florestas.py`, `integ_23b_metricas_florestas.py`, `integ_23c_pagina_florestas.py` | forest validation |

