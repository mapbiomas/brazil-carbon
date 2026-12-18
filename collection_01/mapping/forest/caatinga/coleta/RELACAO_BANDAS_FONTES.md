# Relação de bandas / índices por fonte

Extraído de `AGBD_Brazil_Extracao_100m_2020_v7_1_com_GEDI.ipynb` (Brasil, 2020, 100 m, v7.1).

Divido em duas partes: **(A) bandas de ENTRADA** lidas de cada dataset no GEE, e **(B) variáveis DERIVADAS** (índices/métricas) produzidas pelo notebook, agrupadas por família.

---

## A. Bandas de entrada por dataset (fonte GEE)

| Fonte | Asset GEE | Bandas usadas |
|-------|-----------|---------------|
| HLS L30 | `NASA/HLS/HLSL30/v002` | `B2, B3, B4, B5, B6, B7, Fmask` → renomeadas `Blue, Green, Red, NIR, SWIR1, SWIR2, Fmask` |
| HLS S30 | `NASA/HLS/HLSS30/v002` | `B2, B3, B4, B8A, B11, B12, Fmask` → renomeadas `Blue, Green, Red, NIR, SWIR1, SWIR2, Fmask` |
| GEDI L4A | `LARSE/GEDI/GEDI04_A_002_MONTHLY` | `agbd, agbd_se, pft_class, beam, l4_quality_flag, degrade_flag, sensitivity, solar_elevation` |
| Sentinel-1 GRD | `COPERNICUS/S1_GRD` | `VV, VH` (modo IW, dupla pol.) |
| PALSAR-2 | `JAXA/ALOS/PALSAR/YEARLY/SAR_EPOCH` | `HH, HV, qa` |
| ERA5-Land mensal | `ECMWF/ERA5_LAND/MONTHLY_AGGR` | `temperature_2m, dewpoint_temperature_2m, total_precipitation_sum, potential_evaporation_sum` |
| SRTM | `USGS/SRTMGL1_003` | `elevation` |
| MERIT Hydro | `MERIT/Hydro/v1_0_1` | `elv, upa` |
| HAND | `users/gena/global-hand/hand-100` | mosaico (banda única de altura acima da drenagem) |
| MapBiomas LULC C11 | `.../collection11/mapbiomas_brazil_collection11_coverage_v3` | `classification_1985` … `classification_2020` |
| MapBiomas Fogo C5 | `.../fire/collection5/mapbiomas_fire_collection5_annual_burned_v1` | `burned_area_1985` … `burned_area_2020` |
| Limite Brasil | `FAO/GAUL/2015/level0` | geometria (AOI), não gera banda |

---

## B. Variáveis derivadas por família

Onde indicado, cada variável gera 4 estatísticas temporais anuais: `p10, p50, p90, amp` (amp = p90−p10).

### HLS — reflectâncias brutas (`p10/p50/p90/amp` cada)
```
HLS_RAW: ['Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2']
```

### HLS — índices básicos (`p10/p50/p90/amp` cada)
```
HLS_IDX: ['NDVI', 'EVI', 'NDMI', 'BAI', 'SAVI', 'BSI']
```

### HLS — índices extras (`p10/p50/p90/amp` cada)
```
HLS_EXTRA: ['NBR', 'NBR2', 'MSI', 'GCVI', 'NDWI']
```

### HLS — heterogeneidade espacial + GLCM (sobre p50 em 30 m)
Fontes de textura:
```
HLS_TEXTURE_SOURCES: ['NIR', 'SWIR1', 'SWIR2', 'NDVI', 'NDMI']
```
Para cada fonte: `spatial_mean, spatial_sd, spatial_cv, spatial_p10, spatial_p90, spatial_range, glcm_contrast, glcm_ent, glcm_idm, glcm_var`.

### HLS — SMA / mistura espectral (`p10/p50/p90/amp` cada)
```
SMA: ['GV', 'NPV', 'Soil', 'Shade', 'NDFI']
```
(endmembers: GV, NPV, Soil, Shade nas 6 bandas HLS harmonizadas.)

### Clima — ERA5-Land
```
CLIMA_ENV: ['CWD_current', 'CWD_clim', 'CWD_3yr', 'Tmean_C', 'Prec_mm']
CLIMA_ADV: ['VPD_mean_kPa', 'VPD_max_month_kPa', 'VPD_p90_month_kPa',
            'VPD_dryseason_kPa', 'PET_mm', 'Prec_seasonality_CV_pct',
            'Dry_months_lt100mm', 'Prec_month_min_mm', 'Prec_month_max_mm']
```
(CWD conserva climatologia 2010–2020 e soma dos 3 anos anteriores.)

### Topografia / hidrologia — SRTM + MERIT Hydro
```
TOPO_ADV: ['Elevation_m', 'Slope_deg', 'Roughness_3x3_m', 'TPI_300m',
           'Terrain_laplacian', 'TWI', 'UPA_log10_km2']
HAND: ['HAND_m']   # do ENV v7.1, não duplicado
```

### MapBiomas C11 — classe, proporções e pureza
```
MAPBIOMAS: ['mapbiomas_lulc', 'mb_native_pct', 'mb_purity']
MB_NATIVE_PCT: ['mb_forest_pct', 'mb_floodable_forest_pct', 'mb_savanna_pct',
                'mb_flooded_savanna_pct', 'mb_mangrove_pct', 'mb_wooded_restinga_pct',
                'mb_grassland_pct', 'mb_herbaceous_shrub_pct', 'mb_wetland_pct',
                'mb_saltmarsh_pct', 'mb_herbaceous_restinga_pct', 'mb_apicum_pct',
                'mb_rocky_outcrop_pct']
```
Classes nativas usadas (id→banda): 3, 6, 4, 7, 5, 49, 12, 77, 11, 84, 50, 32, 29.

### Histórico de cobertura — MapBiomas C11 (1985–2020)
```
LULC_HISTORY: ['Native_years_1985_2020', 'Native_persistence_frac',
               'Native_continuous_age_2020', 'Current_class_years_1985_2020',
               'Current_class_persistence_frac', 'Current_class_continuous_age_2020',
               'LULC_changes_1985_2020']
```

### Histórico de fogo — MapBiomas Fogo C5 (1985–2020)
Janelas: `3yr, 5yr, 10yr, 20yr, 1985_2020`. Métricas: frequência média por janela, proporção queimada ≥1 vez por janela, anos desde último fogo (mean/min/max), proporção nunca queimada, proporção queimada em 2020, frequência máxima e desvio-padrão espacial da frequência, proporção queimada nos últimos 1 e 2 anos.

### Sentinel-1 (C-band)
Métricas temporais (`p10/p50/p90/amp` cada):
```
S1_METRICS: ['S1_VV_dB', 'S1_VH_dB', 'S1_VVminusVH_dB', 'S1_RVI']
```
Textura (heterogeneidade + GLCM):
```
S1_TEXTURE_SOURCES: ['S1_VV_dB', 'S1_VH_dB']
```

### PALSAR-2 (L-band)
```
PALSAR: ['PALSAR_HH_dB', 'PALSAR_HV_dB', 'PALSAR_HV_HH_dB', 'PALSAR_RVI',
         'PALSAR_HH_spatial_sd', 'PALSAR_HV_spatial_sd']
PALSAR_GLCM (HH e HV): ['glcm_contrast', 'glcm_ent', 'glcm_idm', 'glcm_var']
```
(DN→dB: `10·log10(DN²) − 83`.)

### GEDI L4A — alvo, agregado em 100 m
```
GEDI_L4A: ['agbd_MgHa', 'agbd_sd', 'agbd_se_mean', 'n_gedi', 'n_gedi_pixels',
           'pft_class', 'longitude', 'latitude', 'grid_col', 'grid_row']
```
QC: `l4_quality_flag=1, degrade_flag=0, agbd>0, agbd_se/agbd<0.50, sensitivity≥0.95, noturno (solar_elevation<0)`, beams válidos `[0,1,2,3,5,6,8,11]`.
