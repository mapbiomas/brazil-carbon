# Plano: herbáceas v5 (rascunho de 10/12/2026, sessão da integração)

## Por que uma v5

Duas coisas mudaram depois da v4.

**1. A Eliana confirmou que o produto dela usa a MÉDIA, não o máximo** (10/12, ao usuário).
- O script `carbon_map/Campestre/herbaceas_geral.js` faz `col.select('biomassa_herbaceas').mean()` sobre as cenas da estação de crescimento do bioma.
- O comentário "REDUCER max" e o README estão desatualizados.

**2. A janela de tempo não bate.** O nosso Jong (Bagé) v3 e o Jong (Carbon Data) v4 fazem a média dos 12 meses do ano civil, e a Eliana faz a média só da estação de crescimento do bioma.

Além disso, o `BRASIL_v3/eliana_original_brasil` está quebrado no Pampa: na Campanha, em 2020, o p95 passa de 93 mil t C/ha, porque a exponencial roda sem teto sobre o HLS. Hoje não existe um Jong (Bagé) utilizável para a integração.

## Os dois produtos da v5

| | Jong (Bagé) v5 | Jong (Carbon Data) v5 |
|---|---|---|
| Para quê, na integração | herbáceas da Mata Atlântica e do Pampa | herbáceas de Amazônia, Cerrado e Caatinga |
| Equação | exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2), em kg MS/ha | ln B = a′ + β·ln E0 por estrato, com Duan; E0 = a equação da Eliana |
| Imagens | **HLS** L30 + S30 v002 (decisão do usuário) | HLS (igual) |
| Harmonização | Roy 2016 invertido, OLI → ETM+ (igual à v3/v4) | igual |
| Nuvem | Fmask bits 0–3 = 0; `CLOUD_COVERAGE` < **80**, como a Eliana (a v4 usava 40) | igual ao Bagé, para o E0 ser o mesmo |
| Teto | `clamp(0, 3000)` por cena, **como no código dela** (o README fala em 4000 comentado) | a decidir (ver as perguntas) |
| Composição | **média das cenas da estação** do bioma | a decidir (ver as perguntas) |
| Fator C | **0,47** (decisão do usuário; a Eliana usa 0,5) | 0,47 |
| Máscara | união 2013–2025 de 7/11/12/29/50/77/84 da Col. 11 (regra da integração) | igual |
| Saída | 13 bandas b2013–b2025, float32, t C/ha, grade da Col. 11 | igual |

### Estação de crescimento (tabela do `herbaceas_geral.js`)

| Bioma | Estação | Ano da banda |
|---|---|---|
| Amazônia | out – abr | ano de início (out/2013–abr/2014 → b2013) |
| Cerrado | out – abr | ano de início |
| Mata Atlântica | out – mar | ano de início |
| Caatinga | **fev – abr** | o próprio ano (não cruza a virada) |
| Pampa | set – mar | ano de início |
| Pantanal | out – mar | ano de início (só para comparação; na integração vale a BAP) |

- O b2025 da estação que cruza o ano vai até abr/2026, que já está disponível.
- O b2013 começa em out/2013. O HLS L30 existe desde abr/2013 e o S30 desde 2015.
- Pixel fora dos biomas IBGE 2026: usar a estação do bioma mais próximo, ou out–abr (a decidir).

## Considerações sobre o Jong (Carbon Data)

O modelo recalibrado foi ajustado **pixel a mês**: o E0 do mês da coleta contra a biomassa medida naquele mês, na base canônica v4 (198 unidades, 27 grupos). Para o produto v5 sair coerente:

1. **A unidade de agregação.** As opções:
   - (a) aplicar o modelo **mês a mês** dentro da estação e tirar a média dos meses. É coerente com a calibração e é o que a v4 já faz, só que no ano inteiro;
   - (b) aplicar o modelo **uma vez** sobre o E0 médio da estação. É coerente com a Eliana, mas o modelo nunca viu um E0 médio de estação, e há o efeito de Jensen, porque ln da média ≠ média do ln.
   - Recomendação: (a). Mostrar (b) só como comparação numa janela pequena.
2. **O E0 tem que ser o mesmo na calibração e no mapa.** Se a v5 mudar o filtro de nuvem (40 → 80) ou ligar o clamp de 3000 no E0, é preciso **reextrair o E0 nos pontos e reajustar os coeficientes** (03_recalibrar / 18d / 28). Coeficiente da v4 aplicado a um E0 da v5 dá um produto inconsistente.
3. **Pontos fora da estação.** A base tem coletas em todos os meses. Opções:
   - calibrar com todos os pontos e validar também só com os que caem na estação;
   - ou calibrar só com os pontos da estação, o que deixa menos grupos.
   - Recomendação: calibrar com todos e reportar as duas validações.
4. **Validação.** Repetir a escada LOGO 150 km da v4 (N0 mediana, E0 fiel, Jong CD) com o E0 da v5. Critério: a razão contra a mediana não pode piorar em relação à v4.
5. **O nível muda.** A média da estação tende a ficar acima da média do ano civil. No teste de 10/12 com o Landsat e o máximo, a diferença foi de 1,5 a 2,3 vezes; com a média, deve ser menor. Comparar a v5 com a v4 por bioma, como soma de C e média, e mostrar ao usuário antes de levar para a integração.

## Execução (outra sessão)

1. Fixar os pontos em aberto com o usuário (ver abaixo).
2. Script `02_export_herbaceas_v5.py`, derivado do v4. Primeiro com `--checar` em janelas pequenas, no interior de cada bioma: Campos Gerais, Mantiqueira, Campanha, Taim, Veadeiros, Jalapão, Chapada Diamantina e lavrado de Roraima.
3. Se o E0 mudar: reextrair o E0 nos pontos da base canônica, reajustar os coeficientes e rodar a escada LOGO.
4. Export por carta (549) pelo mbsa: `HERBACEAS/BRASIL_v5/<teste>/…`, depois a imagem nacional `jongbage_brasil` e `jongcd_brasil`.
   - Tasks com o nome `WS_IPAM_herbaceas_v5_<teste>_<carta>`.
   - Com a fila cheia, usar a conta do usuário.
   - Nunca double.
5. Tabelas de estatística por bioma × ano (como as 13 da v4) e uma comparação v4 × v5.
6. Entregar à integração: o Jong (Bagé) v5 para a Mata Atlântica e o Pampa e o Jong (CD) v5 para Amazônia, Cerrado e Caatinga, congelados em `public_final_assets/entregas/`.

## Decisões do usuário (10/12, à tarde)

- **Jong (CD): sem teto.** O clamp de 3000 vale só para o Jong (Bagé), como no código da Eliana.
- **Seleção e edição dos meses: igual à proposta da Eliana** nos dois produtos. Vale a estação de crescimento de cada bioma, pela tabela acima, e o ano da banda é o ano de início.
- **A integração espera a v5.** A regra por bioma não muda: Jong (CD) em Amazônia, Cerrado e Caatinga; Jong (Bagé) na Mata Atlântica e no Pampa; BAP com o dado do Pantanal.
- Com o Jong (CD) sem clamp e o filtro de nuvem da v4 (< 40), o E0 por cena não muda, então **os coeficientes da v4 continuam válidos** e não é preciso recalibrar. Se o Jong (CD) passar a usar nuvem < 80, aí sim recalibra.
- Ainda em aberto, a confirmar com o usuário na sessão da v5: dentro da estação, o Jong (CD) é mês a mês com média dos meses (recomendado), ou a média das cenas como na Eliana?

## Código e ATBD: dois fluxos, apresentados como escada (pedido do usuário, 10/12)

**Código: um script por fluxo**, cada um rodando sozinho e com o mesmo módulo de E0. A ideia é que a parte da
Eliana possa ser lida e conferida contra o `herbaceas_geral.js` sem misturar com a recalibração.
- `02_codigo/gee/v5_00_e0_comum.py`: HLS, Fmask, Roy OLI→ETM+, a equação da Eliana por cena e a tabela de estações por bioma. É importado pelos dois scripts.
- `02_codigo/gee/v5_01_jong_bage.py`: fluxo 1, a Eliana fiel. Média das cenas da estação, clamp de 3000, 0,47. Gera `BRASIL_v5/jong_bage`.
- `02_codigo/gee/v5_02_jong_cd.py`: fluxo 2, a recalibração Carbon Data. Usa o E0 do módulo comum mais os coeficientes por estrato (28_coeficientes_v4.csv), com Duan e sem teto. Gera `BRASIL_v5/jong_cd`.
- Cada script grava nas propriedades do asset o nome do fluxo, o degrau da escada, o sha1 e o CSV de coeficientes.

**ATBD: a escada**, em que cada degrau acrescenta uma coisa e mostra o ganho sobre o anterior, na mesma validação
LOGO de 150 km e na mesma base canônica v4:

| Degrau | O que é | O que acrescenta | Onde vai no mapa |
|---|---|---|---|
| 0 | Mediana do bioma (N0) | referência sem satélite | não vai (só comparação) |
| 1 | **Jong (Bagé)**: equação da Eliana, fiel | o sinal espectral (red, swir1, swir2) calibrado em Bagé | Mata Atlântica e Pampa |
| 2 | **Jong (Carbon Data)**: degrau 1 recalibrado | o nível por estrato com a base Carbon Data (a′, β, Duan) | Amazônia, Cerrado e Caatinga |

- Para cada degrau: erro típico (fator), viés por bioma, número de grupos e o motivo de ser usado ou não em cada bioma. Exemplos: na Mata Atlântica há 1 grupo e β negativo, por isso fica o degrau 1; o Pantanal e a BAP usam a entrega do GT.
- A validação da Eliana no Ibirapuitã entra no degrau 1: nível ok na estação, sem discriminação no pixel.
- Texto e figura da escada: `00_reuniao_0912/ROTEIRO_DECK_ATBD.md`, a seção da camada herbácea.

## Para o usuário decidir (lista original)

1. **Teto:** clamp de 3000 por cena, como no código da Eliana, ou 4000, como no README?
2. **Jong (CD):** modelo mês a mês com média na estação (recomendado) ou uma vez sobre a média da estação?
3. **Recalibrar o Jong (CD) com o E0 da v5** (nuvem 80, clamp)? É necessário se o E0 mudar.
4. **Integração:** a `beta_v1_0` espera a v5, ou roda antes com o Jong (CD) v4 nas três regiões e deixa a herbácea da Mata Atlântica e do Pampa sem dado até a v5?
