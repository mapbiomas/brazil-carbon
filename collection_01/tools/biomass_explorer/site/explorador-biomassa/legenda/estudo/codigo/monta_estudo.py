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
S_ROS = t('Parte da área de cada grupo de cobertura em cada faixa, com as faixas e cores escolhidas. Amostra de pixels de 2025. Passe o dedo ou o mouse numa fatia para ver os números.',
          'Share of the area of each land cover group in each class, with the chosen classes and colors. Pixel sample from 2025. Hover or tap a slice to see the numbers.',
          'Parte del área de cada grupo de cobertura en cada rango, con los rangos y colores elegidos. Muestra de píxeles de 2025. Pase el dedo o el mouse por una porción para ver los números.')
NAV3 = t('Resumo científico', 'Scientific summary', 'Resumen científico')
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
            'viridis': 'Viridis', 'cividis': 'Cividis', 'batlow': 'Batlow', 'ylgnbu': t('Amarelo ao azul', 'Yellow to blue', 'Amarillo a azul')}
VIS_N = [('normal', t('Comum', 'Normal', 'Común')), ('protan', t('Protanopia', 'Protanopia', 'Protanopía')), ('deutan', t('Deuteranopia', 'Deuteranopia', 'Deuteranopía')),
         ('tritan', t('Tritanopia', 'Tritanopia', 'Tritanopía')), ('cinza', t('Tons de cinza', 'Grayscale', 'Tonos de gris'))]
DICA_N = t('Como ler o número no canto:', 'How to read the number in the corner:', 'Cómo leer el número en la esquina:')
DICA_OK = t('✓ 5 ou mais: as faixas vizinhas se distinguem', '✓ 5 or more: neighboring classes can be told apart', '✓ 5 o más: los rangos vecinos se distinguen')
DICA_RU = t('⚠ abaixo de 5: faixas vizinhas começam a se confundir', '⚠ below 5: neighboring classes start to look alike', '⚠ por debajo de 5: los rangos vecinos empiezan a confundirse')
DICA_F = t('É a menor diferença de cor entre duas faixas vizinhas (OKLab × 100), com daltonismo simulado como em Machado et al. (2009).',
           'It is the smallest color difference between two neighboring classes (OKLab × 100), with color blindness simulated as in Machado et al. (2009).',
           'Es la menor diferencia de color entre dos rangos vecinos (OKLab × 100), con daltonismo simulado como en Machado et al. (2009).')
G_DESC = t('Descartadas pelo estudo, só para comparar:', 'Discarded by the study, for comparison only:', 'Descartados por el estudio, solo para comparar:')
H_EE = t('Ver no Code Editor do Earth Engine', 'See it in the Earth Engine Code Editor', 'Verlo en el Code Editor de Earth Engine')
S_EE = t('Um código só, com as mesmas paletas, faixas e cores do zero desta página. Cole no Code Editor e clique em Run: um painel à esquerda deixa escolher ano, paleta, faixas e zero. Para criar uma paleta ou um conjunto de faixas, acrescente uma linha no objeto options, no topo do código.',
         'A single script with the same palettes, classes and zero colors as this page. Paste it into the Code Editor and click Run: a panel on the left lets you choose year, palette, classes and zero. To create a palette or a set of classes, add a line to the options object at the top of the script.',
         'Un solo código, con las mismas paletas, rangos y colores del cero de esta página. Péguelo en el Code Editor y haga clic en Run: un panel a la izquierda permite elegir año, paleta, rangos y cero. Para crear una paleta o un conjunto de rangos, agregue una línea al objeto options, al inicio del código.')
EE_COP = t('Copiar código', 'Copy code', 'Copiar código')
EE_VER = t('Ver o código', 'Show the code', 'Ver el código')
EE_ABRE = t('Abrir o Code Editor', 'Open the Code Editor', 'Abrir el Code Editor')
COMPART = t('Copiar link desta escolha', 'Copy link to this choice', 'Copiar enlace de esta elección')

A_H = t('Estudo', 'Study', 'Estudio')
RES_H = t('Resumo', 'Summary', 'Resumen')
RES = t(f'Comparamos sete métodos de divisão em classes numa amostra do mapa de 2025. As quebras naturais calculadas no logaritmo dos valores (Fisher-Jenks) deram o melhor equilíbrio entre florestas, pastagens e vegetação herbácea. Arredondadas, resultaram em 13 faixas acima de zero: 0 | 0,25 | 0,5 | 1 | 1,5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. Treze é o maior número de faixas em que cores vizinhas ainda se distinguem para pessoas com daltonismo. A paleta ainda está em discussão.',
        'We compared seven classification methods on a sample of the 2025 map. Natural breaks computed on the logarithm of the values (Fisher-Jenks) gave the best balance between forests, pastures and herbaceous vegetation. Rounded, they resulted in 13 classes above zero: 0 | 0.25 | 0.5 | 1 | 1.5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. Thirteen is the largest number of classes for which neighboring colors can still be told apart by people with color blindness. The palette is still under discussion.',
        'Comparamos siete métodos de división en clases en una muestra del mapa de 2025. Los cortes naturales calculados en el logaritmo de los valores (Fisher-Jenks) dieron el mejor equilibrio entre bosques, pasturas y vegetación herbácea. Redondeados, resultaron en 13 rangos por encima de cero: 0 | 0,25 | 0,5 | 1 | 1,5 | 2 | 5 | 10 | 20 | 30 | 50 | 80 | 120 t C/ha. Trece es el mayor número de rangos en que los colores vecinos todavía se distinguen para personas con daltonismo. La paleta todavía está en discusión.')
S1 = t('1. Dados', '1. Data', '1. Datos')
P1 = t(f'Sorteamos {milhar(N["n_pontos"])} pixels de 30 m em todo o Brasil, com a mesma chance para cada pixel, no mapa de carbono na biomassa viva acima do solo (versão 3, ano de 2025). Destes, {milhar(N["n_com_carbono"])} têm carbono acima de zero. O zero, em áreas sem vegetação, é uma classe à parte. Cada pixel recebeu a classe de cobertura da Coleção 11 do MapBiomas, agrupada em floresta e savana, vegetação herbácea nativa, pastagem e mosaico de usos, agricultura, silvicultura e outros.',
       f'We drew {N["n_pontos"]:,} pixels of 30 m across Brazil, each pixel with the same chance, from the aboveground live biomass carbon map (version 3, year 2025). Of these, {N["n_com_carbono"]:,} have carbon above zero. Zero, in areas with no vegetation, is a separate class. Each pixel received its MapBiomas Collection 11 land cover class, grouped into forest and savanna, native herbaceous vegetation, pasture and land use mosaic, agriculture, forest plantation and other.',
       f'Sorteamos {milhar(N["n_pontos"])} píxeles de 30 m en todo Brasil, con la misma probabilidad para cada píxel, en el mapa de carbono en la biomasa viva sobre el suelo (versión 3, año 2025). De ellos, {milhar(N["n_com_carbono"])} tienen carbono por encima de cero. El cero, en áreas sin vegetación, es una clase aparte. Cada píxel recibió la clase de cobertura de la Colección 11 de MapBiomas, agrupada en bosque y sabana, vegetación herbácea nativa, pastura y mosaico de usos, agricultura, silvicultura y otros.')
S2 = t('2. Métodos', '2. Methods', '2. Métodos')
P2a = t('Testamos sete métodos, todos com 13 faixas: intervalos iguais, mesma área por faixa (quantis), mesmo carbono por faixa, progressão geométrica, cabeça e cauda (Jiang, 2013) e quebras naturais de Fisher-Jenks (Jenks, 1967), calculadas nos valores e no logaritmo deles.',
        'We tested seven methods, all with 13 classes: equal intervals, equal area per class (quantiles), equal carbon per class, geometric progression, head/tail breaks (Jiang, 2013) and Fisher-Jenks natural breaks (Jenks, 1967), computed on the values and on their logarithm.',
        'Probamos siete métodos, todos con 13 rangos: intervalos iguales, misma área por rango (cuantiles), mismo carbono por rango, progresión geométrica, cabeza y cola (Jiang, 2013) y cortes naturales de Fisher-Jenks (Jenks, 1967), calculados en los valores y en su logaritmo.')
P2b = t('Para cada método medimos o ajuste de variância (GVF, de 0 a 1), o número de faixas que o mapa realmente mostra (exponencial da entropia de Shannon da área por faixa), a área da faixa mais cheia e o número médio de faixas que cada grupo de cobertura usa dentro de cada bioma.',
        'For each method we measured the goodness of variance fit (GVF, from 0 to 1), the number of classes the map actually shows (exponential of the Shannon entropy of the area per class), the area of the fullest class and the average number of classes each land cover group uses within each biome.',
        'Para cada método medimos el ajuste de varianza (GVF, de 0 a 1), el número de rangos que el mapa muestra realmente (exponencial de la entropía de Shannon del área por rango), el área del rango más lleno y el número medio de rangos que usa cada grupo de cobertura dentro de cada bioma.')
P2c = t('Para as cores, medimos a distância entre faixas vizinhas no espaço de cor OKLab (Ottosson, 2020), em visão comum, com simulação de protanopia, deuteranopia e tritanopia (Machado et al., 2009) e em tons de cinza. Abaixo de 5 (OKLab × 100), duas cores vizinhas começam a se confundir.',
        'For colors, we measured the distance between neighboring classes in the OKLab color space (Ottosson, 2020), with normal vision, with simulated protanopia, deuteranopia and tritanopia (Machado et al., 2009) and in grayscale. Below 5 (OKLab × 100), two neighboring colors start to look alike.',
        'Para los colores, medimos la distancia entre rangos vecinos en el espacio de color OKLab (Ottosson, 2020), con visión común, con simulación de protanopia, deuteranopia y tritanopia (Machado et al., 2009) y en tonos de gris. Por debajo de 5 (OKLab × 100), dos colores vecinos empiezan a confundirse.')
S3 = t('3. Resultados', '3. Results', '3. Resultados')
P3a = t('A área tem dois picos (Figura 1). Um fica entre 1 e 3 t C/ha, com pastagens, mosaicos de usos e vegetação herbácea nativa. O outro fica entre 100 e 150 t C/ha, nas florestas da Amazônia. A agricultura temporária se concentra em 4,7 t C/ha, o valor usado para essas lavouras. Os valores vão de cerca de 0,2 a 170 t C/ha, quase três ordens de grandeza, por isso as faixas seguem uma escala logarítmica.',
        'The area has two peaks (Figure 1). One lies between 1 and 3 t C/ha, with pastures, land use mosaics and native herbaceous vegetation. The other lies between 100 and 150 t C/ha, in the forests of the Amazônia. Temporary crops are concentrated at 4.7 t C/ha, the value used for these crops. Values range from about 0.2 to 170 t C/ha, almost three orders of magnitude, so the classes follow a logarithmic scale.',
        'El área tiene dos picos (Figura 1). Uno está entre 1 y 3 t C/ha, con pasturas, mosaicos de usos y vegetación herbácea nativa. El otro está entre 100 y 150 t C/ha, en los bosques de la Amazônia. La agricultura temporal se concentra en 4,7 t C/ha, el valor usado para esos cultivos. Los valores van de cerca de 0,2 a 170 t C/ha, casi tres órdenes de magnitud, por eso los rangos siguen una escala logarítmica.')
F1 = t('Distribuição da área com carbono por valor, em escala logarítmica, por grupo de cobertura. As linhas tracejadas são os limites das faixas adotadas.',
       'Distribution of the area with carbon by value, on a logarithmic scale, by land cover group. Dashed lines are the limits of the adopted classes.',
       'Distribución del área con carbono por valor, en escala logarítmica, por grupo de cobertura. Las líneas discontinuas son los límites de los rangos adoptados.')
P3b = t('Os métodos lineares (intervalos iguais, quebras naturais nos valores e mesmo carbono por faixa) gastam quase todos os limites nas florestas e deixam quase metade da área do país numa só faixa (Tabela 1, Figura 2). A divisão por área é a mais equilibrada no país, mas põe toda a vegetação herbácea abaixo de 1 t C/ha numa faixa só. As quebras naturais no logaritmo tiveram o maior ajuste na escala logarítmica e boa separação entre os grupos.',
        'The linear methods (equal intervals, natural breaks on the values and equal carbon per class) spend almost all limits on forests and leave almost half of the country’s area in a single class (Table 1, Figure 2). Splitting by area is the most balanced for the country, but puts all herbaceous vegetation below 1 t C/ha in a single class. Natural breaks on the logarithm had the best fit on the logarithmic scale and a good separation between groups.',
        'Los métodos lineales (intervalos iguales, cortes naturales en los valores y mismo carbono por rango) gastan casi todos los límites en los bosques y dejan casi la mitad del área del país en un solo rango (Tabla 1, Figura 2). La división por área es la más equilibrada en el país, pero pone toda la vegetación herbácea por debajo de 1 t C/ha en un solo rango. Los cortes naturales en el logaritmo tuvieron el mejor ajuste en la escala logarítmica y una buena separación entre los grupos.')
TB1 = t('Comparação dos métodos. GVF: ajuste de variância, de 0 a 1. Faixas que o mapa mostra: exponencial da entropia da área por faixa. Faixas por grupo e bioma: média entre os grupos de cobertura de cada bioma. O método cabeça e cauda parou em 9 faixas, porque a cauda da distribuição acaba antes de 13.',
        'Comparison of methods. GVF: goodness of variance fit, from 0 to 1. Classes the map shows: exponential of the entropy of the area per class. Classes per group and biome: mean across the land cover groups of each biome. The head/tail method stopped at 9 classes because the tail of the distribution ends before 13.',
        'Comparación de los métodos. GVF: ajuste de varianza, de 0 a 1. Rangos que muestra el mapa: exponencial de la entropía del área por rango. Rangos por grupo y bioma: media entre los grupos de cobertura de cada bioma. El método cabeza y cola se detuvo en 9 rangos porque la cola de la distribución termina antes de 13.')
F2 = t('Limites das faixas em cada método, na mesma escala logarítmica.', 'Class limits in each method, on the same logarithmic scale.', 'Límites de los rangos en cada método, en la misma escala logarítmica.')
P3c = t('Mais faixas mostram mais detalhe dentro de cada grupo de cobertura, mas deixam as cores vizinhas mais parecidas (Figura 3). Com 13 faixas, as cores vizinhas ainda ficam acima do limite de conforto para todos os tipos de visão testados. Com 14, ficam abaixo para quem tem daltonismo.',
        'More classes show more detail within each land cover group, but make neighboring colors more alike (Figure 3). With 13 classes, neighboring colors still stay above the comfort limit for all vision types tested. With 14, they fall below it for people with color blindness.',
        'Más rangos muestran más detalle dentro de cada grupo de cobertura, pero hacen más parecidos los colores vecinos (Figura 3). Con 13 rangos, los colores vecinos siguen por encima del límite de confort para todos los tipos de visión probados. Con 14, quedan por debajo para las personas con daltonismo.')
F3 = t('Detalhe dos grupos de cobertura (à esquerda) e menor diferença entre cores vizinhas numa rampa de teste (à direita), conforme o número de faixas. A linha vermelha marca 13 faixas; a pontilhada, o limite de conforto.',
       'Detail of land cover groups (left) and smallest difference between neighboring colors on a test ramp (right), by number of classes. The red line marks 13 classes; the dotted line, the comfort limit.',
       'Detalle de los grupos de cobertura (izquierda) y menor diferencia entre colores vecinos en una rampa de prueba (derecha), según el número de rangos. La línea roja marca 13 rangos; la punteada, el límite de confort.')
S4 = t('4. Faixas adotadas', '4. Adopted classes', '4. Rangos adoptados')
P4a = t('Partimos das quebras naturais no logaritmo e arredondamos os limites para a legenda ser fácil de ler. Em relação às faixas anteriores, entraram 1,5, 20, 30 e 80 t C/ha. O 1,5 separa pastagens mais e menos produtivas, que antes ficavam quase todas na mesma faixa. O 20, o 30 e o 80 dividem as florestas da Mata Atlântica, do Pampa e do Pantanal, que antes caíam em duas ou três faixas largas. Saíram 0,75, 25, 100 e 150 t C/ha.',
        'We started from the natural breaks on the logarithm and rounded the limits so the legend is easy to read. Compared with the previous classes, 1.5, 20, 30 and 80 t C/ha were added. The 1.5 limit separates more and less productive pastures, which used to fall almost entirely in the same class. The 20, 30 and 80 limits split the forests of the Mata Atlântica, the Pampa and the Pantanal, which used to fall in two or three wide classes. The limits of 0.75, 25, 100 and 150 t C/ha were removed.',
        'Partimos de los cortes naturales en el logaritmo y redondeamos los límites para que la leyenda sea fácil de leer. Respecto a los rangos anteriores, entraron 1,5, 20, 30 y 80 t C/ha. El 1,5 separa pasturas más y menos productivas, que antes quedaban casi todas en el mismo rango. El 20, el 30 y el 80 dividen los bosques de la Mata Atlântica, del Pampa y del Pantanal, que antes caían en dos o tres rangos anchos. Salieron 0,75, 25, 100 y 150 t C/ha.')
P4b = t(f'O 0,75 saiu depois de verificarmos onde estão os valores entre 0,75 e 1 t C/ha (Figura 4). Eles ocupam {f(f075["parte_area"])}% da área com carbono, e {f075["pastagem_mosaico"]}% disso é pastagem ou mosaico de usos, sobretudo na Caatinga, no Cerrado e no Mato Grosso do Sul. A vegetação nativa nessa faixa está principalmente nos campos de Roraima. No Pampa, onde o limite foi pensado para os campos, quase nenhum pixel cai entre 0,75 e 1: a maior parte dos campos fica entre 0,25 e 0,75 t C/ha e continua separada pelos limites de 0,25 e 0,5.',
        f'The 0.75 limit was removed after we checked where values between 0.75 and 1 t C/ha are (Figure 4). They cover {fe(f075["parte_area"])}% of the area with carbon, and {f075["pastagem_mosaico"]}% of that is pasture or land use mosaic, mostly in the Caatinga, the Cerrado and Mato Grosso do Sul. The native vegetation in this class is mainly in the grasslands of Roraima. In the Pampa, where the limit was meant for grasslands, almost no pixel falls between 0.75 and 1: most grasslands lie between 0.25 and 0.75 t C/ha and are still separated by the 0.25 and 0.5 limits.',
        f'El 0,75 salió después de verificar dónde están los valores entre 0,75 y 1 t C/ha (Figura 4). Ocupan el {f(f075["parte_area"])}% del área con carbono, y el {f075["pastagem_mosaico"]}% de eso es pastura o mosaico de usos, sobre todo en la Caatinga, el Cerrado y Mato Grosso do Sul. La vegetación nativa en ese rango está principalmente en los campos de Roraima. En el Pampa, donde el límite se pensó para los campos, casi ningún píxel cae entre 0,75 y 1: la mayor parte de los campos está entre 0,25 y 0,75 t C/ha y sigue separada por los límites de 0,25 y 0,5.')
F4 = t(f'Pixels sorteados com 0,75 a 1 t C/ha em 2025 ({f075["n"]} de {milhar(f075["n_total"])}), por tipo de cobertura.',
       f'Sampled pixels with 0.75 to 1 t C/ha in 2025 ({f075["n"]} of {f075["n_total"]:,}), by land cover type.',
       f'Píxeles sorteados con 0,75 a 1 t C/ha en 2025 ({f075["n"]} de {milhar(f075["n_total"])}), por tipo de cobertura.')
S5 = t('5. Paletas', '5. Palettes', '5. Paletas')
P5 = t('Cada paleta parte de algumas cores-âncora e é interpolada em passos iguais no espaço OKLab, para que a diferença entre faixas vizinhas seja parecida ao longo da escala. A Tabela 2 usa as 13 faixas adotadas; na aba do estudo, a nota abaixo do mapa refaz a conta para qualquer combinação de faixas e paleta. Creme ao marinho, Creme ao grafite e Clara passam pelo verde #7FA99B da logo do MapBiomas Carbono, e Creme ao grafite termina no grafite #3B332E da logo. Atual é a paleta usada hoje no site. Viridis, Cividis (Nuñez et al., 2018) e Batlow (Crameri et al., 2020) são paletas científicas desenhadas para leitura por pessoas com daltonismo; Amarelo ao azul é a YlGnBu do ColorBrewer.',
       'Each palette starts from a few anchor colors and is interpolated in equal steps in the OKLab space, so that the difference between neighboring classes is similar along the scale. Table 2 uses the 13 adopted classes; on the study tab, the note below the map redoes the calculation for any combination of classes and palette. Cream to navy, Cream to graphite and Light pass through the green #7FA99B of the MapBiomas Carbono logo, and Cream to graphite ends at the logo graphite #3B332E. Current is the palette used on the site today. Viridis, Cividis (Nuñez et al., 2018) and Batlow (Crameri et al., 2020) are scientific palettes designed to be read by people with color blindness; Yellow to blue is ColorBrewer’s YlGnBu.',
       'Cada paleta parte de algunos colores ancla y se interpola en pasos iguales en el espacio OKLab, para que la diferencia entre rangos vecinos sea parecida a lo largo de la escala. La Tabla 2 usa los 13 rangos adoptados; en la pestaña del estudio, la nota debajo del mapa rehace el cálculo para cualquier combinación de rangos y paleta. Crema a marino, Crema a grafito y Clara pasan por el verde #7FA99B del logo de MapBiomas Carbono, y Crema a grafito termina en el grafito #3B332E del logo. Actual es la paleta usada hoy en el sitio. Viridis, Cividis (Nuñez et al., 2018) y Batlow (Crameri et al., 2020) son paletas científicas diseñadas para ser leídas por personas con daltonismo; Amarillo a azul es la YlGnBu de ColorBrewer.')
TB2 = t('Menor diferença entre cores vizinhas (OKLab × 100), por paleta e tipo de visão, com as 13 faixas adotadas. A estrela marca a proposta deste estudo. Em laranja, abaixo de 5: duas faixas vizinhas começam a se confundir.',
        'Smallest difference between neighboring colors (OKLab × 100), by palette and vision type, with the 13 adopted classes. The star marks this study’s proposal. In orange, below 5: two neighboring classes start to look alike.',
        'Menor diferencia entre colores vecinos (OKLab × 100), por paleta y tipo de visión, con los 13 rangos adoptados. La estrella marca la propuesta de este estudio. En naranja, por debajo de 5: dos rangos vecinos empiezan a confundirse.')
S6 = t('6. Limitações', '6. Limitations', '6. Limitaciones')
P6 = t('A amostra é de 2025; não testamos se a distribuição muda ao longo da série de 2013 a 2025. A simulação de daltonismo é uma aproximação e não substitui a opinião de pessoas daltônicas. Os mapas desta página têm pixels de cerca de 60 m nas regiões e de 2 km no Brasil, mais grossos que os 30 m do mapa original.',
       'The sample is from 2025; we did not test whether the distribution changes over the 2013 to 2025 series. The color blindness simulation is an approximation and does not replace the opinion of color-blind people. The maps on this page have pixels of about 60 m in the regions and 2 km for Brazil, coarser than the 30 m of the original map.',
       'La muestra es de 2025; no probamos si la distribución cambia a lo largo de la serie de 2013 a 2025. La simulación de daltonismo es una aproximación y no sustituye la opinión de personas daltónicas. Los mapas de esta página tienen píxeles de cerca de 60 m en las regiones y de 2 km en Brasil, más gruesos que los 30 m del mapa original.')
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
       'faixa_075': t('Mapa do Brasil com os pixels entre 0,75 e 1 t C/ha', 'Map of Brazil with the pixels between 0.75 and 1 t C/ha', 'Mapa de Brasil con los píxeles entre 0,75 y 1 t C/ha')}
AVISO_FIG = t('O texto dentro das figuras está em português.', 'Text inside the figures is in Portuguese.', 'El texto dentro de las figuras está en portugués.')
CODIGO = [('cores.py', t('cores: OKLab, simulação de daltonismo e distâncias', 'colors: OKLab, color blindness simulation and distances', 'colores: OKLab, simulación de daltonismo y distancias')),
          ('amostra_pontos.py', t('sorteio dos pixels no Earth Engine', 'pixel sampling in Earth Engine', 'sorteo de los píxeles en Earth Engine')),
          ('metodos.py', t('métodos de divisão e métricas', 'classification methods and metrics', 'métodos de división y métricas')),
          ('figuras_legenda.py', t('números e figuras deste estudo', 'numbers and figures of this study', 'números y figuras de este estudio')),
          ('grades.py', t('recortes do mapa para esta página (1)', 'map crops for this page (1)', 'recortes del mapa para esta página (1)')),
          ('grades2.py', t('recortes do mapa para esta página (2)', 'map crops for this page (2)', 'recortes del mapa para esta página (2)')),
          ('dados_estudo.py', t('conversão dos recortes em PNG', 'conversion of the crops to PNG', 'conversión de los recortes a PNG')),
          ('monta_estudo.py', t('montagem desta página', 'build of this page', 'armado de esta página'))]
DADOS = [('numeros_legenda.json', t('números das tabelas e figuras', 'numbers in the tables and figures', 'números de las tablas y figuras')),
         ('amostra_pontos_2025.csv', t('amostra de pixels: posição, t C/ha e classe da Coleção 11', 'pixel sample: position, t C/ha and Collection 11 class', 'muestra de píxeles: posición, t C/ha y clase de la Colección 11')),
         ('paletas_candidatas.json', t('cores-âncora das paletas', 'palette anchor colors', 'colores ancla de las paletas'))]
REFS = [('Crameri, F., Shephard, G. E. & Heron, P. J. (2020). The misuse of colour in science communication. Nature Communications, 11, 5444.', 'https://doi.org/10.1038/s41467-020-19160-7'),
        ('Jenks, G. F. (1967). The data model concept in statistical mapping. International Yearbook of Cartography, 7, 186–190.', ''),
        ('Jiang, B. (2013). Head/tail breaks: a new classification scheme for data with a heavy-tailed distribution. The Professional Geographer, 65(3), 482–494.', 'https://doi.org/10.1080/00330124.2012.700499'),
        ('Machado, G. M., Oliveira, M. M. & Fernandes, L. A. F. (2009). A physiologically-based model for simulation of color vision deficiency. IEEE Transactions on Visualization and Computer Graphics, 15(6), 1291–1298.', 'https://doi.org/10.1109/TVCG.2009.113'),
        ('Nuñez, J. R., Anderton, C. R. & Renslow, R. S. (2018). Optimizing colormaps with consideration for color vision deficiency to enable accurate interpretation of scientific data. PLOS ONE, 13(7), e0199239.', 'https://doi.org/10.1371/journal.pone.0199239'),
        ('Ottosson, B. (2020). A perceptual color space for image processing.', 'https://bottosson.github.io/posts/oklab/')]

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
for _i, _k in enumerate(['logo_suave', 'atual', 'logo_grafite', 'logo_clara', 'viridis', 'cividis', 'batlow', 'ylgnbu']):
    _anc = PAL[_k]
    _c = _anc if len(_anc) == _n else _ru(_anc, _n)
    _a = _av(_c)
    _est = ' ★' if _k == 'logo_suave' else ''
    _lin.append('<tr' + (' class="es-adot"' if _est else '') + '><td><b class="let">' + 'ABCDEFGH'[_i] + '</b> ' + '<span>' + PALNOMES.get(_k, _k) + '</span>' + _est + '</td>'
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
        <div class="resumo"><h3 style="margin-top:0">{RES_H}</h3><p>{RES}</p></div>
        <h3>{S1}</h3><p>{P1}</p>
        <h3>{S2}</h3><p>{P2a}</p><p>{P2b}</p><p>{P2c}</p>
        <h3>{S3}</h3><p>{P3a}</p>
        {fig(1, 'distribuicao', F1)}
        <p>{P3b}</p>
        {tab1}
        {fig(2, 'metodos', F2)}
        <p>{P3c}</p>
        {fig(3, 'numero_faixas', F3)}
        <h3>{S4}</h3><p>{P4a}</p><p>{P4b}</p>
        {fig(4, 'faixa_075', F4, True)}
        <h3>{S5}</h3><p>{P5}</p>
        {tab2}
        <h3>{S6}</h3><p>{P6}</p>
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
ul.lista {{ padding-left: 18px; margin: 0 0 10px; }}
ul.lista li {{ margin: 3px 0; color: var(--ink-2); font-size: .9rem; }}
ul.refs li {{ font-size: .85rem; }}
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
<script src="../topo.js?v=24" data-pagina="legenda"></script>
<main class="wrap">
  <div class="cabeca">
    <p class="sobre">{SOBRE}</p>
    <h1>{TIT}</h1>
    <p class="lead">{LEAD}</p>
  </div>
  <nav class="indice"><a href="./" aria-current="page">{NAV2}</a><a href="resumo/">{NAV3}</a><a href="oficial/">{NAV1D}</a></nav>

  <div class="es">
    <aside class="card ctl" id="ctl">
      <div class="grupo"><b>{G_PAL}</b><div class="chips" id="c-pal"></div></div>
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
<script src="estudo/estudo.js?v=10"></script>
</body>
</html>
'''
import subprocess
_head = HTML[:HTML.index('<body>')]
RESUMO = (_head + '<body>\n<script src="../../topo.js?v=24" data-pagina="legenda"></script>\n<main class="wrap" style="max-width:980px">\n'
          + f'  <div class="cabeca"><p class="sobre">{SOBRE}</p><h1>{NAV3}</h1><p class="lead">{TIT}</p></div>\n'
          + f'  <nav class="indice"><a href="../">{NAV2}</a><a href="./" aria-current="page">{NAV3}</a><a href="../oficial/">{NAV1D}</a></nav>\n'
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
if (LEG / 'faixas').exists():
    shutil.rmtree(LEG / 'faixas')

# legenda atual (versão publicada no main) vai para legenda/oficial/, com o link para o estudo
rel = (LEG / 'index.html').relative_to(SITE.parents[4]).as_posix()
orig = subprocess.run(['git', '-C', str(SITE.parents[4]), 'show', '4d6c443:' + rel], capture_output=True, text=True, encoding='utf8', check=True).stdout
orig = re.sub(r'src="\.\./topo\.js\?v=\d+"', 'src="../../topo.js?v=24"', orig)
orig = orig.replace('<nav class="indice" aria-label="Seções da página">', f'<nav class="indice" aria-label="Seções da página">\n    <a href="../">{NAV2}</a>\n    <a href="../resumo/">{NAV3}</a>', 1)
orig = orig.replace('<a href="#oficial">Legenda oficial</a>', f'<a href="#oficial" aria-current="page">{NAV1D}</a>', 1)
orig = orig.replace('  <div id="recebida"', f'  <div class="em-disc" style="background:var(--warn-bg);color:var(--warn);border-radius:10px;padding:10px 14px;margin:0 0 16px;font-size:.92rem"><b>{DISC_B}</b> <span>{DISC_T}</span> <a href="../" style="color:inherit;font-weight:600">{DISC_A}</a></div>\n  <div id="recebida"', 1)
(LEG / 'oficial').mkdir(exist_ok=True)
(LEG / 'oficial' / 'index.html').write_text(orig, encoding='utf8')
(LEG / 'index.html').write_text(HTML, encoding='utf8')
(LEG / 'resumo').mkdir(exist_ok=True)
(LEG / 'resumo' / 'index.html').write_text(RESUMO, encoding='utf8')

dic = (SITE / 'i18n-dict.js').read_text(encoding='utf8')
dic = re.sub(r'/\* ---- legenda: faixas ---- \*/\nObject\.assign\(window\.MBI18N_DICT, \{.*?\n\}\);\n', '', dic, flags=re.S)
dic = re.sub(r'/\* ---- legenda: estudo ---- \*/\nObject\.assign\(window\.MBI18N_DICT, \{.*?\n\}\);\n', '', dic, flags=re.S)
bloco = '/* ---- legenda: estudo ---- */\nObject.assign(window.MBI18N_DICT, {\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(list(v), ensure_ascii=False)}' for k, v in T.items()) + '\n});\n'
dic = dic.replace('// cabeçalhos dos CSV', bloco + '// cabeçalhos dos CSV', 1)
(SITE / 'i18n-dict.js').write_text(dic, encoding='utf8')
print('ok', len(T), 'textos')
