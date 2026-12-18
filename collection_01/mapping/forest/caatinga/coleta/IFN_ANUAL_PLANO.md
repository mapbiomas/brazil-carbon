# Coleta IFN por ano (cruz de malta v3_1) — 30 m e 100 m

Registro do plano e das mudanças da coleta de covariáveis do IFN por **ano de
medição**, em duas resoluções e dois assets. Os coletores antigos
(`collect_covars_IFN_fromParcelas.py`, `collect_covars_gedi_fromGrade.py`) **não
foram alterados**; os scripts novos herdam deles.

Scripts novos (em `coleta/IFN/`):

| Script | Função |
|---|---|
| `inventario_covars_ano.py` | Rodar primeiro. Só metadados, sem task. Campos dos assets, anos de medição, fontes por ano, bandas por ano e interseção → `covars_por_ano_<BIOMA>.json` |
| `collect_covars_IFN_anual.py` | Coletor. Menu `input()`: bioma, resolução (30/100/ambas), asset (pre2017/full2017/ambos), lote, split (ENTER = sim), CSV no Drive (ENTER = sim). ENTER = ambas/ambos |
| `split_IFN_anual.py` | Só para lotes coletados SEM split (`covar_IFN*`): junta e marca `is_train` por UA (seção 9). Com split no coletor não é preciso |

Ordem: `python inventario_covars_ano.py` → ajustar `CAMPO_*` se preciso →
`python collect_covars_IFN_anual.py`.

---

## 1. Objetivos

1. Coletar amostras por ano de medição, com as covariáveis que existem em todos
   os anos (verificando antes quais existem).
2. Coletar amostras de antes de 2017 com as covariáveis de 2017; de 2017 em
   diante, covariáveis do próprio ano. O AGB mantém o ano da medição.
3. Duas resoluções, em assets separados:
   - **30 m**: 1 pixel por subunidade (`ifn_subunidades_cruz_malta_v3_1`);
   - **100 m**: 1 ponto no centro da cruz de malta (`ifn_centroids_cruz_malta_v3_1`),
     AGB = média das subunidades da UA, covariáveis = média dos pixels de 30 m
     no quadrado de 100 × 100 m.

Testes futuros (só merge dos assets, sem nova coleta):
- **a** — regressão com amostras de anos acumulados (conjuntos 1 e 2);
- **b** — regressão com amostras de todos os anos (conjuntos 1 e 2).

## 2. Assets

| Asset | Amostras | Covariáveis |
|---|---|---|
| `pre2017` | ano < 2017 | do próprio ano, só as famílias que existem no ano |
| `full2017` | ano ≥ 2017 (próprio ano) + ano < 2017 (pilha de 2017) | todas |

- **Conjunto 1** = `pre2017` + `full2017[ano_amostra >= 2017]`, bandas restritas
  às `comuns` do `covars_por_ano_<BIOMA>.json`.
- **Conjunto 2** = `full2017` inteiro.

Saída:

```
.../{BIOMA}_FOREST/SAMPLES/ifn_anual/
    px30_pre2017/   covar_IFN30_pre2017_<lote>
    px30_full2017/  covar_IFN30_full2017_<lote>
    px100_pre2017/  covar_IFN100_pre2017_<lote>
    px100_full2017/ covar_IFN100_full2017_<lote>
```

Uma pasta só por resolução × asset: o GEE recusa o asset com 9 níveis depois
de `projects/*/assets/` (`px30/full2017/<nome>` dava 9).

`lote` = `all` (bioma inteiro), `<ano_covar>` ou `<ano_covar>_<regiao>`.

## 3. Extração

**30 m** — centroide de cada subunidade; valor do pixel de 30 m na grade do
MapBiomas (`reduceRegions` + `first`). AGB = o da subunidade.
`id_amostra = <UA>_S<subunidade>`. `mapbiomas_lulc` fica como classe.

**100 m** — centro da cruz de malta; join das subunidades por `UA`:
`agb_Mg_ha` (média), `agb_Mg_ha_sd`, `_min`, `_max`, `n_sub`.
`id_amostra = <UA>_C`. Quadrado de 100 m:
- contínuas: média;
- `geomorph_class`, `fitofisionomia`: moda;
- `mapbiomas_lulc` substituído por percentuais (somam 100):

| Prop | Classes MapBiomas C11 |
|---|---|
| `floresta_perc` | 3, 5, 6, 49 |
| `savana_perc` | 4, 7 |
| `arbustiva_perc` | 77, 12, 11, 32, 29, 50, 84 (herbácea/arbustiva) |
| `antropico_perc` | resto (inclui água e não vegetado) |

**Sem dado** — pixel mascarado numa banda → `-999`. O ponto **não** é
descartado (o `sampleRegions` dos coletores antigos descartava sem avisar).

## 4. Verificação de fontes por ano (`fontes_por_ano`)

Por ano, na extensão do bioma: banda `classification_<ano>` do LULC, cenas HLS
L30/S30, Sentinel-1 (IW, VV+VH), Landsat 5/7/8/9, ano do PALSAR SAR_EPOCH e
ano do `carbon_<ano>` do solo.

Disponibilidade aproximada: HLS L30 ≥ 2013, S30 ≥ 2015, S1 e PALSAR-2 ≥ 2015,
Landsat desde 1985 — antes de 2013 o único óptico é o Landsat.

Regras:
- `pre2017`: entram só as famílias com cena no ano (`familias_ok`);
- `full2017`: todas; PALSAR ausente → ano mais próximo (`palsar_ano`); sem
  HLS, S1 ou Landsat → ano pulado com aviso;
- ano sem LULC → fora;
- SOC: ano mais próximo quando falta `carbon_<ano>` (`soc_ano`);
- Sentinel-1 **não** é preenchido com outro ano (`S1_PREENCHER` desligado).

## 5. Pilha de covariáveis (`CollectCovarsIFNAnual.buildStack`)

Herdadas (por família): HLS percentis + raw, SMA/NDFI do HLS, PALSAR, S1,
HAND, topografia, clima ERA5, LULC, proporções MapBiomas, histórico LULC,
fitofisionomia.

Novas, vindas do `maps_gee/agb_MA_100m.js`:

| Família | Bandas |
|---|---|
| HLS seca (jul–set) | `NDVI_seca`, `EVI_seca`, `NDMI_seca` |
| MapBiomas Solo col. 3 | `SOC_0_30_tha`, `stoniness50_cm`, `stoniness90_cm` |
| Landsat SMA (C11) | `ls_shade`, `ls_gvs`, `ls_ndfi`, `ls_sefi`, `ls_wefi`, `ls_fns` (mediana anual) + `_seca` |
| Nativo | `nativo_perc_covar` |

Landsat SMA: porta para Python do `add_sma` da C11 (frações 0–100, NDFI/SEFI/
WEFI 0–200) + FNS do módulo JS (`nd(gv + shade, soil)`, escala −1..1).
Landsat C02 L2 escalado para reflectância × 10000; máscara QA_PIXEL bits 1–5.
Prefixo `ls_` porque o SMA do HLS já usa `shade` e `ndfi`.

Mudanças de comportamento em relação ao coletor antigo:
- `HLS_VERSAO = 2` (amostras só-IFN, reflectância 0–1 sem divisão);
- histórico LULC só até o ano da covariável (`HIST_END = min(ano, 2020)`);
  nomes das bandas (`_1985_2020`) mantidos para o merge.

## 6. Propriedades gravadas

`id_amostra`, `UA`, `agb_Mg_ha` (+ estatísticas no 100 m), `ano_amostra`,
`ano_covar`, `escala_m`, `regiao`, `familias_ok`, `palsar_ano`, `soc_ano`,
`hls_versao`, `nativo_perc_amostra` (LULC do ano da medição),
`nativo_perc_covar` (LULC do ano da covariável) + todas as props do asset IFN.

Vegetação nativa **não é filtrada** na coleta, só marcada; o corte fica para a
regressão (importante no `full2017`, onde amostra de 2014 pode ter sido
desmatada até 2017).

`regiao`: join espacial com as regiões do bioma em `REGIONS`
(`make_dictGrade_bacias.py`); Caatinga = `bacias_hidrografica_caatinga_49_regions`,
prop `nunivotto4` (mesmos ids do merge IFN). Outer join: ponto fora das regiões
fica `sem_regiao` (não some). Pampa = região única (nome do bioma).

## 7. Otimização de tasks

Antes: 1 task por parcela ou por região × ano. Agora:
- lote `b` (padrão): **1 task por bioma × resolução × asset** (4 por bioma).
  Cada ano de covariável monta sua pilha e amostra só as amostras do grupo;
  os grupos vão juntos com `ee.FeatureCollection([...]).flatten()`;
- a pilha de 2017 é montada uma vez para todas as amostras < 2017 + 2017;
- `reduceRegions` com `tileScale=16`: avaliação preguiçosa, só os pixels das
  amostras são calculados;
- fallback se estourar memória/tempo: lote `a` (por ano) ou `r` (por região);
- retomada: nomes já existentes na pasta são pulados.

## 8. Pendências / conferir

1. `ENDMEMBERS` do SMA Landsat: valores MapBiomas recuperados de memória;
   conferir com o módulo C11.
2. `CAMPO_*`: `agb_Mgha`, `ua`, `subunid` confirmados; `ano` e `bioma` ainda palpite; o
   coletor aborta se não existirem e o inventário imprime os reais.
3. Grupos de classes dos percentuais (seção 3): confirmar.
4. Conjuntos 1 e 2 e testes a/b: seção 10 (5A/5B). Falta o 5C (exportar o
   cenário escolhido como treino/teste final para o mapa).

## 9. Split train/test

**No coletor (padrão):** com split = sim, o `collect_covars_IFN_anual.py` faz o
join por UA antes de exportar e grava `rois_IFN<res>_<asset>_<lote>` já com
`is_train` (+ CSV no Drive `rois_IFN<res>_<asset>_<BIOMA>_<lote>.csv`, entrada
do 5A). Mesmas regras abaixo. Funções `carregar_split` / `lado_por_ua` /
`aplicar_lado` moram no coletor.

**`split_IFN_anual.py`** — só para os lotes antigos sem split (`covar_IFN*`):

Rodar depois das tasks da coleta. Menu: bioma, pastas (`px<res>_<asset>`;
ENTER = todas), contar (getInfo), CSV no Drive (ENTER = não).

- Junta todos os lotes de cada pasta (`covar_IFN<res>_<asset>_*`) e remove
  duplicata por (`id_amostra`, `ano_covar`) — caso o mesmo grupo tenha saído
  em lote `all` e por região.
- Lado decidido **por UA**, pelo centro da cruz de malta
  (`ifn_centroids_cruz_malta_v3_1`), com as grades de
  `dados/grids/grids_split_<bioma>.json` + grades de borda herdadas do bioma
  vizinho (`completar_split_borda` do `merge_rois_IFN_reg.py`). Divisa
  train/test → train. A mesma `is_train` vai para px30 e px100.
- UA com centro fora de todas as grades: descartada (aparece na contagem).
- Avisa se ainda há task da pasta rodando (pergunta se segue).
- Saída: `SAMPLES/ifn_anual/split/rois_IFN<res>_<asset>` (1 asset por pasta;
  já existente é pulado) e, opcional, CSV no Drive
  `rois_IFN<res>_<asset>_<BIOMA>.csv`.

## 10. Cenários e avaliação nas amostras (`regressao/5A`, `5B`)

Local (sklearn), antes de qualquer mapa. Decisões: acumulado do ano mais
antigo para frente (`ate<Y>`, revisado em 2026-11-14; a opção ii, recente →
antigo, foi abandonada), filtros nativos padrão, escopo bioma inteiro + 4
macro-regiões (`dict_macro_caatinga.json`, 21–24), todas as variáveis.

**5A_montar_cenarios_ifn.py** — lê os CSVs do split
(`/mnt/Almacen/mapbiomas/dados_carbon/csvs/<BIOMA>_IFN_anual/rois_IFN<res>_<asset>_<BIOMA>*.csv`)
e grava em `regressao/saidas/cenarios_ifn/<BIOMA>/`:
- `base_c1_px30`, `base_c1_px100`: `pre2017` + `full2017[ano ≥ 2017]`, só as
  bandas `comuns` do inventário (Caatinga: px30 113 / px100 116; sem
  S1/PALSAR, ausentes em 2013/2014);
- `base_c2_px30`, `base_c2_px100`: `full2017`, pilha completa (131 / 134);
- `base_c3_*` (linhas do c1, `vars_por_ano`) e `base_c4_*` (asset `jan`), ver §11;
- px100: `mapbiomas_lulc` trocado pelos 4 `*_perc`; `nativo_perc_covar` não é
  preditora;
- filtros: nativo (px30 = 100 %, px100 ≥ 80 %, nos anos da amostra e da
  covariável), alvo vazio, `-999`/vazio em qualquer variável do conjunto;
- `manifest.json`: variáveis, descartes por motivo, contagens por ano × lado.

**5B_avaliar_cenarios_ifn.py** — para cada base × escopo × janela × modelo:
- janelas `ate<Y>` (revisado em 2026-11-14): treino **acumulado do ano mais
  antigo até Y**, cada amostra com as covariáveis do seu ano (`ano_covar`):
  - c1: `ate2013`, `ate2014`, … `ate2024` (variáveis comuns desde 2013);
  - c2: começa em 2017 — `ate2017` = amostras < 2017 (AGB e covariáveis de
    2017) + 2017; `ate2018` soma 2018 (covar 2018), …;
  - `ate2024` = todos os anos (antigo teste b);
  - substitui `a_desde<Y>` (recente → antigo) e `b_todos`;
- treino = `is_train` + `ano_covar` ≤ Y + escopo; test:
  `test_ano` (`ano_covar` == Y), `test_fixo` (ano ≥ 2017, todos os anos, igual
  para c1/c2 e todas as janelas), `test_todos`, e `*_ua` (px30 agregado por UA);
  `test_ano` com < 10 UAs não é calculado (ex.: 2020);
- RF e GTB com parâmetros fixos (comparam amostras, não modelos); tradução
  para o `ee.Classifier` no `_detalhes.json`;
- treino < 30 ou test < 10: cenário pulado (log);
- saídas em `.../avaliacao/`: `_resumo.csv`, `_ranking.csv` (por escopo,
  RMSE% em `test_fixo_ua`), `_detalhes.json` (por ano, faixa de AGB, macro),
  `_predicoes.csv.gz`, `fig_<escopo>_<modelo>.png` (R² e RMSE% por ano Y: `test_ano_ua` e
  `test_fixo_ua`).

5C (cenário escolhido → treino/test finais, CSV + asset
`SAMPLES/ifn_anual/final/`) e 5D (mapa) implementados; ver
`regressao/README.md`.

## 11. Cenários 3 e 4 (2026-11-15)

Dois cenários a mais, com um modelo por ano do mapa.

**c3 — modelo do próprio ano** (sem coleta nova; linhas do c1):
- ano Y treina só com as amostras medidas em Y, covariáveis de Y, e TODAS as
  variáveis daquele ano (`vars_por_ano` no manifest; 2013/2014 sem S1/PALSAR);
- ano com treino < 30 (2020: 3 UAs px100) ou sem IFN (2015, 2019, 2021, 2022,
  2025): usa o modelo do último ano com treino; no 2020 as amostras (treino +
  test) viram **validação** do modelo 2018;
- só escopo bioma; anos do mapa 2013–2025.

**c4 — janela móvel com AGB transportado** (coleta nova, asset `jan`):
- para o ano Y, as amostras medidas na janela recebem as covariáveis de Y
  (o AGB da medição vale para Y):

  | Y | medições | Y | medições |
  |---|---|---|---|
  | 2017 | ≤ 2017 | 2021 | 2017–2020 |
  | 2018 | 2015–2018 | 2022 | 2017–2020 |
  | 2019 | 2016–2019 | 2023 | 2020–2023 |
  | 2020 | 2017–2020 | 2024 | 2022–2024 |
  |  |  | 2025 | 2023–2025 |

- `JANELA_C4` no topo do coletor; recoleta tudo (inclusive os pares que já
  existem no full2017) para o cenário ficar num lugar só:
  `SAMPLES/ifn_c4/px<res>/rois_IFN<res>_jan_all`, CSV no Drive
  `<BIOMA>_IFN_c4` → local `/mnt/Almacen/mapbiomas/dados_carbon/csvs/<BIOMA>_IFN_c4`
  ou `/mnt/Almacen/mapbiomas/dados_carbon/<BIOMA>_IFN_c4` (o 5A acha as duas);
- todas as famílias (como full2017); LULC de Y inexistente (2025) → ano mais
  próximo (prop `lulc_ano`); mesmo `is_train` por UA;
- ~3.700 UAs px100 / ~14.800 subunidades px30 (estimativa); 1 task por
  resolução no lote `b` (`a` = 1 por ano, se pesar).

**Avaliação comum (5B):**
- `test_medido` = test medido em Y com covariáveis de Y — o MESMO conjunto
  nos 4 cenários → `_por_ano.csv` e a linha de cima da figura (2017, 2018,
  2023, 2024; 2020 só no c3 como validação);
- `test_fixo` (medidas ≥ 2017 com covariáveis do próprio ano) continua no
  ranking; no c3/c4 cada amostra é prevista pelo modelo do seu ano (janela
  `por_ano`), igual ao mapa;
- 5C grava `modelos` {ano do mapa: ano_covar do treino, vars, gee}; o 5D
  treina 1 modelo por ano (cache por ano de treino).

**Status (2026-11-15):** c4 coletado na Caatinga — 248 CSVs por resolução
(`rois_IFN<res>_jan_CAATINGA_<ano>_<bacia>.csv`), px30 23.028 / px100 5.757
linhas, sem duplicata `id_amostra|ano_covar`; janelas conferidas contra
`JANELA_C4`. 5A/5B rodados com c1–c4.

## 12. Dashboard e resultados (`regressao/5E`)

`5E_dash_cenarios_ifn.py` → `saidas/cenarios_ifn/<BIOMA>/dash/`: R², RMSE,
RMSE%, viés e MAE em cada combinação cenário × resolução × modelo × região ×
ano, recalculados das predições do test do 5B. Comparar cenários na coluna
`2017+` (mesmos anos nos 4). Resultados e leitura: `regressao/README.md`,
seção "Resultados". Resumo (RF px30, UA, 2017+): c1 0,34 · c2 0,38 · c3 0,38 ·
c4 0,39 de R²; RMSE% 104–108; px30 > px100; RF ≥ GTB.
