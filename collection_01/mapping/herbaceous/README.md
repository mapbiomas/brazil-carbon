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

The ATBD and the [herbaceous page of the explorer](https://mapbiomas.github.io/brazil-carbon/collection_01/tools/biomass_explorer/site/explorador-biomassa/herbaceas/) describe which version is used in each biome and how each compares with the field data. How the maps are made, and how to run the code, is in [`recalibrated_jong/`](recalibrated_jong/).

## Pantanal

In the Pantanal, the herbaceous map is the delivery of the Upper Paraguay Basin (BAP) team: Eduardo Rosa, Julya Paes and Mariana Dias. It uses gross primary productivity from Global Pasture Watch, with the conversion to biomass calibrated by land cover class and flood regime. Their code is in [`pantanal_bap/`](pantanal_bap/), a copy of the team's repository, [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), where the method is described.

## Folders

| Folder | Contents |
|---|---|
| [`original_jong/`](original_jong/) | the author's code, unmodified copy; origin in `ORIGIN.md` |
| [`recalibrated_jong/`](recalibrated_jong/) | our two Jong maps (original and recalibrated), the recalibration and its validation; its README describes each subfolder and how to run the code |
| [`03_saidas/`](03_saidas/) | the coefficients of the recalibrated Jong used in the map |
| [`pantanal_bap/`](pantanal_bap/) | herbaceous stratum of the Pantanal team |

## Field data and credits

The recalibration and the validation use 482 measurements of herbaceous biomass at 101 sites, from 42 studies, in the six biomes. Measurements from the same site, year and month are combined by their median, which gives the 198 calibration units, in 27 spatial groups. The data come from the published literature and from datasets shared by their authors, among them the dataset of the Fogo FAPESP project (Unesp), shared by Alessandra Fidelis. The list of sources and the references are in the ATBD. The field data are not in this repository.

Grassland types follow the GrassSyn map: Overbeck et al. (2022), *Perspectives in Plant Ecology, Evolution and Systematics* 56, 125687, https://doi.org/10.1016/j.ppees.2022.125687.

We thank E. L. Fonseca (UFRGS) for the Jong model and the guidance, and all the researchers who shared their field data.
