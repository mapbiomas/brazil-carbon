# Mapa de AGB e carbono da Caatinga — processo e fluxo

Este documento descreve só a cadeia que gera o mapa final de biomassa acima do
solo (AGB) e de carbono da vegetação nativa da Caatinga, série anual 2013–2025,
a 30 m. Linhas testadas e descartadas (GEDI como alvo, cenário `ifn-macro` do
`4F`) ficam fora; o histórico delas está em `README.md` e `regressao/README.md`.

Resumo do método: as parcelas do Inventário Florestal Nacional (IFN, cruz de
malta v3_1) dão o AGB de referência; covariáveis de sensoriamento remoto do ano
de cada medição são coletadas nas parcelas; um Random Forest treinado nelas é
aplicado na pilha de covariáveis de cada ano; o mapa de AGB passa por um ajuste
de distribuição, uma suavização temporal (LandTrendr) e vira carbono
(AGB × 0,47).

```
IFN v3_1 (parcelas) ──► covariáveis por ano ──► split train/test por UA
        │                                              │
        ▼                                              ▼
   inventário de bandas                      bases c1 / c2 (5A)
                                                       │
                                     avaliação nas amostras (5B, 5H)
                                                       │
                                     cenário final do bioma (5C)
                                                       │
                              mapa anual de AGB, 30 m, H1 + H2 (5I)
                                                       │
                          mapa × IFN nas parcelas de test (5O) ─┐
                                                       │        │
                    ajuste do AGB + LandTrendr + × 0,47 (5P) ◄──┘
                                                       │
                       estoque e área por bacia/macro/bioma (5Q, 5R)
```

---

## 0. Pré-requisitos

- Conta Google Earth Engine autenticada (`earthengine authenticate`) com
  escrita em `projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/CAATINGA_FOREST/`.
- Ambiente Python com `earthengine-api`, `pandas`, `numpy`, `scikit-learn`,
  `matplotlib`.
- Arquivos de apoio em `Florestas/dados/grids/`:
  - `dict_regions_Caatinga.json` — as 49 bacias (regiões) do bioma;
  - `dict_macro_caatinga.json` — bacia → macro-região (21, 22, 23, 24);
  - `grids_split_Caatinga.json` — grades de treino/teste (Poisson-disk, 30 %
    de teste), geradas uma vez por `coleta/make_grid/split_grids_train_test.py`;
  - `grids_by_biome.json`.
- Todos os scripts perguntam a configuração por `input()`; ENTER mantém o
  padrão. Rodar cada um de dentro da própria pasta.
- Mantenha a estrutura de pastas: os scripts importam uns aos outros por
  caminho relativo (`coleta/`, `coleta/IFN/`, `regressao/`, `feature_analises/`).

**Os valores de AGB das parcelas IFN não podem ser publicados.** CSVs,
dashboards e figuras com valores por parcela ficam fora do repositório.

---

## 1. Coleta das covariáveis nas parcelas IFN — `coleta/IFN/`

### 1.1 Inventário das bandas por ano — `inventario_covars_ano.py`

Só lê metadados (não submete task). Confere os campos dos assets IFN v3_1, os
anos de medição, as fontes disponíveis por ano (LULC MapBiomas, HLS L30/S30,
Sentinel-1, Landsat, PALSAR, SOC) e a interseção de bandas comum a todos os
anos.

Saída: `coleta/IFN/covars_por_ano_CAATINGA.json` (usado pelo 5A para montar o
conjunto c1).

### 1.2 Coleta por ano de medição — `collect_covars_IFN_anual.py`

Herda a pilha de `collect_covars_IFN_fromParcelas.py`, que por sua vez herda de
`coleta/collect_covars_gedi_fromGrade.py` (classe `ClassCollectGEDICovars`).

Duas resoluções:

| | Fonte | Ponto | AGB |
|---|---|---|---|
| px30 | `ifn_subunidades_cruz_malta_v3_1` | 1 pixel de 30 m no centroide da subunidade | o da subunidade |
| px100 | `ifn_centroids_cruz_malta_v3_1` | centro da cruz de malta, covariáveis = média no quadrado de 100 m | média das subunidades da UA |

Dois assets por resolução, separados em 2017 (antes disso faltam Sentinel-1,
PALSAR-2 e HLS S30):

- `pre2017` — medições com ano < 2017, covariáveis do próprio ano, só as
  famílias existentes naquele ano;
- `full2017` — medições ≥ 2017 com covariáveis do próprio ano + medições
  < 2017 com covariáveis de 2017; pilha completa.

Covariáveis: HLS (anual e seca jul–set), Landsat SMA C11 (anual e seca),
Sentinel-1, PALSAR (HH, HV), topografia, MapBiomas Solo (SOC, pedregosidade),
LULC MapBiomas coleção 11. Pixel sem dado recebe `-999`; o ponto não é
descartado. A vegetação nativa só é marcada (`nativo_perc_amostra`,
`nativo_perc_covar`); o corte é feito no 5A.

Split: `is_train` por UA, pelo centro da cruz de malta, com
`grids_split_Caatinga.json`. UA na divisa vai para o treino. A mesma
`is_train` vale para px30 e px100, então a UA nunca fica dividida.

Saída: `.../CAATINGA_FOREST/SAMPLES/ifn_anual/px<res>_<asset>/` e, opcional,
CSV no Drive `rois_IFN<res>_<asset>_CAATINGA_<lote>.csv`.

### 1.3 Junção dos lotes — `split_IFN_anual.py`

Usado quando a coleta foi feita sem split ou em vários lotes: junta os lotes de
cada pasta, remove duplicatas por (`id_amostra`, `ano_covar`) e marca
`is_train` com a mesma regra do coletor.

Saída: `.../SAMPLES/ifn_anual/split/rois_IFN<res>_<asset>` (+ CSV opcional).

Baixe os CSVs do Drive para a pasta local
(padrão `/mnt/Almacen/mapbiomas/dados_carbon/csvs/CAATINGA_IFN_anual/`).

---

## 2. Escolha do cenário — `regressao/`

### 2.1 Bases — `5A_montar_cenarios_ifn.py`

Lê os CSVs da coleta e o `covars_por_ano_CAATINGA.json` e grava uma base por
conjunto × resolução. Conjuntos usados no mapa final:

- **c1** = `pre2017` + `full2017[ano ≥ 2017]`, só as bandas comuns a todos os
  anos (desde 2013, sem S1/PALSAR); usado para os anos < 2017;
- **c2** = `full2017` inteiro, pilha completa; usado para os anos ≥ 2017.

Filtros padrão: px30 com 100 % de vegetação nativa no ano da medição e no ano
da covariável (px100: ≥ 80 %); linhas com `-999` em alguma variável do
conjunto saem.

Saída: `regressao/saidas/cenarios_ifn/CAATINGA/base_<conj>_px<res>.csv` e
`manifest.json`.

### 2.2 Avaliação nas amostras — `5B_avaliar_cenarios_ifn.py`

Local (scikit-learn), sem GEE. Cruza conjunto × resolução × escopo (bioma ou
macro-região) × janela de anos × modelo (RF/GTB), com parâmetros fixos
traduzíveis para o `ee.Classifier`. Métrica de decisão: `test_fixo_ua` (test
de 2017 em diante, agregado por UA).

Resultado na Caatinga: px30 supera px100 em todos os cenários e RF ≥ GTB.
Diferença entre conjuntos pequena (R² 0,34–0,39 no test 2017+).

Saída: `saidas/cenarios_ifn/CAATINGA/avaliacao/` (`_ranking.csv`,
`_resumo.csv`, `_predicoes.csv.gz`).

### 2.3 Modelo do bioma × modelo da macro-região — `5H_cenario_por_celula_ifn.py`

Compara de forma pareada, em divisões train/test repetidas, o modelo do bioma
com o modelo treinado só na macro-região. Critério: RMSE nas UAs de test da
macro; a macro "supera" o bioma quando ganha em mais de 50 % das repetições.
Relatório: `5H_relatorio_celula.py`.

Resultado px30: o modelo do bioma ganha ou empata nas macros 21, 23 e 24; só a
**macro 22** ganha com modelo próprio. O 5I lê esta saída para montar a H2.

### 2.4 Cenário final — `5C_exportar_cenario_final.py`

Escolhe no `_ranking.csv` do 5B os cenários do bioma (`c1_px30_bioma_<janela>`
e `c2_px30_bioma_<janela>`) e grava, por cenário:

- `saidas/cenarios_ifn/CAATINGA/final/<tag>.json` — variáveis, anos, filtros,
  modelo e parâmetros do `ee.Classifier`, métricas do 5B;
- `<tag>_train.csv`, `<tag>_test.csv`;
- assets `.../SAMPLES/ifn_anual/final/<tag>_{train,test}` (treino no GEE).

`5K_selecionar_vars_ifn.py` é opcional: grava `<tag>_top<N>.json` com as N
variáveis mais importantes, e os mapas feitos com ele ganham o sufixo `_v<N>`.

---

## 3. Mapa anual de AGB — `regressao/5I_mapa_hipoteses_ifn.py`

Gera o AGB de 2013 a 2025 por bacia (49 bacias), a 30 m, na grade MapBiomas.

- Anos < 2017: modelo do cenário **c1**; anos ≥ 2017: modelo do **c2**. Cada
  cenário é um modelo aplicado na pilha de cada ano.
- **H1** — um modelo do bioma (treino em todas as macros), aplicado em todas
  as bacias.
- **H2** — modelo da própria macro, só nas macros escolhidas (ENTER = as que
  superam o bioma no 5H; px30: macro 22).
- **Mapa final** = H1 nas demais macros + H2 nas escolhidas. Cada imagem tem a
  propriedade `mapa_final` (1 = entra). Mosaico do ano:
  `ic.filter(ee.Filter.eq('mapa_final', 1)).filter(ee.Filter.eq('year', ano)).mosaic()`.
- Treino: só as amostras `is_train` (padrão); as de test ficam reservadas para
  validar o mapa (seção 4).
- Modelo: RF com os parâmetros do 5B (35 variáveis por divisão, `bagFraction`
  0,8), salvo em asset (`SAMPLES/ifn_anual/modelos_5I/`) e carregado com
  `ee.Classifier.load`.
- Pilha mínima (`pilha_minima.py`, `grupos_pilha.py`): só as famílias de
  covariáveis que o modelo usa. Máscara nativa do ano aplicada antes da
  classificação. 2025 usa LULC de 2024 e o PALSAR/SOC mais próximo.

Saída: ImageCollection `.../SAMPLES/AGB_ifn_px30`, imagens
`h<1|2>_px30_RF_<ano>_<bacia>`, banda `AGB` int32 (Mg/ha × 100).

Módulos importados pelo 5I (precisam estar na pasta, mesmo sem rodar):
`5D_mapa_cenario_final.py` (inicialização do GEE, pilha e máscara),
`5J_pilha_px100_ifn.py`, `5B_avaliar_cenarios_ifn.py`, `modelos_common.py`.
`5M_mapa_cartas_ifn.py` faz o mesmo mapa exportado por carta 1:250.000 e é
importado pelo 5P.

Retomada: o 5I pula ano/bacia cujo asset já existe ou está na fila; basta
rodar de novo com as mesmas respostas.

---

## 4. Validação do mapa com o IFN — `regressao/5O_mapa_vs_ifn_anos.py`

Extrai o AGB do mapa dentro das parcelas IFN nos anos escolhidos (ENTER = 2017
e 2024), junto com covariáveis e composição de classes. Saída
`_parcelas.csv`, usada pelo notebook `5O_analise_mapa_vs_ifn.ipynb` e pela
etapa 1 do 5P.

Diagnóstico: o mapa é "achatado" em relação ao IFN (superestima AGB baixo,
subestima AGB alto), comportamento esperado de um preditor da média
condicional. Metodologia do ajuste: `regressao/5O_metodologia_ajuste_agb.md`.

---

## 5. Pós-processamento e carbono — `posprocesamento/`

### 5.1 `5P_carbono_pos_classificacao.py`

Duas etapas, cada uma exporta antes da seguinte.

**Etapa 1 — ajuste do AGB** → `SAMPLES/AGB_ifn_px30_ajustado`
1. Filtro de classes MapBiomas do ano: floresta (3, 5, 6, 49), savana (4, 7) e
   arbustiva/herbácea (12, 77), dentro do limite do bioma.
2. Esticamento: `agb_est = a + c × mapa`, com `c = dp(IFN)/dp(mapa)` e
   `a = média(IFN) − c × média(mapa)`, calculados nas parcelas de **test** em
   2017 e 2024 (média dos dois anos).
3. Piso: `agb_est < 5 Mg/ha` volta para o valor do mapa.
4. Redução da cauda: `agb_aj = agb_est − b × max(agb_est − A0, 0)^p`
   (padrão A0 = 20, p = 1,5, 200 → 170). Função crescente, não inverte a ordem.

**Etapa 2 — LandTrendr + carbono**
- LandTrendr sobre a série anual (anos sem valor preenchidos com o ano válido
  anterior antes da segmentação e mascarados de novo depois). Remove a
  oscilação interanual que vem do EVI (resposta à chuva, não à madeira).
  Fundamentação: `posprocesamento/readme_metodologia_ajuste.md`.
- Carbono = AGB × 0,47 (Mg C/ha).
- Versão **A** (final): AGB ajustado → LandTrendr → × 0,47 →
  `SAMPLES/CARBONO_ifn_px30_aj_lt`. Versão B (sem o ajuste da etapa 1):
  `SAMPLES/CARBONO_ifn_px30_lt`.

Banda `C` int32 (Mg C/ha × 100). Export por bacia (padrão) ou por carta.

### 5.2 Estoque e área — `5Q_area_carbono.py`

Por bacia × ano × classe, dentro do limite do bioma (buffer de 3 km, padrão):
`estoque (Mg C) = C × área do pixel` (`ee.Image.pixelArea()`). Soma depois
por macro-região e bioma.

Saída: `regressao/saidas/cenarios_ifn/CAATINGA/carbono_areas/<rodada>/`
(`_carbono_bacias.csv`, `_carbono_macro.csv`, `_carbono_bioma.csv`; colunas
`c_Mg`, `c_Tg`, `area_c_ha`, `c_medio_Mg_ha`, `cobertura`).

### 5.3 Gráficos — `5R_graficos_carbono.py`

Local. Estoque (Tg C) e densidade (Mg C/ha) por grupo de classe e ano, por
macro-região e mapa de calor por bacia. A linha tracejada em 2017 marca a
troca de modelo c1 → c2: um degrau ali pode ser efeito do modelo, não mudança
real.

---

## 6. Ordem de execução

```bash
cd Florestas/coleta/IFN
python inventario_covars_ano.py          # bioma CAATINGA
python collect_covars_IFN_anual.py       # resolução 30, assets pre2017 + full2017
python split_IFN_anual.py                # se a coleta foi sem split / em lotes
# baixar os CSVs do Drive para .../dados_carbon/csvs/CAATINGA_IFN_anual/

cd ../../regressao
python 5A_montar_cenarios_ifn.py
python 5B_avaliar_cenarios_ifn.py
python 5H_cenario_por_celula_ifn.py      # treino 'ambos'; define a H2
python 5C_exportar_cenario_final.py      # c1_px30_bioma e c2_px30_bioma + assets
python 5I_mapa_hipoteses_ifn.py          # H1 + H2, RF, treino só is_train, saída 30
python 5O_mapa_vs_ifn_anos.py            # anos 2017 e 2024

cd ../posprocesamento
python 5P_carbono_pos_classificacao.py   # etapa 1, depois etapa 2 (versão A)
python 5Q_area_carbono.py
python 5R_graficos_carbono.py
```

Visualização no GEE Code Editor: `maps_gee/view_agb_ifn_macro.js` (série por
pixel, bruto × ajustado, tendência).

---

## 7. Assets gerados (raiz `projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/CAATINGA_FOREST/SAMPLES/`)

| Asset | Etapa | Conteúdo |
|---|---|---|
| `ifn_anual/px30_pre2017/`, `ifn_anual/px30_full2017/` | 1.2 | amostras IFN com covariáveis do ano e `is_train` |
| `ifn_anual/final/<tag>_{train,test}` | 2.4 | amostras do cenário final |
| `ifn_anual/modelos_5I/` | 3 | classificadores salvos |
| `AGB_ifn_px30` | 3 | AGB anual 2013–2025, Mg/ha × 100 |
| `AGB_ifn_px30_ajustado` | 5.1 | AGB ajustado, Mg/ha × 100 |
| `CARBONO_ifn_px30_aj_lt` | 5.1 | **carbono final**, Mg C/ha × 100 |

---

## 8. Limitações conhecidas

- O AGB de referência vem de parcelas medidas em anos diferentes; antes de
  2017 o modelo usa só as covariáveis comuns (c1), sem radar. Há um degrau
  possível em 2017.
- Antes de 2015 o PALSAR é preenchido com o de 2015, e 2025 com o de 2024.
- A macro-região 23 tem o pior desempenho (R² 0,10–0,15 nas amostras).
- O mapa subestima AGB alto (> 40 Mg/ha); o ajuste da etapa 1 corrige a
  distribuição, não o erro de cada pixel.
