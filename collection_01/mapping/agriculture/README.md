# Agriculture

Carbon in aboveground biomass of the agricultural classes of Collection 11, in t C/ha, from 2013 to 2025. Sugarcane and forest plantation use municipal data from Embrapa. Temporary and perennial crops use IPCC 2019 Tier 1 default values, a single national value with no municipal or yearly variation. Where biomass is converted to carbon, the carbon fraction of dry matter is 0.47.

| Class | Value | Source |
|---|---|---|
| Sugarcane (20) | municipal Cveg × 0.676: the aboveground share of Cveg, averaged over the crop cycle (half of the pre-harvest stock of stalks, tops and attached dry leaves); constant over time | Hernandes et al. (2026), Embrapa, eq. 1 |
| Forest plantation (9) | municipal Cveg × municipal aboveground fraction (0.75–0.85), averaged over the rotation; linearly interpolated between 2013 and 2022; 2023–2025 repeat 2022 | Batista et al. (2025), Appendix A (IPCC 2019 Tier 1), Embrapa |
| Temporary crops (39, 40, 41, 62) | 4.7 | IPCC 2019, Vol. 4, Ch. 5, Table 5.9 (annual cropland) |
| Perennial crops (35, 46, 47, 48) | 23.85, the mean of the Lmean values 23.7 and 24.0 | IPCC 2019, Vol. 4, Ch. 5, Tables 5.1 and 5.3 |

Cveg is the total vegetation carbon of the Embrapa data (aboveground, belowground and dead organic matter). Lmean is the aboveground carbon stock averaged over the crop cycle.

These values are approximations. The sugarcane and forest plantation values are municipal means that do not follow stand age, harvest or renewal, so recently harvested or young areas are overestimated and areas close to harvest are underestimated. The temporary-crop value is the same for soybean, rice, cotton and other temporary crops, for one or two harvests per year, and approximates standing biomass near harvest. The perennial value is the same for coffee, citrus, oil palm and other perennial crops, whose carbon stocks differ widely. The sugarcane share (0.676) is a single national partition applied to all municipalities; it uses the carbon fraction of 0.47 for consistency with the other classes, and the contents measured by Hernandes et al. (2026) would give 0.654. Sugarcane is semi-perennial and is treated apart from the temporary and perennial classes. Changes between years in sugarcane yield are not represented. In forest plantation, changes between years come from the municipal data, not from harvest or regrowth.

Straw and other crop residues left on the field are dead organic matter and are not included.

A municipality without a value receives the mean of the municipalities of its state, not weighted by area, or the national mean if the state has none; these values are gap-filled estimates. Pixels outside any municipal polygon receive the national mean.

## Folders

| Folder | File | What it does |
|---|---|---|
| `v2/` | `agri_03a_tabela_municipal_v2.py` | builds the municipal table (sugarcane, forest plantation 2013 and 2022, state fill) from the Embrapa spreadsheets |
| `v2/` | `agri_03b_export_agricultura_v2_agb.py` | produces the map in Google Earth Engine (`teste` only samples; `exportar` launches the export) |
| `v2/` | `agri_04_conferir_v2.py` | waits for the export (takes the task ID as argument) and checks the asset: bands, type, sums by biome and comparison with the first Embrapa delivery |
| `v1_float32_copy/` | `agri_01_export_embrapa_float32.py`, `agri_02_conferir_copia_float32.py` | float32 copy of the first Embrapa delivery, and its check |
| `figures/` | `agri_05_medias_mapa.py`, `agri_06_figura_mapa.py` | means by class and 2025 map |

## Assets

- current: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v2`
- first Embrapa delivery (float32): `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v1`

Bands `b2013`–`b2025`, float32, t C/ha, Collection 11 grid.

The agricultural classes are read from `coverage_v1` of Collection 11, while the integration reads `coverage_v3`. In a random sample of up to 15,000 points between 62°W and 40°W, 33°S and 2°S, in 2013, 2020 and 2025, no agricultural pixel had a different class in the two versions.

## References

- Hernandes et al. (2026). Carbon Stocks in Sugarcane Biomass and Their Implications on Land Use Change CO₂ Balance in Brazil. *GCB Bioenergy* 18(8), e70160. https://doi.org/10.1111/gcbb.70160
- Batista et al. (2025). Carbon stocks and CO₂ emissions uncertainties associated with agricultural land use change in Brazil. *Journal of Cleaner Production*. https://doi.org/10.1016/j.jclepro.2025.146494
- IPCC (2019). *2019 Refinement to the 2006 IPCC Guidelines for National Greenhouse Gas Inventories*, Vol. 4, Ch. 5, Cropland.

## Data not included

The Embrapa municipal spreadsheets are not in the repository. The full method is described in the agriculture ATBD.
