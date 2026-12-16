# Collection 1 data (carbon in aboveground biomass)

Aggregated tables produced by the MapBiomas Carbon working group (GT) from the 30 m maps (2013–2025). The scripts that
generate them are in `../tools/` and `../mapping/`; the site that displays them is in `../tools/biomass_explorer/`.

Preliminary figures, subject to revision. Only aggregates are kept here: no plot coordinates, field points or
third-party data with restricted use.

## Folders

| Folder | Contents |
|---|---|
| `integration_v1/raw/` | Integration v1 without filters (raw version), per year: state × biome × BAP × class × source |
| `integration_v1/ft01/` | Integration v1 with the temporal filter (when available) |
| `integration_v1/ft02/` | Final integration v1 (temporal and spatial filters): by source, by state and by municipality |
| `inputs/` | Aggregates of each input dataset (agriculture v2, pasture LAPIG uGPP v1, herbaceous v5, forests from the GTs) |
| `references/4cn/` | 4th National Communication, original and corrected versions, by biome × Collection 11 class of 2010 |
| `validation/` | Validation metrics (forests against IFN and GEDI; herbaceous against field data): multiplicative error, bias, r, quantity and allocation |

## Columns and units

| Column | Meaning |
|---|---|
| `ano` | map year (2013–2025) |
| `uf_cod`, `uf_sigla` | federative unit (state, IBGE) |
| `municipio` | IBGE municipality code (7 digits) |
| `bioma_cod`, `bioma` | IBGE 2026 biome: 1 Amazônia, 2 Caatinga, 3 Cerrado, 4 Mata Atlântica, 5 Pampa, 6 Pantanal (0 = outside) |
| `bap` | 1 inside the Bacia do Alto Paraguai (Pantanal + plateau) used by the Pantanal GT, 0 outside |
| `classe_c11` | MapBiomas Collection 11 land cover and land use class in the same year |
| `fonte` | where the pixel value came from in the integration (table below) |
| `area_ha` | area of the group (ha) |
| `area_valor_ha` | area with a carbon value (ha); `area_sem_valor_ha` = area without a value |
| `carbono_tC` | aboveground carbon, sum of t C/ha × area (t C) |
| `tC_ha` | weighted mean: `carbono_tC` / area with a value (t C/ha) |

Carbon is always in t C (or Gt C in texts), means in t C/ha. Biomass → carbon with a factor of 0.47, unless the
GT method states otherwise (original Jong: 0.5).

### Source codes

| Code | Source |
|---|---|
| 1 | Forest · Amazônia GT (EBA v1) |
| 2 | Forest · Cerrado GT (IFN v1) |
| 3 | Forest · Caatinga GT v1 |
| 4 | Forest · Mata Atlântica GT (IFN v3) |
| 5 | Forest · Pampa GT (IFN v3) |
| 10 | Pantanal GT · BAP (forest + herbaceous) |
| 20 | Herbaceous v5 · recalibrated Jong (coefficients per biome fitted to field points) |
| 21 | Herbaceous v5 · original Jong (coefficients of Fonseca, 2004, calibrated in Bagé), only in Mata Atlântica and Pampa |
| 30 | Pasture and mosaic · LAPIG uGPP v1 |
| 40 | Agriculture · Embrapa v2 (aboveground biomass only) |
| 90 | Zero by rule (classes without vegetation) |
| 0 | No value |

In the filtered versions, `fonte` may carry 100 × the fill type: 2 carried from the previous year, 3 from the next year
(`_ft01`); 4 neighbourhood of the same class (`_ft02`, code 400 + source).

## Origin (Google Earth Engine, project mapbiomas-brazil)

- Integration v1: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/integrado/carbono_agb_integrado_beta_v1_0` (+ `_ft01`, `_ft02`)
- Statistics tables: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/_trabalho/`
- 4CN: `projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/`
