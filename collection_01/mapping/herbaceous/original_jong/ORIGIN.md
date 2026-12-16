# Native herbaceous vegetation: Jong model, Eliana Fonseca

Author: Eliana Fonseca (UFRGS).
Origin: `mapbiomas/carbon_map`, commit `5d2f93a` (30/11/2026), folder `Campestre/`. Last commit in the folder: `374f7dc` (21/11/2026).
Method reference: https://doi.org/10.13140/RG.2.2.27192.30723

The files in this folder are an unchanged copy of the origin. `README.md` is the author's own (in Portuguese).

| File | What it does |
| --- | --- |
| `herbaceas_pampa.js` | original version: Pampa only, fixed warm and cold seasons, classes 12 and 50 |
| `herbaceas_geral.js` | generalization to any biome and any month window, classes 7, 11, 12 and 50 |
| `herbaceas_geral_timeseries.js` | same calculation as `herbaceas_geral.js`, in batch for a series of years |

Model: biomass (kg DM/ha) = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2), in ETM+ reflectance (OLI harmonized following Roy et al. 2016), mean of the scenes of the period per pixel, each scene capped at 3,000 kg DM/ha, carbon factor 0.5.

This is the author's original model. The versions used in MapBiomas Carbon Collection 1 are in [`../recalibrated_jong/`](../recalibrated_jong/); see [`../README.md`](../README.md).
