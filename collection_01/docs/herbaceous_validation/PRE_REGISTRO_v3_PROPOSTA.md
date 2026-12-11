# PROPOSAL for pre-registration v3 (not in force)
Draft of 08/12/2026, produced in the independent review (`REVISAO_METODO_VALIDACAO.md`). **Only valid if the user approves and registers it BEFORE looking at the new data.** v1 and v2, with the results already reported, stay as they are.

## Why change
| problem in v2 | evidence (exploratory) | change |
|---|---|---|
| 2 Pampa groups weigh 56% of the units | `14_composicao_principal.csv` | main metric weighted by group |
| null (median) inconsistent with the metric (RMSE) | ln mean, median and pooling lie between 1.80 and 1.86 | null = ln mean with partial pooling; the median becomes a sensitivity |
| Pontius "allocation" has no spatial meaning at points | E1: 89% of the MSD is lack of correlation | Kobayashi–Salam instead of allocation |
| E0 tested on its own calibration data (Bagé) | Bagé ×1.63 vs rest of the Pampa ×2.07 | E0 evaluated without Bagé |
| uneven assurance of field data | E0: 6.3 (all), 4.9 (without Fidelis), 2.7 (green only) | pre-declared assurance sensitivities |
| choosing the "best" of many models in the same LOGO | selection bias (Varma & Simon 2006; Cawley & Talbot 2010) | nested LOGO + locked test set |
| source effect beyond distance | dependence at < 10 km, almost always within the same source | leave-one-source-out as a mandatory sensitivity |
| undeclared power | only detects gains ≥ 15–20% | declare beforehand |

## Protocol
1. **Locked data.** Every new group, from requests to authors or new searches, goes into a **locked test set** that nobody looks at until the models are frozen. The freeze is recorded with date and script hash. The locked set is evaluated **once**.
2. **Unit.** Pixel-month; value = ln(arithmetic mean of the replicates in kg DM/ha, standing herbaceous aboveground biomass, i.e. available forage). The median is a sensitivity.
3. **Fixed ladder:**
   - (0) null NH = ln mean by biome with partial pooling;
   - (1) faithful E0;
   - (2) global: a + β·E0 and E3, with ridge with nested λ as a variant;
   - (3) UFRGS grassyn: intercept by type with partial pooling + β·E0 within the type.
   - No new model is added after seeing data.
4. **Validation.**
   - Outer fold: LOGO by 150 km group (main), by source, and by 50 km group.
   - Inner fold: LOGO within training for everything that is chosen (λ, pooling).
   - E0 has no choices, so it only goes through the outer fold, without Bagé.
5. **Metrics.**
   - Main: group-weighted typical factor; ratio vs NH and vs the previous step; 95% CI by group bootstrap; exact sign permutation on ΔMSE per group.
   - Secondary: factor per unit, skill score, signed bias (predicted − observed), Kobayashi–Salam, and t/ha with Baskerville or Duan.
6. **Reading.** "Demonstrated gain" = ratio < 1 with the group CI entirely below 1 **and** permutation p < 0.05 **and** most groups better, both in 150 km LOGO and in leave-one-source-out.
   - Declare beforehand: with about 12 groups, power is only good for gains ≥ 15–20%.
   - Step 3 is only tested in types with ≥ 5 groups.
7. **Pre-declared sensitivities:** green units only (assurance); without Fidelis; coordinate with high or medium confidence; + savanna; + neighbours (always separate).
8. **Product.** The stock uses the **arithmetic mean in t DM/ha**, or ln with Baskerville/Duan, by stratum, and then t C/ha = 0.47 × t DM/ha. The map carries the **area of applicability**: pixels outside the spectral and stratum range of the training are flagged. The LOGO error is **not** declared as map accuracy (Wadoux et al. 2021); that requires a probability sample.
