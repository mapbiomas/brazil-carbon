"""Monta a página legenda/estudo/ do explorador: estudo das faixas e das cores do mapa de carbono.

Uso: python monta_estudo.py <pasta explorador-biomassa>
- escreve legenda/estudo/index.html (PT; EN e ES pelo i18n-dict.js, bloco "legenda: estudo")
- copia dados (estudo_dados/*.png), figuras (legenda_faixas/*.webp) e códigos para legenda/estudo/
- tira da página da Legenda a seção provisória #faixas e põe o link para o estudo
Pode rodar de novo: substitui tudo o que gerou antes.
"""
import json, re, shutil, sys
from pathlib import Path

SITE = Path(sys.argv[1]); LEG = SITE / 'legenda'; EST = LEG / 'estudo'; AQUI = Path(__file__).parent
N = json.load(open(AQUI / 'numeros_legenda.json', encoding='utf8'))
PAL = json.load(open(AQUI / 'paletas_candidatas.json', encoding='utf8'))
f = lambda x, c=1: f'{x:.{c}f}'.replace('.', ',')
fe = lambda x, c=1: f'{x:.{c}f}'
milhar = lambda n: f'{n:,}'.replace(',', '.')
f075 = N['faixa_075']; MET = {r['metodo']: r for r in N['metodos']}

T = {}
def t(pt, en, es):
    T[pt] = (en, es); return pt

# ---------------------------------------------------------------- textos
TIT = t('Faixas e cores do mapa de carbono', 'Classes and colors of the carbon map', 'Rangos y colores del mapa de carbono')
SOBRE = t('Legenda · estudo em discussão', 'Legend · study under discussion', 'Leyenda · estudio en discusión')
LEAD = t('Proposta de novas faixas para o mapa de carbono na biomassa viva acima do solo e comparação de paletas de cores. Nada mudou ainda nos mapas do site.',
         'Proposed new classes for the aboveground live biomass carbon map and a comparison of color palettes. Nothing has changed yet in the maps on this site.',
         'Propuesta de nuevos rangos para el mapa de carbono en la biomasa viva sobre el suelo y comparación de paletas de colores. Todavía no cambió nada en los mapas del sitio.')
NAV1 = t('Legenda oficial', 'Official legend', 'Leyenda oficial')
NAV2 = t('Estudo de faixas e cores', 'Study of classes and colors', 'Estudio de rangos y colores')
G_REG = t('Região', 'Region', 'Región'); G_FX = t('Faixas', 'Classes', 'Rangos'); G_PAL = t('Paleta', 'Palette', 'Paleta')
G_ZERO = t('Zero (sem vegetação)', 'Zero (no vegetation)', 'Cero (sin vegetación)'); G_VIS = t('Visão', 'Vision', 'Visión')
INV = t('Inverter as cores', 'Reverse the colors', 'Invertir los colores')
MAIS = t('Mais ajustes', 'More settings', 'Más ajustes')
H_MAPA = t('Mapa de 2025 com a escolha atual', '2025 map with the current choice', 'Mapa de 2025 con la elección actual')
S_MAPA = t('Arraste para mover. Aproxime com a roda do mouse, com dois dedos ou com os botões.',
           'Drag to move. Zoom with the mouse wheel, two fingers or the buttons.',
           'Arrastre para mover. Acerque con la rueda del mouse, con dos dedos o con los botones.')
VER_TUDO = t('Ver tudo', 'Fit', 'Ver todo')
APROX = t('Aproximar', 'Zoom in', 'Acercar'); AFAST = t('Afastar', 'Zoom out', 'Alejar')
H_TODAS = t('Todas as paletas na mesma vista', 'All palettes in the same view', 'Todas las paletas en la misma vista')
S_TODAS = t('Mesmas faixas, região, zoom e visão do mapa acima. Toque numa paleta para escolhê-la. Para dizer qual prefere, basta citar a letra.',
            'Same classes, region, zoom and vision as the map above. Tap a palette to choose it. To say which one you prefer, just give its letter.',
            'Mismos rangos, región, zoom y visión del mapa de arriba. Toque una paleta para elegirla. Para decir cuál prefiere, basta con citar la letra.')
H_ROS = t('Como a área se distribui nas faixas', 'How the area is spread across the classes', 'Cómo se distribuye el área en los rangos')
S_ROS = t('Parte da área de cada grupo de cobertura em cada faixa, com as faixas e cores escolhidas. Área do mapa inteiro de 2025. Passe o dedo ou o mouse numa fatia para ver os números.',
          'Share of the area of each land cover group in each class, with the chosen classes and colors. Area of the whole 2025 map. Hover or tap a slice to see the numbers.',
          'Parte del área de cada grupo de cobertura en cada rango, con los rangos y colores elegidos. Área del mapa completo de 2025. Pase el dedo o el mouse por una porción para ver los números.')
NAV3 = t('Resumo científico', 'Scientific summary', 'Resumen científico')
NAV4 = t('Painel de paletas', 'Palette panel', 'Panel de paletas')
P_LEAD = t('Todas as paletas numa tabela de notas. Filtre por grupo, ordene por coluna e clique numa linha para ver no mapa. O 📌 fixa a paleta nos mapas da direita, para comparar lado a lado.',
           'All palettes in a score table. Filter by group, sort by column and click a row to see it on the map. The 📌 pins the palette to the maps on the right, for side-by-side comparison.',
           'Todas las paletas en una tabla de notas. Filtra por grupo, ordena por columna y haz clic en una fila para verla en el mapa. El 📌 fija la paleta en los mapas de la derecha, para comparar lado a lado.')
H_TAB = t('Tabela de paletas', 'Palette table', 'Tabla de paletas')
S_TAB = t('Grupos: sugestões internas (inspiradas na logo e da equipe), Poke Palettes (davemlz/ee-pokepalettes), GEE Community (gee-community/ee-palettes) e paletas geradas por otimização. Todas foram orientadas do claro (pouco carbono) para o escuro e recalculadas para as faixas escolhidas.',
          'Groups: internal suggestions (inspired by the logo and from the team), Poke Palettes (davemlz/ee-pokepalettes), GEE Community (gee-community/ee-palettes) and palettes generated by optimization. All were oriented from light (little carbon) to dark and recomputed for the chosen classes.',
          'Grupos: sugerencias internas (inspiradas en el logo y del equipo), Poke Palettes (davemlz/ee-pokepalettes), GEE Community (gee-community/ee-palettes) y paletas generadas por optimización. Todas se orientaron de claro (poco carbono) a oscuro y se recalcularon para los rangos elegidos.')
H_FIX = t('Mapas fixados', 'Pinned maps', 'Mapas fijados')
NAV1D = t('Legenda oficial (em discussão)', 'Official legend (under discussion)', 'Leyenda oficial (en discusión)')
H_VIS = t('Como esta paleta aparece para pessoas com daltonismo', 'How this palette looks to people with color blindness', 'Cómo se ve esta paleta para personas con daltonismo')
S_VIS = t('A paleta escolhida, com as mesmas faixas, região e zoom, simulada para cada tipo de visão (Machado et al., 2009). É uma aproximação.',
          'The chosen palette, with the same classes, region and zoom, simulated for each vision type (Machado et al., 2009). It is an approximation.',
          'La paleta elegida, con los mismos rangos, región y zoom, simulada para cada tipo de visión (Machado et al., 2009). Es una aproximación.')
ESTRELA = t('★ proposta deste estudo', '★ this study’s proposal', '★ propuesta de este estudio')
DISC_B = t('Em discussão.', 'Under discussion.', 'En discusión.')
DISC_T = t('As faixas e as cores desta legenda estão sendo revistas e podem mudar.', 'The classes and colors of this legend are being reviewed and may change.', 'Los rangos y los colores de esta leyenda se están revisando y pueden cambiar.')
DISC_A = t('Ver o estudo de faixas e cores', 'See the study of classes and colors', 'Ver el estudio de rangos y colores')
PALNOMES = {'logo_suave': t('Creme ao marinho', 'Cream to navy', 'Crema a marino'), 'atual': t('Atual', 'Current', 'Actual'),
            'logo_grafite': t('Creme ao grafite', 'Cream to graphite', 'Crema a grafito'), 'logo_clara': t('Clara', 'Light', 'Clara'),
            'viridis': 'Viridis', 'cividis': 'Cividis', 'batlow': 'Batlow', 'ylgnbu': t('Amarelo ao azul', 'Yellow to blue', 'Amarillo a azul'), 'equipe': t('Amarelo ao roxo', 'Yellow to purple', 'Amarillo a morado'), 'equipe2': t('Verde ao roxo', 'Green to purple', 'Verde a morado'), 'equipe3': t('Verde, azul e roxo', 'Green, blue and purple', 'Verde, azul y morado')}
VIS_N = [('normal', t('Comum', 'Normal', 'Común')), ('protan', t('Protanopia', 'Protanopia', 'Protanopía')), ('deutan', t('Deuteranopia', 'Deuteranopia', 'Deuteranopía')),
         ('tritan', t('Tritanopia', 'Tritanopia', 'Tritanopía')), ('cinza', t('Tons de cinza', 'Grayscale', 'Tonos de gris'))]
DICA_N = t('Como ler o número no canto:', 'How to read the number in the corner:', 'Cómo leer el número en la esquina:')
DICA_OK = t('✓ 5 ou mais: as faixas vizinhas se distinguem', '✓ 5 or more: neighboring classes can be told apart', '✓ 5 o más: los rangos vecinos se distinguen')
DICA_RU = t('⚠ abaixo de 5: faixas vizinhas começam a se confundir', '⚠ below 5: neighboring classes start to look alike', '⚠ por debajo de 5: los rangos vecinos empiezan a confundirse')
DICA_F = t('É a menor diferença de cor entre duas faixas vizinhas (OKLab × 100), com daltonismo simulado como em Machado et al. (2009).',
           'It is the smallest color difference between two neighboring classes (OKLab × 100), with color blindness simulated as in Machado et al. (2009).',
           'Es la menor diferencia de color entre dos rangos vecinos (OKLab × 100), con daltonismo simulado como en Machado et al. (2009).')
G_DESC = t('Faixas descartadas pelo estudo, só para comparar:', 'Classes discarded by the study, for comparison only:', 'Rangos descartados por el estudio, solo para comparar:')
H_EE = t('Crie a sua paleta no Earth Engine', 'Make your own palette in Earth Engine', 'Cree su propia paleta en Earth Engine')
S_EE = t('Copie o código, cole no Code Editor e clique em Run. Escolha ano, paleta e faixas no painel. Para criar a sua, copie uma linha de options, no topo do código, e troque o nome e as cores.',
         'Copy the code, paste it into the Code Editor and click Run. Pick year, palette and classes in the panel. To make your own, copy a line in options, at the top of the code, and change the name and colors.',
         'Copie el código, péguelo en el Code Editor y haga clic en Run. Elija año, paleta y rangos en el panel. Para crear la suya, copie una línea de options, al inicio del código, y cambie el nombre y los colores.')
EE_COP = t('Copiar código', 'Copy code', 'Copiar código')
EE_VER = t('Ver o código', 'Show the code', 'Ver el código')
EE_ABRE = t('Abrir o Code Editor', 'Open the Code Editor', 'Abrir el Code Editor')
COMPART = t('Copiar link desta escolha', 'Copy link to this choice', 'Copiar enlace de esta elección')

A_H = t('Estudo', 'Study', 'Estudio')
AUTOR = t('Wallace Vieira da Silva · Instituto de Pesquisa Ambiental da Amazônia (IPAM) · dezembro de 2026',
          'Wallace Vieira da Silva · Instituto de Pesquisa Ambiental da Amazônia (IPAM) · December 2026',
          'Wallace Vieira da Silva · Instituto de Pesquisa Ambiental da Amazônia (IPAM) · diciembre de 2026')
_JL = N['metodos'][[r['metodo'] for r in N['metodos']].index('Quebras naturais em log (Jenks)')]['limites']
_jl = lambda fn: ', '.join(fn(x, 2) for x in _JL)
_TR = N['troca']; _SEM = {r['limite']: r for r in N['sem_um_limite']}; _AD = MET['Faixas adotadas']
_C13 = next(r for r in N['curva'] if r['n'] == 13); _C14 = next(r for r in N['curva'] if r['n'] == 14)
RES_H = t('Resumo', 'Abstract', 'Resumen')
RES = t(f'O mapa de carbono na biomassa viva acima do solo vai de menos de 1 a mais de 150 t C/ha, e as faixas da legenda anterior concentravam as florestas fora da Amazônia em poucas cores. Com o histograma de área do mapa inteiro de 2025 ({f(N["area_total_mha"])} milhões de ha), comparamos sete métodos de divisão em 13 faixas e onze paletas em visão comum, em três tipos de daltonismo simulado e em tons de cinza. As quebras naturais no logaritmo dos valores tiveram o melhor ajuste. Arredondadas, e com os limites baixos escolhidos para separar os campos nativos, deram 0 | 0,25 | 0,5 | 1 | 1,5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. Com 13 faixas, só a paleta A (Creme ao marinho), com a claridade em passos iguais, manteve as cores vizinhas distinguíveis em todas as visões simuladas. A escolha final é da equipe.',
        f'The aboveground live biomass carbon map ranges from less than 1 to more than 150 t C/ha, and the previous legend packed forests outside the Amazônia into few colors. Using the area histogram of the whole 2025 map ({fe(N["area_total_mha"])} million ha), we compared seven methods to split the values into 13 classes and eleven palettes under normal vision, three simulated types of color blindness and grayscale. Natural breaks on the logarithm of the values had the best fit. Rounded, and with the low limits chosen to separate native grasslands, they gave 0 | 0.25 | 0.5 | 1 | 1.5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. With 13 classes, only palette A (Cream to navy), with lightness in equal steps, kept neighboring colors distinguishable in all simulated visions. The final choice belongs to the team.',
        f'El mapa de carbono en la biomasa viva sobre el suelo va de menos de 1 a más de 150 t C/ha, y los rangos de la leyenda anterior concentraban los bosques fuera de la Amazônia en pocos colores. Con el histograma de área del mapa completo de 2025 ({f(N["area_total_mha"])} millones de ha), comparamos siete métodos de división en 13 rangos y once paletas en visión común, en tres tipos de daltonismo simulado y en tonos de gris. Los cortes naturales en el logaritmo de los valores tuvieron el mejor ajuste. Redondeados, y con los límites bajos elegidos para separar los campos nativos, dieron 0 | 0,25 | 0,5 | 1 | 1,5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. Con 13 rangos, solo la paleta A (Crema a marino), con la claridad en pasos iguales, mantuvo distinguibles los colores vecinos en todas las visiones simuladas. La elección final es del equipo.')
S0 = t('1. Objetivo', '1. Objective', '1. Objetivo')
P0 = t('Propor faixas e cores para o mapa de carbono que mostrem diferenças dentro de cada tipo de cobertura e de cada bioma, que sejam fáceis de ler e que continuem legíveis para pessoas com daltonismo.',
       'To propose classes and colors for the carbon map that show differences within each land cover type and each biome, that are easy to read and that stay readable for people with color blindness.',
       'Proponer rangos y colores para el mapa de carbono que muestren diferencias dentro de cada tipo de cobertura y de cada bioma, que sean fáciles de leer y que sigan siendo legibles para personas con daltonismo.')
S1 = t('2. Dados', '2. Data', '2. Datos')
P1 = t(f'Usamos o mapa de carbono na biomassa viva acima do solo da Coleção 1, ano de 2025, na versão em g C/m² (inteiro, 30 m; 1 g C/m² = 0,01 t C/ha). No Earth Engine, contamos a área real de cada pixel no mapa inteiro, sem amostra, em caixas de valor de 0,5% de largura em escala logarítmica. Cada pixel recebeu o grupo de cobertura da Coleção 11 do MapBiomas (floresta e savana, vegetação herbácea nativa, pastagem e mosaico de usos, agricultura, silvicultura e outros) e o bioma do IBGE (2026). O resultado tem {milhar(N["linhas_histograma"])} combinações de valor, grupo e bioma e soma {f(N["area_total_mha"])} milhões de ha, dos quais {f(N["area_zero_mha"])} milhões de ha sem carbono. O zero é uma classe à parte e fica fora das contas abaixo.',
       f'We used the Collection 1 aboveground live biomass carbon map, year 2025, in its g C/m² version (integer, 30 m; 1 g C/m² = 0.01 t C/ha). In Earth Engine, we counted the real area of every pixel in the whole map, with no sampling, in value bins 0.5% wide on a logarithmic scale. Each pixel received its MapBiomas Collection 11 land cover group (forest and savanna, native herbaceous vegetation, pasture and land use mosaic, agriculture, forest plantation and other) and its IBGE (2026) biome. The result has {N["linhas_histograma"]:,} combinations of value, group and biome and adds up to {fe(N["area_total_mha"])} million ha, of which {fe(N["area_zero_mha"])} million ha have no carbon. Zero is a separate class and is left out of the calculations below.',
       f'Usamos el mapa de carbono en la biomasa viva sobre el suelo de la Colección 1, año 2025, en la versión en g C/m² (entero, 30 m; 1 g C/m² = 0,01 t C/ha). En Earth Engine, contamos el área real de cada píxel en el mapa completo, sin muestra, en cajas de valor de 0,5% de ancho en escala logarítmica. Cada píxel recibió el grupo de cobertura de la Colección 11 de MapBiomas (bosque y sabana, vegetación herbácea nativa, pastura y mosaico de usos, agricultura, silvicultura y otros) y el bioma del IBGE (2026). El resultado tiene {milhar(N["linhas_histograma"])} combinaciones de valor, grupo y bioma y suma {f(N["area_total_mha"])} millones de ha, de los cuales {f(N["area_zero_mha"])} millones de ha sin carbono. El cero es una clase aparte y queda fuera de los cálculos siguientes.')
S2 = t('3. Métodos', '3. Methods', '3. Métodos')
P2a = t('Testamos sete métodos com 13 faixas: intervalos iguais, mesma área por faixa (quantis), mesmo carbono por faixa, progressão geométrica, cabeça e cauda (Jiang, 2013) e quebras naturais de Fisher-Jenks (Fisher, 1958; Jenks, 1967), nos valores e no logaritmo deles. Para cada um, medimos o ajuste de variância (GVF; Jenks & Caspall, 1971), o número de faixas que o mapa realmente mostra (número de Hill de ordem 1, a exponencial da entropia da área por faixa; Hill, 1973; Jost, 2006), a área da faixa mais cheia e a média desse número em 18 combinações de grupo e bioma (floresta e savana, herbácea nativa e pastagem e mosaico, nos seis biomas). Um valor igual a um limite fica na faixa de baixo.',
        'We tested seven methods with 13 classes: equal intervals, equal area per class (quantiles), equal carbon per class, geometric progression, head/tail breaks (Jiang, 2013) and Fisher-Jenks natural breaks (Fisher, 1958; Jenks, 1967), on the values and on their logarithm. For each, we measured the goodness of variance fit (GVF; Jenks & Caspall, 1971), the number of classes the map actually shows (Hill number of order 1, the exponential of the entropy of the area per class; Hill, 1973; Jost, 2006), the area of the fullest class and the mean of that number over 18 group and biome combinations (forest and savanna, native herbaceous and pasture and mosaic, in the six biomes). A value equal to a limit falls in the lower class.',
        'Probamos siete métodos con 13 rangos: intervalos iguales, misma área por rango (cuantiles), mismo carbono por rango, progresión geométrica, cabeza y cola (Jiang, 2013) y cortes naturales de Fisher-Jenks (Fisher, 1958; Jenks, 1967), en los valores y en su logaritmo. Para cada uno, medimos el ajuste de varianza (GVF; Jenks & Caspall, 1971), el número de rangos que el mapa muestra realmente (número de Hill de orden 1, la exponencial de la entropía del área por rango; Hill, 1973; Jost, 2006), el área del rango más lleno y la media de ese número en 18 combinaciones de grupo y bioma (bosque y sabana, herbácea nativa y pastura y mosaico, en los seis biomas). Un valor igual a un límite queda en el rango de abajo.')
P2c = t('Para as cores, medimos a distância entre faixas vizinhas no espaço OKLab (Ottosson, 2020), em visão comum, com protanopia, deuteranopia e tritanopia simuladas (Machado et al., 2009, severidade máxima) e em tons de cinza. Usamos 5 (OKLab × 100) como critério de trabalho para dizer que duas cores vizinhas se distinguem. Esse valor é uma referência prática e não foi validado com leitores.',
        'For colors, we measured the distance between neighboring classes in the OKLab space (Ottosson, 2020), with normal vision, with simulated protanopia, deuteranopia and tritanopia (Machado et al., 2009, full severity) and in grayscale. We used 5 (OKLab × 100) as a working criterion to say that two neighboring colors can be told apart. This value is a practical reference and was not validated with readers.',
        'Para los colores, medimos la distancia entre rangos vecinos en el espacio OKLab (Ottosson, 2020), en visión común, con protanopía, deuteranopía y tritanopía simuladas (Machado et al., 2009, severidad máxima) y en tonos de gris. Usamos 5 (OKLab × 100) como criterio de trabajo para decir que dos colores vecinos se distinguen. Ese valor es una referencia práctica y no fue validado con lectores.')
S3 = t('4. Resultados', '4. Results', '4. Resultados')
P3a = t(f'A área com carbono tem dois picos (Figura 1): {f(N["entre_1_e_3"])}% fica entre 1 e 3 t C/ha, em pastagens, mosaicos e vegetação herbácea nativa, e {f(N["acima_de_80"])}% fica acima de 80 t C/ha, nas florestas da Amazônia. As medianas por grupo são {f(N["grupos"]["Herbácea nativa"][1], 2)} t C/ha na herbácea nativa, {f(N["grupos"]["Pastagem e mosaico"][1], 2)} na pastagem e mosaico e {f(N["grupos"]["Floresta e savana"][1])} na floresta e savana. A agricultura temporária fica quase toda em 4,7 t C/ha, o valor fixo usado para essas lavouras. Entre os percentis 0,5 e 99,5, os valores vão de {f(N["p05"], 2)} a {f(N["p995"])} t C/ha, quase três ordens de grandeza.',
        f'The area with carbon has two peaks (Figure 1): {fe(N["entre_1_e_3"])}% lies between 1 and 3 t C/ha, in pastures, mosaics and native herbaceous vegetation, and {fe(N["acima_de_80"])}% lies above 80 t C/ha, in the forests of the Amazônia. Medians by group are {fe(N["grupos"]["Herbácea nativa"][1], 2)} t C/ha for native herbaceous vegetation, {fe(N["grupos"]["Pastagem e mosaico"][1], 2)} for pasture and mosaic and {fe(N["grupos"]["Floresta e savana"][1])} for forest and savanna. Temporary crops are almost all at 4.7 t C/ha, the fixed value used for these crops. Between the 0.5 and 99.5 percentiles, values go from {fe(N["p05"], 2)} to {fe(N["p995"])} t C/ha, almost three orders of magnitude.',
        f'El área con carbono tiene dos picos (Figura 1): el {f(N["entre_1_e_3"])}% está entre 1 y 3 t C/ha, en pasturas, mosaicos y vegetación herbácea nativa, y el {f(N["acima_de_80"])}% está por encima de 80 t C/ha, en los bosques de la Amazônia. Las medianas por grupo son {f(N["grupos"]["Herbácea nativa"][1], 2)} t C/ha en la herbácea nativa, {f(N["grupos"]["Pastagem e mosaico"][1], 2)} en la pastura y mosaico y {f(N["grupos"]["Floresta e savana"][1])} en el bosque y sabana. La agricultura temporal queda casi toda en 4,7 t C/ha, el valor fijo usado para esos cultivos. Entre los percentiles 0,5 y 99,5, los valores van de {f(N["p05"], 2)} a {f(N["p995"])} t C/ha, casi tres órdenes de magnitud.')
F1 = t('Distribuição da área com carbono por valor, em escala logarítmica, por grupo de cobertura, no mapa inteiro de 2025. As linhas tracejadas são os limites das faixas adotadas.',
       'Distribution of the area with carbon by value, on a logarithmic scale, by land cover group, in the whole 2025 map. Dashed lines are the limits of the adopted classes.',
       'Distribución del área con carbono por valor, en escala logarítmica, por grupo de cobertura, en el mapa completo de 2025. Las líneas discontinuas son los límites de los rangos adoptados.')
P3b = t('Os métodos lineares (intervalos iguais, quebras naturais nos valores e mesmo carbono por faixa) gastam quase todos os limites nas florestas e deixam de 43% a 59% da área numa só faixa (Tabela 1, Figura 2). A divisão por área é a mais equilibrada no país, mas junta a vegetação herbácea abaixo de 1,2 t C/ha numa faixa. As quebras naturais no logaritmo tiveram o maior ajuste na escala logarítmica (GVF de 0,995) e boa separação dos grupos.',
        'The linear methods (equal intervals, natural breaks on the values and equal carbon per class) spend almost all limits on forests and leave 43% to 59% of the area in a single class (Table 1, Figure 2). Splitting by area is the most balanced for the country, but merges herbaceous vegetation below 1.2 t C/ha into one class. Natural breaks on the logarithm had the best fit on the logarithmic scale (GVF of 0.995) and a good separation of groups.',
        'Los métodos lineales (intervalos iguales, cortes naturales en los valores y mismo carbono por rango) gastan casi todos los límites en los bosques y dejan del 43% al 59% del área en un solo rango (Tabla 1, Figura 2). La división por área es la más equilibrada en el país, pero junta la vegetación herbácea por debajo de 1,2 t C/ha en un rango. Los cortes naturales en el logaritmo tuvieron el mayor ajuste en la escala logarítmica (GVF de 0,995) y una buena separación de los grupos.')
TB1 = t('Comparação dos métodos no mapa inteiro de 2025. GVF: ajuste de variância, de 0 a 1. Faixas que o mapa mostra: número de Hill de ordem 1 da área por faixa. Faixas por grupo e bioma: média nas 18 combinações. O método cabeça e cauda parou em 10 faixas, porque a cauda acaba antes de 13.',
        'Comparison of methods on the whole 2025 map. GVF: goodness of variance fit, from 0 to 1. Classes the map shows: Hill number of order 1 of the area per class. Classes per group and biome: mean over the 18 combinations. The head/tail method stopped at 10 classes because the tail ends before 13.',
        'Comparación de los métodos en el mapa completo de 2025. GVF: ajuste de varianza, de 0 a 1. Rangos que muestra el mapa: número de Hill de orden 1 del área por rango. Rangos por grupo y bioma: media en las 18 combinaciones. El método cabeza y cola se detuvo en 10 rangos porque la cola termina antes de 13.')
F2 = t('Limites das faixas em cada método, na mesma escala logarítmica.', 'Class limits in each method, on the same logarithmic scale.', 'Límites de los rangos en cada método, en la misma escala logarítmica.')
P3c = t(f'Mais faixas mostram mais detalhe dentro dos grupos, mas aproximam as cores vizinhas (Figura 3). O ajuste em escala logarítmica quase para de subir a partir de 12 faixas. Com 13, só a paleta A ficou acima de 5 em todas as visões simuladas ({f(_C13["logo_suave"])} no pior caso). Com 14, nenhuma paleta passou (A ficou em {f(_C14["logo_suave"])}).',
        f'More classes show more detail within groups, but bring neighboring colors closer (Figure 3). The fit on the logarithmic scale almost stops rising from 12 classes on. With 13, only palette A stayed above 5 in all simulated visions ({fe(_C13["logo_suave"])} in the worst case). With 14, no palette passed (A reached {fe(_C14["logo_suave"])}).',
        f'Más rangos muestran más detalle dentro de los grupos, pero acercan los colores vecinos (Figura 3). El ajuste en escala logarítmica casi deja de subir a partir de 12 rangos. Con 13, solo la paleta A quedó por encima de 5 en todas las visiones simuladas ({f(_C13["logo_suave"])} en el peor caso). Con 14, ninguna paleta pasó (A quedó en {f(_C14["logo_suave"])}).')
F3 = t('Detalhe dos grupos de cobertura (à esquerda) e pior diferença entre cores vizinhas em cada paleta, entre as cinco visões (à direita), conforme o número de faixas das quebras naturais no logaritmo. A linha tracejada marca 13 faixas; a pontilhada, o critério de 5.',
       'Detail of land cover groups (left) and worst difference between neighboring colors in each palette, across the five visions (right), by the number of natural-break classes on the logarithm. The dashed line marks 13 classes; the dotted line, the criterion of 5.',
       'Detalle de los grupos de cobertura (izquierda) y peor diferencia entre colores vecinos en cada paleta, entre las cinco visiones (derecha), según el número de rangos de los cortes naturales en el logaritmo. La línea discontinua marca 13 rangos; la punteada, el criterio de 5.')
S4 = t('5. Faixas adotadas', '5. Adopted classes', '5. Rangos adoptados')
P4a = t(f'De 5 t C/ha para cima, arredondamos os limites das quebras naturais no logaritmo ({_jl(f)} t C/ha). Abaixo de 5, onde esses limites caem em {", ".join(f(x, 2) for x in _JL[:5])}, escolhemos limites redondos que mantêm os da legenda anterior quando possível (0,25, 0,5, 1 e 2) e acrescentamos 1,5. Em relação à legenda anterior, entraram 1,5, 20, 30, 80 e 120 t C/ha e saíram 0,75, 25, 100 e 150. Sem o 1,5, as pastagens perdem detalhe (a média por grupo e bioma cai de {f(_AD["grupos"], 2)} para {f(_SEM[1.5]["grupos"], 2)}). Sem o 120, a faixa mais cheia passa a ter {_SEM[120]["maior"]}% da área.',
        f'From 5 t C/ha up, we rounded the limits of the natural breaks on the logarithm ({_jl(fe)} t C/ha). Below 5, where those limits fall at {", ".join(fe(x, 2) for x in _JL[:5])}, we chose round limits that keep those of the previous legend where possible (0.25, 0.5, 1 and 2) and added 1.5. Compared with the previous legend, 1.5, 20, 30, 80 and 120 t C/ha were added and 0.75, 25, 100 and 150 were removed. Without 1.5, pastures lose detail (the mean per group and biome drops from {fe(_AD["grupos"], 2)} to {fe(_SEM[1.5]["grupos"], 2)}). Without 120, the fullest class holds {_SEM[120]["maior"]}% of the area.',
        f'De 5 t C/ha para arriba, redondeamos los límites de los cortes naturales en el logaritmo ({_jl(f)} t C/ha). Por debajo de 5, donde esos límites caen en {", ".join(f(x, 2) for x in _JL[:5])}, elegimos límites redondos que mantienen los de la leyenda anterior cuando es posible (0,25, 0,5, 1 y 2) y agregamos 1,5. Respecto a la leyenda anterior, entraron 1,5, 20, 30, 80 y 120 t C/ha y salieron 0,75, 25, 100 y 150. Sin el 1,5, las pasturas pierden detalle (la media por grupo y bioma baja de {f(_AD["grupos"], 2)} a {f(_SEM[1.5]["grupos"], 2)}). Sin el 120, el rango más lleno pasa a tener el {_SEM[120]["maior"]}% del área.')
P4c = t(f'A alternativa mais próxima do cálculo, trocar o 0,25 por 3, eleva o ajuste em log de {f(_TR["adotadas"]["GVF_log"], 3)} para {f(_TR["troca_025_por_3"]["GVF_log"], 3)} e as faixas que o mapa mostra de {f(_TR["adotadas"]["efetivas"])} para {f(_TR["troca_025_por_3"]["efetivas"])}, mas reduz o detalhe da vegetação herbácea nativa do Pampa e da Mata Atlântica de {f(_TR["adotadas"]["herb_pampa_ma"], 2)} para {f(_TR["troca_025_por_3"]["herb_pampa_ma"], 2)} faixas. Mantivemos o 0,25 porque separar os campos nativos é um dos objetivos da legenda.',
        f'The alternative closest to the calculation, replacing 0.25 with 3, raises the log fit from {fe(_TR["adotadas"]["GVF_log"], 3)} to {fe(_TR["troca_025_por_3"]["GVF_log"], 3)} and the classes the map shows from {fe(_TR["adotadas"]["efetivas"])} to {fe(_TR["troca_025_por_3"]["efetivas"])}, but reduces the detail of native herbaceous vegetation in the Pampa and the Mata Atlântica from {fe(_TR["adotadas"]["herb_pampa_ma"], 2)} to {fe(_TR["troca_025_por_3"]["herb_pampa_ma"], 2)} classes. We kept 0.25 because separating native grasslands is one of the goals of the legend.',
        f'La alternativa más cercana al cálculo, cambiar el 0,25 por 3, sube el ajuste en log de {f(_TR["adotadas"]["GVF_log"], 3)} a {f(_TR["troca_025_por_3"]["GVF_log"], 3)} y los rangos que muestra el mapa de {f(_TR["adotadas"]["efetivas"])} a {f(_TR["troca_025_por_3"]["efetivas"])}, pero reduce el detalle de la vegetación herbácea nativa del Pampa y de la Mata Atlântica de {f(_TR["adotadas"]["herb_pampa_ma"], 2)} a {f(_TR["troca_025_por_3"]["herb_pampa_ma"], 2)} rangos. Mantuvimos el 0,25 porque separar los campos nativos es uno de los objetivos de la leyenda.')
P4b = t(f'O 0,75 saiu porque a faixa de 0,75 a 1 t C/ha tem {f(f075["parte_area"])}% da área com carbono ({f(f075["mha"])} milhões de ha), {f075["pastagem_mosaico"]}% dela em pastagem ou mosaico de usos, sobretudo na Caatinga e no Cerrado (Figura 4). No Pampa, para cujos campos esse limite foi pensado, são {f(f075["por_bioma"]["Pampa"], 2)} milhões de ha, {f(f075["pampa_parte"])}% da área com carbono do bioma. Uma 14ª faixa também deixaria as cores vizinhas abaixo do critério.',
        f'The 0.75 limit was removed because the 0.75 to 1 t C/ha class holds {fe(f075["parte_area"])}% of the area with carbon ({fe(f075["mha"])} million ha), {f075["pastagem_mosaico"]}% of it in pasture or land use mosaic, mostly in the Caatinga and the Cerrado (Figure 4). In the Pampa, whose grasslands this limit was meant for, it covers {fe(f075["por_bioma"]["Pampa"], 2)} million ha, {fe(f075["pampa_parte"])}% of the biome area with carbon. A 14th class would also push neighboring colors below the criterion.',
        f'El 0,75 salió porque el rango de 0,75 a 1 t C/ha tiene el {f(f075["parte_area"])}% del área con carbono ({f(f075["mha"])} millones de ha), el {f075["pastagem_mosaico"]}% de ella en pastura o mosaico de usos, sobre todo en la Caatinga y el Cerrado (Figura 4). En el Pampa, para cuyos campos se pensó ese límite, son {f(f075["por_bioma"]["Pampa"], 2)} millones de ha, el {f(f075["pampa_parte"])}% del área con carbono del bioma. Un 14.º rango también dejaría los colores vecinos por debajo del criterio.')
F4 = t('Área com 0,75 a 1 t C/ha em 2025, por bioma e grupo de cobertura.', 'Area with 0.75 to 1 t C/ha in 2025, by biome and land cover group.', 'Área con 0,75 a 1 t C/ha en 2025, por bioma y grupo de cobertura.')
S5 = t('6. Paletas', '6. Palettes', '6. Paletas')
P5 = t('Cada paleta parte de cores-âncora interpoladas em passos iguais no espaço OKLab. Na paleta A, ajustamos a claridade para subir em passos iguais, o que mantém a separação também em tons de cinza. Creme ao marinho, Creme ao grafite e Clara passam pelo verde #7FA99B da logo do MapBiomas Carbono. Atual é a paleta usada hoje no site. Viridis (van der Walt & Smith, 2015), Cividis (Nuñez et al., 2018), Batlow (Crameri, 2018) e Amarelo ao azul (YlGnBu; Harrower & Brewer, 2003) são paletas científicas de uso comum. Amarelo ao roxo, Verde ao roxo e Verde, azul e roxo foram sugeridas pela equipe durante a discussão; as duas últimas têm passos de cor menores nas primeiras faixas e maiores nas últimas. A Tabela 2 usa as 13 faixas adotadas; na aba do estudo, a nota abaixo do mapa refaz a conta para qualquer combinação. O zero, em cinza claro, fica fora da conta entre vizinhas: na paleta A ele se distingue da primeira faixa em todas as visões (8,7 ou mais), mas em tons de cinza quase some na Batlow (0,5) e fica abaixo de 5 na Viridis e na Cividis.',
       'Each palette starts from anchor colors interpolated in equal steps in the OKLab space. In palette A, we adjusted lightness to rise in equal steps, which keeps the separation in grayscale too. Cream to navy, Cream to graphite and Light pass through the green #7FA99B of the MapBiomas Carbono logo. Current is the palette used on the site today. Viridis (van der Walt & Smith, 2015), Cividis (Nuñez et al., 2018), Batlow (Crameri, 2018) and Yellow to blue (YlGnBu; Harrower & Brewer, 2003) are widely used scientific palettes. Yellow to purple, Green to purple and Green, blue and purple were suggested by the team during the discussion; the last two have smaller color steps in the first classes and larger ones in the last. Table 2 uses the 13 adopted classes; on the study tab, the note below the map redoes the calculation for any combination. Zero, in light gray, is left out of the neighbor calculation: in palette A it stands apart from the first class in all visions (8.7 or more), but in grayscale it almost vanishes in Batlow (0.5) and stays below 5 in Viridis and Cividis.',
       'Cada paleta parte de colores ancla interpolados en pasos iguales en el espacio OKLab. En la paleta A, ajustamos la claridad para que suba en pasos iguales, lo que mantiene la separación también en tonos de gris. Crema a marino, Crema a grafito y Clara pasan por el verde #7FA99B del logo de MapBiomas Carbono. Actual es la paleta usada hoy en el sitio. Viridis (van der Walt & Smith, 2015), Cividis (Nuñez et al., 2018), Batlow (Crameri, 2018) y Amarillo a azul (YlGnBu; Harrower & Brewer, 2003) son paletas científicas de uso común. Amarillo a morado, Verde a morado y Verde, azul y morado fueron sugeridas por el equipo durante la discusión; las dos últimas tienen pasos de color menores en los primeros rangos y mayores en los últimos. La Tabla 2 usa los 13 rangos adoptados; en la pestaña del estudio, la nota debajo del mapa rehace el cálculo para cualquier combinación. El cero, en gris claro, queda fuera del cálculo entre vecinos: en la paleta A se distingue del primer rango en todas las visiones (8,7 o más), pero en tonos de gris casi desaparece en Batlow (0,5) y queda por debajo de 5 en Viridis y Cividis.')
TB2 = t('Menor diferença entre cores vizinhas (OKLab × 100), por paleta e tipo de visão, com as 13 faixas adotadas. A estrela marca a proposta deste estudo. Em laranja, abaixo de 5.',
        'Smallest difference between neighboring colors (OKLab × 100), by palette and vision type, with the 13 adopted classes. The star marks this study’s proposal. In orange, below 5.',
        'Menor diferencia entre colores vecinos (OKLab × 100), por paleta y tipo de visión, con los 13 rangos adoptados. La estrella marca la propuesta de este estudio. En naranja, por debajo de 5.')
S6 = t('7. Limitações', '7. Limitations', '7. Limitaciones')
P6 = t('Analisamos só 2025. As tabelas de 2013 a 2024 estão sendo calculadas e servirão para conferir se as faixas se mantêm na série. A simulação cobre o daltonismo completo (dicromacia) e não as formas parciais, que são mais comuns. Não fizemos teste com pessoas daltônicas, e o critério de 5 não foi validado com leitores. Valores fixos de tabela, como os 4,7 t C/ha da agricultura, concentram muita área num só valor. As caixas do histograma têm 0,5% de largura, então a caixa que contém um limite pode ficar parte de cada lado dele. Os mapas desta página têm pixels de cerca de 60 m nas regiões e de 2 km no Brasil.',
       'We analyzed 2025 only. The tables for 2013 to 2024 are being computed and will be used to check whether the classes hold across the series. The simulation covers full color blindness (dichromacy) and not the partial forms, which are more common. We did not test with color-blind people, and the criterion of 5 was not validated with readers. Fixed table values, such as the 4.7 t C/ha for agriculture, concentrate a lot of area in a single value. Histogram bins are 0.5% wide, so the bin containing a limit may fall partly on each side of it. The maps on this page have pixels of about 60 m in the regions and 2 km for Brazil.',
       'Analizamos solo 2025. Las tablas de 2013 a 2024 se están calculando y servirán para comprobar si los rangos se mantienen en la serie. La simulación cubre el daltonismo completo (dicromacia) y no las formas parciales, que son más comunes. No hicimos pruebas con personas daltónicas, y el criterio de 5 no fue validado con lectores. Valores fijos de tabla, como los 4,7 t C/ha de la agricultura, concentran mucha área en un solo valor. Las cajas del histograma tienen 0,5% de ancho, así que la caja que contiene un límite puede quedar en parte a cada lado. Los mapas de esta página tienen píxeles de cerca de 60 m en las regiones y de 2 km en Brasil.')
S9 = t('8. Conclusão', '8. Conclusion', '8. Conclusión')
P9 = t('Para um mapa com valores que vão de campos a florestas densas, a escala logarítmica é necessária, e 13 faixas são o limite em que as cores ainda se distinguem para quem tem daltonismo. As faixas adotadas seguem o cálculo acima de 5 t C/ha e priorizam os campos nativos abaixo disso. A proposta é usá-las com a paleta A. As outras opções ficam na aba do estudo para a equipe comparar antes da decisão.',
       'For a map whose values go from grasslands to dense forests, a logarithmic scale is needed, and 13 classes are the limit at which colors can still be told apart by people with color blindness. The adopted classes follow the calculation above 5 t C/ha and prioritize native grasslands below it. The proposal is to use them with palette A. The other options are on the study tab for the team to compare before deciding.',
       'Para un mapa con valores que van de campos a bosques densos, la escala logarítmica es necesaria, y 13 rangos son el límite en que los colores todavía se distinguen para quien tiene daltonismo. Los rangos adoptados siguen el cálculo por encima de 5 t C/ha y priorizan los campos nativos por debajo. La propuesta es usarlos con la paleta A. Las demás opciones están en la pestaña del estudio para que el equipo compare antes de decidir.')
S10 = t('Autoria e uso de inteligência artificial', 'Authorship and use of artificial intelligence', 'Autoría y uso de inteligencia artificial')
P10 = t('As análises, o código e a primeira versão do texto foram preparados com apoio do Claude (Anthropic, modelo Claude Opus 5.5). O autor conferiu os resultados, revisou o texto e é responsável pelo conteúdo. A revisão crítica que orientou esta versão também foi feita por inteligência artificial, simulando uma banca; não houve revisão por pares.',
        'The analyses, the code and the first draft of the text were prepared with the support of Claude (Anthropic, Claude Opus 5.5 model). The author checked the results, revised the text and is responsible for the content. The critical review that guided this version was also done by artificial intelligence, simulating a review panel; there was no peer review.',
        'Los análisis, el código y la primera versión del texto se prepararon con apoyo de Claude (Anthropic, modelo Claude Opus 5.5). El autor verificó los resultados, revisó el texto y es responsable del contenido. La revisión crítica que orientó esta versión también fue hecha por inteligencia artificial, simulando un tribunal; no hubo revisión por pares.')
S7 = t('Código e dados', 'Code and data', 'Código y datos')
S8 = t('Referências', 'References', 'Referencias')
FIG = t('Figura', 'Figure', 'Figura'); TAB = t('Tabela', 'Table', 'Tabla')
for _n in range(1, 5):
    t(f'Figura {_n}.', f'Figure {_n}.', f'Figura {_n}.'); t(f'Tabela {_n}.', f'Table {_n}.', f'Tabla {_n}.')
COLS = [t('Método', 'Method', 'Método'), t('Faixas', 'Classes', 'Rangos'), t('GVF', '=', '='), t('GVF no log', 'GVF on log', 'GVF en log'),
        t('Faixas que o mapa mostra', 'Classes the map shows', 'Rangos que muestra el mapa'), t('Maior faixa (% da área)', 'Fullest class (% of area)', 'Rango más lleno (% del área)'),
        t('Faixas por grupo e bioma', 'Classes per group and biome', 'Rangos por grupo y bioma')]
NOMES = {'Faixas anteriores': ('Previous classes', 'Rangos anteriores'), 'Intervalos iguais': ('Equal intervals', 'Intervalos iguales'),
         'Mesma área por faixa': ('Equal area per class', 'Misma área por rango'), 'Mesmo carbono por faixa': ('Equal carbon per class', 'Mismo carbono por rango'),
         'Progressão geométrica': ('Geometric progression', 'Progresión geométrica'), 'Quebras naturais (Jenks)': ('Natural breaks (Jenks)', 'Cortes naturales (Jenks)'),
         'Quebras naturais em log (Jenks)': ('Natural breaks on log (Jenks)', 'Cortes naturales en log (Jenks)'), 'Cabeça e cauda': ('Head/tail breaks', 'Cabeza y cola'),
         'Faixas adotadas': ('Adopted classes', 'Rangos adoptados')}
for k, (en, es) in NOMES.items():
    t(k, en, es)
ALT = {'distribuicao': t('Histograma da área com carbono por valor, colorido por grupo de cobertura', 'Histogram of the area with carbon by value, colored by land cover group', 'Histograma del área con carbono por valor, coloreado por grupo de cobertura'),
       'metodos': t('Limites das faixas em cada método', 'Class limits in each method', 'Límites de los rangos en cada método'),
       'numero_faixas': t('Dois gráficos em função do número de faixas', 'Two charts by number of classes', 'Dos gráficos según el número de rangos'),
       'onde_075': t('Barras com a área entre 0,75 e 1 t C/ha por bioma', 'Bars with the area between 0.75 and 1 t C/ha by biome', 'Barras con el área entre 0,75 y 1 t C/ha por bioma')}
AVISO_FIG = t('O texto dentro das figuras está em português.', 'Text inside the figures is in Portuguese.', 'El texto dentro de las figuras está en portugués.')
CODIGO = [('histograma_area.py', t('histograma de área no Earth Engine (mapa inteiro, por bioma)', 'area histogram in Earth Engine (whole map, by biome)', 'histograma de área en Earth Engine (mapa completo, por bioma)')),
          ('analise_histograma.py', t('leitura do histograma e métricas', 'histogram reading and metrics', 'lectura del histograma y métricas')),
          ('metodos.py', t('métodos de divisão em faixas', 'classification methods', 'métodos de división en rangos')),
          ('cores.py', t('cores: OKLab, simulação de daltonismo e distâncias', 'colors: OKLab, color blindness simulation and distances', 'colores: OKLab, simulación de daltonismo y distancias')),
          ('figuras_legenda.py', t('números, figuras e dados das roscas', 'numbers, figures and donut data', 'números, figuras y datos de las roscas')),
          ('grades.py', t('recortes do mapa para esta página (1)', 'map crops for this page (1)', 'recortes del mapa para esta página (1)')),
          ('grades2.py', t('recortes do mapa para esta página (2)', 'map crops for this page (2)', 'recortes del mapa para esta página (2)')),
          ('biomas_grade.py', t('limites dos biomas no mapa do Brasil desta página', 'biome limits on the Brazil map of this page', 'límites de los biomas en el mapa de Brasil de esta página')),
          ('dados_estudo.py', t('conversão dos recortes em PNG', 'conversion of the crops to PNG', 'conversión de los recortes a PNG')),
          ('monta_estudo.py', t('montagem desta página', 'build of this page', 'armado de esta página'))]
DADOS = [('histograma_area_2025.csv', t('histograma de área de 2025: bioma, grupo, valor (t C/ha) e área (ha)', '2025 area histogram: biome, group, value (t C/ha) and area (ha)', 'histograma de área de 2025: bioma, grupo, valor (t C/ha) y área (ha)')),
         ('numeros_legenda.json', t('números das tabelas e figuras', 'numbers in the tables and figures', 'números de las tablas y figuras')),
         ('paletas_candidatas.json', t('cores-âncora das paletas', 'palette anchor colors', 'colores ancla de las paletas'))]
REFS = [('Crameri, F. (2018). Scientific colour maps. Zenodo.', 'https://doi.org/10.5281/zenodo.1243862'),
        ('Crameri, F., Shephard, G. E. & Heron, P. J. (2020). The misuse of colour in science communication. Nature Communications, 11, 5444.', 'https://doi.org/10.1038/s41467-020-19160-7'),
        ('Brewer, C. A. & Pickle, L. (2002). Evaluation of methods for classifying epidemiological data on choropleth maps in series. Annals of the Association of American Geographers, 92(4), 662–681.', 'https://doi.org/10.1111/1467-8306.00310'),
        ('Evans, I. S. (1977). The selection of class intervals. Transactions of the Institute of British Geographers, 2(1), 98–124.', 'https://doi.org/10.2307/622195'),
        ('Fisher, W. D. (1958). On grouping for maximum homogeneity. Journal of the American Statistical Association, 53(284), 789–798.', 'https://doi.org/10.1080/01621459.1958.10501479'),
        ('Harrower, M. & Brewer, C. A. (2003). ColorBrewer.org: an online tool for selecting colour schemes for maps. The Cartographic Journal, 40(1), 27–37.', 'https://doi.org/10.1179/000870403235002042'),
        ('Hill, M. O. (1973). Diversity and evenness: a unifying notation and its consequences. Ecology, 54(2), 427–432.', 'https://doi.org/10.2307/1934352'),
        ('Jenks, G. F. (1967). The data model concept in statistical mapping. International Yearbook of Cartography, 7, 186–190.', ''),
        ('Jenks, G. F. & Caspall, F. C. (1971). Error on choroplethic maps: definition, measurement, reduction. Annals of the Association of American Geographers, 61(2), 217–244.', 'https://doi.org/10.1111/j.1467-8306.1971.tb00779.x'),
        ('Jiang, B. (2013). Head/tail breaks: a new classification scheme for data with a heavy-tailed distribution. The Professional Geographer, 65(3), 482–494.', 'https://doi.org/10.1080/00330124.2012.700499'),
        ('Jost, L. (2006). Entropy and diversity. Oikos, 113(2), 363–375.', 'https://doi.org/10.1111/j.2006.0030-1299.14714.x'),
        ('Kovesi, P. (2015). Good colour maps: how to design them. arXiv:1509.03700.', 'https://arxiv.org/abs/1509.03700'),
        ('Machado, G. M., Oliveira, M. M. & Fernandes, L. A. F. (2009). A physiologically-based model for simulation of color vision deficiency. IEEE Transactions on Visualization and Computer Graphics, 15(6), 1291–1298.', 'https://doi.org/10.1109/TVCG.2009.113'),
        ('Nuñez, J. R., Anderton, C. R. & Renslow, R. S. (2018). Optimizing colormaps with consideration for color vision deficiency to enable accurate interpretation of scientific data. PLOS ONE, 13(7), e0199239.', 'https://doi.org/10.1371/journal.pone.0199239'),
        ('Ottosson, B. (2020). A perceptual color space for image processing.', 'https://bottosson.github.io/posts/oklab/'),
        ('Slocum, T. A., McMaster, R. B., Kessler, F. C. & Howard, H. H. (2009). Thematic cartography and geovisualization (3rd ed.). Pearson.', ''),
        ('van der Walt, S. & Smith, N. (2015). A better default colormap for Matplotlib. SciPy 2015.', 'https://bids.github.io/colormap/')]

# ---------------------------------------------------------------- HTML
def fig(n, arq, cap, mapa=False):
    return (f'<figure class="es-fig{" es-mapa" if mapa else ""}"><img src="estudo/img/{arq}.webp" alt="{ALT[arq]}" loading="lazy">'
            f'<figcaption><b>{FIG} {n}.</b> <span>{cap}</span></figcaption></figure>')

linhas = []
for r in N['metodos']:
    cls = ' class="es-adot"' if r['metodo'] == 'Faixas adotadas' else ''
    linhas.append(f'<tr{cls}><td>{r["metodo"]}</td><td class="num">{r["faixas"]}</td><td class="num">{f(r["GVF"], 3)}</td><td class="num">{f(r["GVF_log"], 3)}</td>'
                  f'<td class="num">{f(r["efetivas"])}</td><td class="num">{r["maior"]}</td><td class="num">{f(r["grupos"], 2)}</td></tr>')
tab1 = ('<div class="tabela"><table><caption><b>' + TAB + ' 1.</b> <span>' + TB1 + '</span></caption><thead><tr>'
        + ''.join(f'<th{" class=num" if i else ""}>{c}</th>' for i, c in enumerate(COLS)) + '</tr></thead><tbody>' + ''.join(linhas) + '</tbody></table></div>')
import sys as _s; _s.path.insert(0, str(AQUI))
from cores import rampa_uniforme as _ru, avalia as _av
_n = 13
_lin = []
for _i, _k in enumerate(['logo_suave', 'atual', 'logo_grafite', 'logo_clara', 'viridis', 'cividis', 'batlow', 'ylgnbu', 'equipe', 'equipe2', 'equipe3']):
    _anc = PAL[_k]
    _c = _anc if len(_anc) == _n else _ru(_anc, _n)
    _a = _av(_c)
    _est = ' ★' if _k == 'logo_suave' else ''
    _lin.append('<tr' + (' class="es-adot"' if _est else '') + '><td><b class="let">' + 'ABCDEFGHIJK'[_i] + '</b> ' + '<span>' + PALNOMES.get(_k, _k) + '</span>' + _est + '</td>'
                + ''.join('<td class="num' + (' ruim' if _a[v]['min_viz'] < 5 else '') + '">' + f(_a[v]['min_viz']) + '</td>' for v, _ in VIS_N) + '</tr>')
tab2 = ('<div class="tabela"><table><caption><b>' + TAB + ' 2.</b> <span>' + TB2 + '</span></caption><thead><tr><th>' + G_PAL + '</th>'
        + ''.join('<th class="num">' + nm + '</th>' for _, nm in VIS_N) + '</tr></thead><tbody>' + ''.join(_lin) + '</tbody></table></div>')
FXE = []
_mk = {'Intervalos iguais': 'iguais', 'Mesmo carbono por faixa': 'carbono', 'Progressão geométrica': 'geom', 'Quebras naturais (Jenks)': 'jenkslin', 'Cabeça e cauda': 'cauda'}
for _r in N['metodos']:
    if _r['metodo'] in _mk:
        _en, _es = NOMES[_r['metodo']]
        _q = len(_r['limites']) + 1
        FXE.append([_mk[_r['metodo']], f"{_r['metodo']} ({_q})", f"{_en} ({_q})", f"{_es} ({_q})", _r['limites']])
cod = ''.join(f'<li><a href="estudo/codigo/{a}"><code>{a}</code></a> <span>{d}</span></li>' for a, d in CODIGO)
dad = ''.join(f'<li><a href="estudo/codigo/{a}"><code>{a}</code></a> <span>{d}</span></li>' for a, d in DADOS)
refs = ''.join(f'<li><span>{r}</span>{" <a href=" + chr(34) + u + chr(34) + ">" + u.replace("https://", "") + "</a>" if u else ""}</li>' for r, u in REFS)

leg = (LEG / 'index.html').read_text(encoding='utf8')
head_css = re.search(r':root \{.*?\n\}\n:root\[data-theme="dark"\] \{.*?\n\}\n', leg, re.S).group(0)
FONTES = re.search(r'<link rel="preconnect".*?rel="stylesheet">', leg, re.S).group(0)

ARTIGO = f'''      <article class="card">
        <h2>{A_H}</h2>
        <p class="autor">{AUTOR}</p>
        <div class="resumo"><h3 style="margin-top:0">{RES_H}</h3><p>{RES}</p></div>
        <h3>{S0}</h3><p>{P0}</p>
        <h3>{S1}</h3><p>{P1}</p>
        <h3>{S2}</h3><p>{P2a}</p><p>{P2c}</p>
        <h3>{S3}</h3><p>{P3a}</p>
        {fig(1, 'distribuicao', F1)}
        <p>{P3b}</p>
        {tab1}
        {fig(2, 'metodos', F2)}
        <p>{P3c}</p>
        {fig(3, 'numero_faixas', F3)}
        <h3>{S4}</h3><p>{P4a}</p><p>{P4c}</p><p>{P4b}</p>
        {fig(4, 'onde_075', F4)}
        <h3>{S5}</h3><p>{P5}</p>
        {tab2}
        <h3>{S6}</h3><p>{P6}</p>
        <h3>{S9}</h3><p>{P9}</p>
        <h3>{S10}</h3><p>{P10}</p>
        <p class="aviso-fig">{AVISO_FIG}</p>
        <h3>{S7}</h3><ul class="lista">{cod}{dad}</ul>
        <h3>{S8}</h3><ul class="lista refs">{refs}</ul>
      </article>
'''
HTML = f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{TIT} · Explorador do carbono na biomassa</title>
{FONTES}
<style>
/* Estudo de faixas e cores (15/12/2026). Gerada por monta_estudo.py (pasta integracao_v1/paleta). */
{head_css}* {{ box-sizing: border-box; }}
[hidden] {{ display: none !important; }}
body {{ margin: 0; background: var(--page); color: var(--ink); font: 15px/1.55 var(--body); -webkit-font-smoothing: antialiased; overflow-x: hidden; }}
a {{ color: var(--accent); }}
.wrap {{ max-width: 1280px; margin: 0 auto; padding: 14px 18px 60px; }}
h1 {{ font: 600 clamp(1.5rem, 3vw, 2.1rem)/1.15 var(--display); margin: 4px 0 6px; }}
.sobre {{ font: 600 0.75rem/1 var(--mono); letter-spacing: .04em; text-transform: uppercase; color: var(--muted); margin: 0; }}
.cabeca p.lead {{ color: var(--ink-2); max-width: 80ch; margin: 0; }}
.indice {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 12px 0 16px; padding-bottom: 12px; border-bottom: 1px solid var(--axis); }}
.indice a {{ font-size: .85rem; font-weight: 600; color: var(--ink-2); text-decoration: none; padding: 4px 10px; border-radius: 8px; background: var(--paper-2); }}
.indice a[aria-current] {{ background: var(--ink); color: var(--page); }}
.card {{ background: var(--surface); border-radius: 14px; box-shadow: var(--shadow); padding: 14px 16px; }}
.card h3 {{ margin: 0 0 2px; font-size: 1.02rem; }}
.sub {{ margin: 0 0 10px; color: var(--muted); font-size: .86rem; }}
/* layout: coluna de chips + conteúdo */
.es {{ display: grid; grid-template-columns: 264px minmax(0, 1fr); gap: 18px; align-items: start; }}
.ctl {{ position: sticky; top: 10px; max-height: calc(100vh - 20px); overflow-y: auto; padding: 12px; }}
.grupo + .grupo {{ margin-top: 12px; }}
.grupo > b {{ display: block; font: 600 .72rem/1.2 var(--mono); text-transform: uppercase; letter-spacing: .04em; color: var(--muted); margin-bottom: 6px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.chip {{ border: 1px solid var(--axis); background: var(--surface); color: var(--ink); border-radius: 999px; padding: 4px 10px; font-size: .82rem; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }}
.chip[aria-pressed="true"] {{ background: var(--ink); color: var(--page); border-color: var(--ink); }}
.chip .gr {{ width: 34px; height: 10px; border-radius: 3px; box-shadow: inset 0 0 0 1px rgba(0,0,0,.12); }}
.chip .bola {{ width: 12px; height: 12px; border-radius: 50%; box-shadow: inset 0 0 0 1px rgba(0,0,0,.2); }}
.ctl .chip {{ white-space: normal; text-align: left; }}
.ctl {{ overflow-x: hidden; }}
.mais {{ display: none; }}
.inv-l {{ margin-top: 6px; }}
.link-btn {{ margin-top: 14px; width: 100%; border: 1px dashed var(--axis); background: transparent; color: var(--ink-2); border-radius: 8px; padding: 6px; cursor: pointer; font-size: .8rem; }}
.conteudo {{ display: flex; flex-direction: column; gap: 18px; min-width: 0; }}
.mapa-box {{ position: relative; border-radius: 10px; overflow: hidden; background: var(--paper-2); }}
#mapa {{ display: block; width: 100%; touch-action: none; cursor: grab; }}
#mapa.arrasta {{ cursor: grabbing; }}
.zoom {{ position: absolute; right: 8px; top: 8px; display: flex; flex-direction: column; gap: 4px; }}
.zoom button {{ width: 34px; height: 34px; border-radius: 8px; border: 1px solid var(--axis); background: var(--surface); color: var(--ink); font-size: 1.1rem; cursor: pointer; }}
.zoom button.txt {{ width: auto; height: 26px; font-size: .72rem; padding: 0 6px; }}
.reg-nome {{ position: absolute; left: 8px; top: 8px; background: color-mix(in srgb, var(--surface) 88%, transparent); border-radius: 6px; padding: 2px 8px; font-size: .78rem; font-weight: 600; }}
.pal-nome {{ top: auto; bottom: 8px; }}
.let {{ display: inline-grid; place-items: center; min-width: 18px; height: 18px; border-radius: 5px; background: var(--ink); color: var(--page); font: 700 .72rem/1 var(--mono); padding: 0 3px; }}
.chip[aria-pressed="true"] .let {{ background: var(--page); color: var(--ink); }}
.legenda {{ margin-top: 10px; }}
.leg-barra {{ display: flex; height: 18px; border-radius: 4px; overflow: hidden; box-shadow: inset 0 0 0 1px var(--ring); }}
.leg-barra span {{ flex: 1; }}
.leg-barra span.z {{ flex: 0 0 26px; margin-right: 3px; }}
.leg-rot {{ position: relative; height: 16px; font: 500 .7rem/16px var(--mono); color: var(--ink-2); margin-left: 29px; }}
.leg-rot span {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}
.leg-rot span.z {{ left: -16px !important; }}
.leg-un {{ font-size: .75rem; color: var(--muted); margin-top: 2px; }}
.notas {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; font-size: .76rem; }}
.notas span {{ padding: 2px 8px; border-radius: 6px; background: var(--paper-2); }}
.notas span.ruim {{ background: var(--warn-bg); color: var(--warn); font-weight: 600; }}
.minis {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 12px; }}
.visoes {{ grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); }}
.mini {{ border: 2px solid transparent; border-radius: 10px; padding: 6px; cursor: pointer; background: var(--page); }}
.mini[aria-pressed="true"] {{ border-color: var(--ink); }}
.mini canvas {{ display: block; width: 100%; border-radius: 6px; background: var(--paper-2); }}
.mini .nm {{ display: flex; justify-content: space-between; gap: 6px; font-size: .82rem; font-weight: 600; margin: 4px 2px 3px; }}
.mini .nm small {{ font: 500 .7rem var(--mono); color: var(--muted); }}
.mini .nm small.ruim {{ color: var(--warn); }}
.mini .gr {{ height: 8px; border-radius: 3px; display: flex; overflow: hidden; }}
.mini .gr i {{ flex: 1; }}
/* roscas */
.ros-bio {{ margin-bottom: 10px; }}
.roscas {{ display: grid; grid-template-columns: minmax(220px, 1.3fr) repeat(2, minmax(0, 1fr)); grid-template-rows: auto auto; gap: 10px 16px; align-items: center; }}
.rosca {{ text-align: center; min-width: 0; }}
.rosca.grande {{ grid-row: span 2; }}
.rosca svg {{ width: 100%; max-width: 150px; height: auto; display: block; margin: 0 auto; overflow: visible; }}
.rosca.grande svg {{ max-width: 260px; }}
.rosca path {{ stroke: var(--surface); stroke-width: 1.2; cursor: pointer; }}
.rosca path.on {{ stroke: var(--ink); stroke-width: 2; }}
.rosca .t {{ font-size: .84rem; font-weight: 600; margin-top: 4px; }}
.rosca .m {{ font: 500 .72rem var(--mono); color: var(--muted); }}
.ros-dica {{ min-height: 22px; margin-top: 10px; font-size: .84rem; color: var(--ink-2); text-align: center; }}
/* artigo */
article.card {{ padding: 18px 22px; }}
article h2 {{ font: 600 1.35rem/1.2 var(--display); margin: 0 0 8px; }}
article h3 {{ font-size: 1.05rem; margin: 22px 0 6px; }}
article p {{ max-width: 78ch; color: var(--ink-2); margin: 0 0 10px; }}
.resumo {{ background: var(--paper-2); border-radius: 10px; padding: 10px 14px; }}
.resumo p {{ margin: 0; color: var(--ink); }}
.es-fig {{ margin: 10px 0 16px; }}
.es-fig img {{ width: 100%; height: auto; display: block; border-radius: 6px; background: #fff; }}
.es-mapa img {{ max-width: 600px; margin: 0 auto; }}
figcaption, caption {{ font-size: .84rem; color: var(--ink-2); margin-top: 6px; text-align: left; caption-side: top; padding-bottom: 6px; max-width: 90ch; }}
.tabela {{ overflow-x: auto; margin: 10px 0 16px; }}
table {{ border-collapse: collapse; width: 100%; font-size: .84rem; }}
th, td {{ padding: 5px 8px; border-bottom: 1px solid var(--grid); text-align: left; }}
th {{ font-weight: 600; color: var(--ink-2); }}
.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
tr.es-adot td, tr.atual td {{ font-weight: 700; }}
td.ruim {{ background: var(--warn-bg); color: var(--warn); font-weight: 600; }}
.dica {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px; margin: 0 0 12px; font-size: .82rem; }}
.dica span {{ padding: 2px 8px; border-radius: 6px; font-weight: 600; }}
.dica .ok {{ background: var(--accent-weak); color: var(--ok); }}
.dica .ruim {{ background: var(--warn-bg); color: var(--warn); }}
.dica small {{ flex-basis: 100%; color: var(--muted); font-size: .76rem; }}
.mini .nm small.bom {{ color: var(--ok); }}
.sub-g {{ margin: 10px 0 5px; padding-top: 8px; border-top: 1px dashed var(--axis); font-size: .74rem; color: var(--muted); }}
.descart .chip {{ border-style: dashed; color: var(--muted); background: transparent; }}
.descart .chip[aria-pressed="true"] {{ background: var(--warn-bg); color: var(--warn); border-color: var(--warn); }}
.aviso-desc {{ margin-top: 8px; background: var(--warn-bg); color: var(--warn); border-radius: 8px; padding: 6px 10px; font-size: .82rem; }}
.ee-bt {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
.link-btn.ee {{ display: inline-block !important; width: auto; text-decoration: none; text-align: center; }}
.ee-cod {{ max-height: 280px; overflow: auto; background: var(--surface-2, rgba(0,0,0,.04)); border-radius: 8px; padding: 10px 12px; font-size: .74rem; line-height: 1.45; white-space: pre; margin: 0; }}
.ee-det summary {{ cursor: pointer; font-size: .85rem; font-weight: 600; margin: 4px 0 8px; }}
.estrela {{ font-size: .76rem; color: var(--muted); margin: 10px 0 0; }}
.aviso-fig {{ font-size: .8rem; color: var(--muted); }}
.autor {{ font-size: .88rem; color: var(--ink-2); margin: 0 0 12px; }}
ul.lista {{ padding-left: 18px; margin: 0 0 10px; }}
ul.lista li {{ margin: 3px 0; color: var(--ink-2); font-size: .9rem; }}
ul.refs li {{ font-size: .85rem; }}
/* painel de paletas */
.es.painel {{ grid-template-columns: 236px minmax(0, 1.15fr) minmax(300px, 0.85fr); }}
.painel .dir {{ position: sticky; top: 10px; display: flex; flex-direction: column; gap: 12px; max-height: calc(100vh - 20px); overflow-y: auto; min-width: 0; }}
.painel .meio {{ display: flex; flex-direction: column; gap: 18px; min-width: 0; }}
#fixos-l {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
#fixos-l .mini .nm {{ font-size: .74rem; align-items: center; }}
.tira {{ border: 0; background: var(--paper-2); color: var(--ink-2); border-radius: 6px; cursor: pointer; padding: 0 6px; font-size: .9rem; line-height: 1.2; }}
.tpal-box {{ max-height: 72vh; overflow: auto; margin-top: 8px; }}
#tpal th {{ position: sticky; top: 0; background: var(--surface); z-index: 1; }}
#tpal th.ord {{ cursor: pointer; white-space: nowrap; }}
#tpal th.ord.on {{ text-decoration: underline; color: var(--ink); }}
#tpal tbody tr {{ cursor: pointer; }}
#tpal tbody tr:hover td {{ background: var(--paper-2); }}
#tpal {{ font-size: .78rem; }}
#tpal th, #tpal td {{ padding: 4px 5px; }}
#tpal td {{ white-space: nowrap; }}
#tpal td:nth-child(2) {{ white-space: normal; min-width: 150px; line-height: 1.25; }}
#tpal td.ruim {{ background: transparent; color: var(--warn); font-weight: 500; }}
.tgr {{ display: inline-flex; width: 64px; height: 10px; border-radius: 3px; overflow: hidden; margin-right: 6px; vertical-align: middle; box-shadow: inset 0 0 0 1px rgba(0,0,0,.1); }}
.tgr i {{ flex: 1; }}
small.tg {{ color: var(--muted); font-size: .7rem; }}
.pino {{ border: 0; background: none; cursor: pointer; opacity: .3; font-size: .9rem; padding: 0; }}
.pino.on {{ opacity: 1; }}
.ruim-t {{ color: var(--warn); font-weight: 700; }}
#c-filt, #c-vc, #c-mat, #c-vista {{ margin-top: 6px; align-items: center; }}
.chips .rot {{ font-size: .78rem; color: var(--muted); margin-right: 2px; }}
.tgr.g {{ width: 100%; min-width: 260px; height: 22px; border-radius: 5px; margin: 2px 0 3px; }}
#tpal td.larga {{ min-width: 280px; }}
.tpal-n {{ margin: 10px 0 0; font-size: .9rem; }}
.tpal-n b {{ font-size: 1.1rem; }}
@media (max-width: 1100px) {{
  .es.painel {{ grid-template-columns: minmax(0, 1fr); }}
  .painel .dir {{ position: static; max-height: none; overflow: visible; }}
  .painel .meio {{ order: 3; }}
}}
/* celular */
@media (max-width: 900px) {{
  .wrap {{ padding: 10px 12px 50px; }}
  .es {{ grid-template-columns: minmax(0, 1fr); }}
  .ctl, .grupo, .chips, .card {{ min-width: 0; }}
  .ctl {{ position: sticky; top: 0; z-index: 30; max-height: none; overflow: visible; border-radius: 0 0 12px 12px; margin: 0 -12px; padding: 8px 12px; }}
  .chips {{ flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }}
  .chips::-webkit-scrollbar {{ display: none; }}
  .ctl .chip {{ white-space: nowrap; }}
  .grupo + .grupo {{ margin-top: 8px; }}
  .grupo > b {{ margin-bottom: 4px; }}
  .ctl:not(.aberto) .grupo.oc {{ display: none; }}
  .mais {{ display: block; margin-top: 8px; width: 100%; border: 0; background: var(--paper-2); color: var(--ink-2); border-radius: 8px; padding: 6px; font-size: .8rem; font-weight: 600; }}
  .link-btn, .estrela {{ display: none; }}
  .ctl.aberto .estrela {{ display: block; }}
  .ctl.aberto .link-btn {{ display: block; margin-top: 8px; }}
  .leg-rot span:nth-child(2n+3) {{ display: none; }}
  .roscas {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .rosca.grande {{ grid-column: 1 / -1; grid-row: auto; }}
  .rosca.grande svg {{ max-width: 210px; }}
  .minis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
  .mini .nm {{ font-size: .74rem; }}
  article.card {{ padding: 14px; }}
}}
</style>
</head>
<body>
<script src="../topo.js?v=27" data-pagina="legenda"></script>
<main class="wrap">
  <div class="cabeca">
    <p class="sobre">{SOBRE}</p>
    <h1>{TIT}</h1>
    <p class="lead">{LEAD}</p>
  </div>
  <nav class="indice"><a href="./" aria-current="page">{NAV2}</a><a href="painel/">{NAV4}</a><a href="resumo/">{NAV3}</a><a href="oficial/">{NAV1D}</a></nav>

  <div class="es">
    <aside class="card ctl" id="ctl">
      <div class="grupo"><b>{G_PAL}</b><div class="chips" id="c-pal"></div><div class="chips inv-l"><button type="button" class="chip" id="inv" aria-pressed="false">⇄ {INV}</button></div></div>
      <div class="grupo oc"><b>{G_VIS}</b><div class="chips" id="c-vis"></div></div>
      <div class="grupo oc"><b>{G_REG}</b><div class="chips" id="c-reg"></div></div>
      <div class="grupo oc"><b>{G_FX}</b><div class="chips" id="c-fx"></div>
        <p class="sub-g">{G_DESC}</p><div class="chips descart" id="c-fx2"></div></div>
      <div class="grupo oc"><b>{G_ZERO}</b><div class="chips" id="c-zero"></div></div>
      <button class="mais" id="mais" type="button" aria-expanded="false">{MAIS}</button>
      <p class="estrela">{ESTRELA}</p>
      <button class="link-btn" id="link" type="button">{COMPART}</button>
    </aside>

    <div class="conteudo">
      <div class="card">
        <h3>{H_MAPA}</h3>
        <p class="sub">{S_MAPA}</p>
        <div class="mapa-box">
          <canvas id="mapa" aria-label="{H_MAPA}"></canvas>
          <div class="reg-nome" id="reg-nome"></div>
          <div class="reg-nome pal-nome" id="pal-nome"></div>
          <div class="zoom">
            <button type="button" id="z-mais" title="{APROX}" aria-label="{APROX}">+</button>
            <button type="button" id="z-menos" title="{AFAST}" aria-label="{AFAST}">−</button>
            <button type="button" id="z-tudo" class="txt">{VER_TUDO}</button>
          </div>
        </div>
        <div class="legenda" id="legenda"></div>
        <div class="notas" id="notas"></div>
      </div>

      <div class="card">
        <h3>{H_ROS}</h3>
        <p class="sub">{S_ROS}</p>
        <div class="chips ros-bio" id="c-bio"></div>
        <div class="roscas" id="roscas"></div>
        <div class="ros-dica" id="ros-dica"></div>
      </div>

      <div class="card">
        <h3>{H_VIS}</h3>
        <p class="sub">{S_VIS}</p>
        <div class="dica"><b>{DICA_N}</b> <span class="ok">{DICA_OK}</span> <span class="ruim">{DICA_RU}</span> <small>{DICA_F}</small></div>
        <div class="minis visoes" id="visoes"></div>
      </div>

      <div class="card">
        <h3>{H_TODAS}</h3>
        <p class="sub">{S_TODAS}</p>
        <div class="dica"><b>{DICA_N}</b> <span class="ok">{DICA_OK}</span> <span class="ruim">{DICA_RU}</span> <small>{DICA_F}</small></div>
        <div class="minis" id="minis"></div>
      </div>

      <div class="card">
        <h3>{H_EE}</h3>
        <p class="sub">{S_EE}</p>
        <div class="ee-bt"><button class="link-btn ee" id="ee-copia" type="button">{EE_COP}</button><a class="link-btn ee" href="https://code.earthengine.google.com/" target="_blank" rel="noopener">{EE_ABRE}</a></div>
        <details class="ee-det"><summary>{EE_VER}</summary><pre class="ee-cod" id="ee-cod"></pre></details>
      </div>

    </div>
  </div>
</main>
<script>
window.PAL_ANC = {json.dumps(PAL)}; window.ESTUDO_BASE = "estudo/"; window.FX_EXTRA = {json.dumps(FXE, ensure_ascii=False)};
</script>
<script src="estudo/estudo.js?v=21"></script>
</body>
</html>
'''
import subprocess
_head = HTML[:HTML.index('<body>')]
RESUMO = (_head + '<body>\n<script src="../../topo.js?v=27" data-pagina="legenda"></script>\n<main class="wrap" style="max-width:980px">\n'
          + f'  <div class="cabeca"><p class="sobre">{SOBRE}</p><h1>{NAV3}</h1><p class="lead">{TIT}</p></div>\n'
          + f'  <nav class="indice"><a href="../">{NAV2}</a><a href="../painel/">{NAV4}</a><a href="./" aria-current="page">{NAV3}</a><a href="../oficial/">{NAV1D}</a></nav>\n'
          + ARTIGO.replace('src="estudo/img/', 'src="../estudo/img/').replace('href="estudo/codigo/', 'href="../estudo/codigo/')
          + '</main>\n</body>\n</html>\n')
EST.mkdir(exist_ok=True)
if (EST / 'index.html').exists():
    (EST / 'index.html').unlink()
for sub in ('img', 'dados', 'codigo'):
    (EST / sub).mkdir(exist_ok=True)
for a in ALT:
    shutil.copy(AQUI / 'legenda_faixas' / f'{a}.webp', EST / 'img' / f'{a}.webp')
for p in (AQUI / 'estudo_dados').glob('*.*'):
    shutil.copy(p, EST / 'dados' / p.name)
for a, _ in CODIGO + DADOS:
    shutil.copy(AQUI / a, EST / 'codigo' / a)
shutil.copy(AQUI / 'estudo.js', EST / 'estudo.js')
for velho in (EST / 'dados' / 'amostra.json', EST / 'img' / 'faixa_075.webp', EST / 'codigo' / 'amostra_pontos.py', EST / 'codigo' / 'amostra_pontos_2025.csv'):
    if velho.exists():
        velho.unlink()
if (LEG / 'faixas').exists():
    shutil.rmtree(LEG / 'faixas')

# legenda atual (versão publicada no main) vai para legenda/oficial/, com o link para o estudo
rel = (LEG / 'index.html').relative_to(SITE.parents[4]).as_posix()
orig = subprocess.run(['git', '-C', str(SITE.parents[4]), 'show', '4d6c443:' + rel], capture_output=True, text=True, encoding='utf8', check=True).stdout
orig = re.sub(r'src="\.\./topo\.js\?v=\d+"', 'src="../../topo.js?v=27"', orig)
orig = orig.replace('<nav class="indice" aria-label="Seções da página">', f'<nav class="indice" aria-label="Seções da página">\n    <a href="../">{NAV2}</a>\n    <a href="../painel/">{NAV4}</a>\n    <a href="../resumo/">{NAV3}</a>', 1)
orig = orig.replace('<a href="#oficial">Legenda oficial</a>', f'<a href="#oficial" aria-current="page">{NAV1D}</a>', 1)
orig = orig.replace('  <div id="recebida"', f'  <div class="em-disc" style="background:var(--warn-bg);color:var(--warn);border-radius:10px;padding:10px 14px;margin:0 0 16px;font-size:.92rem"><b>{DISC_B}</b> <span>{DISC_T}</span> <a href="../" style="color:inherit;font-weight:600">{DISC_A}</a></div>\n  <div id="recebida"', 1)
(LEG / 'oficial').mkdir(exist_ok=True)
(LEG / 'oficial' / 'index.html').write_text(orig, encoding='utf8')
(LEG / 'index.html').write_text(HTML, encoding='utf8')
_ini = HTML.index('  <div class="es">'); _fim = HTML.index('</main>')
_ctl = HTML[HTML.index('    <aside class="card ctl" id="ctl">'):HTML.index('    </aside>') + len('    </aside>')]
_mapa = HTML[HTML.index('      <div class="card">\n        <h3>{H_MAPA}'.format(H_MAPA=H_MAPA)):HTML.index('      <div class="card">\n        <h3>{H_ROS}'.format(H_ROS=H_ROS))]
_ros = HTML[HTML.index('      <div class="card">\n        <h3>{H_ROS}'.format(H_ROS=H_ROS)):HTML.index('      <div class="card">\n        <h3>{H_TODAS}'.format(H_TODAS=H_TODAS))]
PAINEL = (HTML[:_ini].replace(f'<h1>{TIT}</h1>', f'<h1>{NAV4}</h1>').replace(f'<p class="lead">{LEAD}</p>', f'<p class="lead">{P_LEAD}</p>')
          .replace(f'<a href="./" aria-current="page">{NAV2}</a><a href="painel/">{NAV4}</a><a href="resumo/">{NAV3}</a><a href="oficial/">{NAV1D}</a>',
                   f'<a href="../">{NAV2}</a><a href="./" aria-current="page">{NAV4}</a><a href="../resumo/">{NAV3}</a><a href="../oficial/">{NAV1D}</a>')
          + '  <div class="es painel">\n' + _ctl + '\n    <div class="meio">\n'
          + f'      <div class="card">\n        <h3>{H_TAB}</h3>\n        <p class="sub">{S_TAB}</p>\n        <div class="chips" id="c-grp"></div>\n        <div class="chips" id="c-filt"></div>\n        <div class="chips" id="c-vc"></div>\n        <div class="chips" id="c-mat"></div>\n        <div class="chips" id="c-vista"></div>\n        <p class="tpal-n" id="tpal-n"></p>\n'
          + '        <div class="tabela tpal-box"><table id="tpal"></table></div>\n        <button class="link-btn" id="tpal-mais" type="button"></button>\n      </div>\n'
          + _ros + '    </div>\n    <div class="dir">\n' + _mapa
          + f'      <div class="card" id="fixos">\n        <h3>{H_FIX}</h3>\n        <div id="fixos-l"></div>\n      </div>\n    </div>\n  </div>\n'
          + HTML[_fim:].replace('window.ESTUDO_BASE = "estudo/"', 'window.ESTUDO_BASE = "../estudo/"').replace('src="estudo/estudo.js', 'src="../estudo/estudo.js'))
PAINEL = PAINEL.replace('src="../topo.js', 'src="../../topo.js')
PAINEL = PAINEL.replace('<main class="wrap">', '<main class="wrap" style="max-width:1680px">', 1)
(LEG / 'painel').mkdir(exist_ok=True)
(LEG / 'painel' / 'index.html').write_text(PAINEL, encoding='utf8')
(LEG / 'resumo').mkdir(exist_ok=True)
(LEG / 'resumo' / 'index.html').write_text(RESUMO, encoding='utf8')

dic = (SITE / 'i18n-dict.js').read_text(encoding='utf8')
dic = re.sub(r'/\* ---- legenda: faixas ---- \*/\nObject\.assign\(window\.MBI18N_DICT, \{.*?\n\}\);\n', '', dic, flags=re.S)
dic = re.sub(r'/\* ---- legenda: estudo ---- \*/\nObject\.assign\(window\.MBI18N_DICT, \{.*?\n\}\);\n', '', dic, flags=re.S)
bloco = '/* ---- legenda: estudo ---- */\nObject.assign(window.MBI18N_DICT, {\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(list(v), ensure_ascii=False)}' for k, v in T.items()) + '\n});\n'
dic = dic.replace('// cabeçalhos dos CSV', bloco + '// cabeçalhos dos CSV', 1)
(SITE / 'i18n-dict.js').write_text(dic, encoding='utf8')
print('ok', len(T), 'textos')
