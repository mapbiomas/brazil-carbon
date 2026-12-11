# Dados da Coleção 1 (carbono na biomassa acima do solo)

Tabelas agregadas geradas pelo GT Carbono do MapBiomas a partir dos mapas de 30 m (2013–2025). Os scripts que as geram
ficam em `../tools/` e `../mapping/`; o site que as mostra fica em `../tools/explorador_biomassa/`.

Números preliminares, sujeitos a revisão. Só há agregados aqui: nenhuma coordenada de parcela, ponto de campo ou dado
de terceiros com uso restrito.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `integration_v1/raw/` | Integração v1 sem filtros (versão bruta), por ano: UF × bioma × BAP × classe × fonte |
| `integration_v1/ft01/` | Integração v1 com o filtro temporal (quando sair) |
| `integration_v1/ft02/` | Integração v1 final (filtros temporal e espacial): por fonte, por UF e por município |
| `inputs/` | Agregados de cada dado de entrada (agricultura v2, pastagem LAPIG uGPP v1, herbáceas v5, florestas dos GTs) |
| `references/4cn/` | 4ª Comunicação Nacional, versões original e retificada, por bioma × classe da Coleção 11 de 2010 |
| `validation/` | Métricas de validação (florestas contra IFN e GEDI; herbáceas contra campo): erro ×, viés, r, quantidade e alocação |

## Colunas e unidades

| Coluna | Significado |
|---|---|
| `ano` | ano do mapa (2013–2025) |
| `uf_cod`, `uf_sigla` | unidade da federação (IBGE) |
| `municipio` | código IBGE do município (7 dígitos) |
| `bioma_cod`, `bioma` | bioma IBGE 2026: 1 Amazônia, 2 Caatinga, 3 Cerrado, 4 Mata Atlântica, 5 Pampa, 6 Pantanal (0 = fora) |
| `bap` | 1 dentro da Bacia do Alto Paraguai (Pantanal + planalto) usada pelo GT Pantanal, 0 fora |
| `classe_c11` | classe de cobertura e uso da Coleção 11 do MapBiomas no mesmo ano |
| `fonte` | de onde veio o valor do pixel na integração (tabela abaixo) |
| `area_ha` | área do grupo (ha) |
| `area_valor_ha` | área com valor de carbono (ha); `area_sem_valor_ha` = área sem valor |
| `carbono_tC` | carbono acima do solo, soma de t C/ha × área (t C) |
| `tC_ha` | média ponderada: `carbono_tC` / área com valor (t C/ha) |

Carbono sempre em t C (ou Gt C nos textos), médias em t C/ha. Biomassa → carbono com fator 0,47, salvo onde o
método do GT diz outro (herbáceas de Bagé: 0,5).

### Códigos de fonte

| Código | Fonte |
|---|---|
| 1 | Floresta · GT Amazônia (EBA v1) |
| 2 | Floresta · GT Cerrado (IFN v1) |
| 3 | Floresta · GT Caatinga v1 |
| 4 | Floresta · GT Mata Atlântica (IFN v3) |
| 5 | Floresta · GT Pampa (IFN v3) |
| 10 | GT Pantanal · BAP (floresta + herbáceo) |
| 20 | Herbáceas v5 · Jong (Carbon Data) |
| 21 | Herbáceas v5 · Jong (Bagé), só na Mata Atlântica e no Pampa |
| 30 | Pastagem e mosaico · LAPIG uGPP v1 |
| 40 | Agricultura · Embrapa v2 (só biomassa aérea) |
| 90 | Zero por regra (classes sem vegetação) |
| 0 | Sem valor |

Nas versões filtradas, `fonte` pode vir somada de 100 × preenchimento: 2 herdado do ano anterior, 3 do posterior
(`_ft01`); 4 vizinhança da mesma classe, 5 mediana do estrato (`_ft02`).

## Origem (Google Earth Engine, projeto mapbiomas-brazil)

- Integração v1: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/integrado/carbono_agb_integrado_beta_v1_0` (+ `_ft01`, `_ft02`)
- Tabelas das estatísticas: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/_trabalho/`
- 4CN: `projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/`
