"""Gráfico do andamento dos exports v5 por carta: concluídas / rodando / na fila, separado por via (mbsa × conta do Wallace).
Lê 03_saidas/33_v5_export_log_jong_{bage,cd}.csv (atualizados pelos agendadores a cada 10 min). Saída: 03_saidas/33_v5_progresso.png
"""
import os, datetime as dt
import pandas as pd
import matplotlib.pyplot as plt

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '03_saidas')
N_CARTAS = 549
FLUXOS = [('jong_bage', 'Jong (Bagé)'), ('jong_cd', 'Jong (CD)')]
EST = {'SUCCEEDED': 'concluída', 'RUNNING': 'rodando', 'DISPATCHED': 'rodando', 'QUEUED': 'na fila', 'READY': 'na fila'}
SEG = [('mbsa', 'concluída', '#1757ac'), ('mbsa', 'rodando', '#257de0'), ('mbsa', 'na fila', '#a9cdf6'),
       ('conta', 'concluída', '#b0480f'), ('conta', 'rodando', '#f47230'), ('conta', 'na fila', '#f9c4a4')]
ORD = {'SUCCEEDED': 0, 'RUNNING': 1, 'DISPATCHED': 1, 'QUEUED': 2, 'READY': 2}

import v5_00_e0_comum as C   # só leitura: existe() do nacional
_ref = os.path.join(S, '33_v5_cartas_refazer.csv')
REF = pd.read_csv(_ref) if os.path.exists(_ref) else None   # gerado por v5_09_levantar_cenas_anom.py --baixar
linhas, atual = [], []
for fl, nome in FLUXOS:
    L = pd.read_csv(os.path.join(S, f'33_v5_export_log_{fl}.csv'), dtype=str).fillna('')
    if 'via' not in L:
        L['via'] = ''
    L['via'] = L.via.replace('', 'mbsa')
    L = L[L.estado.isin(ORD)]
    u = L.assign(_o=L.estado.map(ORD)).sort_values('_o').groupby('carta').head(1)
    u['grupo'] = u.estado.map(EST)
    c = u.groupby(['via', 'grupo']).size()
    linhas.append((nome, {(v, g): int(c.get((v, g), 0)) for v, g, _ in SEG}, N_CARTAS - len(u)))
    atual.append(pd.to_datetime(L.atualizado_em.replace('', None)).max())

fig, ax = plt.subplots(figsize=(11, 3.4))
for i, (nome, d, falta) in enumerate(linhas):
    x = 0
    for v, g, cor in SEG:
        n = d[(v, g)]
        if n:
            ax.barh(i, n, left=x, color=cor, edgecolor='white', linewidth=2, height=0.55)
            if n >= 14:
                ax.text(x + n / 2, i, str(n), ha='center', va='center', fontsize=9,
                        color='white' if g != 'na fila' else '#14261C')
        x += n
    if falta:
        ax.barh(i, falta, left=x, color='#e3e3e3', edgecolor='white', linewidth=2, height=0.55)
        ax.text(x + falta / 2, i, str(falta), ha='center', va='center', fontsize=9, color='#14261C')
    ok = d[('mbsa', 'concluída')] + d[('conta', 'concluída')]
    fl = dict((b, a) for a, b in FLUXOS)[nome]
    ref = f'{int((REF.fluxo == fl).sum())} a refazer' if REF is not None else 'a refazer: levantamento na fila'
    nac = 'nacional pronto' if C.existe(f'{C.PASTA}/{fl}_brasil') else 'nacional ainda não'
    ax.text(N_CARTAS + 8, i, f'{ok} de {N_CARTAS} prontas ({int(100 * ok / N_CARTAS)}%)\n{ref}\n{nac}'.replace('.', ','),
            va='center', fontsize=9.5, color='#14261C', linespacing=1.4)
ax.set_yticks(range(len(linhas))); ax.set_yticklabels([l[0] for l in linhas], fontsize=11); ax.invert_yaxis()
ax.set_xlim(0, N_CARTAS); ax.set_xlabel('cartas (549 no total)', color='#5D6A61')
for s_ in ['top', 'right', 'left']:
    ax.spines[s_].set_visible(False)
ax.tick_params(axis='y', length=0)
h = [plt.Rectangle((0, 0), 1, 1, color=c) for *_, c in SEG] + [plt.Rectangle((0, 0), 1, 1, color='#e3e3e3')]
lab = [f'{"mbsa" if v == "mbsa" else "conta Wallace"} · {g}' for v, g, _ in SEG] + ['ainda não enviada']
ax.legend(h, lab, ncol=4, frameon=False, fontsize=8.5, loc='upper center', bbox_to_anchor=(0.5, -0.32))
quando = max(a for a in atual if pd.notna(a))
ax.set_title(f'Exports v5 por carta · log atualizado às {quando:%H:%M} de {quando:%d/%m}', loc='left', fontsize=11, color='#14261C')
plt.subplots_adjust(right=0.8)
out = os.path.join(S, '33_v5_progresso.png')
fig.savefig(out, dpi=170, bbox_inches='tight'); print(out)
for nome, d, falta in linhas:
    print(nome, d, 'não enviadas', falta)
