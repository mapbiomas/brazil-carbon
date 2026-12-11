# Agricultura

Carbono na biomassa acima do solo (AGB) das classes agrícolas da Coleção 11, em t C/ha, de 2013 a 2025. Os valores vêm da Embrapa e do IPCC. O fator biomassa → carbono é 0,47 em toda a agricultura, inclusive no Pampa.

| Classe | Valor (v2) | Fonte |
|---|---|---|
| Cana (20) | Cveg municipal × 0,676 (parte aérea), constante no tempo | Hernandes et al. 2026 |
| Silvicultura (9) | Cveg municipal × fração AGB do município (0,75–0,85), 2013 e 2022 interpolados; 2023–2025 = 2022 | Batista et al. 2025, Apêndice A (IPCC 2019 Tier 1) |
| Temporárias (39, 40, 41, 62) | 4,7 | IPCC 2019, Vol. 4, Cap. 5, Tab. 5.9 (já é AGB) |
| Perenes (35, 46, 47, 48) | 23,85 | IPCC 2019, Tab. 5.1 e 5.3 (Lmean AGB) |

Município sem valor: média da UF; se a UF não tiver nenhum, média nacional. O texto completo do método está em [`../../docs/ATBD_agricultura_v2.md`](../../docs/ATBD_agricultura_v2.md).

## Pastas

| Pasta | Arquivo | O que faz |
|---|---|---|
| `v2/` | `agri_03a_tabela_municipal_v2.py` | monta a tabela por município (cana, silvicultura 2013/2022, preenchimento por UF) a partir das planilhas da Embrapa |
| `v2/` | `agri_03b_export_agricultura_v2_agb.py` | gera o mapa v2 no GEE (`teste` só amostra; `exportar` dispara o export) |
| `v2/` | `agri_04_vigia_conferir_v2.py` | espera o export terminar e confere o asset (bandas, tipo, somas por bioma) |
| `v1_copia_float32/` | `agri_01_export_embrapa_float32.py` | cópia em float32 do dado v1 original da Embrapa (que estava em double) |
| `v1_copia_float32/` | `agri_02_conferir_copia_float32.py` | confere a cópia: soma por bioma, origem × cópia |
| `figuras/` | `agri_05_slide_medias_mapa.py`, `agri_06_figura_mapa_slide.py` | médias por classe e mapa de 2025 para os slides |

## Assets

- v2: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v2`
- v1 (float32): `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v1`

Bandas `b2013`–`b2025`, float32, t C/ha, grade da Coleção 11.

## Dados não incluídos

As planilhas municipais da Embrapa ficam em `v2/entradas/` e não vão para o repositório. As saídas vão para `../03_saidas/`, que também fica de fora.
