# Field data, recalibration and validation

Scripts that prepare the field measurements of herbaceous biomass, recalibrate the Jong model with them and test it. The field data are not in this repository; credits are in the [herbaceous README](../../README.md#field-data-and-credits).

The target variable is standing aboveground herbaceous biomass, live and dead, in dry matter. Roots are excluded. Some sources do not state whether litter was included; `15_conferencia_unidades.py` records this for each measurement.

Main selection rules: known year and month, coordinates of the plot, no fertilized or mown treatments, no fuel-load measurements (they include litter), a clear image in the month of sampling (for Landsat, one month before or after is accepted), and at least 8 of the 9 pixels around the plot in accepted classes. The rules that apply to specific sources are read from a table in the restricted folder by `selecao_fontes.py`.

The current maps use the output of two scripts:

| File | What it does |
|---|---|
| `28a_base_canonica.py` | applies the selection rules to all field measurements and builds the calibration units (site × year × month) and the 150 km groups |
| `28b_coeficientes_v4.py` | fits the recalibrated Jong (coefficients per biome, from the field points) per stratum (biome or wet areas) and writes the coefficients read by [`../v5/`](../v5/) |

`28a` needs the tables written by `11`, `12a` and `17`, and uses functions of `18`.

The other scripts follow the order of the work:

| Files | What they do |
|---|---|
| `01`–`10` | first base: selection of measurements, recalibration tests, HLS against Landsat, grassland types (GrassSyn), time since fire |
| `11`–`13`, `16`, `17` | measurements found in a literature survey: merging, removal of duplicates, classification and table of sources |
| `14a`–`14c`, `15` | review of the validation, and checks of units and biomass compartments |
| `18`–`18f` | comparison of models, from the biome median to several spectral indices, with different sets of points |
| `25`–`27b` | map of the spatial groups, count of points kept at each step, test of a larger base |
| `34`, `35` | choice of strata and errors of the v5 models |

Of the 50 calibration units of the wet stratum (60 measurements), 44 come from a single study.

In the validation, all sites of one group are left out at a time, the model is fitted to the others and then compared with the group left out.

## Terms used in the scripts

| Term | Meaning |
|---|---|
| E0 | biomass estimated by the Jong model with its original coefficients |
| N0 | reference without satellite data: the median of the biome or stratum (the mean, in `01`, `03` and `04`) |
| 3b | Jong recalibrated per stratum: ln B = a′ + β·ln E0 |
| Jong original, `bage` | original Jong: coefficients of Fonseca (2004), calibrated in Bagé |
| Jong recalibrado, `cd` | recalibrated Jong: coefficients per stratum fitted to the field points |
| unidade | calibration unit: site × year × month |
| pureza | fraction of the 3 × 3 pixels around the plot in accepted classes |
| estrato | biome, or wet areas (classes 7 and 11) |
| LOGO | leave-one-group-out cross-validation, with 150 km groups |
| Duan | smearing estimator, which corrects the return from logarithm to biomass |
| escada, degrau | sequence of models, from the simplest to the most complex, and each step of it |
| conferência | result of the check in `15`: completa (dry mass and direct harvest stated), parcial (not stated), compartimento (live + dead differs from the total, or litter included), a revisar (unit or compartment outside the standard) |
| FF | Fogo FAPESP dataset |
| gsyn, grassyn | grassland types of the GrassSyn map (Overbeck et al. 2022) |
