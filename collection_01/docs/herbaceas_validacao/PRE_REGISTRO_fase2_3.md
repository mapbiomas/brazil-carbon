# Pré-registro — fases 2 e 3 (registrado em 08/12/2026, ANTES de ver resultados de E3/E4)

## Unidade e validação (iguais à fase 1)
- Pixel-mês: mediana por sítio × ano × mês; só medições com cena no mês exato (janela = 0).
- Validação deixando um grupo de 150 km de fora (single linkage).
- Métricas: fator típico = exp(RMSE ln); viés ln; Spearman dentro do bioma.

## Critério (não muda depois de ver os números)
Um candidato só substitui o nulo se, na validação por grupo, tiver:
1. fator típico **menor** que o nulo correspondente (N0 para E1/E3; N1 para E2/E4), no conjunto e em cada bioma com ≥ 3 grupos;
2. Spearman > 0 dentro de cada bioma com ≥ 3 grupos.
Biomas com < 3 grupos de 150 km não têm teste válido: o resultado é reportado como "não testável", e não como aprovado.
Se nenhum candidato passar, a camada honesta é N1 (média bioma × tipo de campo).

## Candidatos
| id | forma | parâmetros livres |
|---|---|---|
| E0 | Eliana original, sem teto | nenhum |
| E1 | espectral fixo + intercepto por bioma (+ Duan) | 1 por bioma |
| E2 | espectral fixo + intercepto por bioma × gsyn | 1 por célula (com fallback para o bioma) |
| **E3** | ln B = a + b·red + c·swir1 + d·swir2, os **4 coeficientes** ajustados com o Brasil inteiro (+ Duan) | 4 |
| **E4** | coeficientes espectrais do E3 comuns + intercepto por tipo gsyn agrupado | 3 + 1 por tipo |
| E5 (só se E4 passar) | coeficientes espectrais por tipo gsyn agrupado | 4 por tipo |
| N0 / N1 | nulos | — |

## Regras contra sobreajuste
- Agrupar os tipos gsyn antes de ver o resultado: um tipo só tem parâmetro próprio se tiver ≥ 3 grupos de 150 km e ≥ 10 pixel-mês. Os demais vão para "outros campos" do bioma.
- E5 só é avaliado se E4 passar no critério.
- Sensibilidades (reportadas, mas não decidem): pureza incluindo savana (classe 4); janela ±1 mês; mês apenas exato pelo texto de `metodo`.

## Escopo da camada "fiel"
- Biomassa (Fonseca): por cena, depois média do mês, sem teto, mascarada nas classes campestres do MapBiomas (no Pampa original: 12 e 50, col. 10.1).
- A ANPP de Monteith (εCA mensal calibrado no Pampa) é um componente separado. Ela não entra na recalibração de biomassa sem uma decisão explícita.

## Adendo (08/12/2026, registrado ANTES de olhar): E0 contra biomassa VIVA
Hipótese: a equação da Eliana foi calibrada com forragem disponível (verde, pastejada). Pode medir a fração viva, e não o total em pé (viva + morta).
- Teste: E0-HLS (Roy) e E0-Landsat contra `viva` (t/ha) do dados.js, na mesma unidade pixel-mês (mediana por sítio × ano × mês), só unidades com `viva` preenchida.
- Nulo: mediana do bioma da `viva`, com a mesma validação por grupo de 150 km.
- O critério é o mesmo: fator típico < nulo e Spearman > 0. Isto é só diagnóstico. Não muda o produto sem uma decisão do usuário.

## Escada de testes (registrada em 08/12/2026, ANTES de rodar os degraus 2 e 3)
Objetivo: mapear as herbáceas nativas do Brasil. Cada degrau só é tentado se o anterior for insuficiente pelo critério. O relato segue esta ordem.
- **Degrau 1 (feito, insuficiente):** E0 (Eliana fiel), E1 (intercepto por bioma), E3 (4 coeficientes Brasil).
- **Degrau 2, tipos de campo (grasssyn, Vélez):**
  - N1: mediana bioma × tipo, que é o nulo do degrau.
  - E2: espectral da Eliana fixo + intercepto por bioma × tipo.
  - H1, híbrido: nível = mediana bioma × tipo (treino); sazonalidade = bio_eliana(mês) / média dos meses do ano no pixel. Previsão = nível × razão sazonal.
  - Critério: fator típico < N0 (mediana do bioma) e Spearman > 0 no Cerrado (único bioma com ≥ 3 grupos). H1 e E2 também são comparados com N1.
  - Tipo do sítio = moda do grasssyn das medições do sítio.
- **Degrau 3 (só se o 2 for insuficiente):** fogo como covariável, usando apenas uma variável que exista como **mapa** do Brasil (MapBiomas Fogo: anos desde a última queima no pixel). O tsf de campo não entra. A forma será registrada antes de rodar.
- **Degrau 4:** outra ideia, se surgir; também registrada antes.
- Reflectância usada nos testes: Landsat original (cobre 1985+, inclui Bagé). A ponte já mostrou HLS+Roy ≈ Landsat (razão 0,97), então o mapa final usa HLS+Roy, conforme decidido.

### Degrau 3, forma registrada (08/12/2026, antes de extrair e de ver resultados)
- Covariável de mapa: `anos_sem_fogo` = ano da coleta − último ano com queima no pixel ESTRITAMENTE ANTES do ano da coleta. Fonte: MapBiomas Fogo col. 5.1, `mapbiomas_fire_collection51_annual_burned_v1` (bandas burned_area_1985…2025), pixel de 30 m.
  - Se o pixel nunca queimou desde 1985: anos_sem_fogo = ano − 1984, com `censurado = 1` (sinalizado).
  - Entra como x = ln(1 + anos_sem_fogo).
- F1: mediana do bioma (nível) + β·(x − x̄_bioma). β é comum a todos os biomas e ajustado no treino (regressão do resíduo ln_campo − mediana do bioma contra x).
- F2: Eliana fiel + intercepto por bioma + β·x, com β e os interceptos ajustados no treino (mínimos quadrados) e Duan.
- Mesma unidade, filtros e validação deixando um grupo de 150 km de fora. Critério: fator típico < N0 e Spearman > 0 no Cerrado.
- Sensibilidade: excluir as unidades censuradas.
