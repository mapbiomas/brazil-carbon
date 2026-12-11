# Biomassa aérea e estoque de carbono das herbáceas nativas do Brasil

https://claude.ai/artifact/XgnsC1BTPq5WCvUEiyAXkL

Script para o **Google Earth Engine (GEE, editor JavaScript)** que estima, por pixel Landsat de 30 m,
a **biomassa aérea (kg MS/ha)** e o **estoque de carbono (Mg C/ha)** de vegetações herbáceas e
savânicas nativas de qualquer bioma brasileiro, a partir de reflectância de superfície harmonizada
entre os sensores TM, ETM+ e OLI.

- Arquivo: [herbaceas_geral.js](herbaceas_geral.js)
- Autoria: Eliana Fonseca — eliana.fonseca@ufrgs.br (UFRGS)
- Referência do método: https://doi.org/10.13140/RG.2.2.27192.30723

> **Histórico:** Este script é uma generalização de `herbaceas_pampa.js`, que processava apenas o
> Bioma Pampa com janelas temporais fixas (estação quente/fria). A versão atual permite selecionar
> qualquer bioma e definir livremente o período de interesse por mês.

---

## 1. Ideia geral do método

As vegetações herbáceas e savânicas não têm estrutura lenhosa dominante: a biomassa aérea é
principalmente folha e colmo, que respondem fortemente na região do **vermelho** (absorção pela
clorofila) e do **infravermelho médio / SWIR** (absorção pela água do tecido vegetal e resposta do
material senescente). O método usa um **modelo log-linear empírico** calibrado em campo no Pampa,
aplicado às bandas de reflectância de superfície `red`, `swir1` e `swir2`.

O fluxo tem cinco etapas:

```
1. Recorte espacial    bioma selecionado ∩ herbáceas nativas (MapBiomas classes 7, 11, 12, 50)
2. Recorte temporal    mês inicial e mês final definidos pelo usuário
3. Preparo do acervo   Landsat 5/7/8/9 → nuvem mascarada → escala SR → harmonização OLI→ETM+
4. Modelo              biomassa = exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2)
5. Síntese e conversão máximo do período por pixel → × 0,5 / 1000 → Mg C/ha → export
```

---

## 2. Configuração do período e do bioma

### 2.1 Período de análise

```js
var estacao   = 'UMIDA';   // rótulo livre — só aparece no nome do arquivo de saída
var anoInicio = 2025;

var mesInicial = 1;   // janeiro
var mesFinal   = 4;   // abril (exclusive: vai até 01/05)
```

O `estacao` **não controla mais as datas**: é apenas um identificador que aparece no nome do asset
exportado. As datas de início e fim são calculadas automaticamente a partir de `mesInicial` e
`mesFinal`, suportando janelas que cruzam a virada do ano (ex.: `mesInicial = 10`, `mesFinal = 3`).

Referência de estações de crescimento por bioma:

| Bioma          | Estação de crescimento sugerida |
|----------------|---------------------------------|
| Amazônia       | out – abr                       |
| Cerrado        | out – abr                       |
| Mata Atlântica | out – mar                       |
| Caatinga       | fev – abr                       |
| Pampa          | set – mar                       |
| Pantanal       | out – mar                       |

### 2.2 Bioma

```js
var nomeBioma = 'Caatinga';
// Opções: 'Pampa', 'Cerrado', 'Caatinga', 'Mata Atlântica', 'Amazônia', 'Pantanal'
```

O script carrega o limite do bioma do acervo IBGE no GEE e centraliza o mapa automaticamente
(`Map.centerObject`).

---

## 3. Máscara de herbáceas nativas

O recorte de cobertura usa a **Coleção 11 do MapBiomas**
(`mapbiomas_brazil_collection11_coverage_v3`), banda `classification_<anoInicio>`, com quatro classes:

| Código | Classe                         |
|--------|--------------------------------|
| 7      | Formação Savânica              |
| 11     | Campo Alagado e Área Pantanosa |
| 12     | Formação Campestre             |
| 50     | Restinga Herbácea              |

`.selfMask()` descarta lavoura, silvicultura, pastagem plantada, florestas, água e demais classes.

> A versão anterior (`herbaceas_pampa.js`) usava apenas as classes **12 e 50**. A inclusão de 7 e 11
> permite cobrir fisionomias como campos de murundus (Cerrado), campos úmidos (Pantanal) e campos
> graminosos savânicos.

---

## 4. Preparo do acervo Landsat

### 4.1 Coleções e filtros

| Sensor | Coleção                       | Período aproximado           |
|--------|-------------------------------|------------------------------|
| TM     | `LANDSAT/LT05/C02/T1_L2`      | 1984–2012                    |
| ETM+   | `LANDSAT/LE07/C02/T1_L2`      | 1999–2022 (SLC-off pós 2003) |
| OLI    | `LANDSAT/LC08/C02/T1_L2`      | 2013–                        |
| OLI-2  | `LANDSAT/LC09/C02/T1_L2`      | 2021–                        |

Filtro aplicado a todas: interseção com a geometria do bioma, janela de datas e `CLOUD_COVER < 80`.

### 4.2 Máscara de nuvem (`QA_PIXEL`)

Bits descartados: 1 (nuvem dilatada), 2 (cirrus), 3 (nuvem), 4 (sombra de nuvem).

### 4.3 Escalonamento para reflectância física

```
reflectância = DN × 0,0000275 − 0,2
```

### 4.4 Renomeação para vocabulário único

| Nome padrão | TM / ETM+ (L5, L7) | OLI / OLI-2 (L8, L9) |
|-------------|--------------------|----------------------|
| blue        | SR_B1              | SR_B2                |
| green       | SR_B2              | SR_B3                |
| red         | SR_B3              | SR_B4                |
| nir         | SR_B4              | SR_B5                |
| swir1       | SR_B5              | SR_B6                |
| swir2       | SR_B7              | SR_B7                |

### 4.5 Harmonização OLI → ETM+

O modelo foi **calibrado em reflectância ETM+**. As cenas L8/L9 passam pela transformação de
**Roy et al. (2016)** na forma invertida:

```
ETM+ = (OLI − intercepto) / inclinação
```

| Banda | Inclinação | Intercepto |
|-------|------------|------------|
| blue  | 0,8474     | 0,0003     |
| green | 0,8483     | 0,0088     |
| red   | 0,9047     | 0,0061     |
| nir   | 0,8462     | 0,0412     |
| swir1 | 0,8937     | 0,0254     |
| swir2 | 0,9071     | 0,0172     |

L5 e L7 não passam por essa etapa: já estão na escala de referência ETM+.

---

## 5. Modelo de biomassa

```js
biomassa = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2)   // kg MS/ha
```

Modelo **log-linear empírico** calibrado em campo nativo do Pampa. As entradas são reflectâncias
de superfície ETM+ (0–1). O `.clamp(0, 4000)` está comentado no código — ativá-lo é recomendado
para uso operacional; desativado preserva a distribuição bruta para análise.

> O modelo foi calibrado para campo nativo do Pampa. Aplicado a outros biomas, produz estimativas
> de ordem de grandeza compatível para fisionomias herbáceas, mas sem validação de campo para
> Cerrado, Caatinga, Pantanal, etc.

---

## 6. Composição e conversão para carbono

```js
var biomassa_max = col_HARMONIZED.select('biomassa_herbaceas').max();
var carbono_max  = biomassa_max.multiply(0.5).divide(1000);   // Mg C/ha
```

**Máximo por pixel no período** — captura o pico de acúmulo de biomassa, independente da data exata
por pixel. Sensível a resíduos de nuvem: qualquer pixel ruidoso que escape do `QA_PIXEL` tende a
ser retido pelo operador `max`.

**Fator de carbono: 0,5** (50 % do peso seco, valor genérico do IPCC para vegetação herbácea).
Divisão por 1000 converte kg/ha → Mg/ha.

> Versão anterior usava fator 0,47. O valor 0,5 é mais conservador e amplamente adotado na
> literatura de herbáceas tropicais.

---

## 7. Saídas

### Na tela
- Camada `Carbono máximo - <estacao> <anoInicio>` com paleta verde (0,40–2,00 Mg C/ha).
- Barra de legenda gerada automaticamente.
- No console: período processado e ano da máscara MapBiomas.

### Export para Asset

```js
Export.image.toAsset({
  image:   carbono_export,       // Float32, Mg C/ha
  assetId: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/<bioma>_carbono_<estacao>_<ano>',
  region:  aoi.bounds(),
  scale:   30,
  crs:     'EPSG:4326',
  maxPixels: 1e13,
  pyramidingPolicy: {'.default': 'mean'}
});
```

Metadados no asset: `bioma`, `estacao`, `ano_inicio`, `data_ini`, `data_fim`, `mascara_mapbiomas`,
`fator_carbono`, `unidade`, `system:time_start`, `system:time_end`.

---

## 8. Como executar

1. Abrir o [Code Editor do GEE](https://code.earthengine.google.com/).
2. Colar o conteúdo de [herbaceas_geral.js](herbaceas_geral.js).
3. Ajustar `nomeBioma`, `estacao` (rótulo), `anoInicio`, `mesInicial` e `mesFinal`.
4. Ajustar `pastaAsset` para uma pasta com permissão de escrita.
5. `Run` → conferir mapa e console.
6. Aba **Tasks** → `Run` para exportar.

---

## 9. Limitações e pontos de atenção

- **Modelo calibrado no Pampa.** Extrapolação para outros biomas sem validação de campo.
- **Disponibilidade de sensores.** Antes de 1999 só L5; L7 com falha SLC após 2003; L8/L9 a partir de 2013.
- **Nuvem residual.** `QA_PIXEL` não captura névoa fina; combinada ao `max`, pode gerar superestimação.
- **Fator de carbono fixo.** 0,5 é genérico; o teor real varia com composição florística e fenologia.
- **Sem correção topográfica.** Relevante em áreas de relevo acidentado (Serra Gaúcha, Chapada Diamantina, etc.).
- **`CLOUD_COVER` por cena, não por AOI.** Cenas com nuvem concentrada fora do bioma podem ser incluídas ou excluídas indevidamente.

---

## 10. Referências

- Fonseca, E. **Cálculo da biomassa aérea para vegetação campestre natural do bioma Pampa.**
  https://doi.org/10.13140/RG.2.2.27192.30723
- Roy, D. P. et al. (2016). *Characterization of Landsat-7 to Landsat-8 reflective wavelength and
  normalized difference vegetation index continuity.* Remote Sensing of Environment, 185, 57–70.
- MapBiomas Brasil — Coleção 11 de Cobertura e Uso da Terra. https://mapbiomas.org
- USGS Landsat Collection 2 Level-2 Science Products.
- IBGE — Mapa de Biomas do Brasil, escala 1:250.000.








====================================
# abaixo a versão anterior do readme:
====================================


# Biomassa aérea e estoque de carbono dos campos naturais do Bioma Pampa

Script para o **Google Earth Engine (GEE, editor JavaScript)** que estima, por pixel Landsat de 30 m,
a **biomassa aérea (kg MS/ha)** e o **estoque de carbono (Mg C/ha)** da vegetação campestre natural
do Bioma Pampa, a partir de reflectância de superfície harmonizada entre os sensores TM, ETM+ e OLI.

- Arquivo: [scripts_carbono.js](scripts_carbono.js)
- Autoria: Eliana Fonseca — eliana.fonseca@ufrgs.br (UFRGS)
- Referência do método: https://doi.org/10.13140/RG.2.2.27192.30723

---

## 1. Ideia geral do método

O campo nativo do Pampa não tem estrutura lenhosa: praticamente toda a biomassa aérea é folha e colmo,
que respondem fortemente na região do **vermelho** (absorção pela clorofila) e do **infravermelho médio /
SWIR** (absorção pela água do tecido vegetal e resposta do material senescente). O método explora essa
resposta com um **modelo log-linear empírico** que usa três bandas de reflectância de superfície
(`red`, `swir1`, `swir2`) para prever a matéria seca acumulada.

O fluxo tem cinco etapas:

```
1. Recorte espacial     Pampa (IBGE) ∩ campo nativo (MapBiomas classes 12 e 50)
2. Recorte temporal     estação quente (out–mar) ou fria (abr–ago)
3. Preparo do acervo    Landsat 5/7/8/9 → nuvem mascarada → escala SR → harmonização OLI→ETM+
4. Modelo               biomassa = exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2)
5. Síntese e conversão  máximo da estação por pixel → × 0,5 / 1000 → Mg C/ha → export
```

---

## 2. Definição da estação e do ano

```js
var estacao   = 'quente';   // 'quente' ou 'fria'
var anoInicio = 2024;
```

| Estação  | Janela temporal                       | Máscara MapBiomas usada |
|----------|---------------------------------------|--------------------------|
| `quente` | `anoInicio-10-01` → `anoInicio+1-04-01` | `classification_(anoInicio+1)` |
| `fria`   | `anoInicio-04-01` → `anoInicio-09-01`   | `classification_(anoInicio)`   |

A estação quente atravessa a virada do ano (primavera–verão, pico de crescimento das gramíneas C4);
por isso a máscara de uso e cobertura usada é a do **ano de término** da janela. A estação fria
concentra o crescimento das espécies C3 e a senescência das C4.

> Observação: a janela fria termina em `09-01`, ou seja, cobre de **abril a agosto** (o mês de setembro
> fica de fora). Se a intenção for incluir setembro, trocar para `'-10-01'`.

---

## 3. Máscara de campo nativo do Pampa

Dois recortes são combinados:

1. **Limite do bioma** — `projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old`,
   filtrado por `Bioma == 'Pampa'`. O vetor é rasterizado com `ee.Image().paint()` usando o
   atributo `CD_Bioma` como valor de pixel, gerando uma máscara binária de área.

2. **Classe de cobertura** — MapBiomas Coleção 11
   (`mapbiomas_brazil_collection11_coverage_v3`), banda `classification_<ano>`, mantendo apenas:
   - **12** — Formação Campestre
   - **50** — Restinga Herbácea

   `.selfMask()` descarta o resto (lavoura, silvicultura, água, pastagem plantada, etc.).

O produto final é escrito apenas onde **as duas máscaras coincidem**: campo nativo dentro do Pampa.

> A cada rodada, conferir se a banda `classification_<ano>` existe na coleção do MapBiomas —
> na estação quente o script pede o ano **seguinte** ao `anoInicio`, que pode ainda não ter sido publicado.

---

## 4. Preparo do acervo Landsat

### 4.1 Coleções e filtros

São usadas quatro coleções Collection 2, Tier 1, Level-2 (reflectância de superfície):

| Sensor | Coleção                       | Período aproximado |
|--------|-------------------------------|--------------------|
| TM     | `LANDSAT/LT05/C02/T1_L2`      | 1984–2012          |
| ETM+   | `LANDSAT/LE07/C02/T1_L2`      | 1999–2022 (SLC-off a partir de 2003) |
| OLI    | `LANDSAT/LC08/C02/T1_L2`      | 2013–               |
| OLI-2  | `LANDSAT/LC09/C02/T1_L2`      | 2021–               |

Filtro comum a todas (`filtra`): interseção com a geometria do Pampa, janela da estação e
`CLOUD_COVER < 80`. O limiar é propositalmente permissivo — cenas parcialmente nubladas ainda
contribuem com os pixels limpos, já que a máscara por pixel é aplicada em seguida.

### 4.2 Máscara de nuvem (`QA_PIXEL`)

A banda de qualidade tem o mesmo esquema de bits em TM, ETM+ e OLI. São descartados os pixels com:

| Bit | Significado          |
|-----|----------------------|
| 1   | nuvem dilatada       |
| 2   | cirrus               |
| 3   | nuvem                |
| 4   | sombra de nuvem      |

### 4.3 Escalonamento para reflectância física

Collection 2 Level-2 é distribuída em inteiros escalados. Conversão aplicada a todas as bandas ópticas:

```
reflectância = DN × 0,0000275 − 0,2
```

### 4.4 Renomeação para um vocabulário único

As bandas passam a se chamar `blue, green, red, nir, swir1, swir2`, resolvendo a diferença de
numeração entre sensores:

| Nome padrão | TM / ETM+ (L5, L7) | OLI / OLI-2 (L8, L9) |
|-------------|--------------------|----------------------|
| blue        | SR_B1              | SR_B2                |
| green       | SR_B2              | SR_B3                |
| red         | SR_B3              | SR_B4                |
| nir         | SR_B4              | SR_B5                |
| swir1       | SR_B5              | SR_B6                |
| swir2       | SR_B7              | SR_B7                |

### 4.5 Harmonização OLI → ETM+

O modelo de biomassa foi **calibrado em reflectância ETM+**. Para que as cenas do Landsat 8/9 sejam
comparáveis, aplica-se a transformação de **Roy et al. (2016)** na forma **invertida** (OLI para ETM+):

```
ETM+ = (OLI − intercepto) / inclinação
```

| Banda | Inclinação | Intercepto |
|-------|-----------:|-----------:|
| blue  | 0,8474     | 0,0003     |
| green | 0,8483     | 0,0088     |
| red   | 0,9047     | 0,0061     |
| nir   | 0,8462     | 0,0412     |
| swir1 | 0,8937     | 0,0254     |
| swir2 | 0,9071     | 0,0172     |

As cenas de L5 e L7 **não** passam por essa etapa: já estão na escala de referência.

Só depois disso as quatro coleções são unidas em um único acervo (`col_tese`), com bandas homogêneas
em nome, escala e resposta espectral.

---

## 5. Modelo de biomassa

```js
biomassa = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2)   // kg MS/ha
```

- Forma **log-linear**: a regressão foi ajustada sobre `ln(biomassa)`, de modo que a exponencial
  devolve o valor na escala original e garante resultados sempre positivos.
- Entradas são **reflectâncias de superfície ETM+ (0–1)**, não índices de vegetação.
- Interpretação dos sinais:
  - `red` **positivo** e `swir2` **fortemente negativo** formam, juntos, um contraste próximo ao de um
    índice de umidade/senescência — quanto maior a massa de tecido vivo, menor a reflectância no SWIR2.
  - `swir1` positivo compensa parte da resposta do material seco acumulado (serapilheira em pé),
    que também compõe a matéria seca medida em campo.
- O coeficiente de intercepto `5,8195` equivale a ≈ 336 kg MS/ha de referência para reflectância nula.
- Há um `.clamp(0, 4000)` **comentado** no código. Como a função é exponencial, pixels com
  combinações espectrais atípicas (sombra residual, água, solo exposto úmido, borda de nuvem)
  podem gerar valores muito altos. Ativar o `clamp` é recomendado para uso operacional;
  mantê-lo desligado preserva a distribuição bruta para análise estatística.

A banda `biomassa` é calculada para **todas** as cenas; em seguida uma cópia mascarada pelo campo
nativo é adicionada como `biomassa_campo`.

---

## 6. Composição sazonal e conversão para carbono

```js
var biomassa_max = col_tese.select('biomassa_campo').max();
var carbono_max  = biomassa_max.multiply(0.5).divide(1000);   // Mg C/ha
```

**Máximo por pixel na estação.** Em vez de mediana ou média, usa-se o valor **máximo** observado na
janela: o objetivo é o **pico de acúmulo de biomassa** da estação, isto é, a maior massa que o pixel
sustentou. Como cada pixel pode ter uma data de pico diferente (gradiente latitudinal, solo,
manejo, pastejo), o compósito não corresponde a uma data única — é uma superfície de *potencial
máximo estacional*. O custo desse critério é a sensibilidade a ruído: qualquer resíduo de nuvem ou
sombra que escape do `QA_PIXEL` tende a ser retido, pois superestima. É a principal razão para
considerar o `clamp`.

**Conversão para carbono.** Adota-se o fator padrão de **0,5 g C por g de matéria seca** (≈ 50 % do
peso seco da biomassa vegetal é carbono, valor usado pelo IPCC para vegetação herbácea). A divisão
por 1000 converte kg/ha em Mg/ha (t/ha):

```
C (Mg C/ha) = biomassa (kg MS/ha) × 0,5 / 1000
```

Faixa de visualização: **0,2 a 0,9 Mg C/ha**, equivalente a 400–1800 kg MS/ha — intervalo típico do
campo nativo do Pampa. A paleta vai do creme (pouca biomassa) ao verde-escuro (campo denso).

---

## 7. Saídas

### Na tela
- Camada `Carbono máximo - <estação> <ano>` (a camada de biomassa está comentada e pode ser
  reativada na linha do `Map.addLayer`).
- Barra de legenda gerada por `barraLegenda()`, que cria um gradiente sintético com
  `ee.Image.pixelLonLat()` e o renderiza como `ui.Thumbnail`.
- No console: período processado, máscara utilizada e nº de cenas por sensor.

### Export para Asset

```js
Export.image.toAsset({
  image:   carbono_export,       // Float32, Mg C/ha
  assetId: pastaAsset + '/pampa_carbono_max_<estacao>_<ano>',
  region:  aoi.bounds(),
  scale:   30,
  crs:     'EPSG:4326',
  maxPixels: 1e13,
  pyramidingPolicy: {'.default': 'mean'}
});
```

Metadados gravados no asset: `estacao`, `ano_inicio`, `data_ini`, `data_fim`, `mascara_mapbiomas`,
`fator_carbono`, `unidade`, `system:time_start` e `system:time_end` — o que permite montar uma
`ImageCollection` temporal a partir dos assets anuais.

---

## 8. Como executar

1. Abrir o [Code Editor do GEE](https://code.earthengine.google.com/) com uma conta habilitada.
2. Colar o conteúdo de [scripts_carbono.js](scripts_carbono.js) em um script novo.
3. Ajustar `estacao` e `anoInicio` (linhas 12–13).
4. **Alterar `pastaAsset`** (linha 190) para uma pasta de assets com permissão de escrita —
   o valor atual aponta para o projeto do MapBiomas.
5. `Run` → conferir o mapa e o console.
6. Aba **Tasks** → `Run` na tarefa de export (o processamento de todo o bioma a 30 m leva horas).

Para gerar uma série temporal, repetir variando `anoInicio` — o `nomeAsset` já inclui estação e ano,
evitando sobrescrita.

---

## 9. Limitações e pontos de atenção

- **Disponibilidade de sensores por ano.** Antes de 1999 só há L5; entre 2003 e 2012 o L7 contribui
  com faixas vazias (falha do SLC); de 2013 em diante predominam L8/L9. A densidade de observações
  por estação muda bastante ao longo da série e afeta o compósito de máximo.
- **Extrapolação do modelo.** A equação é empírica e válida para o domínio de calibração
  (campo nativo do Pampa). Aplicada sobre outras fisionomias, produz valores sem significado —
  daí a importância da máscara MapBiomas.
- **Nuvem residual.** `QA_PIXEL` não captura toda névoa fina; combinada ao operador `max`, pode
  gerar manchas de superestimação.
- **Fator de carbono fixo.** 0,5 é um valor genérico; o teor real varia com a composição florística
  e a fração de material senescente.
- **Sem correção de sombreamento topográfico** — relevo ondulado da Serra do Sudeste pode introduzir viés.
- **`CLOUD_COVER` é por cena, não por área de interesse**: cenas com nuvem concentrada fora do
  Pampa podem ser descartadas desnecessariamente, e vice-versa.

---

## 10. Referências

- Fonseca, E. **Cálculo da biomassa aérea para vegetação campestre natural do bioma Pampa.**
  https://doi.org/10.13140/RG.2.2.27192.30723
- Roy, D. P. et al. (2016). *Characterization of Landsat-7 to Landsat-8 reflective wavelength and
  normalized difference vegetation index continuity.* Remote Sensing of Environment, 185, 57–70.
- MapBiomas Brasil — Coleção 11 de Cobertura e Uso da Terra. https://mapbiomas.org
- USGS Landsat Collection 2 Level-2 Science Products (fatores de escala e `QA_PIXEL`).
- IBGE — Mapa de Biomas do Brasil, escala 1:250.000.
