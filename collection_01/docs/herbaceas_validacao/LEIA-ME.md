# Exercício paralelo: recalibração da equação da Eliana (herbáceas)

Começou em 08/12/2026. Fica separado do carboncal_2-0 até a gente levar ao grupo. **Nada daqui vai para o GitHub.**

## Pergunta
A equação de Fonseca (Eliana) pode virar a versão nova do MapBiomas Carbono para herbáceas? O teste usa a equação como ela foi feita (composto mensal, sem teto), com o intercepto recalibrado por bioma e por tipo de campo.

## Critério de sucesso (pré-registrado, não mexer depois de ver os números)
Na validação que deixa um grupo de 150 km de fora, por pixel-mês, a versão nova precisa:
- ter fator típico de erro, exp(RMSE ln), **menor que o nulo** (média do bioma);
- ter Spearman > 0 dentro do bioma.

Se não passar, a versão honesta é a média por bioma × tipo de campo (N1).

## Pastas
| pasta | o que tem |
|---|---|
| 00_reuniao_0912/ | resumo e figura para a reunião com a Eliana (09/12) |
| 01_dados/restrito/ | avaliação de Aline/Manuela, base ISM, pontos (dados.js), pontos para subir no GEE |
| 02_codigo/01_funil_e_barra.py | funil de filtros e barra a superar (nulo, v0_2, v0_1) |
| 02_codigo/02_base_cerrado_ism.py | limpeza da base Cerrado_29_Sept_2026-ISM, efeito do tipo de vegetação |
| 02_codigo/gee/01_extrair_mensal_pontos.js | extração mensal no GEE como no original, com pureza 3×3 e rótulo gsyn |
| 02_codigo/03_recalibrar.py | ajusta E0/E1/E2 contra N0/N1 com o critério acima (testado com dados sintéticos) |
| 03_saidas/ | tabelas geradas |
| dados_externos/ | onde guardar o shapefile gsyn e o Zimbres (não estão aqui, ver abaixo) |

## Bases externas
- **gsyn (Eduardo Vélez)**:
  - "20220601_gsyn_major_grassy_ecosystems" (.shp, .dbf, .shx, .prj), na pasta do Drive que ele mandou em 03/12.
  - Polígonos da distribuição original dos ecossistemas campestres, a partir do mapa de vegetação do IBGE 1:250.000 reclassificado por especialistas de cada bioma.
  - Usar o rótulo **grassyn** para as classes do paper.
  - O download direto do Drive foi bloqueado no ambiente do Claude. Suba o shapefile como asset no GEE e coloque o ID em `GSYN` no script 01.
- **Zimbres et al. 2021 (Ottmar)**:
  - Asset `projects/ee-ipam/assets/MAPBIOMAS/CARBON/FIELDDATA/261204_Zimbres_etal_2021`, 13 pontos.
  - Os estoques estão em biomassa (não carbono). Mas é biomassa **lenhosa**: todo campo limpo vale 0 t/ha e o ano é "1995" em todos.
  - Não entra na regressão herbácea. Serve como rótulo campo limpo × campo sujo para conferir o gsyn.
- **Cerrado_29_Sept_2026-ISM**:
  - 197 medições aproveitáveis, mas 193 já estão na base de 599, então não é validação independente.
  - 102 linhas "Newberry Updated" têm o valor constante 1,02 kg/m², que parece imputado. 3 linhas do IBGE estão com latitude −5,85.
  - Serve para o efeito do tipo: campo úmido ×1,6 em relação ao campo sujo.

## Passos
1. [ ] Subir `01_dados/restrito/pontos_gee_86.csv` e o shapefile gsyn como assets no GEE.
2. [ ] Conferir no script 01 o ID do fogo mensal do MapBiomas e o nome exato da coluna grassyn.
3. [ ] Rodar o script 01 e olhar primeiro Bagé: a reprodução precisa subir de out→mar (campo 0,6 → 3,0 t/ha).
4. [ ] Exportar `extracao_mensal_86.csv` para `01_dados/restrito/` e rodar `02_codigo/03_recalibrar.py`.
5. [ ] Levar ao grupo: resultado principal mais as duas sensibilidades (pureza com savana; ±1 mês).

## Lembretes
- O corte de 3 t/ha foi introduzido na nossa réplica, não no código da Eliana (errata no PR #5).

## Alertas de qualidade nos dados Fogo FAPESP (vindos da sessão na nuvem session_01MqG9uqkGC2i16wpQ2qiA4K, 08/12/2026). Conferir antes de fechar resultados
- Itirapina 2014 (CER-023 a 030): bio de 6 a 21,8 t/ha, bem acima de viva + morta (CER-025: bio 21,8, viva 7,0, morta 6,8). A coluna bio pode incluir outro componente.
- Itirapina 2016 (CER-031 a 036): viva > bio.
- Valores duplicados exatos: CER-056 = CER-059 (Serra das Araras) e CER-048 = CER-053.
- Muitos pontos usam a coordenada do sítio, como Tombador (−13.58333, −47.75). Barbosa14 tem a obs "latlon_trocadas".
- Serra das Araras vem convertida de g/m² ("serap_g_m2").
