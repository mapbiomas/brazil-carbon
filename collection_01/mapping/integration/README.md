# Integration v1: integrated aboveground carbon (MapBiomas Carbon)

This folder holds the code and documentation of the integration. The herbaceous map (v5, Jong Bagé and Jong Carbon Data)
has its own folder: `../herbaceous/recalibrated_jong/` and `../../docs/PLANO_V5_HERBACEAS.md`.

| File | What it is |
|---|---|
| `../../docs/ATBD_INTEGRACAO.md` | technical document of the integration: sources, rule, conversions, versions, quality control and limitations |
| `../../docs/PLANO_ASSETS_INTEGRACAO.md` | asset organization (entregas/, auxiliares/, integrado/, _trabalho/), the class → source rule and status |
| `integ_01_beta_v1_0.py` | base version without filters (`carbono_agb_integrado_beta_v1_0`); `--faltando` lists the missing inputs |
| `integ_02_ft01_gapfill.py` | temporal gap filling within the same class group, first from the past and then from the future (`_ft01`) |
| (decision pending) | two base versions: Atlantic Forest and Pampa herbaceous with Jong (Bagé) v5 (`herb_ma_pampa='jong_bage'`, current rule) or with Jong (CD) v5 (`'jong_cd'`); see ATBD, section 5 |
| `integ_03_exportar_encadeado.py` | chained export: base → check of the saved asset → `_ft01` (option B names in `NOMES`) |
| `integ_07_vigia_madrugada.py` | watcher: waits for v5 + checked agriculture v2, launches the base versions and chains `_ft01`; log in `logs/` |
| `integ_08_ft02_espacial.py` | spatial `_ft02` and the in-memory test on the windows (`logs/teste_ft02.json`) |
| `integ_06_slide_sintese.py`, `integ_09_slide_filtros.py`, `integ_10_exemplo_ft02.py` | figures: summary slide, filters slide, real example of `_ft02` |
| statistics by biome × class × year | produced by the explorer panel (`../../tools/biomass_explorer/35_explorador_estatisticas.py`) |

## Input scripts

| Script | Produces |
|---|---|
| `../pasture_mosaic_ugpp/ugpp_01_conferir_k.py`, `ugpp_02_export_pastagem_mosaico.py`, `ugpp_03_conferir_bioma_classe_ano.py` | `entregas/pastagem_mosaico_brasil_lapigugpp_v1` |
| `../agriculture/v1_float32_copy/agri_01_export_embrapa_float32.py`, `agri_02_conferir_copia_float32.py` | `entregas/agricultura_brasil_embrapa_v1` |
| `../agriculture/v2/agri_03a_tabela_municipal_v2.py`, `agri_03b_export_agricultura_v2_agb.py` | `entregas/agricultura_brasil_embrapa_v2` (AGB only: sugarcane and silviculture by municipality, Embrapa 2025–26; temporary crops 4.7; perennial crops 23.85; text in `../../docs/ATBD_agricultura_v2.md`) |
| `../forest/caatinga/caat_01_export_florestal_float32.py` | `entregas/florestal_caatinga_gt_v1` |
| `../herbaceous/recalibrated_jong/jong_bage_landsat_superseded/` | superseded (Landsat + maximum); do not use |

The `script` property of the assets records the path of each script in the original working folder (`collection_00`).
The auxiliary assets `auxiliares/biomas_ibge_2026` and `auxiliares/bap_pantanal_planalto` are direct copies
(`ee.data.copyAsset`, 10/12/2026), without a script.

## Project rules

- GEE: project `mapbiomas-brazil`; tasks named `WS_IPAM_CARBONO_{file}`.
- Export through mbsa (priority 100); when the queue is full, through the user's own account.
- Never double: always float32 or scaled integer.
- Always measure coverage at 30 m and only inside the right subset (biome, BAP).
- Nothing is deleted without the list on screen and the user's approval. Nothing is published without their approval.
