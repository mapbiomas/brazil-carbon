# Agriculture

Carbon in aboveground biomass (AGB) of the agricultural classes of Collection 11, in t C/ha, from 2013 to 2025. Values come from Embrapa and the IPCC. The biomass → carbon factor is 0.47 across all agriculture, including the Pampa.

| Class | Value (v2) | Source |
|---|---|---|
| Sugarcane (20) | municipal Cveg × 0.676 (aboveground part), constant over time | Hernandes et al. 2026 |
| Silviculture (9) | municipal Cveg × municipal AGB fraction (0.75–0.85), 2013 and 2022 interpolated; 2023–2025 = 2022 | Batista et al. 2025, Appendix A (IPCC 2019 Tier 1) |
| Temporary crops (39, 40, 41, 62) | 4.7 | IPCC 2019, Vol. 4, Ch. 5, Table 5.9 (already AGB) |
| Perennial crops (35, 46, 47, 48) | 23.85 | IPCC 2019, Tables 5.1 and 5.3 (Lmean AGB) |

Municipality without a value: state mean; if the state has none, national mean. The full method is in [`../../docs/ATBD_agricultura_v2.md`](../../docs/ATBD_agricultura_v2.md).

## Folders

| Folder | File | What it does |
|---|---|---|
| `v2/` | `agri_03a_tabela_municipal_v2.py` | builds the municipal table (sugarcane, silviculture 2013/2022, state fill) from the Embrapa spreadsheets |
| `v2/` | `agri_03b_export_agricultura_v2_agb.py` | produces the v2 map in GEE (`teste` only samples; `exportar` launches the export) |
| `v2/` | `agri_04_vigia_conferir_v2.py` | waits for the export to finish and checks the asset (bands, type, sums by biome) |
| `v1_float32_copy/` | `agri_01_export_embrapa_float32.py` | float32 copy of Embrapa's original v1 data (which was in double) |
| `v1_float32_copy/` | `agri_02_conferir_copia_float32.py` | checks the copy: sum by biome, origin × copy |
| `figures/` | `agri_05_slide_medias_mapa.py`, `agri_06_figura_mapa_slide.py` | means by class and 2025 map for the slides |

## Assets

- v2: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v2`
- v1 (float32): `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v1`

Bands `b2013`–`b2025`, float32, t C/ha, Collection 11 grid.

## Data not included

The Embrapa municipal spreadsheets are kept in `v2/entradas/` and are not in the repository. Outputs go to `../03_saidas/`, which is also left out.
