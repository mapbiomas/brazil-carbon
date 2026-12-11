"""[09/12/2026] Tabela de coeficientes v4 (28b) para o slide da decisão. Saída: 03_saidas/29_deck_v4/coef_v4.png"""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); S = os.path.join(R, '03_saidas')
C = pd.read_csv(os.path.join(S, '28_coeficientes_v4.csv'))
U = pd.read_csv(os.path.join(R, '01_dados', 'restrito', '28_base_canonica_unidades.csv')); U = U[U.entra == True]
EST = ['Cerrado', 'Úmido', 'Pampa', 'Pantanal', 'Mata Atlântica', 'Caatinga', 'Amazônia']
f = lambda v, d=2: ('%.*f' % (d, v)).replace('.', ',').replace('-', '−')
rows = []
for e in EST:
    b3 = C[(C.degrau.str.startswith('3b')) & (C.bioma == e)].iloc[0]
    nd = C[(C.degrau == '4 ndvi+bioma') & (C.bioma == e)].iloc[0]
    u = U[U.estrato == e]
    rows.append([e, len(u), u.g150.nunique(), f(b3.intercepto), f(b3.b_lnE0), f(b3.duan), f(nd.intercepto), f(nd.duan)])
T = pd.DataFrame(rows, columns=['Estrato', 'Unid.', 'Grupos', 'CD·Bagé: a', 'β', 'Duan', 'CD·NDVI: a', 'Duan '])
fig, ax = plt.subplots(figsize=(12, 0.42 * (len(T) + 1)), dpi=200); ax.set_axis_off()
tb = ax.table(cellText=T.values, colLabels=T.columns, loc='center', cellLoc='left', colLoc='left',
              colWidths=[0.17, 0.08, 0.09, 0.16, 0.09, 0.1, 0.17, 0.1], bbox=[0, 0, 1, 1])
tb.auto_set_font_size(False); tb.set_fontsize(11)
for (i, j), c in tb.get_celld().items():
    c.set_edgecolor('#e6e6e6'); c.set_linewidth(0.6)
    if i == 0: c.set_text_props(fontweight='bold', color='#191919'); c.set_facecolor('#f9f9f9')
fig.savefig(os.path.join(S, '29_deck_v4', 'coef_v4.png'), bbox_inches='tight', facecolor='white')
print(T.to_string(index=False))
