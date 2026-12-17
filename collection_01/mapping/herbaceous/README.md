# Native herbaceous vegetation

Code for the carbon map of native grasslands and other herbaceous vegetation (MapBiomas Collection 11 classes 7, flooded savanna; 11, wetland; 12, grassland; 29, rocky outcrop; 50, herbaceous sandbank vegetation (restinga); 77, herbaceous and shrub formation; and 84, salt marsh), 2013–2025, 30 m, t C/ha. The official description of the method is the ATBD of MapBiomas Carbon Collection 1.

## The Jong model

The map starts from the Jong model, developed by Fonseca (2004, UFRGS) for native grasslands:

Fonseca, E. L. (2004). *Desenvolvimento de modelo da disponibilidade de fitomassa aérea para formações campestres naturais a partir de dados espectrais orbitais e agrometeorológicos.* https://doi.org/10.13140/RG.2.2.27192.30723

We use the spectral part of the model, which estimates aboveground herbaceous biomass (kg DM/ha) from red, SWIR1 and SWIR2 reflectance:

```
biomass = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2)
```

where DM is dry matter and reflectance ranges from 0 to 1.

The MapBiomas Carbon team produced two versions of the map with it:

| Name | What it is | Carbon factor |
|---|---|---|
| Original Jong | the model with the coefficients of Fonseca (2004), calibrated in Bagé, in the Campanha gaúcha (Pampa), applied to HLS reflectance (Landsat and Sentinel-2) converted to ETM+ equivalents following Roy et al. (2016), averaged over each biome's growing-season scenes, with each scene capped at 3,000 kg DM/ha as in the author's code | 0.5 |
| Recalibrated Jong | the same model with coefficients per biome fitted to the field points by the MapBiomas Carbon team, with a separate stratum for wet areas (classes 7 and 11): ln B = a′ + β·ln Jong, back-transformed with Duan's smearing estimator | 0.47 |

The original Jong map is ours and is produced in [`recalibrated_jong/v5/`](recalibrated_jong/v5/). It is not the folder [`original_jong/`](original_jong/), which holds the author's code. In asset and file names the two maps appear as `jong_bage` (original) and `jong_cd` (recalibrated).

The recalibrated Jong is used in Amazônia, Cerrado and Caatinga. The Pampa uses the original Jong because the model was developed there. Mata Atlântica also uses it, as a conservative choice: its field data come from a single spatial group, so the recalibration cannot be validated there. Its southern grasslands were assumed to be similar to those of the Pampa, which still needs testing.

Scenes enter the average when the cloud cover given in the HLS metadata is below 80% (original Jong) or below 40% (recalibrated Jong; scenes up to 80% only fill Caatinga pixels left without a scene). Pixels flagged as cirrus, cloud, adjacent to cloud or cloud shadow (Fmask bits 0 to 3) are removed. A scene is also dropped from a whole map sheet when more than 10% of its valid pixels have estimates above 20,000 kg DM/ha, a sign of undetected cloud.

Biomes follow the IBGE 2026 boundaries. Coastal pixels outside these boundaries are assigned the growing season of the predominant biome in their map sheet. The ATBD and the [herbaceous page of the explorer](https://mapbiomas.github.io/brazil-carbon/collection_01/tools/biomass_explorer/site/explorador-biomassa/herbaceas/) describe which version is used in each biome and how each compares with the field data.

## Pantanal

In the Pantanal, the herbaceous map is the delivery of the Upper Paraguay Basin (BAP) team: Eduardo Rosa, Julya Paes and Mariana Dias. It uses gross primary productivity from Global Pasture Watch, with the conversion to biomass calibrated by land cover class and flood regime. Their code is in [`pantanal_bap/`](pantanal_bap/), a copy of the team's repository, [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), where the method is described.

## Folders

| Folder | Contents |
|---|---|
| [`original_jong/`](original_jong/) | the author's code, unmodified copy; origin in `ORIGIN.md` |
| [`recalibrated_jong/v5/`](recalibrated_jong/v5/) | current maps, processed in Google Earth Engine by 1:250,000 map sheet (549 sheets). `v5_00_e0_comum.py`, `v5_01_jong_bage.py` and `v5_02_jong_cd.py` define the maps; the other scripts are checks |
| [`recalibrated_jong/field_points_and_validation/`](recalibrated_jong/field_points_and_validation/) | preparation of the field data, recalibration and leave-one-group-out spatial cross-validation, with sites within 150 km of each other grouped together |
| [`recalibrated_jong/gee_point_extraction/`](recalibrated_jong/gee_point_extraction/) | extraction of reflectance time series, land cover, canopy cover and fire history at the field sites, plus auxiliary scripts for map sheets |
| [`recalibrated_jong/previous_versions_v3_v4/`](recalibrated_jong/previous_versions_v3_v4/), [`recalibrated_jong/jong_bage_landsat_superseded/`](recalibrated_jong/jong_bage_landsat_superseded/) | earlier versions, kept as history |
| [`pantanal_bap/`](pantanal_bap/) | herbaceous stratum of the Pantanal team |

Script names and code comments are in Portuguese. The scripts were written for a working folder with `01_dados/` (inputs) and `03_saidas/` (outputs) next to the code folder `02_codigo/`. These folders are not in the repository, so the paths need adjusting before running. The one file published from them is [`03_saidas/28_coeficientes_v4.csv`](03_saidas/28_coeficientes_v4.csv), with the eight rows of recalibrated Jong coefficients used in the map (one per stratum and one for Brazil as a whole), written by `28b_coeficientes_v4.py` and read by `v5_02_jong_cd.py`. The other model steps compared during the recalibration are not published; they are recomputed by `28b_coeficientes_v4.py` from the field data.

## Reproducing the map and the validation

To run the model without recalibrating it, use the coefficients already fitted by the MapBiomas Carbon team, in [`03_saidas/28_coeficientes_v4.csv`](03_saidas/28_coeficientes_v4.csv), with the scripts in [`recalibrated_jong/v5/`](recalibrated_jong/v5/), in Google Earth Engine. No field data are needed. For one map sheet:

```
python v5_02_jong_cd.py --enviar --carta SF-23-V-A
```

Before running, set your own Earth Engine project and output folder in `v5_00_e0_comum.py` (`ee.Initialize` and `PASTA`). The scripts read the map sheet grid (`projects/mapbiomas-workspace/AUXILIAR/cartas`) and the IBGE 2026 biome limits (`projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026`), which need read access. The first run computes the biomes of each sheet and saves them in `03_saidas/33_v5_cartas_biomas.csv`. Without `--carta`, they read the list of sheets from `03_saidas/20_cartas_lista.txt`, one sheet name per line. We ran 549 sheets: the 558 `grid_name` values of the grid minus nine border and coastal sheets (NA-20-V-A, NA-21-V-D, NA-22-X-A, NB-20-Y-C, NB-21-Y-A, SB-18-Z-A, SC-18-X-A, SC-19-Y-D, SF-24-Y-C).

To recalibrate the model or repeat the validation, download the field measurements from Carbon Data (or use any other database). They are not in this repository. With a different set of measurements, the coefficients and the errors will differ from the ones published here. The scripts in [`recalibrated_jong/field_points_and_validation/`](recalibrated_jong/field_points_and_validation/) and [`recalibrated_jong/gee_point_extraction/`](recalibrated_jong/gee_point_extraction/) record how the selection, the spectral extraction, the fit and the leave-one-group-out validation were done, in the order of their numbers. They read intermediate tables written by earlier steps in the working folder, and to run them with another database those tables have to be rebuilt in the same structure. The scripts in `previous_versions_v3_v4/` used coefficient tables that are not published and do not run with the table above.

## Field data and credits

The recalibration and the validation use 482 measurements of herbaceous biomass at 101 sites, from 42 studies, in the six biomes. Measurements from the same site, year and month are combined by their median, which gives the 198 calibration units, in 27 spatial groups. The data come from the published literature and from datasets shared by their authors, among them the dataset of the Fogo FAPESP project (Unesp), shared by Alessandra Fidelis. The list of sources and the references are in the ATBD. The field data are not in this repository.

Grassland types follow the GrassSyn map: Overbeck et al. (2022), *Perspectives in Plant Ecology, Evolution and Systematics* 56, 125687, https://doi.org/10.1016/j.ppees.2022.125687.

We thank E. L. Fonseca (UFRGS) for the Jong model and the guidance, and all the researchers who shared their field data.

## Note on AI use

Part of the code and documentation in this folder was written with the help of an AI assistant (Claude, by Anthropic), used for programming, organizing and revising text. Method decisions, checking of results and responsibility for the content rest with the MapBiomas Carbon team.
