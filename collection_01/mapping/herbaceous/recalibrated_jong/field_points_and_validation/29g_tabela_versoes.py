"""[09/12/2026] Tabela v2 × v3 (Bagé-HLS) × v4 (Carbon Data) para o deck.
v3: 02_codigo/gee/02_export_herbaceas_v3.py e 03_saidas/18d_escada_metricas.csv (base 'F nativas (11/12/50)').
v4: 02_codigo/gee/02_export_herbaceas_v4.py e 03_saidas/28_metricas_v4.csv.
v2: não há mapa nacional v2 no projeto (lá, v2 = protocolo de validação de 08/12) -> 'a confirmar'.
Saída: 03_saidas/29_deck_v4/versoes_tabela.png
"""
import os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
AC = 'a confirmar'
linhas = [
    ['Equação', AC, 'Bagé, coeficientes\npublicados', 'CD·Bagé, CD·NDVI e\nCD·mediana, por estrato'],
    ['Fonte espectral', AC, 'HLS L30+S30,\nOLI→ETM+ (Roy 2016)', 'HLS + Roy; Landsat ±1 mês\nsó em pontos antigos'],
    ['Carbono', AC, '0,47 × MS', '0,47 × MS'],
    ['Base de pontos', AC, '65 unidades, 13 grupos\n(classes 11, 12, 50)', 'Carbon Data: 198 unid.,\n27 grupos (+ classe 4)'],
    ['Estratos', AC, '6 biomas; Caatinga sem\ndados; sem Úmido', 'Biomas IBGE 2026\n+ Úmido (7/11 no ano)'],
    ['Máscara', AC, '7, 11, 12, 29, 50, 77, 84', '7, 11, 12, 29, 50, 77, 84'],
    ['Erro ÷ mediana\n(região nova)', AC, 'Bagé 2,46 [1,18–6,17]\nrecalibrada 1,06 [0,98–1,25]', 'CD·Bagé 1,02 [0,82–1,23]\nCD·NDVI 1,02 [0,95–1,11]'],
]
cols = ['', 'v2', 'v3 · Bagé-HLS', 'v4 · Carbon Data']
fig, ax = plt.subplots(figsize=(9.4, 5.2)); ax.axis('off')
t = ax.table(cellText=linhas, colLabels=cols, loc='center', cellLoc='center', colWidths=[0.2, 0.13, 0.32, 0.35])
t.auto_set_font_size(False); t.set_fontsize(10.5); t.scale(1, 2.75)
for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor('#d8d8d0'); cell.set_linewidth(0.6)
    tx = cell.get_text()
    if r == 0:
        cell.set_facecolor(['white', '#9a9a92', '#8a4b2a', '#1d5e33'][c]); tx.set_color('white'); tx.set_fontweight('bold')
        cell.set_height(cell.get_height() * 0.6)
        if c == 0:
            cell.set_edgecolor('white')
    else:
        cell.set_facecolor('#f6f6f1' if r % 2 else 'white')
        if c == 0:
            tx.set_fontweight('bold'); tx.set_ha('left'); cell.PAD = 0.04
        if c == 1:
            tx.set_color('#8a8a84'); tx.set_style('italic')
        if c == 3:
            tx.set_color('#123d22')
out = os.path.join(R, '03_saidas', '29_deck_v4', 'versoes_tabela.png')
fig.savefig(out, dpi=220, bbox_inches='tight', facecolor='white'); plt.close(fig)
print(out)
