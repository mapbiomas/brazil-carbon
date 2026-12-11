# Garantia de unidade e compartimento

Gerado por `02_codigo/15_garantia_unidades.py`. O arquivo é regerado a cada rodada.

## O que estamos medindo

| | Definição |
|---|---|
| **O que a equação da Eliana prevê** | Forragem disponível, ou seja, biomassa **aérea** herbácea **em pé**, em **massa seca** (kg MS/ha). Calibrada em campo nativo pastejado de Bagé-RS, com corte direto (Fonseca 2004/2005). |
| **O que comparamos no teste** | Biomassa aérea herbácea em pé, em t MS/ha, convertida para ln(kg MS/ha). A unidade de teste é a mediana por pixel × mês. |
| **O que fica fora** | Raízes e biomassa subterrânea, rebrote em gaiola, taxas de crescimento (ANPP) e valores sem ano e mês. |
| **Carbono** | Só no produto final: **t C/ha = 0.47 × t MS/ha** (fator IPCC, decisão de 08/12). O teste é feito em biomassa, não em carbono. |

Cadeia de unidades: unidade original da fonte → fator conferido → t MS/ha → ln(kg MS/ha), comparada com a saída da equação em kg MS/ha.

## Checagens no teste principal (Brasil)

52 unidades pixel-mês e 109 medições de campo.

| Checagem | Resultado |
|---|---|
| Fator de conversão confere com a unidade original | 109/109 medições |
| Valor dentro de 0.05–30 t MS/ha | 109/109 |
| Viva + morta = total, quando as duas vêm separadas | 97/109 |
| A mediana das medições reproduz o valor da unidade | 63/63 unidades (todos os testes) |
| Alguma medição com raiz | 0 |

### Semáforo de garantia (teste principal)

Uma unidade herda a pior cor entre as suas medições.

| garantia | unidades |
|---|---|
| verde: MS declarada e corte direto | 37 |
| amarelo: MS presumida ou método não descrito | 10 |
| amarelo forte: compartimento ambíguo (soma viva+morta não fecha ou inclui serapilheira) | 5 |

| Fontes em amarelo forte | Medições | Unidades | Motivo |
|---|---|---|---|
| FOGO_FAPESP:Dataset_Fidelis | 12 | 5 | soma viva+morta não fecha com o total |

### Compartimento (teste principal)

| compartimento | medicoes | unidades |
|---|---|---|
| aérea em pé (viva + morta), sem serapilheira | 7 | 7 |
| aérea em pé, serapilheira não informada | 102 | 45 |

### Massa seca e método de corte (teste principal)

| massa_seca | corte | medicoes | unidades |
|---|---|---|---|
| declarada | corte direto | 65 | 37 |
| declarada | não descrito | 4 | 3 |
| presumida | não descrito | 40 | 12 |

### Unidades originais das fontes (teste principal)

| bio_unidade | medicoes | fator |
|---|---|---|
| g/m2 | 2 | 0.01 |
| kg MS/ha | 20 | 0.001 |
| kg/ha | 6 | 0.001 |
| t ha-1 (vivo + morto, sem miscelânea) | 1 | 1.0 |
| t/ha (já convertida na compilação v1) | 80 | 1.0 |

## Pendências

Nenhuma medição com problema de conversão ou de faixa.

Limites desta garantia:
- **Base v1 (dados.js):** essas medições já foram convertidas para t/ha na compilação original, e a unidade original não ficou registrada linha a linha. Aqui só conferimos a faixa e a soma viva + morta; a conversão foi conferida na época, fonte a fonte.
- **Fidelis (Fogo FAPESP):** o total não fecha com viva + morta, e fora de jul/2017 o método não é descrito. O total pode incluir serapilheira ou arbustos. Vale rodar uma sensibilidade sem essa fonte.

Detalhe por medição: `03_saidas/garantia_unidades_medicoes.csv`.

"Serapilheira não informada" quer dizer que a fonte não diz se incluiu a palha solta. O valor continua sendo biomassa aérea em pé, mas pode vir um pouco acima. A tabela do compartimento mostra quantas unidades estão nessa situação.
