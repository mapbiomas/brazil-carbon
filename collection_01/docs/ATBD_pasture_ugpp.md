# ATBD: aboveground carbon of pasture and mosaic of uses (MapBiomas Carbon, Collection 1, uGPP v1)

Version of 11/12/2026. Input of integration v1 (`ATBD_INTEGRACAO.md`, section 4.3) for classes **15 (pasture)** and
**21 (mosaic of uses)** of Collection 11, code **30** in `fonte_YYYY`.

## 1. Product

| Item | Value |
|---|---|
| Variable | carbon in live aboveground biomass |
| Unit | t C/ha, float32 (no scaling) |
| Period | 2013 to 2025, bands `b2013`–`b2025` |
| Grid | MapBiomas Collection 11 grid (about 30 m) |
| Mask | per year: class 15 or 21 of Col. 11 in that year, inside the IBGE 2026 biomes |
| Asset | `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1` |
| Code | `../mapping/pasture_mosaic_ugpp/ugpp_02_export_pastagem_mosaico.py` (sha1 `a498904b…`); checks in `ugpp_01_conferir_k.py` and `ugpp_03_conferir_bioma_classe_ano.py` |

## 2. Why recompute from uGPP

The reference model is LAPIG's model for carbon stocks in pastures, published as a Col. 11 product
(`LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock`, v4). That asset covers 100% of class 15, but has
**0% coverage in class 21 in all biomes**: it is masked exactly to class 15 of Col. 11 (checked at 30 m, about
35 thousand points × year, 2013–2025). To have both classes with the same model, aboveground carbon was recomputed
directly from LAPIG's input, the uncalibrated gross primary productivity (**uGPP**) of Global Pasture Watch
(`projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m`, band `gc_m2`, gC/m²/year, 2000–2025).

## 3. Formula

```
ANPP_C (t C/ha/year) = 0.00495 × uGPP
Aboveground C (t C/ha) = 0.35 × ANPP_C  =  0.0017325 × uGPP   (≈ 0.001732 × uGPP)
```

- The constant 0.00495 is the observed ratio between LAPIG's `anpp_c` band and uGPP. The LAPIG asset declares the
  source parameters (light use efficiency 0.5, carbon fraction 0.43, root allocation 0.45, dry matter conversion 2.3),
  but their exact composition was not reconstructed.
- The factor 0.35 is LAPIG's `tau_ab` (aboveground stock / ANPP).
- uGPP is read by nearest neighbour, the GEE default. With bilinear, agreement with LAPIG drops to 39% of the pixels.
- No scaling is applied (LAPIG stores uint16 × 0.01).

## 4. Checks

- **Coefficient:** in 2,970 pixels of class 15, in 2013, 2020 and 2025 and in the 5 biomes covered by LAPIG, the median
  k is between 0.0017296 and 0.0017318, with no variation across years or biomes.
- **On LAPIG's native grid**, 100% of the pixels reproduce the published value within rounding (0.01 t C/ha), with a
  mean error of 0.11%.
- **On the Col. 11 grid**, shifted 0.8 pixel relative to LAPIG's, the per-pixel value differs on average about 3% from
  LAPIG; regional totals differ by less than 1%.
- **After the export** (`ugpp_03_conferencia_LEIAME.md`, about 35 thousand points × year):
  - class 15: export/LAPIG ratio between 0.998 and 1.002 per biome and between 0.997 and 1.006 per year;
  - class 21, mean in t C/ha: Amazon 3.17; Caatinga 1.43; Cerrado 2.17; Atlantic Forest 2.47; Pampa 2.04;
    Pantanal 2.22;
  - 8 points without value (0.02%), due to gaps in uGPP itself.

## 5. Limitations

1. **No field calibration in this integration:** it is a fixed factor on uGPP, inherited from LAPIG.
2. **Class 21 by extension:** the model was parameterized for pasture; in the mosaic of uses it is applied by
   extension, and LAPIG has 0% coverage in that class to compare with.
3. **Caatinga and Pampa are an extrapolation:** LAPIG declares the Amazon, Cerrado, Atlantic Forest and Pantanal as
   valid (LAPIG v4 has values in the Caatinga, but outside the declared validity).
4. **Productivity, not measured stock:** the value comes from ANPP × `tau_ab`, not from a direct measurement of
   standing biomass.
5. Inside the BAP, classes 15 and 21 follow this national rule (the BAP delivery only applies to the native classes).
