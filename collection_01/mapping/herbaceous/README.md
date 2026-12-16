# Native herbaceous vegetation

Code for the carbon map of native grasslands and other herbaceous vegetation (MapBiomas Collection 11 classes 7, flooded savanna; 11, wetland; 12, grassland; 29, rocky outcrop; 50, herbaceous sandbank vegetation (restinga); 77, herbaceous and shrub formation; and 84, salt marsh), 2013–2025, 30 m, t C/ha. The official description of the method is the ATBD of MapBiomas Carbon Collection 1.

## The Jong model

The map starts from the Jong model, developed by Eliana Fonseca (UFRGS) for native grasslands:

Fonseca, E. L. (2004). *Desenvolvimento de modelo da disponibilidade de fitomassa aérea para formações campestres naturais a partir de dados espectrais orbitais e agrometeorológicos.* https://doi.org/10.13140/RG.2.2.27192.30723

We use the spectral part of the model, which estimates aboveground herbaceous biomass (kg DM/ha) from red, SWIR1 and SWIR2 reflectance:

```
biomass = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2)
```

where DM is dry matter and reflectance ranges from 0 to 1.

The MapBiomas Carbon team produced two versions of the map with it:

| Name | What it is | Carbon factor |
|---|---|---|
| Jong (Bagé) | the model with its original coefficients, applied to HLS reflectance (Landsat and Sentinel-2) converted to ETM+ equivalents following Roy et al. (2016), averaged over each biome's growing-season scenes, with each scene capped at 3,000 kg DM/ha as in the author's code | 0.5 |
| Jong (Carbon Data) | the same model recalibrated per biome, with a separate stratum for wet areas (classes 7 and 11), against field measurements compiled for MapBiomas Carbon (ln B = a′ + β·ln Jong), back-transformed with Duan's smearing estimator | 0.47 |

Biomes follow the IBGE 2026 boundaries. Coastal pixels outside these boundaries are assigned the growing season of the predominant biome in their map sheet. The ATBD and the [herbaceous page of the explorer](https://mapbiomas.github.io/brazil-carbon/collection_01/tools/biomass_explorer/site/explorador-biomassa/herbaceas/) describe which version is used in each biome and how each compares with the field data. In the Pantanal, the herbaceous map comes from the Pantanal team ([`pantanal_bap/`](pantanal_bap/)).

## Folders

| Folder | Contents |
|---|---|
| [`original_jong/`](original_jong/) | the author's code, unmodified copy; origin in `ORIGIN.md` |
| [`recalibrated_jong/v5/`](recalibrated_jong/v5/) | current maps, processed in Google Earth Engine by 1:250,000 map sheet (549 sheets). `v5_00_e0_comum.py`, `v5_01_jong_bage.py` and `v5_02_jong_cd.py` define the maps; the other scripts are checks |
| [`recalibrated_jong/field_points_and_validation/`](recalibrated_jong/field_points_and_validation/) | preparation of the field data, recalibration and leave-one-group-out spatial cross-validation, with sites within 150 km of each other grouped together |
| [`recalibrated_jong/gee_point_extraction/`](recalibrated_jong/gee_point_extraction/) | extraction of reflectance time series, land cover, canopy cover and fire history at the field sites, plus auxiliary scripts for map sheets |
| [`recalibrated_jong/previous_versions_v3_v4/`](recalibrated_jong/previous_versions_v3_v4/), [`recalibrated_jong/jong_bage_landsat_superseded/`](recalibrated_jong/jong_bage_landsat_superseded/) | earlier versions, kept as history |
| [`pantanal_bap/`](pantanal_bap/) | herbaceous stratum of the Pantanal team |

Script names and code comments are in Portuguese. The scripts were written for a working folder with `01_dados/` (inputs) and `03_saidas/` (outputs) next to the code folder `02_codigo/`. These folders are not in the repository, so the paths need adjusting before running. The one file published from them is [`03_saidas/28_coeficientes_v4.csv`](03_saidas/28_coeficientes_v4.csv), the Jong (Carbon Data) coefficients per stratum, written by `28b_coeficientes_v4.py` and read by `v5_02_jong_cd.py`.

## Field data and credits

The recalibration and the validation use 482 measurements of herbaceous biomass at 101 sites, from 42 studies, in the six biomes. Measurements from the same site, year and month are combined by their median, which gives the 198 calibration units, in 27 spatial groups. The data come from the published literature and from datasets shared by their authors, among them the dataset of the Fogo FAPESP project (Unesp), shared by Alessandra Fidelis. The list of sources and the references are in the ATBD. The field data are not in this repository.

Grassland types follow the GrassSyn map: Overbeck et al. (2022), *Perspectives in Plant Ecology, Evolution and Systematics* 56, 125687, https://doi.org/10.1016/j.ppees.2022.125687.

We thank Eliana Fonseca for the model and her guidance, and all the researchers who shared their field data.

## Note on AI use

Part of the code and documentation in this folder was written with the help of an AI assistant (Claude, by Anthropic), used for programming, organizing and revising text. Method decisions, checking of results and responsibility for the content rest with the MapBiomas Carbon team.
