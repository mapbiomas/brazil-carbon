"""[09/12/2026] Tabela das equações finais v4 (Carbon Data) para o deck, a partir de 03_saidas/28_coeficientes_v4.csv.
a' = intercepto + ln(Duan do estrato), como entra na predição (02_export_herbaceas_v4.py, coefs()).
CD·mediana em t MS/ha = exp(a') / 1000.
Saída: 03_saidas/29_deck_v4/equacoes_v4_tabela.png
"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
C = pd.read_csv(os.path.join(R, '03_saidas', '28_coeficientes_v4.csv'), encoding='utf-8')
C['a2'] = C.intercepto + np.log(C.duan)
ORD = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'Úmido', '(global)']
def v(x, n=2):
    return '—' if pd.isna(x) else f'{x:.{n}f}'.replace('.', ',').replace('-', '−')
def pega(deg, b, col):
    q = C[(C.degrau == deg) & (C.bioma == b)]
    return q[col].iloc[0] if len(q) else np.nan
linhas = []
for b in ORD:
    n0 = pega('N0', b, 'a2')
    linhas.append([('Fora dos biomas' if b == '(global)' else b),
                   v(np.exp(n0) / 1000 if not pd.isna(n0) else np.nan),
                   v(pega('3b bioma: a+β·E0 (pp)', b, 'a2')), v(pega('3b bioma: a+β·E0 (pp)', b, 'b_lnE0'), 3),
                   v(pega('4 ndvi+bioma', b, 'a2'))])
cols = ['Estrato', "CD·mediana\nt MS/ha", "CD·Bagé\na′", 'CD·Bagé\nβ', "CD·NDVI\na′"]
fig, ax = plt.subplots(figsize=(6.6, 3.9)); ax.axis('off')
t = ax.table(cellText=linhas, colLabels=cols, loc='center', cellLoc='center', colWidths=[0.28, 0.22, 0.17, 0.17, 0.17])
t.auto_set_font_size(False); t.set_fontsize(11); t.scale(1, 1.75)
for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor('#d8d8d0'); cell.set_linewidth(0.6)
    if r == 0:
        cell.set_facecolor('#1d5e33'); cell.get_text().set_color('white'); cell.get_text().set_fontweight('bold'); cell.set_height(cell.get_height() * 1.5)
    else:
        cell.set_facecolor('#f6f6f1' if r % 2 else 'white')
        if c == 0:
            cell.get_text().set_ha('left'); cell.PAD = 0.04
out = os.path.join(R, '03_saidas', '29_deck_v4', 'equacoes_v4_tabela.png')
fig.savefig(out, dpi=220, bbox_inches='tight', facecolor='white'); plt.close(fig)
print(out); print(pd.DataFrame(linhas, columns=[c.replace('\n', ' ') for c in cols]).to_string(index=False))
