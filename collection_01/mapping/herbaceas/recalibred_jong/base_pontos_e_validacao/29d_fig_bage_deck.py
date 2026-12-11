"""Figura de Bagé do deck, com rótulos sem o nome da autora (mesma lógica da fig3 de 00_reuniao_0912/fig_reuniao.py).
Saída: 03_saidas/29_deck_v4/bage.png
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ld = lambda *p: os.path.join(R, *p)
O = ld('03_saidas', '29_deck_v4'); os.makedirs(O, exist_ok=True)

U = pd.read_csv(ld('03_saidas', 'unidades.csv'))
U['uid'] = ['U%03d' % i for i in range(len(U))]
X = pd.read_csv(ld('01_dados', 'restrito', 'extracao_mensal_86.csv'))
d = U.merge(X[['uid', 'bio_eliana']], on='uid')
d['campo_t_ha'] = np.exp(d.ln)
d['orig_t_ha'] = d.bio_eliana / 1000
d['teste_antigo_t_ha'] = d.v01

B = d[d.sitio_id.str.startswith('FONSECA_2004_TESE')].copy()
B['data'] = pd.to_datetime(dict(year=B.ano, month=B.mes, day=15))
fig, axs = plt.subplots(1, B.sitio_id.nunique(), figsize=(11, 3.8), sharey=True)
for ax, (s, g) in zip(np.atleast_1d(axs), B.groupby('sitio_id')):
    g = g.sort_values('data')
    ax.plot(g.data, g.campo_t_ha, 'ko-', label='campo (tese)')
    ax.plot(g.data, g.orig_t_ha, 's-', c='#66a61e', label='Bagé, mensal (GEE)')
    ax.plot(g.data, g.teste_antigo_t_ha, '^--', c='#999', label='teste antigo (constante)')
    ax.set_title(s.split(':')[0] + '  ' + ':'.join(s.split(':')[1:]), fontsize=9)
    ax.tick_params(axis='x', labelsize=8); ax.set_ylim(0, 3.4)
    for t in ['top', 'right']: ax.spines[t].set_visible(False)
np.atleast_1d(axs)[0].set_ylabel('t/ha'); np.atleast_1d(axs)[0].legend(fontsize=8, frameon=False)
fig.suptitle('Bagé (sítio da tese): out/2002 → mar/2003', fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(O, 'bage.png'), dpi=150); plt.close(fig)
print(B[['sitio_id', 'ano', 'mes', 'campo_t_ha', 'orig_t_ha']].round(2).to_string(index=False))
