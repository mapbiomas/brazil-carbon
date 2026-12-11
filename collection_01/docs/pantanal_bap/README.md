# Above-ground carbon in the Upper Paraguay Basin (BAP), 2013–2025

Pantanal team: Eduardo Rosa, Julya Paes, Mariana Dias.

Methodological summary of the BAP maps in MapBiomas Carbon Collection 1 (beta). The official description of the method is the ATBD; this page summarizes the method and links it to the code in [`mapping/floresta/pantanal_bap/`](../../mapping/floresta/pantanal_bap/) and [`mapping/herbaceas/pantanal_bap/`](../../mapping/herbaceas/pantanal_bap/).

## Product

Annual maps of above-ground carbon for the Upper Paraguay Basin (BAP, *Bacia do Alto Paraguai*), which comprises the Pantanal floodplain and the surrounding Cerrado plateau. The product is split into two strata because their biomass and dynamics differ: woody vegetation stores tens of tonnes per hectare that change slowly, whereas herbaceous vegetation stores a few tonnes per hectare that are renewed every season.

| Asset | Content |
|---|---|
| `BAP_carbono_florestal_v1` | woody carbon: Forest Formation (3), Savanna Formation (4) and any pixel with woody AGB ≥ 30 Mg/ha |
| `BAP_carbono_herbaceo_v1` | herbaceous carbon: Wetland (11), Grassland (12), Pasture (15) and seasonal water (33) |

Both assets are multiband images with bands `agb_carbon_2013` … `agb_carbon_2025`, in t C/ha, at 30 m on the MapBiomas Collection 11 grid. **The above-ground carbon of a pixel is the sum of the two assets**; the integration step (below) prevents double counting.

## Workflow

```mermaid
flowchart TD
    subgraph WOODY["Woody stratum: forest and savanna"]
        NFI["NFI 2018 subunits<br/>filtered"]
        GEDI["GEDI L4A shots 2019–2024<br/>filtered"]
        COV["44 annual covariates<br/>HLS, PALSAR, terrain, soil,<br/>fire, climate, flooding, canopy height"]
        B["Model B: Random Forest<br/>covariates → GEDI AGB"]
        C2["Model C2: Random Forest<br/>covariates + predB → NFI AGB<br/>log scale, Duan correction"]
        GEDI --> B
        COV --> B
        B -- "predB" --> C2
        NFI --> C2
        COV --> C2
    end
    subgraph HERB["Herbaceous stratum: classes 11, 12, 15, 33"]
        GPP["Global Pasture Watch uGPP<br/>annual, 30 m"]
        REG["Flood regime per pixel and year<br/>never, seasonal, long flood"]
        TAU["τ calibrated with field biomass<br/>by class and flood regime"]
        HAGB["AGB = GPP × class factor × τ / 365<br/>flood unit, gap filling"]
        GPP --> HAGB
        REG --> TAU
        TAU --> HAGB
    end
    C2 --> INT
    HAGB --> INT
    INT["Integration, each year 2013–2025<br/>woody weight w over a 5-year window<br/>woody AGB ≥ 30 Mg/ha → w = 1"]
    INT --> F["BAP_carbono_florestal_v1<br/>w × 0.47 × woody AGB"]
    INT --> H["BAP_carbono_herbaceo_v1<br/>(1 − w) × 0.47 × herbaceous AGB"]
```

## Woody stratum

The woody stratum estimates woody above-ground biomass (AGB, Mg/ha) of forest and savanna by combining two complementary sources. The National Forest Inventory (NFI, *Inventário Florestal Nacional*) measures biomass accurately but at few locations; GEDI provides tens of thousands of lidar measurements, but its L4A biomass model was calibrated elsewhere and does not match the NFI level in the BAP. The chained C2 workflow uses GEDI for the spatial pattern and the NFI for the level.

**NFI samples.** Subunits of the 2018 NFI campaign within the BAP plus a 5 km buffer, applied in this order: subunits with no measured trees removed; class 3 or 4 (MapBiomas mode within 15 m); class purity ≥ 0.8 within 30 m in the year before, the year of and the year after measurement; ≥ 30 m from the class patch edge; outliers beyond 3.5 robust deviations (MAD) from the class median on log scale removed; samples with missing covariates removed.

**GEDI samples.** L4A shots from 2019–2024. Sensor quality: `l4_quality_flag = 1`, `degrade_flag = 0`, sensitivity ≥ 0.95, night shots only. Consistency with the land cover map: class 3 or 4 in the shot year; shots with AGB > 20 Mg/ha and standard error ≥ 50% of AGB removed; ≥ 30 m from the patch edge; no class change from the previous year; no fire in the shot year; values above the 98th (forest) or 95th (savanna) percentile removed; L2A rh98 height consistent with the class; at most one shot per 75 m per year (lowest error kept). The training table was sampled with probability proportional to 1/SE², up to 20,000 shots per class.

**Covariates.** 44 covariates computed for each year: HLS Landsat (HLSL30) spectral indices as annual percentiles (NDVI, EVI, NDMI, NBR, NIR, SWIR1) and spectral mixture fractions (GV, NPV, soil, shade, NDFI); ALOS PALSAR L-band (HH, HV, HV/HH); terrain from NASADEM and MERIT Hydro (elevation, slope, curvature, TPI, HAND); soil stoniness depth (MapBiomas Soil); MapBiomas Fire Collection 5 (fire in the year, fire frequency over 10 years, years since last fire); ERA5-Land 30-year climatology (water deficit, precipitation, temperature); flooding from MapBiomas Pantanal (distance to the flooded area in the year, cumulative flood frequency); and ETH 2020 canopy height. Only Landsat is used so that the series is consistent from 2013. Climate of the individual year was excluded because, with a single NFI campaign, it is nearly constant across samples and could tie biomass to a year rather than to a location.

**Models.** Model B (Random Forest) predicts GEDI AGB from the covariates. Model C2 (Random Forest) predicts NFI AGB from the same covariates plus the model B prediction (predB). Both are fitted separately for forest and savanna, on log(1 + AGB), and back-transformed with the Duan smearing factor of each model and class. Model selection was done in Python (scikit-learn, block cross-validation); the maps were produced in Earth Engine (`smileRandomForest`, 200 trees, minimum leaf size 5, 10 variables per split, bag fraction 0.632), trained with the same filtered samples and the Duan factors from the notebook.

**Annual application.** For each year, forest and savanna predictions are produced for every BAP pixel; the choice between them is made in the integration. PALSAR exists only for 2015–2023, so earlier and later years use the nearest available year; HLS gaps are filled with the adjacent years (±1 year).

## Herbaceous stratum

There is no plot network or reliable lidar product for herbaceous vegetation in the BAP (GEDI does not separate vegetation below 1–2 m from the ground). The method therefore starts from a productivity product and sets its level with published field measurements.

**Base rule.** From MapBiomas Pasture: standing AGB (Mg/ha) = annual uGPP × class factor × τ / 365, where τ is the number of days of production that remain standing. With the national value τ = 30, the rule gives about half of the biomass measured in the Pantanal, so τ was recalibrated for the BAP while keeping GPP for the spatial and interannual variation.

**Field targets** (above-ground dry biomass):

| Class | Flood regime | Target (Mg/ha) | Source |
|---|---|---|---|
| 11 Wetland | never or seasonal | 3.4 | Pozer & Nogueira (2004) |
| 11 Wetland | long flood | 1.1 | Crispim et al. (2017) |
| 12 Grassland | all | 3.5 | Embrapa Pantanal; Crispim et al. |
| 15 Pasture | all | 2.9 | Crispim et al.; Barioni & Ferreira (2007) |

**Flood regime.** Each pixel and year is assigned a regime from two MapBiomas Pantanal layers, cumulative flood frequency (1985–2025) and distance to the flooded area in the year: *never* (frequency = 0), *seasonal* (frequency > 0 but below 18.5, or not flooded in the year) and *long flood* (frequency ≥ 18.5 and flooded in the year). The 18.5 threshold is the median frequency of class 11 pixels flooded at least once. The same pixel can therefore change regime between wet and dry years.

**τ calibration.** For each class and regime, τ = 30 × field target / median AGB obtained with τ = 30.

| Class | never | seasonal | long flood |
|---|---|---|---|
| 11 Wetland | 49.9 | 51.4 | 17.5 |
| 12 Grassland | 57.0 | 59.7 | 65.3 |
| 15 Pasture | 85.1 | 90.0 | 92.5 |
| whole area, no class | 46.9 | 48.9 | 16.0 |

The "no class" row is calibrated without the class factor, using the Wetland targets per regime. It applies to pixels of the flood unit and to herbaceous pixels outside classes 11, 12 and 15 in a given year (e.g. seasonal water).

**Flood unit.** In the floodplain the same pixel moves between Grassland (12), Wetland (11) and water (33) with the flood pulse. Within this set, class areas track the flooded area of each year (Spearman 0.96 for class 11, 0.97 for 33, −0.98 for 12) while the total area stays at 71–72 thousand km². Pixels in classes 11, 12 or 33 in at least 80% of the years and with flood frequency > 0 form the flood unit, where herbaceous AGB follows the flood regime of the year ("no class" τ) instead of the class.

**Gap filling.** uGPP is empty over open water. Missing pixel-years are filled with the pixel median of other years in the same regime, then the pixel median of all other years, then the field target of the regime. Only permanent water (class 33 in every year) remains empty.

**Tested alternative.** The spectral model of Fonseca (UFRGS), developed for Pampa grasslands and applied with Landsat 7/8 harmonization (Roy et al., 2016), gave 0.8–1.1 Mg/ha in the BAP, one quarter to one third of field values, and weak agreement with the GPP pattern in Wetland (Spearman 0.25). It was not adopted because recalibration would require herbaceous plots that do not exist in the BAP.

## Integration

Both strata are predicted over the whole BAP. Summing them everywhere would double count, and using only the class of each year would make carbon jump whenever MapBiomas switches a pixel between savanna and grassland. Each pixel is therefore split by a woody weight **w**, the fraction of years classified as forest or savanna within a 5-year window (map year ± 2):

- w = years in classes 3 or 4 / years in classes 3, 4, 11, 12, 15 or 33;
- woody carbon = w × 0.47 × woody AGB; herbaceous carbon = (1 − w) × 0.47 × herbaceous AGB;
- woody AGB is the mean of the forest and savanna predictions weighted by years in each class; pixels never classified as forest or savanna use the savanna model;
- where woody AGB ≥ 30 Mg/ha (about 14 t C/ha), the pixel is assigned w = 1 regardless of class, to retain trees mapped as pasture or grassland. This threshold is a methodological choice and was not calibrated.

Masks: the woody mask includes pixels that were forest or savanna in any year of the window or have woody AGB ≥ 30 Mg/ha. The herbaceous mask is fixed for the period: every pixel in classes 11, 12, 15 or 33 in any year from 2013 to 2025, except permanent water, so that the series is compared over the same set of pixels. Biomass is converted to carbon with the fraction 0.47 (IPCC, 2006) in both strata.

## Code

| Step | Script | Purpose |
|---|---|---|
| 1 | [`01_amostras/BAP_v3_amostras.js`](../../mapping/floresta/pantanal_bap/01_amostras/) | NFI subunits and GEDI shots with covariates |
| 2 | [`02_modelo_c2/BAP_v3_C2_anual.ipynb`](../../mapping/floresta/pantanal_bap/02_modelo_c2/) | sample filtering, block cross-validation, Duan factors, training tables |
| 3 | [`03_mapa_c2/BAP_v3_mapa_C2_anual.js`](../../mapping/floresta/pantanal_bap/03_mapa_c2/) | models B and C2 applied year by year |
| 4a–4c | [`04_herbaceo/`](../../mapping/herbaceas/pantanal_bap/04_herbaceo/) | flood unit, annual herbaceous AGB, comparison with the spectral model |
| 5 | [`05_entrega/BAP_entrega_carbono.js`](../../mapping/floresta/pantanal_bap/05_entrega/) | integration and final assets in t C/ha |

## References

- Barioni, L. G.; Ferreira, A. C. 2007. [Boletim de Pesquisa e Desenvolvimento 191](https://www.infoteca.cnptia.embrapa.br/bitstream/doc/571495/1/bolpd191.pdf). Embrapa Cerrados.
- Crispim, S. M. A. et al. 2017. [Documentos 148](https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1086752/1/DOC148SandraMarafinal.pdf). Embrapa Pantanal.
- Crispim, S. M. A. et al. [Biomassa de pastagem nativa e cultivada no Pantanal (2014–2015)](https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1057897/1/crispimbiomass.pdf). Embrapa Pantanal.
- de Castro, E. A.; Kauffman, J. B. 1998. [Ecosystem structure in the Brazilian Cerrado](https://doi.org/10.1017/S0266467498000212). Journal of Tropical Ecology.
- Embrapa Pantanal. [Pastagem nativa: produtividade das pastagens nativas do Pantanal](https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/946134/1/3493.pdf). Coleção 500 Perguntas, 500 Respostas.
- IPCC. 2006. Guidelines for National Greenhouse Gas Inventories, vol. 4 (AFOLU).
- Pozer, C. G.; Nogueira, F. 2004. [Flooded native pastures of the northern region of the Pantanal of Mato Grosso: biomass and primary productivity variations](https://doi.org/10.1590/S1519-69842004000500016). Brazilian Journal of Biology.
- Roy, D. P. et al. 2016. Characterization of Landsat-7 to Landsat-8 reflective wavelength and normalized difference vegetation index continuity. Remote Sensing of Environment.
