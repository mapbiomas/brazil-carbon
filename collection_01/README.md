# MapBiomas Carbono — Coleção 1 (beta)

Mapas anuais (2013–2025) de carbono na biomassa acima do solo (t C/ha, 30 m) para o Brasil, na grade da Coleção 11 do MapBiomas, e a integração dos temas num único mapa.

## Estrutura

Três partes: `mapping/` traz os métodos de mapeamento de cada tema e a integração; `tools/` traz ferramentas que usam os mapas, como o explorador de biomassa; `docs/` traz a documentação.

| Pasta | Conteúdo |
|---|---|
| `docs/` | ATBD da integração e da agricultura, plano de assets, plano da v5 das herbáceas |
| `docs/herbaceas_validacao/` | pré-registros, relatórios e revisão do método de validação das herbáceas |
| `docs/pantanal_bap/` | síntese metodológica da equipe Pantanal (BAP) |
| `mapping/floresta/atlantic_forest/` | Mata Atlântica e Pampa, estrato florestal (trabalho em conjunto com o GT Mata Atlântica): amostras do IFN com covariáveis no ano de coleta, escolha do método, mapas de biomassa a 30 m e 100 m, remendo da costa e padronização em t C/ha por ano (`step_01` a `step_04`) |
| `mapping/floresta/caatinga/` | cópia float32 do florestal do GT Caatinga |
| `mapping/floresta/pantanal_bap/` | BAP, estrato florestal (equipe Pantanal), incluindo a entrega dos dois estratos |
| `mapping/herbaceas/recalibred_jong/v5/` | campos nativos v5: Jong (Bagé) e Jong (Carbon Data), por estação de cada bioma, com HLS |
| `mapping/herbaceas/recalibred_jong/base_pontos_e_validacao/` | base de pontos de campo, recalibração, validação cruzada por grupos e Pontius |
| `mapping/herbaceas/recalibred_jong/extracao_pontos_gee/` | extração de séries no GEE nos pontos de campo |
| `mapping/herbaceas/recalibred_jong/versoes_anteriores_v3_v4/` | exports e estatísticas das versões v3 e v4 (histórico) |
| `mapping/herbaceas/recalibred_jong/jong_bage_landsat_superado/` | primeira versão do Jong (Bagé) com Landsat (superada pela v5) |
| `mapping/herbaceas/original_jong/` | modelo Jong (Bagé) original da Eliana Fonseca (UFRGS), cópia sem alteração; origem em `ORIGEM.md` |
| `mapping/herbaceas/pantanal_bap/` | BAP, estrato herbáceo (equipe Pantanal) |
| `mapping/agricultura/` | agricultura v2: só biomassa aérea, fator C 0,47 (cana, silvicultura, temporárias, perenes); `v2/`, `v1_copia_float32/` e `figuras/`, ver o README da pasta |
| `mapping/pastagem_mosaico_ugpp/` | pastagem (15) e mosaico de usos (21) a partir do uGPP do Global Pasture Watch (C ≈ 0,001732 × uGPP) |
| `mapping/integration/` | versão-base, `_ft01` (gapfill temporal no mesmo grupo de classe), `_ft02` (filtro espacial, em avaliação), export encadeado, tabelas preliminares (`integ_12`–`15`), versões para a plataforma (`integ_16`) e as figuras dos slides e do ATBD (`integ_04`–`06`, `09b`, `09c`, `10`, `11`), todos na mesma pasta porque importam uns aos outros |
| `tools/explorador_biomassa/` | ferramenta: explorador de biomassa (estatísticas e páginas); `site/` é o rascunho das páginas |
| `data/` | tabelas agregadas para uso fora do site: integração v1 (bruta, `_ft01`, `_ft02`, por UF e município), dados de entrada, 4CN e métricas de validação; dicionário de colunas e códigos de fonte no `data/README.md` |

## Convenções

- Projeto GEE `mapbiomas-brazil`. Tasks nomeadas `WS_IPAM_{projeto}_{arquivo}`.
- Exports só em float32 ou inteiro escalado, nunca float64.
- Exports em massa pelo mbsa (MapBiomas Super Accounts), sempre em lote nomeado.
- Mapas com o limite dos biomas do IBGE (2026).

## Dados não incluídos

Os scripts leem dados que não vão para o repositório: os pontos de campo em `01_dados/restrito/` (coordenadas e medições com restrição de uso) e as planilhas municipais da Embrapa em `mapping/agricultura/v2/entradas/`. As saídas (`03_saidas/`) e os logs também ficam de fora.
