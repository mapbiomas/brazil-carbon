# MapBiomas Carbon — Collection 1 (beta)

Annual maps (2013–2025) of aboveground biomass carbon (t C/ha, 30 m) for Brazil, on the grid of MapBiomas Collection 11, and the integration of all themes into a single map.

## Integrated map

The integrated map of Collection 1 (beta) is in Earth Engine at `projects/mapbiomas-public/assets/brazil/carbon/collection1/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1`. It is one image with 13 bands, `aboveground_biomass_carbon_2013` to `aboveground_biomass_carbon_2025`, in t C/ha.

```javascript
var carbon = ee.Image('projects/mapbiomas-public/assets/brazil/carbon/collection1/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1');
var c2025 = carbon.select('aboveground_biomass_carbon_2025');  // t C/ha
Map.addLayer(c2025, {min: 0, max: 150}, 'Aboveground carbon 2025');
```

Collection 1 is a beta release: values may still change. It is suited to a single year; do not use the time series to estimate emissions. It should not be used to make decisions.

## Structure

Four parts: `mapping/` holds the mapping methods for each theme and the integration; `tools/` holds tools that use the maps, such as the biomass explorer; `docs/` holds the documentation; `data/` holds aggregated tables.

| Folder | Contents |
|---|---|
| `docs/pantanal_bap/` | methodological summary of the Bacia do Alto Paraguai (BAP) maps, by the Pantanal team |
| `mapping/forest/atlantic_forest/` | Mata Atlântica and Pampa, forest stratum (joint work with the Mata Atlântica working group, GT): National Forest Inventory (IFN) samples with covariates in the year of collection, choice of method, biomass maps at 30 m and 100 m, coastal patch and standardization in t C/ha per year (`step_01` to `step_04`) |
| `mapping/forest/caatinga/` | float32 copy of the forest map by the Caatinga GT |
| `mapping/forest/pantanal_bap/` | BAP, forest stratum (Pantanal team), including the delivery of both strata |
| `mapping/herbaceous/` | native herbaceous vegetation: overview, model names and credits in the folder README |
| `mapping/herbaceous/recalibrated_jong/v5/` | current herbaceous maps: original Jong (coefficients of Fonseca, 2004, calibrated in Bagé, Campanha gaúcha) and recalibrated Jong (coefficients per biome fitted to field points by the MapBiomas Carbon team), by season in each biome, with HLS |
| `mapping/herbaceous/recalibrated_jong/field_points_and_validation/` | preparation of the field data, recalibration and grouped cross-validation |
| `mapping/herbaceous/recalibrated_jong/gee_point_extraction/` | extraction of time series in GEE at the field points |
| `mapping/herbaceous/recalibrated_jong/previous_versions_v3_v4/` | exports and statistics of earlier herbaceous maps (history) |
| `mapping/herbaceous/recalibrated_jong/jong_bage_landsat_superseded/` | first version of the original Jong map, with Landsat (history; replaced by the maps in `v5/`) |
| `mapping/herbaceous/original_jong/` | the author's code, by Eliana Fonseca (UFRGS), unchanged copy; origin in `ORIGIN.md`. It is not the map called "original Jong", which is produced in `recalibrated_jong/v5/` |
| `mapping/herbaceous/pantanal_bap/` | BAP, herbaceous stratum (Pantanal team) |
| `mapping/agriculture/` | agriculture (current Embrapa delivery): aboveground biomass only, carbon fraction 0.47 (sugarcane, forest plantation, temporary and perennial crops); `v2/`, `v1_float32_copy/` and `figures/`, see the folder README |
| `mapping/pasture/` | pasture (15) and mosaic of uses (21), current code: LAPIG v5 in class 15 and the uGPP of Global Pasture Watch, converted, in class 21. In the current release it applies outside the Pantanal biome |
| `mapping/pasture_mosaic_ugpp/` | first release (history), with another conversion factor; superseded by `mapping/pasture/` |
| `mapping/integration/v3/` | current code: in the Pantanal biome, the maps of the Pantanal team are used also in pasture, mosaic of uses, water and areas without vegetation; agriculture stays with Embrapa. It starts from the maps of `v2/` and writes the eleven final maps |
| `mapping/integration/v2/` | base of the current maps: the full sequence, from the inputs to ten final maps, with the check against the published maps |
| `mapping/integration/` | first release (history): base version, `_ft01` (temporal gap filling within the same class group), `_ft02` (spatial filter), chained export, statistics (`integ_12`, `12b`, `12c`, `14`, `18`), platform versions (`integ_16`), explorer data (`integ_19`, `20`) and comparison of the forest maps (`integ_23`), all in the same folder because they import each other |
| `tools/biomass_explorer/` | tool: biomass explorer (statistics and pages); `site/` holds the pages, served by GitHub Pages at <https://mapbiomas.github.io/brazil-carbon/> (Portuguese, with Spanish and English) |
| `data/` | aggregated table of the 4th National Communication (4CN); column dictionary and source codes of the integration tables in `data/README.md` |

## Releases

The folder and file names keep the order in which the maps were made. The terms used in the READMEs are:

| Term | Maps | Code |
|---|---|---|
| first release | first complete integration | `mapping/integration/` |
| previous release | pasture and mosaic of uses updated | `mapping/integration/v2/` |
| current release | the maps published as Collection 1 (beta): previous release with the Pantanal biome updated | `mapping/integration/v3/` |

## Conventions

- GEE project `mapbiomas-brazil`.
- Exports only in float32 or scaled integer, never float64.
- Maps with the IBGE biome boundaries (2026).

## Data not included

The scripts read data that is not in the repository: the field points in `01_dados/restrito/` (coordinates and measurements with restricted use) and the Embrapa municipal spreadsheets in `mapping/agriculture/v2/entradas/`. Outputs (`03_saidas/`) and logs are also left out, except `mapping/herbaceous/03_saidas/28_coeficientes_v4.csv`, the table of coefficients per biome used by the current herbaceous maps.

Script, function and variable names, and most code comments, are in Portuguese.
