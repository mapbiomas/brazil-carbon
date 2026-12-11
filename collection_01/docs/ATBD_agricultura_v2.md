# Trecho para o ATBD: carbono na agricultura (v2, só biomassa acima do solo)

Rascunho para revisão da equipe da Embrapa. Substitui a linha da agricultura na tabela de insumos do
`ATBD_INTEGRACAO.md` quando a integração passar a usar a v2.

**Asset:** `projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v2`
(13 bandas `b2013`–`b2025`, float32, t C/ha, grade da Coleção 11).
**Código:** `02_codigo/agri_03a_tabela_municipal_v2.py` (tabela por município) e `02_codigo/agri_03b_export_agricultura_v2_agb.py` (mapa).

## Texto

O estoque de carbono das áreas agrícolas representa apenas a biomassa viva acima do solo (AGB), coerente com os
demais temas do mapa. O valor de cada pixel depende da classe de cobertura da Coleção 11 no ano e, para cana-de-açúcar
e silvicultura, do município (malha municipal do IBGE de 2025).

**Cana-de-açúcar (classe 20).** Usamos o estoque por município de Hernandes et al. (2026), obtido do fator de
conversão (CF_SUG) aplicado à produtividade média da Produção Agrícola Municipal (PAM/IBGE). Esse estoque soma
parte aérea, raízes, rizomas e palhada (13,0 Mg C/ha na média do artigo, equação 1). Para manter o mesmo fator de
conversão biomassa → carbono do restante do mapa (0,47), a parte aérea foi recalculada com as massas secas de colmo,
folha seca e ponteiro das Tabelas 1 e 2 do artigo (25,8 + 7,7 + 3,9 t/ha), o fator 0,47 e o fator 0,5 de média no
ciclo: 8,79 Mg C/ha, ou 67,6% do total. O mapa usa 0,676 × o estoque municipal, constante no período. (Com os teores
de carbono medidos no artigo, de 44,96% a 46,67%, a fração seria 0,654.)

**Fator de carbono.** Toda a agricultura usa 0,47 t C por t de biomassa seca, inclusive no Pampa.

**Silvicultura (classe 9).** Usamos o estoque por município de Batista et al. (2025), calculado pelo Tier 1 do
IPCC (2019): biomassa aérea por espécie (Tabela 4.8) e razão raiz:parte aérea por clima (Tabela 4.4), ponderadas
pela proporção das zonas climáticas no município e das espécies na PEVS/IBGE, com fração de carbono 0,47 e fator
0,5 de média no ciclo. Reproduzimos o cálculo do Apêndice A para cada município e retiramos o termo (1 + R:S),
o que dá uma fração de parte aérea entre 0,75 e 0,85 (mediana 0,78). Essa fração foi aplicada aos estoques de 2013
e 2022. Entre esses anos, o valor é interpolado linearmente; de 2023 a 2025, repete-se o de 2022.

**Lavouras temporárias (classes 39, 40, 41 e 62).** 4,7 t C/ha, o valor padrão do IPCC (2019, Vol. 4, Cap. 5,
Tabela 5.9) para lavoura anual um ano após a conversão (10 t de matéria seca × 0,47). O capítulo considera apenas
a biomassa acima do solo nesse cálculo.

**Lavouras perenes (classes 35, 46, 47 e 48).** 23,85 t C/ha, a média do estoque médio no ciclo (Lmean) de
sistemas perenes tropicais do IPCC (2019, Tabelas 5.1 e 5.3): 23,7 (alley cropping) e 24,0 (perenes sombreadas).
Esses valores já são de biomassa acima do solo. A versão anterior (30 t C/ha) incluía a raiz.

**Municípios sem valor.** Recebem a média dos municípios da mesma UF. Na cana, isso vale para os 1.932 municípios
sem produção na PAM, como em Hernandes et al. (2026). O Distrito Federal, sem nenhum município com valor, recebe
a média nacional. Na silvicultura, 4 municípios recebem a média da UF. Pixels agrícolas fora da malha municipal
(costa e bordas) recebem a média nacional.

| Classe | 2013 | 2022 | Fonte |
|---|---|---|---|
| Temporárias | 4,7 | 4,7 | IPCC 2019, Tab. 5.9 |
| Perenes | 23,85 | 23,85 | IPCC 2019, Tab. 5.1/5.3 |
| Cana (média dos municípios) | 4,49 | 4,49 | Hernandes et al. 2026 × 0,676 |
| Silvicultura (média dos municípios) | 22,6 | 23,2 | Batista et al. 2025 × fração AGB |

**Diferença em relação à v1.** A v1 usava os mesmos valores de cana e silvicultura com raiz (e palhada, na cana)
e perenes com 30 t C/ha. A v2 reduz cana em cerca de 32%, silvicultura em cerca de 22% e perenes em 20%; as
temporárias não mudam.

## Referências

- Batista et al. (2025). BRLUC 2.1. Apêndice A: REDAPE, doi:10.48432/SGA5UL.
- Hernandes et al. (2026). Estoques de carbono da biomassa de cana-de-açúcar por município.
- IPCC (2019). 2019 Refinement to the 2006 IPCC Guidelines, Vol. 4, Cap. 4 (Forest Land) e Cap. 5 (Cropland).
