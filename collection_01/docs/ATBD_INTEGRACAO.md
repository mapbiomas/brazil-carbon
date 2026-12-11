# ATBD: integração do carbono acima do solo (MapBiomas Carbono, Coleção 0, v1)

Rascunho de 10/12/2026. Este documento cobre só a **integração**. Os métodos de cada insumo ficam nos ATBDs
dos GTs e das equipes; o das herbáceas está em `../herbacias_recalibracao/herbaceas_eliana_recal/`.

---

## 1. Produto

| Item | Valor |
|---|---|
| Variável | carbono na biomassa viva acima do solo (AGC) |
| Unidade | t C/ha (= Mg C/ha) |
| Período | 2013 a 2025, uma banda por ano |
| Grade | a da Coleção 11 do MapBiomas (EPSG:4326, cerca de 30 m) |
| Tipo | float32 (`agb_YYYY`) + código da fonte em uint8 (`fonte_YYYY`) |
| Versões | `carbono_agb_integrado_beta_v1_0` (sem filtro) e `_ft01`, `_ft02`, … (cada filtro sobre o anterior) |

A ideia central: **não há um modelo único de carbono.** Em cada pixel e ano, a classe de cobertura da Col. 11 e o
bioma IBGE escolhem a entrega da equipe que mapeou aquele tema. O mapa integrado é um mosaico de fontes
especializadas, com a origem de cada pixel registrada na banda `fonte_YYYY`.

## 2. Insumos

Todos ficam congelados em `public_final_assets/entregas/` e `auxiliares/` antes da rodada final. Todos estão em
float32 e t C/ha. Os caminhos abaixo são relativos a `projects/mapbiomas-brazil/assets/CARBON/MAPPING/`.

| Tema | Fonte | Asset de origem | Transformação na integração |
|---|---|---|---|
| Floresta, Amazônia | GT Amazônia (EBA, RF sd_arvores v1, interpolação temporal) | `public_final_assets/entregas_pre_integracao/amazonia_carbono_eba_sdarv_v1_interp` | nenhuma (já AGB × 0,47) |
| Floresta, Cerrado | GT Cerrado (IFN, RF sd_arvores v1) | `public_final_assets/entregas_pre_integracao/cerrado_carbono_ifn_sdarv_v1` | nenhuma (já AGB × 0,47) |
| Floresta, Caatinga | GT Caatinga (IFN, px30, ajustado) | `COLLECTION_00/CAATINGA_FOREST/SAMPLES/AGB_ifn_px30_ajustado` | AGB (Mg/ha × 100, int32) ÷ 100 × 0,47; mosaico das 49 bacias por ano |
| Floresta, Mata Atlântica | GT Mata Atlântica (IFN v3, v3 com a costa preenchida) | `COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono` | nenhuma (já × 0,47) |
| Floresta, Pampa | GT Pampa (IFN v3, v3 com a costa preenchida) | `COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono` | nenhuma (já × 0,47) |
| Herbáceas, Amazônia, Cerrado e Caatinga | Jong (Carbon Data), degrau 2 da escada | `HERBACEAS/BRASIL_v5/jong_cd` (a produzir) | nenhuma (0,47) |
| Herbáceas, Mata Atlântica e Pampa | Jong (Bagé), degrau 1 da escada | `HERBACEAS/BRASIL_v5/jong_bage` (a produzir) | nenhuma (0,47) |
| BAP (Pantanal e planalto), nativas | equipe do Pantanal | `COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1` + `BAP_carbono_herbaceo_v1` | soma dos dois no pixel |
| Pastagem (15) e mosaico de usos (21) | LAPIG, recalculado do uGPP do GPW | `public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1` | já em t C/ha (ver 4.2) |
| Agricultura | Embrapa | `public_final_assets/entregas/agricultura_brasil_embrapa_v1` | double → float32, sem mudar valores |
| Limite dos biomas | IBGE 2026 | `public_final_assets/auxiliares/biomas_ibge_2026` | — |
| Limite da BAP | Bacia do Alto Paraguai (FEATURE_ID 3 = Pantanal + Planalto) | `public_final_assets/auxiliares/bap_pantanal_planalto` | — |
| Cobertura | MapBiomas Col. 11 v3 | `projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3` | a classe 13 já vem como 77 |

## 3. Regra de integração

### 3.1 Classe → fonte

| Grupo | Classes da Col. 11 | Fonte |
|---|---|---|
| Floresta | 3 floresta, 4 savana, 5 mangue, 6 floresta alagável, 49 restinga arbórea | GT do bioma |
| Herbácea nativa | 7 savana alagada, 11 campo alagado, 12 campestre, 29 afloramento, 50 restinga herbácea, 77 herbáceo-arbustiva, 84 marisma | Jong (CD) em Amazônia, Cerrado e Caatinga; Jong (Bagé) em Mata Atlântica e Pampa |
| Pastagem e mosaico | 15, 21 | LAPIG / uGPP |
| Agricultura | 9, 20, 35, 39, 40, 41, 46, 47, 48, 62 | Embrapa |
| Sem vegetação | 23, 24, 25, 30, 31, 32, 33, 75 | 0 |

- A **savana (4)** e o **mangue (5)** contam como floresta.
- O **afloramento (29)** recebe o valor herbáceo. Ele deixou de ser zerado em 10/12/2026.

**Figura síntese:** `figuras/slide_integracao_2020.png` (`codigo/integ_06_slide_sintese.py`): o carbono acima do solo do Brasil
(grosseiro, 0,04°) com o limite dos biomas do IBGE, a vista explodida de uma área no sul de MT (um grupo de cobertura
por camada) e os cinco grupos com as classes do MapBiomas de cada um.

**Figura (vista explodida, estática):** `figuras/camadas_<janela>_2020.png`, gerada por `codigo/integ_05_camadas_explodidas.py`.
A animação (`.gif`) é só para apresentação; não entra no ATBD.
O mapa integrado se abre em camadas, uma por fonte: cada camada só tem valor onde a regra escolhe aquela fonte, e a
soma das camadas é o integrado. Janelas: borda da BAP no Cerrado (MT), Campos Gerais (PR) e Novo Progresso (PA).
A versão em painéis lado a lado é `figuras/algebra_*.png` (`integ_04`). Até a v5, as herbáceas aparecem com o Jong (CD) v4.

### 3.2 Bacia do Alto Paraguai

Dentro do limite da BAP, **e só nas classes nativas** (floresta e herbácea), vale a entrega da equipe do Pantanal,
em qualquer bioma: Pantanal com 150 mil km², Cerrado com 178 mil km² e Amazônia com 35 mil km². O valor do pixel é a soma
do florestal com o herbáceo da BAP. As classes antrópicas dentro da BAP seguem a regra nacional.

Onde a BAP não tem valor numa classe nativa, o pixel fica sem dado na versão-base. **Não há fallback para o GT do
bioma.** Em 2020, numa grade de pontos só dentro da BAP, 99% dos pixels nativos do planalto e 100% dos do Pantanal
têm valor.

### 3.3 Ordem e precedência

Cada pixel cai em exatamente um grupo, pela classe, e numa fonte, pelo bioma e pela BAP. Não há cadeia de fontes
reserva: onde a fonte escolhida não tem valor, o pixel fica sem dado e o código `fonte_YYYY` = 0. É uma decisão de
desenho, para que cada pixel tenha uma única origem rastreável.

## 4. Conversões e padronização

### 4.1 Fator de carbono

**C = 0,47 × biomassa seca**, para todas as fontes, inclusive as herbáceas. A Eliana usa 0,5 no script original; a integração
padroniza em 0,47.

### 4.2 Pastagem e mosaico a partir do uGPP

O asset do LAPIG (`LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock`, v4) cobre 100% da classe 15, mas
tem **0% de cobertura na classe 21 em todos os biomas** (conferido em 30 m, cerca de 35 mil pontos × ano, 2013–2025): ele está mascarado exatamente na classe 15 da Col. 11. A fórmula do LAPIG foi reconstruída e aplicada ao uGPP do Global Pasture Watch
(`projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m`, banda `gc_m2`, gC/m²/ano, 2000–2025):

```
ANPP_C (t C/ha)       = 0,00495 × uGPP
C aéreo (t C/ha)      = 0,35 × ANPP_C  =  0,0017325 × uGPP
```

- A constante 0,00495 é a razão observada entre a banda `anpp_c` do LAPIG e o uGPP. O asset declara os parâmetros de
  origem (LUE 0,5, fração C 0,43, partição para raízes 0,45, conversão de MS 2,3), mas a composição exata deles não foi
  reconstituída. O fator 0,35 é o `tau_ab` (estoque aéreo / ANPP).
- O uGPP é lido pelo vizinho mais próximo; com bilinear, a concordância com o LAPIG cai para 39% dos pixels.
- Máscara por ano: classe 15 ou 21 da Col. 11 naquele ano, dentro dos biomas IBGE 2026. Sem escala (o LAPIG grava uint16 × 0,01).
- Script: `../02_codigo/ugpp_02_export_pastagem_mosaico.py` (sha1 `a498904b…`).
- **Conferência pós-export** (`../03_saidas/ugpp_03_conferencia_LEIAME.md`), cerca de 35 mil pontos × ano:
  - classe 15: razão export/LAPIG entre 0,998 e 1,002 por bioma e entre 0,997 e 1,006 por ano;
  - classe 21, média em t C/ha: Amazônia 3,17; Caatinga 1,43; Cerrado 2,17; Mata Atlântica 2,47; Pampa 2,04; Pantanal 2,22;
  - 8 pontos sem valor (0,02%), por lacunas do próprio uGPP.
- **Conferência** em 2.970 pixels da classe 15, em 2013, 2020 e 2025 e em 5 biomas: o k mediano fica entre 0,0017296 e 0,0017318,
  e o erro do total fica abaixo de 0,9%.
- Na grade nativa do LAPIG, 100% dos pixels batem dentro do arredondamento de 0,01, com erro médio de 0,11%.
- A grade do LAPIG está deslocada 0,8 px em relação à da Col. 11. Por isso, por pixel, o export difere cerca de 3% do LAPIG, e os
  totais diferem menos de 1%.

### 4.3 Formato

- Toda entrada e saída é float32 ou inteiro escalado, **nunca double**. A agricultura veio em double e foi convertida.
- Bandas renomeadas para `b2013`–`b2025`.
- Propriedades obrigatórias em cada entrega: `origem`, `responsavel`, `data_copia`, `script`, `sha1`, `transformacao`,
  `unidade`.

## 5. Versões e filtros

| Versão | O que faz |
|---|---|
| `beta_v1_0` (nome-base) | aplica a regra da seção 3, sem preencher nada |
| `beta_v1_0_ft01` | **gapfill temporal:** o pixel sem valor num ano herda o valor do ano anterior mais próximo com valor; se não houver, o do próximo ano com valor. A banda `fonte_YYYY` marca o preenchimento (código + 200 = herdou do passado, + 300 = herdou do futuro) |
| `_ft02`, … | filtros seguintes, cada um sobre o anterior (o `_ft02` espacial é proposta) |

- **O gapfill só herda dentro do mesmo grupo de classe** (floresta, herbácea, pastagem e mosaico, agricultura, sem vegetação), decisão do usuário em 10/12/2026. O pixel procura o ano mais próximo **em que estava no mesmo grupo e tinha valor**: primeiro no passado, depois no futuro. Assim, o carbono de floresta não passa para a pastagem no ano do desmatamento. Se o pixel nunca teve valor naquele grupo, fica sem dado.
- **O `_ft01` não resolve buraco espacial:** um pixel que a fonte nunca cobriu, em nenhum ano, continua sem dado.

**Alternativa nas herbáceas da Mata Atlântica e do Pampa (PENDENTE DE DECISÃO, pedido do usuário em 10/12/2026).**
Saem duas versões-base, idênticas em tudo menos nas herbáceas (classes 7, 11, 12, 29, 50, 77, 84) desses dois biomas,
fora da BAP:

| Propriedade `herb_ma_pampa` | Herbáceas da Mata Atlântica e do Pampa | Código em `fonte_YYYY` |
|---|---|---|
| `jong_bage` | Jong (Bagé) v5, que é a regra da seção 3 | 21 |
| `jong_cd` | Jong (CD) v5, o mesmo modelo da Amazônia, do Cerrado e da Caatinga | 20 |

Cada uma tem o seu `_ft01`. Nomes (decididos pelo usuário em 10/12/2026): `carbono_agb_integrado_beta_v1_0` para a
regra atual (Jong Bagé) e `carbono_agb_integrado_beta_v1_0_alt_jongcd` para a alternativa, cada um com `_ft01`.
O export é encadeado (`integ_03_exportar_encadeado.py`): base → conferência do asset salvo (26 bandas, tipos, sem
negativo nem valor > 1000 t C/ha, cobertura por bioma × grupo em amostra de 30 m ≥ 90%) → `_ft01` lido do asset salvo;
se a conferência falha, o `_ft01` não sai. Para apoiar a decisão,
a conferência compara as duas lado a lado: Σ t C por bioma × ano, na Mata Atlântica e no Pampa, com a diferença em %.
A validação da v4 (só contexto, a v5 ainda não foi validada) deu MAD menor para o Jong (CD) em todos os biomas:

| Bioma | MAD do Jong (CD) | MAD do Jong (Bagé) | Observação |
|---|---|---|---|
| Pampa | 0,27 | 0,39 | |
| Mata Atlântica | 4,31 | 5,25 | só 14 pontos, de um único grupo |

No código, a escolha é o argumento `herb_ma_pampa` de `montar()`/`montar_ano()` (`integ_01`), e o `_ft01` copia a
propriedade.

### 5.1 Códigos de `fonte_YYYY`

| Código | Fonte |
|---|---|
| 0 | sem dado |
| 1, 2, 3, 4, 5 | floresta: GT Amazônia, Cerrado, Caatinga, Mata Atlântica, Pampa |
| 10 | BAP (equipe do Pantanal) |
| 20 | herbácea Jong (Carbon Data) |
| 21 | herbácea Jong (Bagé) |
| 30 | pastagem e mosaico LAPIG / uGPP |
| 40 | agricultura Embrapa |
| 90 | sem vegetação, valor 0 de propósito |
| +200 / +300 | preenchido pelo `_ft01` a partir do passado / do futuro |
| +400 | preenchido pelo `_ft02` com os vizinhos da mesma classe (PROPOSTA); o resto é o código da fonte dominante dos vizinhos |

### 5.2 Filtros pós-integração

**Ordem:** versão-base → `_ft01` (no tempo) → `_ft02` (no espaço, **PROPOSTA**: não aprovada nem encadeada no
export). Cada filtro lê o anterior. Nenhum filtro altera um valor existente: os dois só preenchem pixels sem valor numa
classe que deveria ter carbono (floresta, herbácea, pastagem e mosaico, agricultura). As classes "sem vegetação" já
saem com 0 da base.

Figuras: `figuras/slide_filtros.png` (esquema dos dois filtros) e `figuras/exemplo_ft02_2020.png` (exemplo real nos
mangues de Paranaguá e do Jaguaribe).

**`_ft01`, no tempo** (`integ_02_ft01_gapfill.py`). O pixel sem valor num ano procura o ano mais próximo em que estava
**no mesmo grupo de classe** e tinha valor: primeiro no passado, depois no futuro. Uma floresta que virou pastagem não
herda o carbono da floresta: procura valor de pastagem nos anos seguintes. Marca: fonte + 200 (passado) ou + 300
(futuro).

**`_ft02`, no espaço** (`integ_08_ft02_espacial.py`, PROPOSTA de 10/12/2026). O pixel que continua sem valor recebe a
**mediana dos vizinhos da mesma classe da Col. 11 naquele ano**, em janelas crescentes 3×3 → 5×5 → 9×9 → 17×17 →
33×33 pixels (≈ 1 km). Vale a primeira janela que tiver vizinho da mesma classe com valor. Marca: 400 + a fonte
dominante dos vizinhos. O que sobra fica sem dado.
- **Último recurso não recomendado:** a mediana da classe no bioma × ano preencheria tudo, mas, no teste, o que sobra
  depois da vizinhança é sobretudo **falta no próprio insumo** (abaixo), e preencher isso com uma mediana regional
  esconderia o problema. Proposta: parar na vizinhança de 1 km e corrigir o insumo.

**Banda de qualidade:** a própria `fonte_YYYY` diz a origem de cada pixel: < 100 = valor original; 2xx e 3xx = `_ft01`;
4xx = `_ft02`; 0 = continua sem dado.

**Teste em memória (2020, herbáceas v4 como substituto)**, em % dos pixels das classes que deveriam ter carbono, em
janelas de cerca de 0,1° × 0,1°:

| Janela | Sem dado na base | Preenchido pelo `_ft01` | Preenchido pelo `_ft02` | Continua sem dado |
|---|---|---|---|---|
| Amazônia / Novo Progresso | 0,02% | 0,02% | 0,004% | 0 |
| Cerrado / borda da BAP (MT) | 0,08% | 0,02% | 0,06% | 0 |
| Caatinga / sertão da BA | 0,001% | 0 | 0,001% | 0 |
| Caatinga / mangue do Jaguaribe (CE) | 29,7% | 0 | 6,7% | **23,0%** |
| Mata Atlântica / Campos Gerais | 0 | 0 | 0 | 0 |
| Mata Atlântica / mangue de Paranaguá (PR) | 6,0% | 0 | 5,9% | 0,14% |
| Pampa / Campanha | 0,53% | 0,41% | 0,12% | 0 |
| Pantanal / Nhecolândia | 0,18% | 0,08% | 0,10% | 0 |

- Fora dos mangues, a base já cobre mais de 99,4% e os dois filtros fecham o resto.
- No mangue de Paranaguá, o `_ft02` resolve quase tudo: são bordas finas de mangue (5) e de restinga arbórea (49),
  quase sempre na janela 3×3.
- No Jaguaribe sobram 23%, quase todos de floresta (classe 3). Não é borda: o florestal do GT Caatinga
  (`entregas/florestal_caatinga_gt_v1`) não tem valor num bloco com corte reto em −4,45° de latitude. A floresta
  entre −37,8° e −37,6° de longitude, ao norte de −4,45°, tem 0% de valor, contra 93–100% em volta (medido em 30 m).
  Parece faltar uma carta no mosaico do GT. A correção é no insumo, não no filtro.

**Limitações:**
1. A mediana da vizinhança suaviza o valor (perde a variação dentro da mancha).
2. Janelas de até 1 km podem buscar vizinhos de outra mancha da mesma classe.
3. O teste usa as herbáceas v4 e só oito janelas; a fração preenchida no Brasil inteiro sairá da estatística por
   etapa (painel do explorador, coluna `preenchido`).

## 6. Controle de qualidade

1. **Cópia de cada insumo:** a Σ de carbono por bioma tem que bater entre origem e cópia em até 0,1%.
2. **Cobertura de cada fonte nas suas classes**, medida **em 30 m** e **só dentro do recorte** (bioma ou BAP).
   - Duas armadilhas encontradas em 10/12/2026:
     - em escala grosseira, a pirâmide de média do GEE "vaza" valor para classes vizinhas e inventa cobertura. A classe 21 aparecia com até 97% de LAPIG, e a real é 0%;
     - uma janela retangular que pega área fora do recorte conta pixels fora da entrega como buraco. O planalto da BAP aparecia com 3% de savana coberta, e o real é 99%.
3. **Estatística da versão final** por bioma × classe × ano: Σ de carbono, Σ de área e média, para a `v1_0` e a `_ft01`,
   mais a fração de pixels preenchidos pelo gapfill.
4. Comparação com a `alfa_v0_2_pre` (seção 8) por bioma, para explicar as mudanças de nível.

## 7. Limitações conhecidas

- **Buracos espaciais** que o gapfill temporal não preenche. Medidos em janelas que ainda não foram recortadas pelo bioma, então são
  provisórios:
  - mangue (5): Caatinga 37–46%, Mata Atlântica 61–86%;
  - floresta (3): Caatinga 77–84% em algumas janelas.
  - Ficam para depois da integração, a medir dentro do limite de cada bioma.
- **Pixels fora do limite IBGE**, por exemplo mangue na linha da costa, não recebem fonte florestal. A regra para eles está a definir.
- **Herbáceas:**
  - nenhum modelo com satélite supera, com significância, a mediana do bioma;
  - o Jong (Bagé) tem nível validado só no Pampa e não discrimina pixel a pixel (validação da Eliana no Ibirapuitã);
  - a Mata Atlântica tem um único grupo de pontos de campo.
  - Ver a escada no ATBD das herbáceas.
- **BAP:** a separação lenhoso/herbáceo é por limiar de AGB (30 Mg/ha), não pela classe da Col. 11.
- **Pastagem e mosaico:**
  - a fórmula do LAPIG é um fator fixo sobre o uGPP, sem calibração local de campo nesta integração;
  - o modelo foi parametrizado para pastagem; na classe 21 é aplicado por extensão;
  - o LAPIG declara como válidos Amazônia, Cerrado, Mata Atlântica e Pantanal; na Caatinga e no Pampa é extrapolação;
  - o valor vem da produtividade (ANPP × `tau_ab`), não de medida de biomassa em pé.
- **Fator 0,47** fixo para todas as fisionomias.

## 8. Diferenças em relação à `alfa_v0_2_pre` (02/12/2026)

| Item | alfa v0_2_pre | beta v1_0 |
|---|---|---|
| Fontes reserva | cadeia (ESA CCI, IFN+EBA, GPP) onde faltava a entrega | nenhuma: pixel sem fonte fica sem dado |
| Florestas | ESA/IFN+EBA na Amazônia, Mata Atlântica e Pampa (entregas pendentes); Cerrado com LT | entrega de cada GT, **sem LandTrendr** |
| Herbáceas | GPP (campo_gpp) e Pampa QUENTE | Jong (CD) / Jong (Bagé) v5 |
| Classe 21 | GPP provisório (código 107) | LAPIG / uGPP |
| Pastagem | LAPIG v3 (coleção da Col. 11) | LAPIG / uGPP na grade da Col. 11 |
| Classe 29 | zerada (código 98) | valor herbáceo |
| BAP | prioridade Pantanal em todas as classes | só nas classes nativas, sem fallback |

## 9. Código

`integracao_v1/codigo/`. O índice dos scripts dos insumos está no `LEIA-ME.md` desta pasta.
