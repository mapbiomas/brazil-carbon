# Adendo ao pré-registro v2: pontos de países vizinhos

Registrado em 08/12/2026, **antes** de buscar ou rodar qualquer dado de fora do Brasil.

## Por quê
A base brasileira tem 51 pixel-mês em 12 grupos independentes no teste principal, e o Pampa tem só 3 grupos. Algumas paisagens vizinhas são o mesmo ecossistema de um bioma brasileiro:
- os Campos do Uruguai e de Corrientes/Entre Ríos, na Argentina, equivalem ao Pampa;
- o Rupununi, na Guiana, é contíguo ao lavrado de Roraima;
- os Llanos e a Gran Sabana (Venezuela, Colômbia) equivalem à savana amazônica e ao Cerrado;
- Moxos e o Cerrado chiquitano (Bolívia) equivalem ao Cerrado e ao Pantanal;
- o Chaco úmido e o Pantanal do Paraguai equivalem ao Pantanal.

Esses pontos podem testar se a relação satélite–biomassa se sustenta em mais sítios independentes.

## Regras (fixadas agora)
1. **O teste principal continua só com o Brasil.** Os resultados com vizinhos são **análise de sensibilidade**, reportada à parte e nunca usada como resultado do Brasil.
2. **Bioma equivalente:** cada ponto recebe o bioma brasileiro equivalente pela tabela acima, e nos outros casos fica como "fora". As medianas N0 são calculadas por bioma equivalente.
3. **Mesmos filtros do Brasil:**
   - coordenada, ano e mês;
   - ano a partir de 1985;
   - pelo menos 1 cena Landsat C02 no mês exato;
   - pixel de campo puro, com pelo menos 8 dos 9 vizinhos em campo na coleção MapBiomas do país (Pampa Trinacional, Chaco, Bolívia, Venezuela, Colômbia, Peru, Equador); onde não houver coleção, o ponto não entra;
   - sem fertilização nem sobressemeadura, salvo o controle nativo;
   - sem tratamento de parcela pequena que o pixel não representa.
4. **Grupos espaciais:** single linkage de 150 km calculado junto com os sítios brasileiros. Um grupo que atravesse a fronteira conta como **um** grupo.
5. **Leitura:**
   - Se um modelo espectral superar a mediana **só** com os vizinhos e não no Brasil, isso **não** muda a conclusão para o Brasil. Indica apenas que vale buscar no Brasil o tipo de dado que os vizinhos têm, por exemplo séries mensais.
   - Se o resultado do Brasil se mantiver com os vizinhos, a conclusão fica mais robusta.
6. **Sem retroajuste:** os modelos são os mesmos do pré-registro v2 (N0, N1, E0–E3, H1, F1, F2). Nenhum modelo novo entra por causa dos vizinhos.
