# Plan: organized carbon integration assets (09/12/2026)

## Why a plan

The intermediate versions will be deleted: map sheets, tiles, super-sheets, tests, the alpha versions and the `_rm` copies. The final integrated map cannot depend on anything that will disappear. Today `alfa_v0_2_pre` reads assets from four different projects: `mapbiomas-brazil`, `ee-redd-brazil`, `ee-ipam` and `ee-arcplan`. It only takes one of them changing for the integration to become impossible to rebuild.

The principle of the plan: **each input is copied once, already standardized, to a folder of ours. The integrated map reads only from that folder. Everything else is work in progress and can be deleted after being checked.**

## Proposed structure

Base: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/`

```
public_final_assets/
  entregas/        frozen inputs, one asset per source
  auxiliares/      boundaries and masks used by the rule
  integrado/       the publishable versions
  referencias/     products for comparison only, not used in the map
  _trabalho/       tiles, sheets, tests; can be deleted at any time
```

### entregas/: one input per source, same format

- **Format:** one image per source, 13 bands `b2013` to `b2025`, float32, t C/ha, Col. 11 grid.
- **Name:** `{theme}_{subset}_{source}_v{N}`.
- **Mandatory properties:**
  - `origem`: original asset;
  - `responsavel`: working group (GT) or team;
  - `data_copia`;
  - `script` and `sha1` of what produced it;
  - `transformacao`: for example "AGB × 0.47" or "double → float32".

| Asset in entregas/ | Current origin |
|---|---|
| `florestal_amazonia_gt_v1` | `entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp` (or the `_lt_v1` version) |
| `florestal_cerrado_gt_v1` | `entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1` (or `_lt_v1`; the alpha used `ee-redd-brazil/AGB_IFN_CERRADO_sdarv_LT_v1_2`) |
| `florestal_caatinga_gt_v1` | `entregas_pre_integracao/caatinga_florestal_carbono_gt_v1_filtro_temporal` |
| `florestal_mata_atlantica_gt_v1` | today only as a read in test v1_1 (IFN v3 × 0.47); confirm the delivery |
| `florestal_pampa_gt_v1` | same |
| `florestal_bap_gt_v1` | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1` |
| `herbaceo_bap_gt_v1` | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1` |
| `herbaceo_pampa_gt_v1` | `HERBACEAS/pampa_carbono_QUENTE_{year}`; confirm whether it is the Pampa delivery |
| `herbaceo_brasil_cdbage_v4` | `HERBACEAS/BRASIL_v4/eq_3b_brasil` (mosaic running) |
| `pastagem_brasil_lapig_v3` | `entregas_pre_integracao/pastagem_carbono_lapig_v3` |
| `mosaico_brasil_lapig_v3` | to be defined: does LAPIG v3 cover class 21? |
| `agricultura_brasil_embrapa_v1` | `ee-ipam/.../C_agriculture_c11_2013_2025`; the copy in `versoes_alternativas` is in double and must become float32 |

### auxiliares/

This folder holds copies of everything the rule queries:
- `biomas_ibge_2026`, today at `ee-ipam/IBGE/limite_biomas_IBGE_2026`;
- `bap_limite`, today at `ee-arcplan/bap_pantanal_planalto`, FEATURE_ID 3;
- `mascara_herbacea_c11` (7/11/12/29/50/77/84);
- the Col. 11 reference used (`collection11_coverage_v3`), recorded only as a property, because it is a stable public asset.

### integrado/: the publishable versions

| Name | What it is |
|---|---|
| `carbono_agb_integrado_beta_v1_0` | direct integration, without filters |
| `carbono_agb_integrado_beta_v1_0_ft01` | temporal gap filling: past first, then future |
| `..._ft02`, … | next filters, each on top of the previous one |

- **Bands:** each version has `agb_YYYY` (t C/ha) plus `fonte_YYYY` (source code). In `_ftNN`, the source band flags the filled pixel, for example with code + 200 = inherited from the past and + 300 = inherited from the future.
- **Annual collection:** `_anual`, with one image per year, only if the platform asks for it.
- **Properties:** each version stores the full rule by biome and class, the list of `entregas/` used, the script and the sha1, as `alfa_v0_2_pre` already does.

### referencias/

Products that are currently mixed with the deliveries, but do not enter the map:
- `esa_cci_agb_essay/`;
- `gpp_global_pasture_watch/`;
- `pastagem_lapig_v3/`, the full 2000–2025 series with roots, vigour and ANPP;
- the references from test v1_1: Avitabile, Baccini, Saatchi, Zimbres and the others.

### _trabalho/: everything that will go

- **Integration:**
  - `beta_v1_1_supercartas` (285 pieces);
  - `beta_v1_1_teste` (28 layers);
  - `teste_v1_1_fontes_2019`;
  - the empty collections `beta_v1_0_anual`, `beta_v1_0_partes` and `beta_v1_1_anual`.
- **LandTrendr tiles:** `amazonia_..._lt_v1` (122) and `cerrado_..._lt_v1` (78), after being mosaicked into `entregas/`.
- **Herbaceous, outside this folder:**
  - `HERBACEAS/BRASIL_v4/dois_testes`, 549 sheets including the `_rm` ones, once `eq_3b_brasil` is checked;
  - `BRASIL_v3`, once the deck no longer needs it.
- **Alphas:** `alfa_v0_1*` and `alfa_v0_2*`, after beta v1_0 is checked. The suggestion is to keep only `alfa_v0_2_pre` until the launch, as a reference.
- **versoes_alternativas/:** `campestre_pampa_carbono_quente_v1`, `herbaceas_carbono_cerrado_fidelis_ensaio_v0_1`, `pastagem_campos_carbono_gpp_lapig_v0_1` and agriculture in double.

## v1 rule: class → source (decisions of 10/12/2026)

| Group | Col. 11 classes | Source | Asset |
|---|---|---|---|
| Forest | 3, 4, 5, 6, 49 | biome GT, **without LandTrendr** | Amazon `entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp`; Cerrado `entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1`; Caatinga `COLLECTION_00/CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado` (AGB × 100 int32 → ÷ 100 × 0.47); Atlantic Forest `COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono`; Pampa `COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono` (confirmed on 10/12) |
| Native herbaceous | 7, 11, 12, 29, 50, 77, 84 (29 receives the herbaceous value; decision of 10/12, it is no longer zeroed) | Cerrado, Amazon and Caatinga: Jong (Carbon Data). Atlantic Forest and Pampa: Jong (Bagé), the original equation. Pantanal and BAP: Pantanal team | Jong (CD): `HERBACEAS/BRASIL_v4/eq_3b_brasil`; Jong (Bagé): **revised** following Eliana's current README (`02_codigo/jongbage_01_herbaceo_ma_pampa.py`), destination `_trabalho/jongbage_v2` → `entregas/`. Do not use `BRASIL_v3/eliana_original_brasil`: it explodes in the Pampa; BAP: `COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1` |
| Pasture and mosaic | 15, 21 | LAPIG, recomputed from uGPP v1-1 (C ≈ 0.001732 × uGPP), because the LAPIG asset covers 0% of class 21 | `entregas/pastagem_mosaico_brasil_lapigugpp_v1` (export in progress) |
| Agriculture | 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa, converted from double to float32 | `entregas/agricultura_brasil_embrapa_v1` (to be exported) |
| No vegetation | 23, 24, 25, 30, 31, 32, 33, 75 | 0 | — |

**BAP (boundary `bap_pantanal_planalto`, FEATURE_ID 3):**
- Where there is BAP, the Pantanal team's data applies, in any biome: Pantanal 150 thousand km², Cerrado 178 thousand km², Amazon 35 thousand km². That is, the Cerrado and Amazon sources apply only outside the BAP.
- **This applies only to native classes** (forest and herbaceous): `BAP_carbono_florestal_v1` + `BAP_carbono_herbaceo_v1`, summed at the pixel. Anthropic classes inside the BAP follow the national rule.
- Where the BAP has no value for a native class, the pixel has no data in the base version and `_ft01` fills it later. There is no fallback to the GT. Coverage measured at 30 m in 2020, on a point grid only inside the BAP, is 99% of the native classes on the plateau and 100% in the Pantanal. The low figures circulated earlier came from windows that included area outside the BAP.

**Status on 10/12, late afternoon:**
- `auxiliares/biomas_ibge_2026` and `auxiliares/bap_pantanal_planalto` copied (6 and 3 features, same as the origin).
- `entregas/agricultura_brasil_embrapa_v1` ✅ ready and checked: Σ t C by biome in 2013, 2019 and 2025, maximum difference of 0.000004% (`03_saidas/agri_02_conferir_copia_float32.csv`).
- `entregas/pastagem_mosaico_brasil_lapigugpp_v1` ✅ ready and checked: class 15 matches LAPIG v4 (ratio 0.997–1.006); LAPIG has 0% of class 21 in every biome (`03_saidas/ugpp_03_conferencia_LEIAME.md`).
- `entregas/florestal_caatinga_gt_v1`: export launched (task 4RCX5X6VKUF4EOVIPUNATLST).
- Herbaceous: waiting for v5 (`PLANO_V5_HERBACEAS.md`); the integration waits.
- Base version script: `../mapping/integration/integ_01_beta_v1_0.py` (draft; `--faltando` lists what is missing). Not yet tested on a pixel.

**Pending:**
- Savanna (4) and mangrove (5) count as forest (confirmed on 10/12).
- **Decision of 10/12: spatial gaps are left until after the integration**, to be measured only within each biome's boundary. Gaps that temporal gap filling does not fill: mangrove in the Caatinga (37–46%) and in the Atlantic Forest (61–86%); forest (3) in the Caatinga (77–84% in some windows). Proposal: a spatial `_ft02` (to be decided).
- Native non-vegetated classes, currently 0: 23 beach/dune, 25 other non-vegetated, 32 salt flat (apicum), 33 water. To be confirmed.

## Execution order

1. **Manifest.** One row per current asset, with path, type, bands, dtype, destination and action (copy, move, keep or delete), in `03_saidas/manifesto_assets_integracao.csv`. The action for each row is decided with you.
2. **Freeze the inputs.** For each "copy" row:
   - export standardized to `entregas/` (rename bands, float32, × 0.47 where it is AGB), through mbsa;
   - check the carbon sum by biome: original and copy must match within 0.1%.
3. **Copy the auxiliary assets.**
4. **Run `beta_v1_0`** reading only `entregas/` and `auxiliares/`.
5. **Run `beta_v1_0_ft01`** on v1_0.
6. **Check.** Statistics by biome × class × year for both versions, and the fraction of pixels filled by ft01.
7. **Clean up.** Delete `_trabalho/` and the intermediates in batches, each batch with the list on screen and your approval beforehand. Deleting an asset in GEE cannot be undone.

## Rules to avoid a mess again

- Nothing in production reads outside `entregas/` and `auxiliares/`.
- Tests, tiles, sheets and redundant copies are created in `_trabalho/` or in the producer's folder, never next to the final product.
- Every new version of an input gets a new `v{N}`; the previous one only goes once the integrated map that used it has been replaced.
- Exports always in float32 or scaled integer, never double. Tasks follow the pattern `WS_IPAM_{project}_{file}`.
