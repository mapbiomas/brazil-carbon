# Validation v2: all tests, what each one is for and what we concluded
08/12/2026. Protocol registered before running: `PRE_REGISTRO_validacao_v2.md`. Script: `02_codigo/10_validacao_v2.py`. Tables: `03_saidas/validacao_v2_*.csv`.

## 1. Why redesign
The review of the Geostatistics (GEA) material showed five weaknesses in v1:

| v1 weakness | consequence | v2 correction |
|---|---|---|
| Spearman computed with predictions from different folds | even the null, which has no information about the point, gives about −0.5. The "Spearman > 0" criterion is biased | Spearman of the **gain** over the null, plus Spearman **between** and **within** groups |
| Measurements treated as independent | the "ranking" may be between regions only | independent unit = **spatial group**; tests paired by group |
| Only one metric (typical factor) | does not say *why* the model is wrong | **Pontius decomposition**: quantity error (level) × allocation error (position) |
| No uncertainty | 2.22 vs 2.03 looked "worse" | **95% CI by group bootstrap** and **Wilcoxon/sign tests** by group |
| No minimum-error reference | unknown whether there was room to gain | **error floor** between field replicates |

A single null was also fixed (N0 = ln median by biome), metrics moved to ln **without Duan**, and group sensitivities with 50 and 300 km were added.

## 2. Kappa or Pontius?
- **Kappa does not apply.** It measures agreement between **categorical** maps (right × wrong class). Biomass is continuous. Moreover, Pontius himself (Pontius & Millones 2011, *Death to Kappa*) recommends abandoning Kappa: it compares against a chance that makes no sense for maps and mixes two types of error.
- **Pontius applies, in its continuous version** (Pontius, Thontteh & Chen 2008). The mean absolute error splits into two parts:
  - **quantity = |mean error|**: the map gets the **level** wrong (shifts everything up or down);
  - **allocation = MAE − |mean error|**: the total level is right, but the value is in the **wrong place** (swaps high for low).
  This is the question that matters for the map: is the problem calibration (level) or spatial pattern (position)?

## 3. Catalogue of tests

| # | test / metric | question it answers | unit | why this one and not another |
|---|---|---|---|---|
| 1 | **Typical factor** = exp(RMSE in ln) | how wrong is the model, in times? | pixel-month | biomass is skewed; in ln, ×2 and ÷2 weigh the same |
| 2 | **Bias** (mean error in ln) | does it err up or down? | pixel-month | it is Pontius's signed "quantity" part |
| 3 | **Pontius: quantity × allocation** | is the error one of level or of position? | pixel-month | replaces Kappa for a continuous variable |
| 4 | **Ratio vs null + 95% group bootstrap CI** | is it better than the biome median, accounting for uncertainty? | group (resampled) | resampling groups, not points, respects spatial dependence |
| 5 | **Groups where it improves** + **sign test** | does it improve in most places or only one? | group | non-parametric, robust to one extreme group |
| 6 | **Wilcoxon signed-rank** (paired, exact) | is the gain per group consistent? | group | uses the size of the difference; exact for small k (GEA 3D) |
| 7 | **Gain Spearman** | does what the model adds to the null point in the right direction? | pixel-month, same fold | removes the v1 artefact: the null gives 0 by construction |
| 8 | **Between-group Spearman** | does the model rank regions? | median per group | separates the regional signal |
| 9 | **Within-group Spearman** | does the model rank points within a region? | pixel-month within group | it is what a 30 m map needs |
| 10 | **Error floor** (replicates; between years) | what is the smallest possible error with these data? | measurement | "pure error × lack of fit" (GEA 4A) |
| 11 | **Kruskal-Wallis** (types; biomes) | does biomass differ between grassland types / biomes? | **site** | non-parametric, with the site as replicate (avoids pseudo-replication) |
| 12 | **Mann-Whitney** savanna × rocky grassland | do the two Cerrado types differ? | site | two-group case of Kruskal |
| 13 | **50 / 150 / 300 km sensitivity** | does the conclusion depend on group size? | — | the semivariogram showed no clear range |

**Reading decided beforehand:** "demonstrates gain" = ratio < 1 with the whole CI below 1, most groups better and gain Spearman > 0. "Not distinguishable" = CI crosses 1. "Worse" = whole CI above 1.

## 4. Results: Cerrado, main analysis (14 pixel-months, **5 groups**), 150 km groups
Null N0: typical factor **1.89**, quantity 0.08, allocation 0.37.

| model | typical factor | ratio vs N0 [95% CI] | Pontius quant. / alloc. | groups better | Wilcoxon p | gain Spearman | between / within | reading |
|---|---|---|---|---|---|---|---|---|
| N1 median biome × type | 1.89 | 1.00 [0.99–1.00] | 0.09 / 0.35 | 2/5 | 0.63 | 0.56 | — | **same as the null** |
| E0 faithful Eliana | 20.15 | 10.65 [7.2–14.9] | **2.90 / 0.00** | 0/5 | 0.06 | 0.38 | 0.90 / −0.03 | **worse: 100% level error** |
| E1 Eliana + intercept by biome | 2.22 | 1.17 [1.03–1.65] | 0.05 / **0.65** | 0/5 | 0.06 | 0.32 | 0.80 / −0.03 | **worse: right level, wrong position** |
| E2 + intercept by type | 2.21 | 1.17 [1.01–1.73] | 0.02 / 0.64 | 1/5 | 0.13 | 0.32 | 0.80 / −0.03 | worse |
| E3 4 Brazil coefficients | 2.63 | 1.39 [1.23–2.12] | 0.01 / 0.81 | 0/5 | 0.06 | −0.53 | −0.70 / 0.25 | worse |
| H1 seasonal hybrid | 2.45 | 1.29 [0.98–1.84] | 0.37 / 0.40 | 2/5 | 0.31 | −0.09 | 0.10 / 0.14 | not distinguishable (leaning worse) |
| F1 median + fire | 2.04 | 1.08 [1.00–1.47] | 0.12 / 0.41 | 1/5 | 0.19 | −0.29 | −0.60 / −0.84 | not distinguishable |
| F2 Eliana + biome + fire | 2.04 | 1.08 [0.87–1.89] | 0.01 / 0.52 | 3/5 | 0.81 | 0.35 | 0.70 / 0.21 | not distinguishable |

In the sensitivity with savanna (42 pixel-months, 8 groups; N0 = 1.72), the picture repeats. E0, E1, E2, E3 and H1 are **worse** (CI above 1); F1 [1.01–1.26] and F2 [0.95–1.65] are borderline, and N1 [1.00–1.15] is equal. With 50 km and 300 km groups, the conclusions **do not change** (table in `validacao_v2_metricas.csv`).

## 5. Error floor and grassland types

| reference | typical factor |
|---|---|
| replicates at the same site, year and month (540 measurements, 101 sets) | **1.44** (Cerrado 1.45; Pampa 1.30; Pantanal 1.62) |
| same site and month, different years | 1.53 |
| null N0 in the Cerrado | 1.72 to 1.89 |

| test (site = unit) | result |
|---|---|
| Kruskal-Wallis between biomes (5 biomes, 50 sites) | H = 17.2, **p = 0.002**: biomes differ |
| Kruskal-Wallis between gsyn types in the Cerrado (31 sites) | H = 0.68, **p = 0.41**: they do not differ |
| Mann-Whitney savanna × rocky grassland | p = 0.42; ratio of medians 0.84 |

## 6. Conclusions
1. **The error of Eliana's equation is one of level, not pattern.** Pontius shows that 100% of E0's error is quantity (allocation = 0): it underestimates every Cerrado point, without exception. It is the cleanest diagnosis we had: the problem is calibration.
2. **Correcting the level is not enough, because the equation's spectral pattern adds position error.** When E1 removes the bias, allocation rises from 0.37 (null) to 0.65. Reflectance variation within the Cerrado spreads the values more than it explains them. With a CI above 1, E1 is **worse** than the biome median, not just "not better".
3. **The equation's "ranking" is between regions, not within them.** Between-group Spearman of 0.80 to 0.90, against about 0 within groups. For a 30 m map, what matters is "within", and there the equation does not help. This confirms the pseudo-replication pointed out in the review.
4. **gsyn grassland types do not separate biomass in the Cerrado** (Kruskal p = 0.41). Between biomes they do (p = 0.002). That is why N1 ties with N0. gsyn is useful to stratify the map and to guide sampling, not to predict.
5. **Fire as a covariate: no demonstrated effect.** F1 and F2 are borderline with the null, with groups split.
6. **There is still room for improvement.** The null (1.72–1.89) is 20–30% above the replicate floor (1.44). A good predictor would have room to gain, but none of those tested did.
7. **Group size changes nothing** (50, 150 or 300 km). The conclusion is robust to this choice.
8. **Limit of the test:** only the Cerrado has enough groups (5 to 8). Pampa, Pantanal, Atlantic Forest and Amazon have 1 or 2 groups and are **not testable**. With 5 groups, the smallest possible Wilcoxon p is 0.0625, so no small gain would be detectable.

**In one sentence:** with the current points, the best honest layer is the observed median by biome. Eliana's equation gets the level wrong outside the Pampa, and its spectral pattern does not improve position within the Cerrado. What unlocks this is **more independent sites**, preferably in the biomes and types without groups.

## 7. Implications for the product (without deciding for you)
- If the layer is the median by biome, the total carbon stock calls for the **arithmetic mean** (or median × back-transformation factor), not just the median. The review estimated a difference of +20 to +36%.
- In the map report, weight the error by the area of each biome × type and flag regions without a nearby site.
