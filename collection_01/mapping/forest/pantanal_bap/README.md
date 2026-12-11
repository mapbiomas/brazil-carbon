# Upper Paraguay Basin (BAP): forest stratum

Pantanal team: Eduardo Rosa, Julya Paes, Mariana Dias.
Origin: [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), commit `997529c` (04/12/2026), folder `bap-carbono-agb/`.

Forest and savanna: C2 workflow, Random Forest trained on the National Forest Inventory (IFN) with the prediction of a GEDI model as a covariate.

| Step | File | What it does |
| --- | --- | --- |
| 1 | `01_samples/BAP_v3_amostras.js` | IFN subunits and GEDI L4A shots with covariates |
| 2 | `02_model_c2/BAP_v3_C2_anual.ipynb` | filtering, block cross-validation, Duan factors, training tables |
| 3 | `03_map_c2/BAP_v3_mapa_C2_anual.js` | RF B and C2 applied year by year (2013–2025) |
| 4 | see `../../herbaceous/pantanal_bap/` | herbaceous stratum |
| 5 | `05_delivery/BAP_entrega_carbono.js` | combines both strata and produces `BAP_carbono_florestal_v1` and `BAP_carbono_herbaceo_v1` (t C/ha) |
| — | `extras/` | time series viewer and statistics for the Pantanal biome only |

Step 5 combines forest and herbaceous, which is why it lives here, in the workflow that produces the forest asset. The original README, with the "before running" instructions, is in `README_original.md` (its paths are those of the source repository; folder names here were translated to English, file names were kept). The methodological summary is in `../../../docs/pantanal_bap/`.
