# Validation v2 with the expanded database (deep research + user downloads + Wayback)

Updated on 08/12/2026, with 2 search rounds, the PDFs and data downloaded by the user (LBA LC-07/LC-19, Koproski, Sousa, Palácio, Menezes, Garbin, Diniz, Pott, Leite) and 4 PDFs from LUME recovered from the Wayback Machine (Santo 2023, Irigoyen 2024, Pinto 2011, Silveira 2026).
**Check (08/12):** the numbers match `03_saidas/validacao_v2_ampliada_metricas.csv`.

Correction made: in Roraima (Araújo Neto 1994), each unit was the median of 7 treatments, including burned and mowed plots. Now only the control is kept, without fire or mowing, because a 30 m pixel does not represent a treatment applied to a small plot.

Caveats that remain:
- **Encruzilhada (Irigoyen):** the year of the Feb/Mar collections is uncertain (2020, according to the text), and half of the values were read from a figure.
- **Taim:** the Sep–Oct/2019 measurements were made in exclusion cages, but with cattle out of the area.

The protocol is identical to PRE_REGISTRO_validacao_v2.md: pixel-month, leave-one-group-out with 150 km groups, typical factor, Pontius decomposition and group bootstrap.
Scripts: `11_juntar_candidatos.py`, `12a_preparar_ampliada.py`, `gee/01c --pontos pontos_gee_cand.csv`, `gee/01e cand`, `gee/01f cand`, `10_validacao_v2.py ampliada`. Outputs: `03_saidas/validacao_v2_ampliada_*.csv`. Documented exclusions are in `01_dados/candidatos/_EXCLUIR_FONTES.csv`.

## 1. Funnel: from candidates to the test

| Stage | Count |
|---|---|
| Candidate measurements | 538 |
| Usable (coordinate, year and biomass; no duplicate or exclusion) | 386 |
| With **month** and year ≥ 1985, after cleaning | 178 pixel-months at 82 sites |
| In the main test (scene in the exact month, pure grassland pixel in MapBiomas, no wetlands) | **28 new**: Pampa 23, Amazon 3, Pantanal 2 |

**The bottleneck is not finding papers, it is the measurement falling on a grassland pixel.**
- **Caatinga:** 33 new units, none on a grassland pixel. They are herbaceous-layer measurements under tree caatinga and only enter when the savanna class (4) is accepted.
- **Cerrado:** the 6 new units also fall outside.
- **Pampa:** where the database grew the most. Pinto 2011 and Irigoyen 2024 entered with monthly series.

Adding the old database and the new one, the main test has **51 pixel-months in 12 groups**. Before there were 23 pixel-months in 7 groups.

## 2. Result (main filter, 150 km groups)

| Model | Typical factor | Ratio vs biome median [95% CI] | Bias (ln) |
|---|---|---|---|
| N0 biome median | **1.77** | 1.00 | +0.05 |
| F1 median + fire | 1.81 | 1.02 [0.99–1.09] | +0.06 |
| E3 4 Brazil coefficients | 2.11 | 1.19 [1.04–1.43] | −0.05 |
| E1 Eliana + biome intercept | 2.53 | 1.43 [1.19–2.07] | +0.01 |
| E0 faithful Eliana | 6.12 | 3.45 [1.74–8.49] | +1.18 |

**Pampa** (31 pixel-months, 3 groups):

| Model | Typical factor | Ratio vs median [95% CI] |
|---|---|---|
| N0 biome median | 1.59 | 1.00 |
| E3 4 coefficients | 1.88 | 1.18 [1.05–2.21] |
| E0 faithful Eliana | 1.96 | 1.23 [1.05–2.79] |

- The faithful equation overestimates by about 43% in the Pampa (bias +0.36 ln). With 150 km groups it is slightly worse than the median, but **this is not robust**. With 50 km groups (5 groups in the Pampa), the CI includes 1: 1.19 [0.94–1.67]. The honest reading is "tied with the median, with a positive bias".
- **Cerrado** (14 pixel-months): nothing changed. The faithful equation errs by 20×, and the recalibration is tied with or worse than the median.
- **Sensitivities:**
  - With wet grasslands and floodplain (61 pixel-months): nothing beats the median with a CI that excludes 1.
  - With savanna included (92 pixel-months, 16 groups): the median has a factor of 1.67; the order is the same, and all spectral models are worse than the median.
  - With 300 km groups, the 4-coefficient model shows a ratio of 0.90 [0.87–1.40] to the median. This is not evidence of gain, for two reasons:
    - the CI includes 1;
    - at 300 km the Pampa becomes a single group, and when it is left out the "biome median" becomes the national median.

## 3. Conclusion

1. The expanded database **confirms** the previous conclusion, now with twice as many units in the test. **No spectral model beats the biome median**, not even in the Pampa.
2. Eliana's equation gets the order of magnitude right in the Pampa (typical error ~2×) and the level wrong outside it: in the Cerrado, about 20×.
3. Recalibrating (E1/E3) corrects the level, but brings no information beyond the median. Variation between sites is captured; variation within the site (seasonal) is not.
4. The next piece of data that changes the picture is not another published paper. It is **plot-level data, with a precise coordinate on a grassland pixel and collection month**, which only exists on request to the authors (see the help table).

## 4. Pending items

- **User decisions:** do wet grasslands (14–31 t/ha) and the LC-07 floodplain belong to the class? Today they only enter the sensitivity.
- **Points without a month** (seasonal or annual means, or before 1985) do not enter the pixel-month test. They could enter an annual test, which is not in the pre-registration.
- **Requests for plot-level data that would change the test:**
  - Bremm/UFRGS: Santo 2023 and Irigoyen 2024, with Tavares (coast), Alegrete and São Francisco de Paula.
  - PELD Campos Sulinos (Ferreira 2020): Alegrete, Aratinga and Aparados.
  - Leite 2022: 50 plots with GPS in the Cerrado.
  - Menezes 2020: collection dates at Catimbau.

## Update 08/12: extra downloads + neighbouring countries (sensitivity)

**New data:**
- **Brazil:** Rodrigues 2018 (PE Vila Velha) with 3 rows in Mar, Jun and Oct/2016; 1 unit passes the filter. Barbosa 2012 (RR) and Nunes 2026 (Serra Fina) have no month. VCS 2465, PMIF Rio Negro, Guimarães 2023, Ximenes 2019, Santos 2019, Barni 2016 and Fearnside 2002 yielded no rows.
- **Neighbours:**
  - Kurtz 2016 (INTA Corrientes, AR): 6 units in a new group.
  - Orcasberro 2021 and Do Carmo 2021 (EEBR, UY): 5 units in the existing Pampa group.
  - Calabozo (VE): ORNL NPP_CLB and Hernández. Excluded by purity: the station coordinate (8.88/-67.32) falls in "agriculture/pasture mosaic" (class 21) in MapBiomas Venezuela.
  - FAN 2021 (BO) and Altesor 2005 (UY) are also excluded by purity.

**Code changes:**
- `01f`: a year before the start of the fire collection now gives an empty `anos_sem_fogo` (it used to be negative).
- `10_validacao_v2`: F1/F2 use only rows with fire data.

**Calabozo without the purity filter:** a user decision, considering class 21 a likely misclassification of the Estación Biológica savanna. It is an extra sensitivity, outside the pre-registration.

| filter (150 km) | n | groups | N0 | E0 | E3 (ratio; 95% CI) | F1 (ratio; 95% CI) |
|---|---|---|---|---|---|---|
| main, BR only | 52 | 12 | 1.83 | 6.28 | 1.17 (1.02–1.41) | 1.03 (1.00–1.10) |
| + neighbours | 63 | 13 | 2.41 | 6.99 | 1.02 (0.78–1.30) | 1.10 (1.01–1.21) |
| + neighbours incl. savanna | 104 | 17 | 2.04 | 7.09 | 1.20 (0.94–1.49) | 0.99 (0.97–1.01) |
| + neighbours + Calabozo without purity | 70 | 14 | 2.78 | 7.82 | 1.11 (0.85–1.34) | 1.10 (1.01–1.20) |

N0 and E0 numbers are the typical error factor (lower is better). E3 and F1 numbers are the ratio over N0, where below 1 the model is better than the biome median.

**Reading:**
- The conclusion does not change: no spectral model is better than the biome median.
- With the neighbours, E3 ties with N0 (ratio 1.02), but the CI crosses 1 and the tie does not hold at 50 km (0.98) or 300 km (1.05).
- With Calabozo, E3 gets worse (1.11).
- N0 rises from 1.83 to 2.41, because the Corrientes control is more variable.
