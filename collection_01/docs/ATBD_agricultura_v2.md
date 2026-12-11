# ATBD section: carbon in agriculture (v2, aboveground biomass only)

Draft for review by the Embrapa team. Replaces the agriculture row in the input table of
`ATBD_INTEGRACAO.md` once the integration uses v2.

**Asset:** `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v2`
(13 bands `b2013`–`b2025`, float32, t C/ha, Collection 11 grid).
**Code:** `../mapping/agriculture/v2/agri_03a_tabela_municipal_v2.py` (municipal table) and `../mapping/agriculture/v2/agri_03b_export_agricultura_v2_agb.py` (map).

## Text

The carbon stock of agricultural areas represents only live aboveground biomass (AGB), consistent with the
other themes of the map. The value of each pixel depends on the Collection 11 cover class in that year and, for sugarcane
and silviculture, on the municipality (IBGE 2025 municipal boundaries).

**Sugarcane (class 20).** We use the municipal stock from Hernandes et al. (2026), obtained from the conversion
factor (CF_SUG) applied to the mean yield of the Municipal Agricultural Production survey (PAM/IBGE). That stock adds up
aboveground parts, roots, rhizomes and straw (13.0 Mg C/ha on average in the paper, equation 1). To keep the same
biomass → carbon conversion factor as the rest of the map (0.47), the aboveground part was recomputed with the dry masses of stalk,
dry leaves and tops from Tables 1 and 2 of the paper (25.8 + 7.7 + 3.9 t/ha), the factor 0.47 and the cycle-average
factor 0.5: 8.79 Mg C/ha, or 67.6% of the total. The map uses 0.676 × the municipal stock, constant over the period. (With the
carbon contents measured in the paper, from 44.96% to 46.67%, the fraction would be 0.654.)

**Carbon factor.** All agriculture uses 0.47 t C per t of dry biomass, including in the Pampa.

**Silviculture (class 9).** We use the municipal stock from Batista et al. (2025), computed with IPCC (2019)
Tier 1: aboveground biomass by species (Table 4.8) and root:shoot ratio by climate (Table 4.4), weighted
by the share of climate zones in the municipality and of species in PEVS/IBGE, with carbon fraction 0.47 and cycle-average
factor 0.5. We reproduced the Appendix A calculation for each municipality and removed the (1 + R:S) term,
which gives an aboveground fraction between 0.75 and 0.85 (median 0.78). This fraction was applied to the 2013
and 2022 stocks. Between those years the value is linearly interpolated; from 2023 to 2025 the 2022 value is repeated.

**Temporary crops (classes 39, 40, 41 and 62).** 4.7 t C/ha, the IPCC default value (2019, Vol. 4, Ch. 5,
Table 5.9) for annual cropland one year after conversion (10 t of dry matter × 0.47). The chapter considers only
aboveground biomass in this calculation.

**Perennial crops (classes 35, 46, 47 and 48).** 23.85 t C/ha, the mean of the cycle-average stock (Lmean) of
tropical perennial systems in IPCC (2019, Tables 5.1 and 5.3): 23.7 (alley cropping) and 24.0 (shaded perennials).
These values are already aboveground biomass. The previous version (30 t C/ha) included roots.

**Municipalities without a value.** They receive the mean of the municipalities of the same state. For sugarcane this applies to the 1,932 municipalities
without production in PAM, as in Hernandes et al. (2026). The Federal District, with no municipality with a value, receives
the national mean. For silviculture, 4 municipalities receive the state mean. Agricultural pixels outside the municipal boundaries
(coast and edges) receive the national mean.

| Class | 2013 | 2022 | Source |
|---|---|---|---|
| Temporary crops | 4.7 | 4.7 | IPCC 2019, Table 5.9 |
| Perennial crops | 23.85 | 23.85 | IPCC 2019, Tables 5.1/5.3 |
| Sugarcane (mean of municipalities) | 4.49 | 4.49 | Hernandes et al. 2026 × 0.676 |
| Silviculture (mean of municipalities) | 22.6 | 23.2 | Batista et al. 2025 × AGB fraction |

**Difference from v1.** v1 used the same sugarcane and silviculture values including roots (and straw, for sugarcane)
and perennial crops at 30 t C/ha. v2 lowers sugarcane by about 32%, silviculture by about 22% and perennial crops by 20%;
temporary crops do not change.

## References

- Batista et al. (2025). BRLUC 2.1. Appendix A: REDAPE, doi:10.48432/SGA5UL.
- Hernandes et al. (2026). Carbon stocks of sugarcane biomass by municipality.
- IPCC (2019). 2019 Refinement to the 2006 IPCC Guidelines, Vol. 4, Ch. 4 (Forest Land) and Ch. 5 (Cropland).
