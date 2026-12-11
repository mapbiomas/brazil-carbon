# Integração v1: carbono acima do solo integrado (MapBiomas Carbono)

Esta pasta guarda o código e a documentação da integração. As herbáceas (v5, Jong Bagé e Jong Carbon Data) têm
pasta e sessão próprias: `../herbacias_recalibracao/herbaceas_eliana_recal/` e `PLANO_V5_HERBACEAS.md`.

| Arquivo | O que é |
|---|---|
| `ATBD_INTEGRACAO.md` | documento técnico da integração: fontes, regra, conversões, versões, controle de qualidade e limitações |
| `../PLANO_ASSETS_INTEGRACAO.md` | organização dos assets (entregas/, auxiliares/, integrado/, _trabalho/), a regra classe → fonte e o estado |
| `codigo/integ_01_beta_v1_0.py` | versão-base sem filtro (`carbono_agb_integrado_beta_v1_0`); `--faltando` lista as entradas que faltam |
| `codigo/integ_02_ft01_gapfill.py` | gapfill temporal dentro do mesmo grupo de classes, primeiro o passado e depois o futuro (`_ft01`) |
| (pendente de decisão) | duas versões-base: herbáceas da Mata Atlântica e do Pampa com Jong (Bagé) v5 (`herb_ma_pampa='jong_bage'`, regra atual) ou com Jong (CD) v5 (`'jong_cd'`); ver ATBD, seção 5 |
| `codigo/integ_03_exportar_encadeado.py` | export encadeado: base → conferência do asset salvo → `_ft01` (nomes da opção B em `NOMES`) |
| `codigo/integ_07_vigia_madrugada.py` | vigia: espera v5 + agricultura v2 conferida, dispara as bases e encadeia o `_ft01`; log em `logs/` |
| `codigo/integ_08_ft02_espacial.py` | `_ft02` espacial (PROPOSTA) e o teste em memória nas janelas (`logs/teste_ft02.json`) |
| `codigo/integ_06_slide_sintese.py`, `integ_09_slide_filtros.py`, `integ_10_exemplo_ft02.py` | figuras: slide síntese, slide dos filtros, exemplo real do `_ft02` |
| estatística por bioma × classe × ano | feita pelo painel do explorador (`02_codigo/35_explorador_estatisticas.py`, CSV longo em `03_saidas/35_explorador/`) |

## Scripts dos insumos (ficam em `../02_codigo/`)

Não foram movidos, porque o caminho está gravado na propriedade `script` dos assets que eles geraram.

| Script | Gera | Sessão |
|---|---|---|
| `../02_codigo/ugpp_01_conferir_k.py`, `ugpp_02_export_pastagem_mosaico.py`, `ugpp_03_conferir_bioma_classe_ano.py` | `entregas/pastagem_mosaico_brasil_lapigugpp_v1` | export-ugpp-pastagem |
| `../02_codigo/agri_01_export_embrapa_float32.py`, `agri_02_conferir_copia_float32.py` | `entregas/agricultura_brasil_embrapa_v1` | sessão da agricultura |
| `../02_codigo/agri_03a_tabela_municipal_v2.py`, `agri_03b_export_agricultura_v2_agb.py` | `entregas/agricultura_brasil_embrapa_v2` (só AGB: cana e silvicultura por município, Embrapa 2025–26; temporárias 4,7; perenes 23,85; texto em `ATBD_agricultura_v2.md`) | sessão da agricultura |
| `../02_codigo/caat_01_export_florestal_float32.py` | `entregas/florestal_caatinga_gt_v1` | esta |
| `../02_codigo/jongbage_01_herbaceo_ma_pampa.py` | superado (Landsat + máximo); não usar | — |

Os auxiliares `auxiliares/biomas_ibge_2026` e `auxiliares/bap_pantanal_planalto` são cópias diretas
(`ee.data.copyAsset`, 10/12/2026), sem script.

## Regras do projeto

- GEE: projeto `mapbiomas-brazil`; tasks com o nome `WS_IPAM_CARBONO_{arquivo}`.
- Exportar pelo mbsa; com a fila cheia, pela conta do usuário.
- Nunca double: sempre float32 ou inteiro escalado.
- Medir cobertura sempre em 30 m e só dentro do recorte certo (bioma, BAP).
- Nada é apagado sem a lista na tela e o ok do usuário. Nada é publicado sem o ok dele.
