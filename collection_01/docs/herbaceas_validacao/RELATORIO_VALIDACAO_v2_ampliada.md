# Validação v2 com a base ampliada (deep research + downloads do usuário + Wayback)

Atualizado em 08/12/2026, com 2 rodadas de busca, os PDFs e dados baixados pelo usuário (LBA LC-07/LC-19, Koproski, Sousa, Palácio, Menezes, Garbin, Diniz, Pott, Leite) e 4 PDFs do LUME recuperados no Wayback (Santo 2023, Irigoyen 2024, Pinto 2011, Silveira 2026).
**Conferência (08/12):** os números batem com `03_saidas/validacao_v2_ampliada_metricas.csv`.

Correção feita: em Roraima (Araújo Neto 1994), cada unidade era a mediana de 7 tratamentos, incluindo parcelas queimadas e roçadas. Agora fica só o controle, sem fogo nem roçada, porque um pixel de 30 m não representa um tratamento aplicado em parcela pequena.

Ressalvas que permanecem:
- **Encruzilhada (Irigoyen):** o ano das coletas de fev/mar é incerto (2020, segundo o texto), e metade dos valores foi lida de figura.
- **Taim:** as medições de set–out/2019 foram feitas em gaiola de exclusão, mas com o gado fora da área.

O protocolo é idêntico ao de PRE_REGISTRO_validacao_v2.md: pixel-mês, leave-one-group-out com grupos de 150 km, fator típico, decomposição de Pontius e bootstrap de grupos.
Scripts: `11_juntar_candidatos.py`, `12a_preparar_ampliada.py`, `gee/01c --pontos pontos_gee_cand.csv`, `gee/01e cand`, `gee/01f cand`, `10_validacao_v2.py ampliada`. Saídas: `03_saidas/validacao_v2_ampliada_*.csv`. As exclusões documentadas estão em `01_dados/candidatos/_EXCLUIR_FONTES.csv`.

## 1. Funil: dos candidatos ao teste

| Etapa | Quantidade |
|---|---|
| Medições candidatas | 538 |
| Usáveis (coordenada, ano e biomassa; sem duplicata nem exclusão) | 386 |
| Com **mês** e ano ≥ 1985, depois da limpeza | 178 pixel-mês em 82 sítios |
| No teste principal (cena no mês exato, pixel de campo puro no MapBiomas, sem úmidos) | **28 novas**: Pampa 23, Amazônia 3, Pantanal 2 |

**O gargalo não é achar artigos, é a medição cair num pixel de campo.**
- **Caatinga:** 33 unidades novas, nenhuma em pixel de campo. São medições de estrato herbáceo sob caatinga arbórea e só entram quando se aceita a classe savana (4).
- **Cerrado:** as 6 unidades novas também caem fora.
- **Pampa:** é onde a base mais cresceu. Pinto 2011 e Irigoyen 2024 entraram com séries mensais.

Somando a base antiga e as novas, o teste principal ficou com **51 pixel-mês em 12 grupos**. Antes eram 23 pixel-mês em 7 grupos.

## 2. Resultado (filtro principal, grupos de 150 km)

| Modelo | Fator típico | Razão vs mediana do bioma [IC95] | Viés (ln) |
|---|---|---|---|
| N0 mediana do bioma | **1,77** | 1,00 | +0,05 |
| F1 mediana + fogo | 1,81 | 1,02 [0,99–1,09] | +0,06 |
| E3 4 coeficientes Brasil | 2,11 | 1,19 [1,04–1,43] | −0,05 |
| E1 Eliana + intercepto bioma | 2,53 | 1,43 [1,19–2,07] | +0,01 |
| E0 Eliana fiel | 6,12 | 3,45 [1,74–8,49] | +1,18 |

**Pampa** (31 pixel-mês, 3 grupos):

| Modelo | Fator típico | Razão vs mediana [IC95] |
|---|---|---|
| N0 mediana do bioma | 1,59 | 1,00 |
| E3 4 coeficientes | 1,88 | 1,18 [1,05–2,21] |
| E0 Eliana fiel | 1,96 | 1,23 [1,05–2,79] |

- A equação fiel superestima cerca de 43% no Pampa (viés +0,36 ln). Com grupos de 150 km ela fica levemente pior que a mediana, mas **isso não é robusto**. Com grupos de 50 km (5 grupos no Pampa), o IC inclui 1: 1,19 [0,94–1,67]. A leitura honesta é "empatada com a mediana, com viés positivo".
- **Cerrado** (14 pixel-mês): nada mudou. A equação fiel erra 20×, e a recalibração fica empatada ou pior que a mediana.
- **Sensibilidades:**
  - Com campos úmidos e várzea (61 pixel-mês): nada supera a mediana com IC que exclua 1.
  - Com savana incluída (92 pixel-mês, 16 grupos): a mediana tem fator 1,67; a ordem é a mesma, e todos os modelos espectrais ficam pior que a mediana.
  - Com grupos de 300 km, o modelo de 4 coeficientes aparece com razão 0,90 [0,87–1,40] da mediana. Isso não é evidência de ganho, por dois motivos:
    - o IC inclui 1;
    - a 300 km o Pampa vira um grupo só, e ao deixá-lo de fora a "mediana do bioma" passa a ser a mediana nacional.

## 3. Conclusão

1. A base ampliada **confirma** a conclusão anterior, agora com o dobro de unidades no teste. **Nenhum modelo espectral supera a mediana do bioma**, nem no Pampa.
2. A equação da Eliana acerta a ordem de grandeza no Pampa (erro típico ~2×) e erra o nível fora dele: no Cerrado, cerca de 20×.
3. Recalibrar (E1/E3) corrige o nível, mas não traz informação além da mediana. A variação entre sítios é capturada; a variação dentro do sítio (sazonal) não é.
4. O próximo dado que muda o quadro não é mais um artigo publicado. É **dado por parcela, com coordenada precisa em pixel de campo e mês de coleta**, que só existe sob pedido aos autores (ver tabela de ajuda).

## 4. Pendências

- **Decisões do usuário:** os campos úmidos (14–31 t/ha) e a várzea do LC-07 entram na classe? Hoje entram só na sensibilidade.
- **Pontos sem mês** (médias de estação ou de ano, ou anteriores a 1985) não entram no teste pixel-mês. Poderiam entrar num teste anual, que não está no pré-registro.
- **Pedidos de dados por parcela que mudariam o teste:**
  - Bremm/UFRGS: Santo 2023 e Irigoyen 2024, com Tavares (litoral), Alegrete e São Francisco de Paula.
  - PELD Campos Sulinos (Ferreira 2020): Alegrete, Aratinga e Aparados.
  - Leite 2022: 50 parcelas com GPS no Cerrado.
  - Menezes 2020: datas das coletas no Catimbau.

## Atualização 08/12: downloads extras + países vizinhos (sensibilidade)

**Novos dados:**
- **Brasil:** Rodrigues 2018 (PE Vila Velha) com 3 linhas em mar, jun e out/2016; 1 unidade passa no filtro. Barbosa 2012 (RR) e Nunes 2026 (Serra Fina) não têm mês. VCS 2465, PMIF Rio Negro, Guimarães 2023, Ximenes 2019, Santos 2019, Barni 2016 e Fearnside 2002 não renderam nenhuma linha.
- **Vizinhos:**
  - Kurtz 2016 (INTA Corrientes, AR): 6 unidades num grupo novo.
  - Orcasberro 2021 e Do Carmo 2021 (EEBR, UY): 5 unidades no grupo do Pampa que já existe.
  - Calabozo (VE): ORNL NPP_CLB e Hernández. Fica fora pela pureza: a coordenada da estação (8.88/-67.32) cai em "mosaico agricultura/pastagem" (classe 21) no MapBiomas VE.
  - FAN 2021 (BO) e Altesor 2005 (UY) também ficam fora pela pureza.

**Mudanças de código:**
- `01f`: ano anterior ao início da coleção de fogo passa a dar `anos_sem_fogo` vazio (antes saía negativo).
- `10_validacao_v2`: F1/F2 usam só as linhas com dado de fogo.

**Calabozo sem filtro de pureza:** decisão do usuário, que considera a classe 21 provável erro de classificação da savana da Estación Biológica. É uma sensibilidade extra, fora do pré-registro.

| filtro (150 km) | n | grupos | N0 | E0 | E3 (razão; IC95) | F1 (razão; IC95) |
|---|---|---|---|---|---|---|
| principal, só BR | 52 | 12 | 1,83 | 6,28 | 1,17 (1,02–1,41) | 1,03 (1,00–1,10) |
| + vizinhos | 63 | 13 | 2,41 | 6,99 | 1,02 (0,78–1,30) | 1,10 (1,01–1,21) |
| + vizinhos incl. savana | 104 | 17 | 2,04 | 7,09 | 1,20 (0,94–1,49) | 0,99 (0,97–1,01) |
| + vizinhos + Calabozo sem pureza | 70 | 14 | 2,78 | 7,82 | 1,11 (0,85–1,34) | 1,10 (1,01–1,20) |

Os números de N0 e E0 são o fator típico de erro (menor é melhor). Os de E3 e F1 são a razão sobre N0, em que abaixo de 1 o modelo é melhor que a mediana do bioma.

**Leitura:**
- A conclusão não muda: nenhum modelo espectral é melhor que a mediana do bioma.
- Com os vizinhos, E3 empata com N0 (razão 1,02), mas o IC cruza 1 e o empate não se sustenta em 50 km (0,98) nem em 300 km (1,05).
- Com Calabozo, E3 piora (1,11).
- O N0 sobe de 1,83 para 2,41, porque o controle de Corrientes é mais variável.
