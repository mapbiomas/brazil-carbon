# Addendum to pre-registration v2: points from neighbouring countries

Registered on 08/12/2026, **before** searching for or running any data from outside Brazil.

## Why
The Brazilian database has 51 pixel-months in 12 independent groups in the main test, and the Pampa has only 3 groups. Some neighbouring landscapes are the same ecosystem as a Brazilian biome:
- the Campos of Uruguay and of Corrientes/Entre Ríos, in Argentina, are equivalent to the Pampa;
- the Rupununi, in Guyana, is contiguous with the lavrado of Roraima;
- the Llanos and the Gran Sabana (Venezuela, Colombia) are equivalent to the Amazon savanna and the Cerrado;
- Moxos and the Chiquitano Cerrado (Bolivia) are equivalent to the Cerrado and the Pantanal;
- the humid Chaco and the Paraguayan Pantanal are equivalent to the Pantanal.

These points can test whether the satellite–biomass relationship holds across more independent sites.

## Rules (fixed now)
1. **The main test remains Brazil only.** Results with neighbours are a **sensitivity analysis**, reported separately and never used as the Brazil result.
2. **Equivalent biome:** each point receives the equivalent Brazilian biome from the list above, and otherwise is "outside". N0 medians are computed by equivalent biome.
3. **Same filters as Brazil:**
   - coordinate, year and month;
   - year from 1985 on;
   - at least 1 Landsat C02 scene in the exact month;
   - pure grassland pixel, with at least 8 of the 9 neighbours as grassland in the country's MapBiomas collection (Trinational Pampa, Chaco, Bolivia, Venezuela, Colombia, Peru, Ecuador); where there is no collection, the point is not included;
   - no fertilization or overseeding, except the native control;
   - no small-plot treatment that the pixel does not represent.
4. **Spatial groups:** 150 km single linkage computed together with the Brazilian sites. A group that crosses the border counts as **one** group.
5. **Reading:**
   - If a spectral model beats the median **only** with the neighbours and not in Brazil, this does **not** change the conclusion for Brazil. It only indicates that it is worth looking in Brazil for the kind of data the neighbours have, for example monthly series.
   - If the Brazil result holds with the neighbours, the conclusion becomes more robust.
6. **No back-fitting:** the models are the same as in pre-registration v2 (N0, N1, E0–E3, H1, F1, F2). No new model is added because of the neighbours.
