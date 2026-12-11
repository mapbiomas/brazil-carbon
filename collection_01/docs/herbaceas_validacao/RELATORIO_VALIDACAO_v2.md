# Validação v2: todos os testes, para que serve cada um e o que concluímos
08/12/2026. Protocolo registrado antes de rodar: `PRE_REGISTRO_validacao_v2.md`. Script: `02_codigo/10_validacao_v2.py`. Tabelas: `03_saidas/validacao_v2_*.csv`.

## 1. Por que redesenhar
A revisão do material de Geoestatística (GEA) mostrou cinco fragilidades na v1:

| fragilidade da v1 | consequência | correção na v2 |
|---|---|---|
| Spearman calculado com previsões de dobras diferentes | até o nulo, que não tem informação sobre o ponto, dá cerca de −0,5. O critério "Spearman > 0" fica viciado | Spearman do **ganho** sobre o nulo, mais Spearman **entre** e **dentro** de grupos |
| Medições tratadas como independentes | a "ordenação" pode ser só entre regiões | unidade independente = **grupo espacial**; testes pareados por grupo |
| Só uma métrica (fator típico) | não diz *por que* o modelo erra | **decomposição de Pontius**: erro de quantidade (nível) × erro de alocação (posição) |
| Sem incerteza | 2,22 contra 2,03 parecia "pior" | **IC 95% por bootstrap de grupos** e **Wilcoxon/sinais** por grupo |
| Sem referência de erro mínimo | não se sabia se havia espaço para ganhar | **piso de erro** entre réplicas de campo |

Também ficou fixado um nulo único (N0 = mediana do ln por bioma), as métricas passaram a ser em ln **sem Duan**, e entraram sensibilidades de grupo com 50 e 300 km.

## 2. Kappa ou Pontius?
- **Kappa não serve.** Ele mede a concordância entre mapas **categóricos** (classe certa × errada). A biomassa é contínua. Além disso, o próprio Pontius (Pontius & Millones 2011, *Death to Kappa*) recomenda abandonar o Kappa: ele compara com um acaso que não faz sentido para mapas e mistura dois tipos de erro.
- **Pontius serve, na versão contínua** (Pontius, Thontteh & Chen 2008). O erro médio absoluto se divide em duas partes:
  - **quantidade = |erro médio|**: o mapa erra o **nível** (sobe ou desce tudo);
  - **alocação = MAE − |erro médio|**: o nível total está certo, mas o valor está no **lugar errado** (troca alto por baixo).
  É a pergunta que importa para o mapa: o problema é de calibração (nível) ou de padrão espacial (posição)?

## 3. Catálogo de testes

| # | teste / métrica | pergunta que responde | unidade | por que este e não outro |
|---|---|---|---|---|
| 1 | **Fator típico** = exp(RMSE em ln) | quanto o modelo erra, em vezes? | pixel-mês | biomassa é assimétrica; em ln, ×2 e ÷2 pesam igual |
| 2 | **Viés** (erro médio em ln) | erra para cima ou para baixo? | pixel-mês | é a parte "quantidade" de Pontius com sinal |
| 3 | **Pontius: quantidade × alocação** | o erro é de nível ou de posição? | pixel-mês | substitui o Kappa para variável contínua |
| 4 | **Razão vs nulo + IC 95% bootstrap de grupos** | é melhor que a mediana do bioma, considerando a incerteza? | grupo (reamostrado) | reamostrar grupos, e não pontos, respeita a dependência espacial |
| 5 | **Grupos em que melhora** + **teste dos sinais** | melhora na maioria dos lugares ou só em um? | grupo | não paramétrico, robusto a um grupo extremo |
| 6 | **Wilcoxon de postos sinalizados** (pareado, exato) | o ganho por grupo é consistente? | grupo | usa o tamanho da diferença; exato para k pequeno (GEA 3D) |
| 7 | **Spearman do ganho** | o que o modelo acrescenta ao nulo aponta na direção certa? | pixel-mês, mesma dobra | remove o artefato da v1: o nulo dá 0 por construção |
| 8 | **Spearman entre grupos** | o modelo ordena regiões? | mediana por grupo | separa sinal regional |
| 9 | **Spearman dentro dos grupos** | o modelo ordena pontos dentro de uma região? | pixel-mês dentro do grupo | é o que um mapa de 30 m precisa |
| 10 | **Piso de erro** (réplicas; entre anos) | qual é o menor erro possível com esses dados? | medição | "erro puro × falta de ajuste" (GEA 4A) |
| 11 | **Kruskal-Wallis** (tipos; biomas) | a biomassa difere entre tipos de campo / biomas? | **sítio** | não paramétrico, com o sítio como réplica (evita pseudo-replicação) |
| 12 | **Mann-Whitney** savana × campo rupestre | os dois tipos do Cerrado diferem? | sítio | caso de dois grupos do Kruskal |
| 13 | **Sensibilidade de 50 / 150 / 300 km** | a conclusão depende do tamanho do grupo? | — | o semivariograma não mostrou alcance claro |

**Leitura decidida antes:** "demonstra ganho" = razão < 1 com IC inteiro abaixo de 1, maioria dos grupos melhor e Spearman do ganho > 0. "Não distinguível" = IC cruza 1. "Pior" = IC inteiro acima de 1.

## 4. Resultados: Cerrado, análise principal (14 pixel-mês, **5 grupos**), grupos de 150 km
Nulo N0: fator típico **1,89**, quantidade 0,08, alocação 0,37.

| modelo | fator típico | razão vs N0 [IC 95%] | Pontius quant. / aloc. | grupos melhores | Wilcoxon p | Spearman ganho | entre / dentro | leitura |
|---|---|---|---|---|---|---|---|---|
| N1 mediana bioma × tipo | 1,89 | 1,00 [0,99–1,00] | 0,09 / 0,35 | 2/5 | 0,63 | 0,56 | — | **igual ao nulo** |
| E0 Eliana fiel | 20,15 | 10,65 [7,2–14,9] | **2,90 / 0,00** | 0/5 | 0,06 | 0,38 | 0,90 / −0,03 | **pior: erro 100% de nível** |
| E1 Eliana + intercepto por bioma | 2,22 | 1,17 [1,03–1,65] | 0,05 / **0,65** | 0/5 | 0,06 | 0,32 | 0,80 / −0,03 | **pior: acerta o nível, erra a posição** |
| E2 + intercepto por tipo | 2,21 | 1,17 [1,01–1,73] | 0,02 / 0,64 | 1/5 | 0,13 | 0,32 | 0,80 / −0,03 | pior |
| E3 4 coeficientes Brasil | 2,63 | 1,39 [1,23–2,12] | 0,01 / 0,81 | 0/5 | 0,06 | −0,53 | −0,70 / 0,25 | pior |
| H1 híbrido sazonal | 2,45 | 1,29 [0,98–1,84] | 0,37 / 0,40 | 2/5 | 0,31 | −0,09 | 0,10 / 0,14 | não distinguível (tendendo a pior) |
| F1 mediana + fogo | 2,04 | 1,08 [1,00–1,47] | 0,12 / 0,41 | 1/5 | 0,19 | −0,29 | −0,60 / −0,84 | não distinguível |
| F2 Eliana + bioma + fogo | 2,04 | 1,08 [0,87–1,89] | 0,01 / 0,52 | 3/5 | 0,81 | 0,35 | 0,70 / 0,21 | não distinguível |

Na sensibilidade com savana (42 pixel-mês, 8 grupos; N0 = 1,72), o quadro se repete. E0, E1, E2, E3 e H1 ficam **piores** (IC acima de 1); F1 [1,01–1,26] e F2 [0,95–1,65] ficam no limite, e N1 [1,00–1,15] fica igual. Com grupos de 50 km e de 300 km, as conclusões **não mudam** (tabela em `validacao_v2_metricas.csv`).

## 5. Piso de erro e tipos de campo

| referência | fator típico |
|---|---|
| réplicas no mesmo sítio, ano e mês (540 medições, 101 conjuntos) | **1,44** (Cerrado 1,45; Pampa 1,30; Pantanal 1,62) |
| mesmo sítio e mês, anos diferentes | 1,53 |
| nulo N0 no Cerrado | 1,72 a 1,89 |

| teste (sítio = unidade) | resultado |
|---|---|
| Kruskal-Wallis entre biomas (5 biomas, 50 sítios) | H = 17,2, **p = 0,002**: os biomas diferem |
| Kruskal-Wallis entre tipos gsyn no Cerrado (31 sítios) | H = 0,68, **p = 0,41**: não diferem |
| Mann-Whitney savana × campo rupestre | p = 0,42; razão das medianas 0,84 |

## 6. Conclusões
1. **O erro da equação da Eliana é de nível, não de padrão.** Pontius mostra que 100% do erro do E0 é de quantidade (alocação = 0): ela subestima todos os pontos do Cerrado, sem exceção. É o diagnóstico mais limpo que tínhamos: o problema é de calibração.
2. **Corrigir o nível não basta, porque o padrão espectral da equação acrescenta erro de posição.** Quando o E1 tira o viés, a alocação sobe de 0,37 (nulo) para 0,65. A variação de reflectância dentro do Cerrado espalha os valores mais do que os explica. Com IC acima de 1, o E1 é **pior** que a mediana do bioma, não só "não melhor".
3. **A "ordenação" da equação é entre regiões, não dentro delas.** Spearman entre grupos de 0,80 a 0,90, contra cerca de 0 dentro dos grupos. Para um mapa de 30 m, o que importa é o "dentro", e ali a equação não ajuda. Isso confirma a pseudo-replicação apontada na revisão.
4. **Tipos de campo do gsyn não separam biomassa no Cerrado** (Kruskal p = 0,41). Entre biomas, sim (p = 0,002). Por isso o N1 empata com o N0. O gsyn é útil para estratificar o mapa e para orientar a amostragem, não para prever.
5. **Fogo como covariável: sem efeito demonstrado.** F1 e F2 ficam no limite do nulo, com grupos divididos.
6. **Ainda há espaço para melhorar.** O nulo (1,72–1,89) está 20–30% acima do piso de réplicas (1,44). Um preditor bom teria onde ganhar, mas nenhum dos testados ganhou.
7. **O tamanho do grupo não muda nada** (50, 150 ou 300 km). A conclusão é robusta a essa escolha.
8. **Limite do teste:** só o Cerrado tem grupos suficientes (5 a 8). Pampa, Pantanal, Mata Atlântica e Amazônia têm 1 ou 2 grupos e **não são testáveis**. Com 5 grupos, o menor p possível no Wilcoxon é 0,0625, então nenhum ganho pequeno seria detectável.

**Em uma frase:** com os pontos atuais, a melhor camada honesta é a mediana observada por bioma. A equação da Eliana erra o nível fora do Pampa, e o seu padrão espectral não melhora a posição dentro do Cerrado. O que destrava isso é **mais sítios independentes**, de preferência nos biomas e tipos sem grupos.

## 7. Implicações para o produto (sem decidir por você)
- Se a camada for a mediana por bioma, o estoque total de carbono pede **média aritmética** (ou mediana × fator de retransformação), não só a mediana. A revisão estimou uma diferença de +20 a +36%.
- No relatório do mapa, ponderar o erro pela área de cada bioma × tipo e marcar as regiões sem sítio próximo.
