# Upper Paraguay Basin (BAP): herbaceous stratum

Pantanal team: Eduardo Rosa, Julya Paes, Mariana Dias.
Origin: [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), commit `997529c` (04/12/2026), folder `bap-carbono-agb/04_herbaceo/`.

Flooded grassland, grassland formation, pasture and seasonal water: GPP from Global Pasture Watch with τ recalibrated by class and flood regime.

| Step | File | What it does |
| --- | --- | --- |
| 4a | `04_herbaceous/BAP_unidade_inundacao.js` | alternation of classes 11/12/33 with flooding, and flood unit (diagnostic) |
| 4b | `04_herbaceous/BAP_herbaceo_anual.js` | calibrates τ by class × regime and produces the annual herbaceous map (`BAP_AGB_HERB_V1`) |
| 4c | `04_herbaceous/BAP_herbaceo_comparacao.js` | compares original GPP, calibrated GPP and the Fonseca spectral model |

The final delivery (`BAP_carbono_herbaceo_v1`) is made by step 5, in `../../forest/pantanal_bap/05_delivery/`. In the MapBiomas Carbon integration, inside the BAP this team's data is used for the native classes.
