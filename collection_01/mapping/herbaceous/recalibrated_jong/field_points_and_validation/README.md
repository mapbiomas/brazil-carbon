# Field data, recalibration and validation

Scripts that prepare the field measurements of herbaceous biomass, recalibrate the Jong model with them and test it. The field data are not in this repository; credits are in the [herbaceous README](../../README.md#field-data-and-credits).

The current maps use the output of two scripts:

| File | What it does |
|---|---|
| `28a_base_canonica.py` | applies the selection rules to all field measurements and builds the calibration units (site × year × month) and the 150 km groups |
| `28b_coeficientes_v4.py` | fits Jong (Carbon Data) per stratum (biome or wet grassland) and writes the coefficients read by [`../v5/`](../v5/) |

The other scripts follow the order of the work:

| Files | What they do |
|---|---|
| `01`–`10` | first base: selection of measurements, recalibration tests, HLS against Landsat, grassland types (GrassSyn), time since fire |
| `11`–`13`, `16`, `17` | measurements found in a literature survey: merging, removal of duplicates, classification and table of sources |
| `14a`–`14c`, `15` | review of the validation, and checks of units and biomass compartments |
| `18`–`18f` | comparison of models, from the biome median to several spectral indices, with different sets of points |
| `25`–`27b` | map of the spatial groups, count of points kept at each step, test of a larger base |
| `34`, `34b`, `35` | choice of strata and errors of the v5 models |
| `29`–`29h`, `30`–`32` | figures, tables and pages |

In the validation, all sites of one group are left out at a time, the model is fitted to the others and then compared with the group left out.
