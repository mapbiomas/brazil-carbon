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

The field data are not in this repository. The herbaceous README explains how to make the map with the published coefficients and how to refit the model with data from Carbon Data or another database.

The code and text in this folder were written with the help of an AI assistant (Claude, by Anthropic). The rules, decisions and checks are the team's, who reviewed the results and are responsible for the content.
