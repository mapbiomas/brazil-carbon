# PROPOSTA de pré-registro v3 (não vigente)
Rascunho de 08/12/2026, gerado na revisão independente (`REVISAO_METODO_VALIDACAO.md`). **Só vale se o usuário aprovar e registrar ANTES de olhar os dados novos.** A v1 e a v2, com os resultados já reportados, ficam como estão.

## Por que mudar
| problema na v2 | evidência (exploratória) | mudança |
|---|---|---|
| 2 grupos do Pampa pesam 56% das unidades | `14_composicao_principal.csv` | métrica principal ponderada por grupo |
| nulo (mediana) incoerente com a métrica (RMSE) | média do ln, mediana e pooling ficam entre 1,80 e 1,86 | nulo = média do ln com pooling parcial; a mediana vira sensibilidade |
| "alocação" de Pontius sem sentido espacial em pontos | E1: 89% do MSD é falta de correlação | Kobayashi–Salam no lugar da alocação |
| E0 testado no próprio dado de calibração (Bagé) | Bagé ×1,63 contra resto do Pampa ×2,07 | E0 avaliado sem Bagé |
| garantia desigual dos dados de campo | E0: 6,3 (todos), 4,9 (sem Fidelis), 2,7 (só verdes) | sensibilidades de garantia pré-declaradas |
| escolher o "melhor" entre muitos modelos no mesmo LOGO | viés de seleção (Varma & Simon 2006; Cawley & Talbot 2010) | LOGO aninhado + conjunto de teste travado |
| efeito de fonte além da distância | dependência a < 10 km, quase sempre na mesma fonte | deixa-uma-fonte como sensibilidade obrigatória |
| poder não declarado | só detecta ganho ≥ 15–20% | declarar antes |

## Protocolo
1. **Dados travados.** Todo grupo novo, de pedidos aos autores ou de novas buscas, entra num **conjunto de teste travado** que ninguém olha até os modelos estarem congelados. O congelamento vale com data e hash do script. O travado é avaliado **uma vez**.
2. **Unidade.** Pixel-mês; valor = ln(média aritmética das réplicas em kg MS/ha, biomassa aérea herbácea em pé, ou seja, forragem disponível). A mediana entra como sensibilidade.
3. **Escada fixa:**
   - (0) nulo NH = média do ln por bioma com pooling parcial;
   - (1) E0 fiel;
   - (2) global: a + β·E0 e E3, com o ridge com λ aninhado como variante;
   - (3) grassyn UFRGS: intercepto por tipo com pooling parcial + β·E0 dentro do tipo.
   - Nenhum modelo novo entra depois de ver dados.
4. **Validação.**
   - Dobra externa: LOGO por grupo de 150 km (principal), por fonte, e por grupo de 50 km.
   - Dobra interna: LOGO no treino para tudo que é escolhido (λ, pooling).
   - O E0 não tem escolhas, então só passa pela dobra externa, sem Bagé.
5. **Métricas.**
   - Principal: fator típico ponderado por grupo; razão vs NH e vs degrau anterior; IC 95% por bootstrap de grupos; permutação exata de sinais sobre o ΔMSE por grupo.
   - Secundárias: fator por unidade, skill score, viés com sinal (previsto − observado), Kobayashi–Salam, e t/ha com Baskerville ou Duan.
6. **Leitura.** "Ganho demonstrado" = razão < 1 com IC por grupo inteiro abaixo de 1 **e** permutação p < 0,05 **e** maioria dos grupos melhor, tanto no LOGO de 150 km quanto no deixa-uma-fonte.
   - Declarar antes: com cerca de 12 grupos, o poder só é bom para ganhos ≥ 15–20%.
   - O degrau 3 só é testado nos tipos com ≥ 5 grupos.
7. **Sensibilidades pré-declaradas:** só unidades verdes (garantia); sem Fidelis; coordenada com confiança alta ou média; + savana; + vizinhos (sempre à parte).
8. **Produto.** O estoque usa a **média aritmética em t MS/ha**, ou ln com Baskerville/Duan, por estrato, e depois t C/ha = 0,47 × t MS/ha. O mapa traz a **área de aplicabilidade**: pixels fora da faixa espectral e de estrato do treino ficam marcados. O erro do LOGO **não** é declarado como acurácia do mapa (Wadoux et al. 2021); essa só com amostra probabilística.
