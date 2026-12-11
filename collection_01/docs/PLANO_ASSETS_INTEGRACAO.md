# Plano: assets da integração do carbono organizados (09/12/2026)

## Por que um plano

As versões intermediárias vão ser apagadas: cartas, tiles, supercartas, testes, as alfas e as cópias `_rm`. O integrado final não pode depender de nada que vá sumir. Hoje a `alfa_v0_2_pre` lê assets de quatro projetos diferentes: `mapbiomas-brazil`, `ee-redd-brazil`, `ee-ipam` e `ee-arcplan`. Basta um deles mudar para a integração não poder mais ser refeita.

O princípio do plano: **cada insumo é copiado uma vez, já padronizado, para uma pasta nossa. O integrado lê só dessa pasta. Todo o resto é trabalho e pode ser apagado depois de conferido.**

## Estrutura proposta

Base: `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/`

```
public_final_assets/
  entregas/        insumos congelados, um asset por fonte
  auxiliares/      limites e máscaras usados pela regra
  integrado/       as versões publicáveis
  referencias/     produtos só para comparação, que não entram no mapa
  _trabalho/       tiles, cartas, testes; apagável a qualquer momento
```

### entregas/: um insumo por fonte, mesmo formato

- **Formato:** uma imagem por fonte, 13 bandas `b2013` a `b2025`, float32, t C/ha, grade da Col. 11.
- **Nome:** `{tema}_{recorte}_{fonte}_v{N}`.
- **Propriedades obrigatórias:**
  - `origem`: asset original;
  - `responsavel`: GT ou equipe;
  - `data_copia`;
  - `script` e `sha1` de quem gerou;
  - `transformacao`: por exemplo "AGB × 0,47" ou "double → float32".

| Asset em entregas/ | Origem hoje |
|---|---|
| `florestal_amazonia_gt_v1` | `entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp` (ou a versão `_lt_v1`) |
| `florestal_cerrado_gt_v1` | `entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1` (ou `_lt_v1`; a alfa usou `ee-redd-brazil/AGB_IFN_CERRADO_sdarv_LT_v1_2`) |
| `florestal_caatinga_gt_v1` | `entregas_pre_integracao/caatinga_florestal_carbono_gt_v1_filtro_temporal` |
| `florestal_mata_atlantica_gt_v1` | hoje só como leitura no teste v1_1 (IFN v3 × 0,47); confirmar a entrega |
| `florestal_pampa_gt_v1` | idem |
| `florestal_bap_gt_v1` | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1` |
| `herbaceo_bap_gt_v1` | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1` |
| `herbaceo_pampa_gt_v1` | `HERBACEAS/pampa_carbono_QUENTE_{ano}`; confirmar se é a entrega do Pampa |
| `herbaceo_brasil_cdbage_v4` | `HERBACEAS/BRASIL_v4/eq_3b_brasil` (mosaico rodando) |
| `pastagem_brasil_lapig_v3` | `entregas_pre_integracao/pastagem_carbono_lapig_v3` |
| `mosaico_brasil_lapig_v3` | a definir: o LAPIG v3 cobre a classe 21? |
| `agricultura_brasil_embrapa_v1` | `ee-ipam/.../C_agriculture_c11_2013_2025`; a cópia em `versoes_alternativas` está em double e precisa virar float32 |

### auxiliares/

Esta pasta guarda as cópias de tudo o que a regra consulta:
- `biomas_ibge_2026`, hoje em `ee-ipam/IBGE/limite_biomas_IBGE_2026`;
- `bap_limite`, hoje em `ee-arcplan/bap_pantanal_planalto`, FEATURE_ID 3;
- `mascara_herbacea_c11` (7/11/12/29/50/77/84);
- a referência da Col. 11 usada (`collection11_coverage_v3`), registrada só como propriedade, porque é um asset público estável.

### integrado/: as versões publicáveis

| Nome | O que é |
|---|---|
| `carbono_agb_integrado_beta_v1_0` | integração direta, sem filtro |
| `carbono_agb_integrado_beta_v1_0_ft01` | gapfill temporal: passado primeiro, depois futuro |
| `..._ft02`, … | próximos filtros, cada um sobre o anterior |

- **Bandas:** cada versão tem `agb_YYYY` (t C/ha) mais `fonte_YYYY` (código da fonte). Na `_ftNN`, a banda de fonte marca o pixel preenchido, por exemplo com código + 200 = herdado do passado e + 300 = herdado do futuro.
- **Coleção anual:** `_anual`, com uma imagem por ano, só se a plataforma pedir.
- **Propriedades:** cada versão guarda a regra completa por bioma e classe, a lista de `entregas/` usadas, o script e o sha1, como já faz a `alfa_v0_2_pre`.

### referencias/

Produtos que hoje estão misturados com as entregas, mas não entram no mapa:
- `esa_cci_agb_essay/`;
- `gpp_global_pasture_watch/`;
- `pastagem_lapig_v3/`, a série completa 2000–2025 com raiz, vigor e ANPP;
- as referências do teste v1_1: Avitabile, Baccini, Saatchi, Zimbres e as demais.

### _trabalho/: tudo que vai embora

- **Integração:**
  - `beta_v1_1_supercartas` (285 pedaços);
  - `beta_v1_1_teste` (28 camadas);
  - `teste_v1_1_fontes_2019`;
  - as coleções vazias `beta_v1_0_anual`, `beta_v1_0_partes` e `beta_v1_1_anual`.
- **Tiles LandTrendr:** `amazonia_..._lt_v1` (122) e `cerrado_..._lt_v1` (78), depois de mosaicadas em `entregas/`.
- **Herbáceas, fora desta pasta:**
  - `HERBACEAS/BRASIL_v4/dois_testes`, 549 cartas incluindo as `_rm`, depois que `eq_3b_brasil` estiver conferido;
  - `BRASIL_v3`, depois que o deck não precisar mais.
- **Alfas:** `alfa_v0_1*` e `alfa_v0_2*`, depois da beta v1_0 conferida. A sugestão é manter só a `alfa_v0_2_pre` até o lançamento, como referência.
- **versoes_alternativas/:** `campestre_pampa_carbono_quente_v1`, `herbaceas_carbono_cerrado_fidelis_ensaio_v0_1`, `pastagem_campos_carbono_gpp_lapig_v0_1` e a agricultura em double.

## Regra da v1: classe → fonte (decisões de 10/12/2026)

| Grupo | Classes Col. 11 | Fonte | Asset |
|---|---|---|---|
| Florestal | 3, 4, 5, 6, 49 | GT do bioma, **sem LandTrendr** | Amazônia `entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp`; Cerrado `entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1`; Caatinga `COLLECTION_00/CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado` (AGB × 100 int32 → ÷ 100 × 0,47); Mata Atlântica `COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono`; Pampa `COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono` (confirmados em 10/12) |
| Herbáceas nativas | 7, 11, 12, 29, 50, 77, 84 (a 29 recebe o valor herbáceo; decisão de 10/12, deixou de ser zerada) | Cerrado, Amazônia e Caatinga: Jong (Carbon Data). Mata Atlântica e Pampa: Jong (Bagé), a equação original. Pantanal e BAP: equipe do Pantanal | Jong (CD): `HERBACEAS/BRASIL_v4/eq_3b_brasil`; Jong (Bagé): **revisado** pelo README atual da Eliana (`02_codigo/jongbage_01_herbaceo_ma_pampa.py`), destino `_trabalho/jongbage_v2` → `entregas/`. Não usar o `BRASIL_v3/eliana_original_brasil`: ele explode no Pampa; BAP: `COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1` |
| Pastagem e mosaico | 15, 21 | LAPIG, recalculado do uGPP v1-1 (C ≈ 0,001732 × uGPP), porque o asset do LAPIG cobre 0% da 21 | `entregas/pastagem_mosaico_brasil_lapigugpp_v1` (export em andamento) |
| Agricultura | 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa, convertida de double para float32 | `entregas/agricultura_brasil_embrapa_v1` (a exportar) |
| Sem vegetação | 23, 24, 25, 30, 31, 32, 33, 75 | 0 | — |

**BAP (limite `bap_pantanal_planalto`, FEATURE_ID 3):**
- Onde tem BAP, vale o dado da equipe do Pantanal, em qualquer bioma: Pantanal 150 mil km², Cerrado 178 mil km², Amazônia 35 mil km². Ou seja, o Cerrado e a Amazônia valem só fora da BAP.
- **Isso vale só nas classes nativas** (florestais e herbáceas): `BAP_carbono_florestal_v1` + `BAP_carbono_herbaceo_v1`, somados no pixel. As classes antrópicas dentro da BAP seguem a regra nacional.
- Onde a BAP não tem valor numa classe nativa, o pixel fica sem dado na versão-base e o `_ft01` preenche depois. Não há fallback para o GT. A cobertura medida em 30 m em 2020, numa grade de pontos só dentro da BAP, é de 99% das classes nativas no planalto e 100% no Pantanal. Os números baixos que circularam antes vinham de janelas que pegavam área fora da BAP.

**Estado em 10/12, fim da tarde:**
- `auxiliares/biomas_ibge_2026` e `auxiliares/bap_pantanal_planalto` copiados (6 e 3 feições, iguais à origem).
- `entregas/agricultura_brasil_embrapa_v1` ✅ pronta e conferida: Σ t C por bioma em 2013, 2019 e 2025, diferença máxima de 0,000004% (`03_saidas/agri_02_conferir_copia_float32.csv`).
- `entregas/pastagem_mosaico_brasil_lapigugpp_v1` ✅ pronta e conferida: classe 15 bate com o LAPIG v4 (razão 0,997–1,006); o LAPIG tem 0% da 21 em todos os biomas (`03_saidas/ugpp_03_conferencia_LEIAME.md`).
- `entregas/florestal_caatinga_gt_v1`: export disparado (task 4RCX5X6VKUF4EOVIPUNATLST).
- Herbáceas: esperando a v5 (`herbacias_recalibracao/herbaceas_eliana_recal/PLANO_V5_HERBACEAS.md`); a integração espera.
- Script da versão-base: `integracao_v1/codigo/integ_01_beta_v1_0.py` (rascunho; `--faltando` lista o que falta). Ainda não testado num pixel.

**Pendentes:**
- Savana (4) e mangue (5) contam como floresta (confirmado em 10/12).
- **Decisão de 10/12: os buracos espaciais ficam para depois da integração**, a medir só dentro do limite de cada bioma. Buracos que o gapfill temporal não preenche: mangue na Caatinga (37–46%) e na Mata Atlântica (61–86%); floresta (3) na Caatinga (77–84% em algumas janelas). Proposta: um `_ft02` espacial (a decidir).
- Classes nativas não vegetadas, hoje com 0: 23 praia/duna, 25 outras não vegetadas, 32 apicum, 33 água. Confirmar.

## Ordem de execução

1. **Manifesto.** Uma linha por asset atual, com caminho, tipo, bandas, dtype, destino e ação (copiar, mover, manter ou apagar), em `03_saidas/manifesto_assets_integracao.csv`. A ação de cada linha é decidida com você.
2. **Congelar os insumos.** Para cada linha "copiar":
   - exportar padronizado para `entregas/` (renomear bandas, float32, × 0,47 onde for AGB), pelo mbsa;
   - conferir a soma de carbono por bioma: original e cópia têm que bater em até 0,1%.
3. **Copiar os auxiliares.**
4. **Rodar `beta_v1_0`** lendo só `entregas/` e `auxiliares/`.
5. **Rodar `beta_v1_0_ft01`** sobre a v1_0.
6. **Conferir.** Estatística por bioma × classe × ano das duas versões, e a fração de pixels preenchidos pelo ft01.
7. **Limpar.** Apagar `_trabalho/` e os intermediários em lotes, cada lote com a lista na tela e o seu ok antes. Apagar um asset no GEE não tem volta.

## Regras para não bagunçar de novo

- Nada de produção lê fora de `entregas/` e `auxiliares/`.
- Teste, tile, carta e cópia redundante nascem em `_trabalho/` ou na pasta do produtor, nunca ao lado do produto final.
- Toda versão nova de insumo ganha outro `v{N}`; a anterior só sai depois que o integrado que a usava for substituído.
- Exports sempre em float32 ou inteiro escalado, nunca double. Tasks seguem o padrão `WS_IPAM_{projeto}_{arquivo}`.
