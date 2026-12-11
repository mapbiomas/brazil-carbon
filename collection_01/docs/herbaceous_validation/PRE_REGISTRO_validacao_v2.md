# Pre-registration: validation protocol v2 (08/12/2026, registered BEFORE running)

Motivation: the review of the GEA material (`00_reuniao_0912/LICOES_ESTATISTICA.md`) showed weaknesses in v1.
- Out-of-sample Spearman has an artefact: the null gives about −0.5.
- There is pseudo-replication: the ranking appears between regions, not within them.
- There are too few groups for the required statistical power.
- The null varied between scripts (mean and median).
- The 150 km distance was not measured.

The v1 criterion (PRE_REGISTRO_fase2_3.md) still holds and is reported as it was. v2 **adds** metrics and tests; it does not rewrite the previous decision.

## Unit, null and scale
- Unit: pixel-month (median per site × year × month). What is independent is the **spatial group**.
- Single null: **N0 = median of ln by biome**, in training. All metrics are in ln, **without the Duan factor** (Duan only enters the stock product).
- Validation leaving out one group. Main distance: **150 km**. Sensitivity with 50 and 300 km (single linkage on site coordinates).

## Candidates (the same already tested; none new)
N0, N1 (median biome × gsyn type), E0 (faithful Eliana, Landsat), E1 (Eliana + intercept by biome), E2 (+ intercept biome × type), E3 (4 coefficients), H1 (level biome × type × Eliana seasonal ratio), F1 (N0 + β·ln(1 + years without fire)), F2 (Eliana + biome + fire).

## Metrics and tests (what each answers)
1. **Level and position error (Pontius).** For a continuous variable, Kappa does not apply: it is for categorical maps, and Pontius himself (Pontius & Millones 2011, "Death to Kappa") recommends replacing it with quantity and allocation disagreement. For continuous variables (Pontius, Thontteh & Chen 2008), the mean absolute error decomposes into **quantity = |mean error|** and **allocation = MAE − |mean error|**.
   - Quantity = the model gets the level wrong.
   - Allocation = the model gets the level right, but puts the value in the wrong place.
   - The typical factor = exp(RMSE) is also reported.
2. **Gain over the null, group by group.** In each group, Δ = mean squared error(model) − mean squared error(N0).
   - Count of groups where the model is better.
   - **Sign test** and **Wilcoxon signed-rank** (paired by group, two-sided, exact).
3. **95% CI by group bootstrap** (2000 resamples of the groups) of the ratio typical factor(model) / typical factor(N0).
4. **Ranking without the artefact.**
   - (a) **Gain Spearman:** correlation between (model prediction − N0 prediction) and (observed − N0 prediction), in the same fold. N0 is 0 by construction.
   - (b) Spearman **between** groups: medians per group, observed × predicted.
   - (c) Spearman **within** groups: weighted mean over groups with ≥ 3 units.
5. **Error floor** (lack of fit × pure error, GEA 4A), on the 599 measurements:
   - typical factor between replicates of the same site × year × month;
   - between years, at the same site and month.
   No model can have less error than this floor.
6. **Grassland types.** Kruskal-Wallis of the ln median per **site** between gsyn types in the Cerrado, and Mann-Whitney between savanna and rocky grassland (campo rupestre). Also Kruskal-Wallis between biomes, as a reference.

## Reading (decided beforehand)
- A model "demonstrates gain" only if, in biomes with ≥ 3 groups: ratio < 1 with the whole 95% CI below 1, most groups better, and gain Spearman > 0.
- Ratio < 1 with a CI crossing 1 = "**not distinguishable** from the null" (not "worse").
- Ratio > 1 with the whole CI above 1 = "worse than the null".
- If N0 is within ≤ 15% of the error floor, declare "no room for gain with the current data".
