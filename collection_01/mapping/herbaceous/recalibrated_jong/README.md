# Recalibrated Jong

The two herbaceous maps of Collection 1 are made here: the original Jong, with the coefficients of Fonseca (2004), and the recalibrated Jong, the same model refitted per biome to field measurements. The model and where each map is used are described in the [herbaceous README](../README.md).

## v5: the maps

[`v5/`](v5/) runs in Google Earth Engine and exports one 1:250,000 map sheet at a time, then joins the sheets into a national image.

`v5_00_e0_comum.py` holds what the two maps share: the growing season of each biome, the HLS scenes and their cloud filters, the conversion of HLS to ETM+ reflectance and the export by map sheet. `v5_01_jong_bage.py` makes the original Jong and `v5_02_jong_cd.py` the recalibrated one, which reads its coefficients from [`../03_saidas/28_coeficientes_v4.csv`](../03_saidas/28_coeficientes_v4.csv).

The other scripts were checks on the maps. `v5_03` tests the maps in small windows inside each biome before any export, `v5_04` compares v4 with v5 by biome, `v5_07` looks at the very high values the v4 map had in the Campos Gerais (Paraná), `v5_09` lists the HLS scenes with undetected cloud, which led to the scene filter, and `v5_12` compares the original and the recalibrated Jong in the Mata Atlântica and the Pampa against the field data.

## field_points_and_validation: the fit

[`field_points_and_validation/`](field_points_and_validation/) prepares the field measurements, fits the model and runs the spatial cross-validation, leaving out one group of sites (within 150 km) at a time. The scripts are numbered in the order of the work, so the early ones are tests that led to the later ones. The map depends on two of them: `28a_base_canonica.py`, which builds the calibration units, and `28b_coeficientes_v4.py`, which writes the coefficients. `35_erros_v5.py` computes the errors shown in the ATBD. The folder has its own README with the order of the scripts and the terms they use (E0, escada, degrau, pureza).

## gee_point_extraction: data at the field sites

[`gee_point_extraction/`](gee_point_extraction/) extracts from Earth Engine what the fit needs at each field site. `01_extrair_mensal_pontos.js` and `01c` take monthly Landsat reflectance with the preprocessing of the original model, `01d` does the same with HLS, `01e` takes the twelve months of the sampling year, `01f` the fire history, `01h` the spectral indices, `01j` the land cover in the 3 × 3 pixels around the plot and `01k` the woody canopy cover. `01i` samples the published maps at the field sites for the explorer, `01l` measures the area of the herbaceous classes in each map sheet and `01n` downloads a simplified biome boundary for figures.

## Older versions

[`previous_versions_v3_v4/`](previous_versions_v3_v4/) and [`jong_bage_landsat_superseded/`](jong_bage_landsat_superseded/) are earlier versions of the maps, kept as history. They read coefficient tables that are not published.

## Scenes and cloud

Scenes enter the average when the cloud cover given in the HLS metadata is below 80% (original Jong) or below 40% (recalibrated Jong; scenes up to 80% only fill Caatinga pixels left without a scene). Pixels flagged as cirrus, cloud, adjacent to cloud or cloud shadow (Fmask bits 0 to 3) are removed. A scene is also dropped from a whole map sheet when more than 10% of its valid pixels have estimates above 20,000 kg DM/ha, a sign of undetected cloud.

Biomes follow the IBGE 2026 boundaries. Coastal pixels outside these boundaries are assigned the growing season of the predominant biome in their map sheet.

## Running the code

Script names and code comments are in Portuguese. The scripts were written for a working folder with `01_dados/` (inputs) and `03_saidas/` (outputs) next to the code folder `02_codigo/`. These folders are not in the repository, so the paths need adjusting before running. The one file published from them is [`03_saidas/28_coeficientes_v4.csv`](../03_saidas/28_coeficientes_v4.csv), with the eight rows of recalibrated Jong coefficients used in the map (one per stratum and one for Brazil as a whole), written by `28b_coeficientes_v4.py` and read by `v5_02_jong_cd.py`. The other model steps compared during the recalibration are not published; they are recomputed by `28b_coeficientes_v4.py` from the field data.

To make the map without recalibrating, the published coefficients are enough: run the scripts in [`v5/`](v5/) in Google Earth Engine, with no field data. For one map sheet:

```
python v5_02_jong_cd.py --enviar --carta SF-23-V-A
```

Before running, set your own Earth Engine project and output folder in `v5_00_e0_comum.py` (`ee.Initialize` and `PASTA`). The scripts read the map sheet grid (`projects/mapbiomas-workspace/AUXILIAR/cartas`) and the IBGE 2026 biome limits (`projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026`), which need read access. The first run computes the biomes of each sheet and saves them in `03_saidas/33_v5_cartas_biomas.csv`. Without `--carta`, they read the list of sheets from `03_saidas/20_cartas_lista.txt`, one sheet name per line. We ran 549 sheets: the 558 `grid_name` values of the grid minus nine border and coastal sheets (NA-20-V-A, NA-21-V-D, NA-22-X-A, NB-20-Y-C, NB-21-Y-A, SB-18-Z-A, SC-18-X-A, SC-19-Y-D, SF-24-Y-C).

To recalibrate the model or repeat the validation, download the field measurements from Carbon Data (or use any other database). They are not in this repository. With a different set of measurements, the coefficients and the errors will differ from the ones published here. The scripts in [`field_points_and_validation/`](field_points_and_validation/) and [`gee_point_extraction/`](gee_point_extraction/) record how the selection, the spectral extraction, the fit and the leave-one-group-out validation were done, in the order of their numbers. They read intermediate tables written by earlier steps in the working folder, and to run them with another database those tables have to be rebuilt in the same structure. The scripts in `previous_versions_v3_v4/` used coefficient tables that are not published and do not run with the table above.

The code and text in this folder were written with the help of an AI assistant (Claude, by Anthropic). The rules, decisions and checks are the team's, who reviewed the results and are responsible for the content.
