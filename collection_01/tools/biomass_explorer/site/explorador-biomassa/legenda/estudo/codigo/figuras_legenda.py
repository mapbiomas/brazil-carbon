"""Números e figuras da seção "Como escolhemos as faixas" da página Legenda.

Base: amostra_pontos_2025.csv, 40 mil pontos de 30 m sorteados em todo o Brasil com peso pela área
(mapa oficial, versão 3, 2025). Cada ponto vale a mesma área. Zero fica fora (classe à parte).
Saída: figuras em legenda_faixas/ e numeros_legenda.json.
"""
import numpy as np, pandas as pd, json, os, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from metodos import fisher_jenks, cabeca_cauda, wquant, gvf
from cores import rampa_uniforme, avalia

os.makedirs('legenda_faixas', exist_ok=True)
NB = ['', 'Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
d = pd.read_csv('amostra_pontos_2025.csv'); d['bioma'] = d.b.map(lambda i: NB[int(i)])
G = {}
for k in (3, 4, 5, 6, 49): G[k] = 'Floresta e savana'
for k in (7, 11, 12, 29, 50, 77, 84): G[k] = 'Herbácea nativa'
for k in (15, 21): G[k] = 'Pastagem e mosaico'
for k in (9,): G[k] = 'Silvicultura'
for k in (18, 19, 20, 35, 36, 39, 40, 41, 46, 47, 48, 62): G[k] = 'Agricultura'
d['g'] = d.k.map(G).fillna('Outros')
p = d[d.c > 0].copy(); v = p.c.values.astype(float); w = np.ones(len(v)) / len(v)

FINAL = [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]
ATUAL = [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]


def efetivo(x, lim):
    i = np.searchsorted(lim, x, side='left'); q = np.bincount(i, minlength=len(lim) + 1) / len(x); q = q[q > 0]
    return float(np.exp(-(q * np.log(q)).sum())), float(q.max())


CEL = [(g, b, s.c.values) for (g, b), s in p[p.g.isin(['Floresta e savana', 'Herbácea nativa', 'Pastagem e mosaico'])].groupby(['g', 'bioma'])
       if len(s) >= 80 and s.c.nunique() > 3]


def mede(lim):
    lim = np.asarray(lim, float); e, mx = efetivo(v, lim)
    cel = [efetivo(x, lim)[0] for _, _, x in CEL]
    return dict(faixas=len(lim) + 1, GVF=round(gvf(v, w, lim), 3), GVF_log=round(gvf(v, w, lim, True), 3), efetivas=round(e, 1),
                maior=round(100 * mx), grupos=round(float(np.mean(cel)), 2))


k = 13
p995 = wquant(v, w, [.995])[0]
MET = {
    'Intervalos iguais': np.linspace(0, p995, k + 1)[1:-1],
    'Mesma área por faixa': wquant(v, w, np.arange(1, k) / k),
    'Mesmo carbono por faixa': wquant(v, w * v, np.arange(1, k) / k),
    'Progressão geométrica': np.geomspace(0.25, p995, k - 1),
    'Quebras naturais (Jenks)': fisher_jenks(v, w, k),
    'Quebras naturais em log (Jenks)': fisher_jenks(v, w, k, log=True),
    'Cabeça e cauda': cabeca_cauda(v, w, k),
}
tab = [dict(metodo='Faixas anteriores', limites=ATUAL, **mede(ATUAL))]
tab += [dict(metodo=n, limites=[round(float(x), 2) for x in l], **mede(l)) for n, l in MET.items()]
tab += [dict(metodo='Faixas adotadas', limites=FINAL, **mede(FINAL))]

# curva: número de faixas
AN = ['#FBF6E2', '#EEE1AA', '#C5CE9A', '#7FA99B', '#4B8790', '#36627A', '#2E3F5C', '#1F2A44']
curva = []
for n in range(6, 17):
    l = fisher_jenks(v, w, n, log=True); m = mede(l); a = avalia(rampa_uniforme(AN, n))
    curva.append(dict(n=n, GVF_log=m['GVF_log'], grupos=m['grupos'], cor=a['normal']['min_viz'], cor_daltonismo=min(a[t]['min_viz'] for t in ('protan', 'deutan', 'tritan'))))

# faixa 0,75–1
s = p[(p.c > 0.75) & (p.c <= 1)]
f075 = dict(parte_area=round(100 * len(s) / len(p), 1), pastagem_mosaico=round(100 * s.g.eq('Pastagem e mosaico').mean()),
            por_bioma={b: int(n) for b, n in s.bioma.value_counts().items()}, n=len(s), n_total=len(p))
abaixo1 = round(100 * (p.c <= 1).mean(), 1)
num = dict(n_pontos=len(d), n_com_carbono=len(p), abaixo_de_1=abaixo1, metodos=tab, curva=curva, faixa_075=f075,
           grupos={g: [round(float(x), 2) for x in np.quantile(s2.c, [.1, .5, .9])] for g, s2 in p.groupby('g')})
json.dump(num, open('numeros_legenda.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1, default=float)

# Figura 1: distribuição por grupo com as faixas adotadas
COR = [('Floresta e savana', '#3E6B5C'), ('Herbácea nativa', '#C9A227'), ('Pastagem e mosaico', '#9DB88A'), ('Agricultura', '#B07A5A'), ('Silvicultura', '#6E6E9E'), ('Outros', '#BBBBBB')]
bins = np.geomspace(0.1, 250, 80)
fig, ax = plt.subplots(figsize=(10, 3.8), dpi=150)
base = np.zeros(len(bins) - 1)
for g, c in COR:
    h, _ = np.histogram(p.c[p.g == g], bins); h = 100 * h / len(p)
    ax.bar(bins[:-1], h, width=np.diff(bins), bottom=base, align='edge', color=c, label=g, edgecolor='white', linewidth=.2); base += h
for x in FINAL:
    ax.axvline(x, color='#222', lw=.8, ls=(0, (3, 2)))
ax.set_ylim(0, base.max() * 1.08)
ax.set_xscale('log'); ax.set_xlim(0.1, 250)
t = [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]
ax.set_xticks(t); ax.set_xticklabels([str(x).replace('.', ',') for x in t], fontsize=8); ax.minorticks_off()
ax.set_xlabel('t C/ha (escala logarítmica); linhas tracejadas: limites das faixas', fontsize=9); ax.set_ylabel('% da área com carbono', fontsize=9)
ax.spines[['top', 'right']].set_visible(False); ax.legend(fontsize=7.5, ncol=3, frameon=False, loc='upper left')
fig.tight_layout(); fig.savefig('legenda_faixas/distribuicao.png', facecolor='white'); plt.close(fig)

# Figura 2: onde cada método põe os limites
MOST = [('Faixas anteriores', ATUAL)] + [(n, MET[n]) for n in ('Intervalos iguais', 'Mesma área por faixa', 'Progressão geométrica', 'Quebras naturais em log (Jenks)')] + [('Faixas adotadas', FINAL)]
fig, ax = plt.subplots(len(MOST), 1, figsize=(10, 0.55 * len(MOST) + .6), dpi=150, sharex=True)
for a, (n, l) in zip(ax, MOST):
    for x in l:
        a.axvline(x, color='#1F2A44' if n == 'Faixas adotadas' else '#444', lw=1.6 if n == 'Faixas adotadas' else 1.1)
    a.set_yticks([]); a.spines[['top', 'right', 'left']].set_visible(False); a.set_ylabel(n, rotation=0, ha='right', va='center', fontsize=8.5, weight='bold' if n == 'Faixas adotadas' else None)
ax[-1].set_xscale('log'); ax[-1].set_xlim(0.1, 250); ax[-1].set_xticks(t); ax[-1].set_xticklabels([str(x).replace('.', ',') for x in t], fontsize=8); ax[-1].minorticks_off()
ax[-1].set_xlabel('t C/ha (escala logarítmica)', fontsize=9)
fig.subplots_adjust(left=0.2, right=0.98, bottom=0.17, top=0.97, hspace=0.35); fig.savefig('legenda_faixas/metodos.png', facecolor='white'); plt.close(fig)

# Figura 3: número de faixas
c = pd.DataFrame(curva)
fig, a1 = plt.subplots(figsize=(7.5, 3.4), dpi=150)
a1.plot(c.n, c.grupos, '-o', color='#36627A', ms=4, lw=2, label='Detalhe dos grupos (faixas usadas por grupo e bioma)')
a1.set_xlabel('Número de faixas acima de zero', fontsize=9); a1.set_ylabel('faixas usadas, em média', fontsize=9, color='#36627A')
a2 = a1.twinx() if False else None
a1.spines[['top', 'right']].set_visible(False)
fig2, b = plt.subplots(figsize=(7.5, 3.4), dpi=150)
plt.close(fig2)
plt.close(fig)
# duas figuras pequenas lado a lado, sem eixo duplo
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.4), dpi=150)
a1.plot(c.n, c.grupos, '-o', color='#36627A', ms=4, lw=2); a1.set_title('Detalhe dos grupos de cobertura', fontsize=9, loc='left')
a1.set_ylabel('faixas usadas por grupo e bioma (média)', fontsize=8)
a2.plot(c.n, c.cor, '-o', color='#7FA99B', ms=4, lw=2, label='visão comum'); a2.plot(c.n, c.cor_daltonismo, '-o', color='#1F2A44', ms=4, lw=2, label='pior tipo de daltonismo')
a2.axhline(5, color='#999', lw=.8, ls=':'); a2.text(16.2, 5, 'limite\nde conforto', fontsize=7, va='center', color='#777')
a2.set_title('Diferença entre cores vizinhas', fontsize=9, loc='left'); a2.set_ylabel('distância de cor (OKLab × 100)', fontsize=8); a2.legend(fontsize=7.5, frameon=False)
for a in (a1, a2):
    a.axvline(13, color='#C0532B', lw=1, ls='--'); a.set_xlabel('número de faixas acima de zero', fontsize=8); a.spines[['top', 'right']].set_visible(False); a.tick_params(labelsize=8)
fig.tight_layout(); fig.savefig('legenda_faixas/numero_faixas.png', facecolor='white'); plt.close(fig)
print(json.dumps({k: v for k, v in num.items() if k not in ('metodos', 'curva')}, ensure_ascii=False))
for r in tab:
    print(r)
for r in curva:
    print(r)
