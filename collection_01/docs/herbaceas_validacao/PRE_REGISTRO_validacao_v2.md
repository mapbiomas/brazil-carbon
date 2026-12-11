# Pré-registro: protocolo de validação v2 (08/12/2026, registrado ANTES de rodar)

Motivação: a revisão do material GEA (`00_reuniao_0912/LICOES_ESTATISTICA.md`) mostrou fragilidades na v1.
- O Spearman fora da amostra tem um artefato: o nulo dá cerca de −0,5.
- Há pseudo-replicação: a ordenação aparece entre regiões, não dentro delas.
- Há poucos grupos para o poder estatístico necessário.
- O nulo variou entre os scripts (média e mediana).
- A distância de 150 km não foi medida.

O critério v1 (PRE_REGISTRO_fase2_3.md) continua valendo e é reportado como estava. A v2 **acrescenta** métricas e testes; não reescreve a decisão anterior.

## Unidade, nulo e escala
- Unidade: pixel-mês (mediana por sítio × ano × mês). O que é independente é o **grupo espacial**.
- Nulo único: **N0 = mediana do ln por bioma**, no treino. Todas as métricas são em ln, **sem fator de Duan** (o Duan só entra no produto de estoque).
- Validação deixando um grupo de fora. Distância principal: **150 km**. Sensibilidade com 50 e 300 km (single linkage nas coordenadas dos sítios).

## Candidatos (os mesmos já testados; nenhum novo)
N0, N1 (mediana bioma × tipo gsyn), E0 (Eliana fiel, Landsat), E1 (Eliana + intercepto por bioma), E2 (+ intercepto bioma × tipo), E3 (4 coeficientes), H1 (nível bioma × tipo × razão sazonal da Eliana), F1 (N0 + β·ln(1 + anos sem fogo)), F2 (Eliana + bioma + fogo).

## Métricas e testes (o que cada um responde)
1. **Erro de nível e de posição (Pontius).** Para uma variável contínua, o Kappa não se aplica: é para mapas categóricos, e o próprio Pontius (Pontius & Millones 2011, "Death to Kappa") recomenda trocá-lo por discordância de quantidade e de alocação. Para contínuas (Pontius, Thontteh & Chen 2008), o erro médio absoluto se decompõe em **quantidade = |erro médio|** e **alocação = MAE − |erro médio|**.
   - Quantidade = o modelo erra o nível.
   - Alocação = o modelo acerta o nível, mas põe o valor no lugar errado.
   - Também é reportado o fator típico = exp(RMSE).
2. **Ganho sobre o nulo, grupo a grupo.** Em cada grupo, Δ = erro quadrático médio(modelo) − erro quadrático médio(N0).
   - Contagem de grupos em que o modelo é melhor.
   - **Teste dos sinais** e **Wilcoxon de postos sinalizados** (pareado por grupo, bicaudal, exato).
3. **IC 95% por bootstrap de grupos** (2000 reamostragens dos grupos) da razão fator típico(modelo) / fator típico(N0).
4. **Ordenação sem o artefato.**
   - (a) **Spearman do ganho:** correlação entre (previsão do modelo − previsão do N0) e (observado − previsão do N0), na mesma dobra. O N0 vale 0 por construção.
   - (b) Spearman **entre** grupos: medianas por grupo, observado × previsto.
   - (c) Spearman **dentro** dos grupos: média ponderada nos grupos com ≥ 3 unidades.
5. **Piso de erro** (falta de ajuste × erro puro, GEA 4A), nas 599 medições:
   - fator típico entre réplicas do mesmo sítio × ano × mês;
   - entre anos, no mesmo sítio e mês.
   Nenhum modelo pode errar menos que esse piso.
6. **Tipos de campo.** Kruskal-Wallis da mediana do ln por **sítio** entre tipos gsyn no Cerrado, e Mann-Whitney entre savana e campo rupestre. Também Kruskal-Wallis entre biomas, como referência.

## Leitura (decidida antes)
- Um modelo "demonstra ganho" só se, nos biomas com ≥ 3 grupos: razão < 1 com IC 95% inteiro abaixo de 1, maioria dos grupos melhor, e Spearman do ganho > 0.
- Razão < 1 com IC que cruza 1 = "**não distinguível** do nulo" (não é "pior").
- Razão > 1 com IC inteiro acima de 1 = "pior que o nulo".
- Se o N0 estiver a ≤ 15% do piso de erro, declarar "sem margem para ganho com os dados atuais".
