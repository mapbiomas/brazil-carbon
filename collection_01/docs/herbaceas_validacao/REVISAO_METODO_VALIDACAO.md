# Revisão crítica do método de validação: equação da Eliana para herbáceas
08/12/2026. Revisão independente, feita em sessão separada.

> **Tudo aqui é EXPLORATÓRIO.** O teste pré-registrado e os resultados já reportados não foram alterados. As mudanças de protocolo que proponho estão em `PRE_REGISTRO_v3_PROPOSTA.md`.
>
> **Scripts** (nenhum script antigo foi editado):
> - `02_codigo/14a_base_auditoria.py` reconstrói a base e confere os números reportados: N0 1,83, E0 6,28, E3 1,17×N0. **Bate.**
> - `02_codigo/14b_revisao_metricas.py` calcula as métricas, os esquemas de validação e a escala t/ha.
> - `02_codigo/14c_escada_poder_piso.py` roda a escada de modelos, as sensibilidades de garantia, a permutação, o poder, o piso e o variograma.
>
> **Saídas:** `03_saidas/14_*.csv`, `03_saidas/14c_*.csv` e os logs `14b_log.txt` e `14c_log.txt`.
>
> **Convenção de sinal:** neste documento, viés = previsto − observado em ln. Positivo quer dizer que o modelo superestima. Atenção: nos CSVs antigos (`10_validacao_v2.py`) o `vies_ln` tem o sinal oposto (observado − previsto).

---

## 0. Resumo em 8 linhas
1. **O desenho (LOGO por grupos de 150 km) está correto e é conservador.**
   - O variograma dos resíduos mostra dependência só até cerca de 10 km, e talvez até 50 km.
   - Não há vazamento nos modelos reajustados. Há vazamento no E0 do Pampa, porque Bagé é o próprio dado de calibração.
2. **O tamanho efetivo da amostra é de 12 grupos (18 sítios), não 52.** O critério pré-registrado detecta um ganho verdadeiro de 15–20% (razão ≤ 0,85) com 65–90% de poder. Ganhos de 5–10% são indetectáveis.
3. **Há um erro de sinal no relatório.** No Pampa, a equação fiel **subestima** (cerca de ×1,4), e não superestima. Em Bagé ela superestima (×1,25); fora de Bagé, subestima (×1,8).
4. **O E0 é avaliado fora do seu domínio.** Todas as unidades fora do Pampa e 17 das 31 do Pampa estão fora da faixa espectral de Bagé.
   - O erro do E0 também é inflado por dados de garantia fraca: sem a fonte Fidelis, o fator cai de 6,3 para 4,9; só com unidades verdes, cai para 2,7.
5. **Os espectros têm informação real, mas insuficiente.**
   - Pela permutação, um E3 com espectros embaralhados dá 1,35×N0. O E3 real dá 1,17×N0 (p < 0,003).
   - Mesmo assim, nenhum modelo espectral, global ou por grassyn UFRGS, supera a mediana do bioma.
6. **A "predição global" (degrau 2) inverte o sinal da equação.** No Brasil todo, a inclinação estimada sobre o E0 é β ≈ −0,37. Dentro do mesmo tipo grassyn UFRGS, é β ≈ +0,13. O ganho do degrau 2 sobre o E0 vem de reproduzir a diferença entre biomas, não da física da equação.
7. **O degrau grassyn UFRGS não é testável além do bioma com estes dados.** Só 2 tipos têm 2 ou mais grupos, e o tipo coincide quase sempre com o bioma.
8. **Métricas:**
   - Manter o fator típico exp(RMSE ln), que não tem viés de retransformação.
   - Acrescentar a versão ponderada por grupo e o skill score.
   - Trocar a "alocação" de Pontius pela decomposição de Kobayashi–Salam.
   - No produto de carbono, usar a **média aritmética** (ou ln + Baskerville/Duan). A mediana subestima o total em cerca de 25%; a média aritmética, em cerca de 13%.

**Conclusão: o método está basicamente certo e a conclusão "nada supera a mediana do bioma" se mantém em todas as variantes.** As mudanças propostas são de reporte (sinal, peso por grupo, domínio, garantia) e de protocolo para a próxima rodada (v3). Nenhuma alteração faz a equação passar.

---

## 1. O desenho da validação está certo?

### 1.1 Poder com 12–17 grupos
**Diagnóstico.**
- O teste principal tem 52 unidades, mas só 18 sítios e 12 grupos de 150 km (`14_composicao_principal.csv`).
- Dois grupos do Pampa somam 56% das unidades: o grupo 27 tem 35% e o grupo 29 tem 21%.
- Na métrica por unidade, o resultado "Brasil" é em boa parte um resultado do Pampa.

**Teste: simulação de poder** (`14c_poder.csv`).
- Usei os 12 grupos reais e um preditor sintético com ganho verdadeiro conhecido.
- O erro foi simulado de duas formas: 100% independente, ou 50% compartilhado dentro do grupo.
- Para cada cenário, verifiquei se o critério pré-registrado declara "demonstra ganho": IC inteiro abaixo de 1, maioria dos grupos melhor e Spearman do ganho > 0.

| razão verdadeira vs N0 | poder do critério pré-registrado | poder do Wilcoxon por grupo (p < 0,05) |
|---|---|---|
| 0,95 | 5–8% | ~0% |
| 0,90 | 24–33% | ~1% |
| 0,85 | 63–70% | ~9% |
| 0,80 | 89–93% | ~21% |
| 0,70 | 100% | ~90% |

**Leitura.**
- Com 12 grupos, só um ganho de pelo menos 15–20% no fator típico tem boa chance de aparecer.
- O Wilcoxon por grupo é muito menos poderoso: precisa de cerca de 30% de ganho. Ele deve servir como confirmação, não como critério.
- "Não passou" quer dizer "não há ganho ≥ 15–20%", e não "não há ganho". Isso precisa estar no texto.

### 1.2 Ligação simples a 150 km: é razoável?
**Teste: variograma dos resíduos com envelope de permutação** (`14c_variograma_residuos.csv`).
- Usei 71 sítios brasileiros, com o resíduo = mediana do ln do sítio menos a mediana do bioma, e só pares do mesmo bioma.
- O envelope vem de 500 permutações dos resíduos dentro de cada bioma.

| distância | pares | γ | envelope 95% | leitura |
|---|---|---|---|---|
| 0–10 km | 22 | 0,095 | 0,16–0,50 | **dependência clara** (p < 0,001) |
| 10–25 km | 22 | 0,21 | 0,16–0,54 | parte baixa do envelope |
| 25–50 km | 21 | 0,18 | 0,12–0,51 | parte baixa do envelope |
| 50–100 km | 22 | 0,42 | 0,20–0,51 | sem dependência |
| >100 km | 545 | 0,11–0,34 | dentro | sem dependência |

**Leitura.**
- A dependência detectável vai até cerca de 10 km, e talvez até 50 km.
- Pares a menos de 10 km são quase sempre da mesma fonte. Parte do que parece autocorrelação é **efeito de fonte** (mesmo método e mesmo autor).
- **150 km é conservador.** O teste "deixa-uma-fonte" é um complemento necessário, porque a fonte é uma segunda fonte de dependência que a distância não captura.

Os outros esquemas comparados (`14_metricas_revisao.csv`, N0 no principal):

| esquema | grupos | N0 (fator) | E3 (razão) | leitura |
|---|---|---|---|---|
| LOGO 150 km (pré-registro) | 12 | 1,83 | 1,17 | referência |
| LOGO 50 km | 14 | 1,87 | 1,14 | igual |
| LOGO 300 km | 6 | — | — | poucos grupos; o Pampa vira um grupo só |
| deixa-uma-fonte | 14 | 1,66 | 1,33 | E3 ainda pior |
| deixa-um-sítio | 18 | — | — | ver CSV, mesma ordem |
| k-fold aleatório | — | — | — | **otimista**: não usar |

- **Blocos espaciais regulares** (grade de 1–2°) dariam praticamente os mesmos grupos, porque os 18 sítios estão em cerca de 12 aglomerados distantes. Não acrescentam nada.
- **Contraponto teórico.** Wadoux et al. (2021) mostram que nenhuma validação cruzada, espacial ou não, estima a acurácia de um **mapa** quando a amostra é agrupada e de conveniência. Só uma amostra probabilística estima isso.
- O LOGO responde a outra pergunta: "o modelo funciona em um lugar novo, sem dados de calibração ali?". Essa é a pergunta certa **para escolher o modelo**. Mas o erro do LOGO **não é** o erro do mapa do Brasil, e isso deve ficar escrito.

### 1.3 Há vazamento (fuga de dados)?
- **N0, N1, E1, E2, E3, F1, F2 e H1:** sem vazamento. Os parâmetros são estimados só no treino de cada dobra (conferido no código).
- **E0 no Pampa: há vazamento.** As 8 unidades de Bagé (FONSECA_2004_TESE) são os dados que geraram os coeficientes da equação.
  - Em Bagé, o E0 erra ×1,63 e superestima (+0,22 ln).
  - No resto do Pampa, erra ×2,07 e subestima (−0,57 ln).
  - Recomendação: reportar o E0 do Pampa **sem Bagé**, ou com Bagé marcado como "ajuste".
- **Vazamento de decisão** (o "jardim dos caminhos que se bifurcam"): filtros e sensibilidades foram acrescentados depois de ver os números. Exemplos são Calabozo sem pureza e a exclusão dos campos úmidos. Isso não favorece a equação, porque nada passou, mas toda sensibilidade decidida depois de ver dados deve continuar rotulada como tal, como já está.
- **Validação aninhada:** só é necessária quando algo é **escolhido** com os mesmos dados. Exemplos: λ do ridge, número de coeficientes, ou o "melhor modelo" entre vários. Hoje, escolher o vencedor entre 9 candidatos pelo mesmo LOGO seria otimista. Como nenhum venceu, isso não teve efeito. No ridge que testei, o λ foi escolhido por LOGO interno (aninhado).

### 1.4 A unidade pixel-mês com mediana é a melhor?
- **Pixel-mês: sim.** É a escala em que a equação é usada (composto mensal). As alternativas, anual ou por sítio, perdem a sazonalidade, que é a promessa da equação.
- **Mediana: não é a ideal.**
  - O pixel integra a biomassa de forma **linear** na área (soma de t/ha em 900 m²). O valor de campo que corresponde ao pixel é a **média aritmética** dos quadros, e só depois vem o ln.
  - A mediana do ln estima a média geométrica, que fica abaixo da média aritmética por cerca de exp(σ²/2). Com σ ≈ 0,24 entre réplicas da mesma unidade, isso dá cerca de +3%.
  - O efeito é pequeno, mas sistemático e maior nos sítios heterogêneos.
  - **Proposta v3:** unidade = ln(média aritmética das réplicas). A mediana fica como sensibilidade. Não mudaria a conclusão: 3% está muito abaixo da diferença entre modelos.
- **O peso real é o grupo.** Unidades de um mesmo grupo não são independentes. A métrica principal deveria ser **ponderada por grupo**, com a ponderada por unidade ao lado (ver 2.3).

---

## 2. A métrica de erro está certa?

### 2.1 exp(RMSE ln) tem viés de retransformação?
- **Não, para o que ele mede.** exp(RMSE ln) é um fator multiplicativo típico, calculado inteiro em ln. O viés de retransformação (Duan 1983; Baskerville 1972; Sprugel 1983) aparece quando se volta para **t/ha** para estimar uma **média** ou um **total**. Isso afeta o produto, não a métrica.
- **O pré-registro v2 está certo** em validar em ln sem Duan e aplicar a correção só no estoque.

### 2.2 MAE, viés, R² e NSE em ln e em t/ha
Principal, LOGO 150 km (`14_metricas_revisao.csv` e `14_metricas_tha.csv`):

| modelo | fator típico | skill MSE vs N0 | NSE (ln) | MAE (ln) | viés prev−obs (ln) |
|---|---|---|---|---|---|
| N0 mediana do ln por bioma | 1,83 | 0 | 0,40 | 0,44 | +0,08 |
| N0m média do ln por bioma | 1,86 | −0,04 | 0,37 | 0,46 | +0,08 |
| NH média por bioma com pooling parcial | 1,80 | +0,06 | 0,43 | 0,46 | +0,07 |
| E0 Eliana fiel | 6,28 | −8,2 | −4,5 | 1,33 | −1,22 |
| E1 Eliana + intercepto por bioma | 2,59 | −1,46 | −0,48 | 0,70 | +0,04 |
| E3 4 coeficientes | 2,15 | −0,58 | 0,05 | 0,56 | −0,05 |
| E1β intercepto por bioma + inclinação estimada | 1,87 | −0,06 | 0,36 | 0,47 | +0,05 |

- O NSE do N0 (0,40) mostra que a mediana do bioma já explica cerca de 40% da variância do ln. Quase todo o sinal disponível é **entre biomas**.
- O **skill score** (1 − MSE_modelo/MSE_N0; Murphy 1988) é a forma padrão de "razão vs nulo" e é aditivo. Recomendo reportá-lo ao lado da razão dos fatores.

Em t/ha (LOGO 150 km; o observado médio é 2,75 t/ha):

| previsão | RMSE (t/ha) | viés no total |
|---|---|---|
| exp(mediana do ln) | 2,55 | **−25%** |
| exp(mediana do ln) × Duan | 2,55 | −20% |
| exp(média do ln) × Baskerville | 2,58 | −14% |
| exp(média do ln) × Duan | 2,58 | −15% |
| **média aritmética em t/ha** | **2,54** | **−13%** |
| E1 × Duan | 3,79 | +29% |
| E0 Eliana fiel | 3,60 | −72% |

O viés negativo que sobra na média aritmética (−13%) vem do LOGO. Quando sai um grupo alto (Campos Gerais, Itirapina), o bioma dele fica sem dado ou com dado baixo. É o custo de prever um lugar novo, não um defeito do estimador.

### 2.3 Ponderado por grupo ou por unidade
- **Por unidade**, o N0 tem fator 1,83 e é dominado pelos 2 grupos grandes do Pampa.
- **Por grupo** (cada grupo pesa igual), o N0 tem fator 1,98.
- **As razões dos modelos quase não mudam:** E3 1,17 → 1,23; E1β 1,02 → 1,02.
- **Recomendação:** a métrica principal deveria ser a por grupo, porque cada grupo é uma réplica independente. A por unidade fica ao lado. O IC por bootstrap de grupos já é coerente com o peso por grupo.

### 2.4 Piso de erro do dado de campo
O piso v2 (1,44) é o desvio **entre quadros**. A unidade, porém, é a mediana de n quadros, então o piso dela é menor.

**Teste** (`14c_piso_unidade.csv`, 109 medições da garantia de unidades):

| componente | sd (ln) | fator |
|---|---|---|
| réplicas dentro da unidade (por medição) | 0,24 | 1,27 |
| **réplicas → unidade** ((π/2)·σ²/n) | **0,21** | **1,24** |
| compartimento: serapilheira não informada em 45 de 52 unidades | não estimável com os dados | cenário abaixo |
| **N0 (LOGO 150 km)** | 0,61 | **1,83** |

- **Incerteza de compartimento.** Nenhuma fonte traz a serapilheira em número (só sim, não ou incerto), então não consegui estimá-la com dados.
  - Cenário: se a serapilheira solta vale de 20 a 50% da biomassa em pé, e se é 50% provável que tenha entrado, o desvio é de 0,08 a 0,19 em ln.
  - Com isso, o piso da unidade sobe para cerca de 1,25–1,33.
- **Componentes que não dá para medir aqui:** erro de georreferenciamento e diferença de suporte entre quadro e pixel. Esses provavelmente dominam.
- **Leitura.** O N0 (1,83) está bem acima do piso do dado (cerca de 1,24–1,33). **Há margem para um bom preditor ganhar.** A regra de que o "N0 está a ≤ 15% do piso" não é acionada.
- O que impede o ganho não é o ruído das réplicas. É, provavelmente, a **coordenada**: dos 9 sítios novos, só 1 tem confiança "alta", e os sítios FF são um caso à parte.
  - **Correção de 09/12** (ver `03_saidas/18_RESUMO.md`): os sítios FF **têm** coordenada por parcela na base 599. O problema é a unidade v2 juntar, no mesmo sítio × mês, parcelas a até cerca de 80 km de distância e usar uma coordenada mediana.
  - Reagrupando por coordenada de medição (a "base C", 67 unidades), a conclusão não muda.

### 2.5 Sensibilidades de garantia (pedido da sessão principal)
LOGO 150 km. Os valores são o fator típico; entre parênteses, a razão vs N0 (`14c_escada.csv`).

| base | n / grupos | N0 | E0 fiel | E3 global | β·E0 dentro do grassyn UFRGS |
|---|---|---|---|---|---|
| principal | 52 / 12 | 1,83 | 6,28 | 2,15 (1,17) | 1,92 (1,05) |
| sem Fidelis | 46 / 11 | 1,83 | **4,89** | 2,05 (1,12) | 1,86 (1,02) |
| só verdes | 37 / 7 | 1,79 | **2,71** | 1,95 (1,09) | 1,81 (1,01) |
| sem Bagé | 44 / 12 | 1,84 | 7,29 | 2,15 (1,17) | 1,97 (1,07) |

- O erro do E0 é muito sensível à garantia. As unidades de compartimento ambíguo, em geral do Cerrado e mais altas, inflam o erro da equação.
- Só com as unidades verdes, o E0 erra ×2,7 (razão 1,5), contra ×6,3 na base principal.
- **Para "medir com justiça" a equação, reportar o E0 também em "só verdes" e "sem Bagé".**
- A conclusão "nada supera o N0" não muda em nenhuma das bases.

---

## 3. Mediana ou média como nulo; o que usar no produto
- **Coerência entre nulo e métrica.** A média do ln minimiza o erro quadrático do ln; a mediana minimiza o erro absoluto. Com RMSE como métrica, o nulo "justo" é a média do ln.
- **Na prática, não fez diferença.** A média do ln dá 1,86, a mediana 1,83, e o pooling parcial 1,80 [IC 0,86–1,09 vs N0]. Fora da amostra, a mediana foi até um pouco melhor, porque é robusta aos grupos extremos.
- **Recomendação para o nulo (v3):** média do ln por bioma **com pooling parcial** (Bayes empírico, Gelman & Hill 2007). Ela é coerente com o RMSE e não depende de bioma com um grupo só. A mediana fica como sensibilidade. **Não reescrever a v2.**
- **Recomendação para o produto (estoque em t/ha, depois × 0,47 para t C/ha):** usar a **média aritmética em t/ha** por estrato, ou exp(média do ln) com Baskerville ou Duan. Os dois dão quase o mesmo resultado (−13 a −15% no LOGO, contra −25% com a mediana). A mediana **subestima** o estoque total.
- Declarar no mapa: "valor = média esperada de biomassa aérea herbácea em pé (forragem disponível, kg MS/ha) por estrato".

---

## 4. Pontius: origem, adequação, decisão
- **Origem.** O pré-registro v2 cita duas fontes:
  - Pontius & Millones (2011), "Death to Kappa", *Int. J. Remote Sensing* 32:4407–4429. É para mapas categóricos.
  - Pontius, Thontteh & Chen (2008), *Environmental and Ecological Statistics* 15:111–142, para mapas de uma **variável real**. A ideia central do artigo é separar a informação de **quantidade** da informação de **localização**, em várias resoluções. A forma MAE = |erro médio| + (MAE − |erro médio|) aparece nos trabalhos posteriores de Pontius (*Metrics That Make a Difference*, 2022).
  - Só consegui confirmar o resumo do artigo de 2008, não o texto completo.
- **Faz sentido para nós?**
  - A parte de **quantidade** é o |viés|. Vale para qualquer comparação.
  - A parte de **alocação** foi pensada para um mapa em que o total é fixo e o erro é "pôr o valor no pixel errado". Numa regressão pontual com 52 pontos espalhados, ela é só "erro não sistemático", sem conteúdo espacial.
  - O nome engana: sugere troca de lugar entre pixels, o que não testamos.
- **Alternativa coerente com o RMSE:** a decomposição de Kobayashi & Salam (2000), MSD = viés² + (diferença de desvios-padrão)² + falta de correlação.
  - E1: viés² 0,001, escala 0,01, **falta de correlação 0,89**.
  - E3: 0,003 / 0,14 / 0,44.
  - N0: 0,006 / 0,08 / 0,28.
  - Ela mostra que o problema do E1 não é "espalhar demais" (escala). É **não acompanhar a variação** (correlação).
- **Decisão: adaptar.** Manter a quantidade (viés, com sinal). Trocar a "alocação" por Kobayashi–Salam. Pontius volta quando houver um mapa e uma amostra probabilística para avaliá-lo.

---

## 5. Otimizar a regressão: o que a literatura faz e o que testei
### 5.1 Literatura (busca moderada)
- **Pampa.**
  - Bremm et al. estimaram a massa de forragem de campo nativo com NDVI do Landsat, com R² ≈ 0,61 na validação (n = 114).
  - Guerini Filho & Kuplich, com espectrorradiometria de campo em Santa Maria, chegaram a R² ajustado de 0,72 com EVI e **CAI** (índice de celulose, sensível ao material seco).
  - Há estudos com MODIS na APA do Ibirapuitã.
  - Esses números vêm de **validação dentro do mesmo sítio ou região**, que é otimista para o nosso caso.
- **Cerrado:** quase todo o trabalho com Landsat ou Sentinel-2 é sobre biomassa **lenhosa**. Não achei uma calibração de biomassa herbácea de campo limpo ou campo sujo com satélite.
- **Campos do mundo:**
  - A diferença de escala entre quadro (0,25 m²) e pixel é um problema reconhecido; há quem use drone (UAV) como ponte (ESSD 2023, Planalto Tibetano).
  - Diferenças de método, tamanho de quadro e corte entre fontes afetam a acurácia.
- **Validação espacial:** Roberts et al. (2017), Meyer et al. (2019), Ploton et al. (2020), Meyer & Pebesma (2021, área de aplicabilidade), Wadoux et al. (2021) e de Bruin et al. (2022, amostras agrupadas).
  - **Consenso prático:** para escolher o modelo, usar CV por blocos ou grupos. Para declarar a acurácia do mapa, usar amostra probabilística. Sempre reportar a **área de aplicabilidade** (onde os preditores estão dentro da faixa de treino).

### 5.2 O que testei
Tudo com LOGO de 150 km e as mesmas 52 unidades:

| alternativa | razão vs N0 | grupos melhores | leitura |
|---|---|---|---|
| E1β: Eliana com inclinação estimada + bioma (β ≈ 0,17) | 1,02 | 7/12 | encolhe a equação em cerca de 80% e empata |
| ridge nas 3 bandas + bioma (λ aninhado) | 1,02 | 5/12 | λ escolhido é alto, então volta ao nulo |
| NDTI (SWIR1−SWIR2)/(SWIR1+SWIR2) + bioma | 1,02 | 6/12 | igual |
| média anual da Eliana (12 meses) + bioma | 1,24 | 3/12 | pior |
| nível do bioma com pooling parcial | 0,98 [0,86–1,09] | 6/12 | melhor nulo, sem diferença demonstrável |
| **só no Pampa** (LOGO 50 km, 5 grupos): E1β | 0,986 [0,97–1,00] | 4/5 | indício local; permutação p = 0,125 |

**Não testado, com justificativa:**
- **Random forest:** n = 52 em 12 grupos e 3–4 preditores. Um modelo flexível só aumentaria o sobreajuste, e o próprio ridge já escolhe "nenhum sinal". O scikit-learn também não está instalado, e não instalei pacotes. Fica para quando houver mais de 50 grupos.
- **NDVI, EVI e CAI:** a extração atual só tem red, swir1 e swir2. Precisa de nova extração no GEE (nir; e CAI pede bandas hiperespectrais, então no Landsat o substituto é o NDTI, que testei).
- **Série temporal completa:** testei a média anual e a anomalia sazonal (H1 na v2). Uma fenologia por pixel (amplitude, data do pico) pede extração de vários anos.

**Permutação dos espectros** (`14c_permutacao_espectros.csv`, 300 permutações): ela pergunta qual razão um modelo **sem informação** espectral obtém.

| modelo | observado | com espectros embaralhados (mediana [5–95%]) | p |
|---|---|---|---|
| E3 4 coeficientes | 1,17 | 1,35 [1,28–1,44] | < 0,003 |
| a + β·E0 global | 1,20 | 1,33 [1,29–1,37] | < 0,003 |
| ridge global | 1,30 | 1,32 [1,29–1,40] | 0,08 |

**Leitura.** O espectro **tem** informação: o E3 real é bem melhor que um E3 com ruído. Mas a informação não chega a cobrir o custo de estimar os coeficientes com 12 grupos. Por isso nenhum modelo passa da mediana do bioma.

---

## 6. A escada do projeto: base → global → grassyn UFRGS
Principal Brasil, LOGO 150 km (`14c_escada.csv`). Cada degrau é comparado ao **nulo** e ao **degrau anterior**, grupo a grupo. A coluna "grupos melhores" usa permutação exata de sinais sobre o ΔMSE por grupo; os IC são por bootstrap de grupos.

| degrau | modelo | fator típico | razão vs N0 [IC grupo] | grupos melhores que N0 | razão vs degrau anterior [IC] | grupos melhores que o anterior (p) |
|---|---|---|---|---|---|---|
| nulo | N0 mediana do bioma | 1,83 | 1 | — | — | — |
| **1 BASE** | **E0 Eliana fiel** | **6,28** | 3,43 [3,0–7,5] | 1/12 | — | — |
| 2 global | E0 + nível único (1 parâmetro) | 5,09 | 2,78 | 0/12 | 0,81 [0,40–0,78] | 8/12 (0,02) |
| 2 global | a + β·E0 (2 parâmetros) | 2,20 | 1,20 [1,01–1,65] | 2/12 | 0,35 [0,16–0,45] | 9/12 (0,006) |
| 2 global | E3, 4 coeficientes | 2,15 | 1,17 [0,99–1,63] | 4/12 | 0,34 | 10/12 (0,007) |
| 2 global | ridge, λ aninhado | 2,38 | 1,30 [1,06–1,65] | 4/12 | 0,38 | 10/12 (0,007) |
| 3 grassyn UFRGS | nível por tipo (pooling parcial) | 1,91 | 1,04 [0,90–1,38] | 3/12 | 0,87 vs a+β·E0 [0,75–0,99] | 9/12 (0,06) |
| 3 grassyn UFRGS | N1 mediana por tipo | 1,91 | 1,04 [1,00–1,37] | 3/12 | 0,87 | 10/12 (0,16) |
| 3 grassyn UFRGS | a + β·E0 + tipo (pooling parcial) | 2,04 | 1,11 [0,91–1,65] | 1/12 | 0,93 | 7/12 (0,50) |
| 3 grassyn UFRGS | β·E0 dentro do tipo (β ≈ +0,13) | 1,92 | 1,05 [1,00–1,27] | 5/12 | 0,87 | 9/12 (0,13) |

Nota: as razões são calculadas por unidade, e os IC entre colchetes por grupo (bootstrap da razão ponderada por grupo). Por isso uma razão pode cair fora do seu IC, como em 0,81 [0,40–0,78].

**Leitura degrau a degrau.**
1. **Base (E0).**
   - Erra ×6,3 no Brasil e ×2,7 só com unidades verdes.
   - Fora do Pampa, todas as unidades estão fora da faixa espectral de Bagé (`14c_dominio_bage.csv`), então é extrapolação.
   - O erro é de nível: subestima o Cerrado em cerca de 18×.
   - Validação justa da base: (i) excluir Bagé; (ii) reportar por bioma; (iii) reportar a área de aplicabilidade.
2. **Global.**
   - Ganha muito em relação ao E0 (razão 0,34–0,38, 10 de 12 grupos, p < 0,01). **Esse é o único ganho demonstrável da escada.**
   - Mas fica **pior ou igual ao nulo** (1,17–1,30).
   - **Atenção:** o β global é **negativo** (mediana −0,37). No Brasil todo, uma previsão da Eliana mais alta corresponde a biomassa observada mais baixa. O Cerrado tem reflectância de "pouca forragem" e biomassa alta.
   - Ou seja, a recalibração global "funciona" porque transforma a equação num proxy de bioma. É o paradoxo de Simpson.
   - **Não é uma versão melhorada da Eliana, e não deve ser apresentada assim.**
3. **grassyn UFRGS.**
   - Dentro do mesmo tipo, a inclinação volta a ser positiva (β ≈ +0,13), mas é pequena. Empata com o nulo (1,04–1,05).
   - Ganha do degrau global (0,87), mas sem significância.
   - **No teste principal, só "Savannas in the Cerrado" (4 grupos) e "Pampa grasslands" (2 grupos) têm 2 ou mais grupos.** Os outros tipos coincidem com o bioma.
   - **Com estes dados, o degrau 3 não é distinguível de "bioma"**, então não dá para afirmar nem negar valor do grassyn UFRGS.

**O número de grupos permite afirmar o ganho?**
- Do degrau 1 para o 2: sim, a melhora é grande e consistente.
- Do degrau 2 para o 3, e de qualquer degrau contra o nulo: não. Para ganhos de 10%, o poder fica abaixo de 35% (seção 1.1).
- Para testar o grassyn UFRGS, é preciso ter pelo menos cerca de 5 grupos por tipo nos tipos que diferem do bioma.

---

## 7. Protocolo para validar de forma justa, com ou sem otimização
Os detalhes estão em `PRE_REGISTRO_v3_PROPOSTA.md`. Em resumo:
1. **Conjunto de teste travado (holdout).** Os próximos grupos que chegarem por pedido aos autores ficam **trancados** até que todos os modelos estejam congelados. Eles são avaliados uma única vez.
2. **LOGO aninhado para tudo que tem escolha.** A dobra externa é um grupo de 150 km ou uma fonte, e mede o erro. A dobra interna é LOGO no treino e escolhe hiperparâmetros (λ, número de coeficientes, pooling).
   - O E0 fiel não tem nada a escolher. É avaliado só na dobra externa, sem Bagé.
   - Assim, a equação fiel e qualquer versão otimizada são comparadas nas **mesmas** dobras externas.
3. **A escada é comparada a dois referenciais:** o nulo (bioma com pooling parcial) e o degrau anterior. Teste por grupo com permutação de sinais e IC por bootstrap de grupos.
4. **Métricas.**
   - Principal: fator típico **ponderado por grupo** e skill score.
   - Ao lado: o fator por unidade, viés com sinal, Kobayashi–Salam, e métricas em t/ha com Baskerville ou Duan.
5. **Base e sensibilidades pré-declaradas:** só verdes; sem Fidelis; sem Bagé (para o E0); deixa-uma-fonte; coordenada com confiança alta ou média.
6. **Área de aplicabilidade:** marcar no mapa os pixels cujo espectro e estrato ficam fora da faixa de treino (Meyer & Pebesma 2021).
7. **Leitura do poder:** declarar antes que o teste só detecta ganhos de pelo menos 15–20%.

---

## 8. Tabela final

| item | manter | mudar | testar depois |
|---|---|---|---|
| LOGO com grupos de 150 km | ✔ (conservador, confirmado pelo variograma) | | |
| deixa-uma-fonte | | acrescentar como sensibilidade obrigatória | |
| unidade pixel-mês | ✔ | | |
| mediana das réplicas | | ln(média aritmética das réplicas) na v3 | |
| fator típico exp(RMSE ln) | ✔ | | |
| peso das unidades | | métrica principal **por grupo**; por unidade ao lado | |
| skill score, NSE, MAE, viés com sinal | | acrescentar | |
| Pontius quantidade | ✔ (= viés) | | |
| Pontius alocação | | trocar por Kobayashi–Salam | volta com mapa + amostra probabilística |
| nulo = mediana do bioma | ✔ na v2 | média do ln com pooling parcial na v3 | |
| produto de estoque | | **média aritmética** (ou Baskerville/Duan), não mediana; depois × 0,47 | |
| piso de erro | | piso por unidade (cerca de 1,24) + cenário de compartimento | georreferenciamento (variabilidade dentro do raio da coordenada, no GEE) |
| vazamento de Bagé no E0 | | reportar o E0 sem Bagé | |
| sinal do viés do Pampa no relatório | | **corrigir: subestima** | |
| E0 em "só verdes" | | reportar ao lado | |
| degrau global (E3 etc.) | | apresentar como "proxy de bioma" (β < 0), não como Eliana melhorada | |
| grassyn UFRGS | | | precisa de ≥ 5 grupos por tipo |
| NDVI/EVI, fenologia | | | nova extração no GEE |
| random forest | | | só com > 50 grupos |
| conjunto de teste travado + LOGO aninhado | | adotar na v3 | |
| área de aplicabilidade | | adotar no mapa | |

---

## Referências
- Baskerville, G.L. (1972). Use of logarithmic regression in the estimation of plant biomass. *Can. J. Forest Res.* 2:49–53.
- Bremm, C. et al. Landsat/NDVI e massa de forragem em campo nativo do Sul do Brasil. Visto em PMC: https://pmc.ncbi.nlm.nih.gov/articles/4541953/ (dados bibliográficos completos a conferir).
- Cawley, G.C. & Talbot, N.L.C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *JMLR* 11:2079–2107.
- de Bruin, S., Brus, D.J., Heuvelink, G.B.M., van Ebbenhorst Tengbergen, T. & Wadoux, A.M.J-C. (2022). Dealing with clustered samples for assessing map accuracy by cross-validation. *Ecological Informatics* 69:101665.
- Duan, N. (1983). Smearing estimate: a nonparametric retransformation method. *JASA* 78:605–610.
- Gauch, H.G., Hwang, J.T.G. & Fick, G.W. (2003). Model evaluation by comparison of model-based predictions and measured values. *Agronomy Journal* 95:1442–1446.
- Gelman, A. & Hill, J. (2007). *Data Analysis Using Regression and Multilevel/Hierarchical Models*. Cambridge.
- Guerini Filho, M. & Kuplich, T.M. Avaliação de dados hiperespectrais como preditores para biomassa de campos nativos. *Rev. Bras. Cartografia*. https://seer.ufu.br/index.php/revistabrasileiracartografia/article/view/44114
- Kobayashi, K. & Salam, M.U. (2000). Comparing simulated and measured values using mean squared deviation and its components. *Agronomy Journal* 92:345–352.
- Meyer, H., Reudenbach, C., Wöllauer, S. & Nauss, T. (2019). Importance of spatial predictor variable selection in machine learning applications. *Ecological Modelling* 411:108815.
- Meyer, H. & Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. *Methods Ecol. Evol.* 12:1620–1633. https://arxiv.org/abs/2005.07939
- Murphy, A.H. (1988). Skill scores based on the mean square error and their relationships to the correlation coefficient. *Monthly Weather Review* 116:2417–2424.
- Ploton, P. et al. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications* 11:4540.
- Pontius, R.G. Jr., Thontteh, O. & Chen, H. (2008). Components of information for multiple resolution comparison between maps that share a real variable. *Environ. Ecol. Stat.* 15:111–142. https://commons.clarku.edu/faculty_geography/770
- Pontius, R.G. Jr. & Millones, M. (2011). Death to Kappa. *Int. J. Remote Sensing* 32:4407–4429.
- Pontius, R.G. Jr. (2022). *Metrics That Make a Difference*. Springer.
- Roberts, D.R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40:913–929.
- Sprugel, D.G. (1983). Correcting for bias in log-transformed allometric equations. *Ecology* 64:209–210.
- Varma, S. & Simon, R. (2006). Bias in error estimation when using cross-validation for model selection. *BMC Bioinformatics* 7:91.
- Wadoux, A.M.J-C., Heuvelink, G.B.M., de Bruin, S. & Brus, D.J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. *Ecological Modelling* 457:109692. https://research.wur.nl/en/publications/spatial-cross-validation-is-not-the-right-way-to-evaluate-map-acc/
- ESSD (2023), 15:821: biomassa de campo no Planalto Tibetano com drone como ponte quadro–pixel. https://essd.copernicus.org/articles/15/821/2023/

---

## Para a apresentação (1–2 slides)

**Slide A. A validação está certa; a equação não passa, e já sabemos por quê.**

Mensagem: o teste é justo e conservador. A equação da Eliana tem sinal espectral, mas fraco demais, com os pontos que temos, para superar a média de cada bioma.

- Nos lugares independentes que temos (12), um ganho só aparece se for de pelo menos 15–20%.
- No Pampa, fora de Bagé, a equação **subestima** (cerca de ×1,8). Bagé é onde ela foi ajustada e não conta como teste.
- Fora do Pampa, a equação trabalha fora da faixa de cores de Bagé. No Cerrado, subestima cerca de 18×.
- Recalibrar para o Brasil todo melhora muito a equação, mas só porque ela passa a "adivinhar o bioma" (a inclinação vira negativa). Dentro de cada tipo de campo, o efeito é pequeno.
- O que falta não é método: são **coordenadas precisas** (parcela com GPS) e **mais lugares independentes**, sobretudo nos tipos grassyn UFRGS fora do Pampa e do Cerrado.

| degrau | erro típico | vs média do bioma |
|---|---|---|
| média do bioma (referência) | ×1,8 | — |
| 1. Eliana fiel | ×6,3 (×2,7 só com dados verdes) | muito pior |
| 2. coeficientes do Brasil | ×2,2 | pior ou igual |
| 3. por tipo grassyn UFRGS | ×1,9 | igual (não testável além do bioma) |

**Slide B (opcional). O que muda no método (v3).**
- Erro médio por **lugar**, não por medição: dois lugares do Pampa pesavam mais da metade.
- Mapa de carbono com a **média** (e não a mediana) de biomassa. A mediana subestima o estoque em cerca de 25%; depois aplica-se × 0,47 para carbono.
- Novos dados ficam **trancados** até o fim, como um teste final único, para avaliar com justiça tanto a equação original quanto qualquer versão ajustada.
