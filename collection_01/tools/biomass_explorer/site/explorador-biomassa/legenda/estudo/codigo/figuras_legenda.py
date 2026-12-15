"""Números, figuras e dados das roscas do estudo de faixas e cores (página Legenda do explorador).

Base: histograma de área do mapa inteiro de 2025 (Coleção 1), por bioma e grupo de cobertura,
em hist/{bioma}_2025.csv (saída de histograma_area.py; leitura em analise_histograma.py).
Não há amostra: cada valor entra com a sua área real. Zero (sem vegetação) é uma classe à parte.

Saída:
  numeros_legenda.json          números das tabelas e do texto
  legenda_faixas/*.png          Figuras 1 a 4
  estudo_dados/hist.json        área por valor, grupo e bioma, para as roscas da página
"""
import json, os
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analise_histograma import carrega, celulas, mede, limites, efetivo
from metodos import fisher_jenks, wquant
from cores import rampa_uniforme, avalia

os.makedirs('legenda_faixas', exist_ok=True); os.makedirs('estudo_dados', exist_ok=True)
FINAL = [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]
ATUAL = [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]
PAL = json.load(open('paletas_candidatas.json', encoding='utf8'))
ORDEM = ['logo_suave', 'atual', 'logo_grafite', 'logo_clara', 'viridis', 'cividis', 'batlow', 'ylgnbu', 'equipe', 'equipe2', 'equipe3']
LETRA = dict(zip(ORDEM, 'ABCDEFGHIJK'))

h = carrega()
p = h[h.caixa > 0]; c, a = p.c.values, p.area.values; w = a / a.sum()
cel = celulas(h)

# ------------------------------------------------------------ métodos (13 faixas)
NOMES = {'Intervalos iguais': 'Intervalos iguais', 'Mesma área': 'Mesma área por faixa', 'Mesmo carbono': 'Mesmo carbono por faixa',
         'Progressão geométrica': 'Progressão geométrica', 'Jenks': 'Quebras naturais (Jenks)', 'Jenks em log': 'Quebras naturais em log (Jenks)',
         'Cabeça e cauda': 'Cabeça e cauda'}
MET = {NOMES[k]: v for k, v in limites(h, 13).items()}
tab = [dict(metodo='Faixas anteriores', limites=ATUAL, **mede(h, ATUAL, cel))]
tab += [dict(metodo=n, limites=[round(float(x), 2) for x in l], **mede(h, l, cel)) for n, l in MET.items()]
tab += [dict(metodo='Faixas adotadas', limites=FINAL, **mede(h, FINAL, cel))]
for r in tab:
    r['grupos'] = r.pop('grupo_bioma')

# ------------------------------------------------------------ cada limite das adotadas: o que se perde sem ele
sem = []
for x in FINAL:
    m = mede(h, [y for y in FINAL if y != x], cel)
    sem.append(dict(limite=x, grupos=m['grupo_bioma'], GVF_log=m['GVF_log'], maior=m['maior']))

# troca 0,25 -> 3 (a alternativa do Jenks em log arredondado)
def grupo(lim, g, biomas=None):
    v = [efetivo(x, ww, np.array(lim, float))[0] for gg, b, x, ww in cel if gg == g and (biomas is None or b in biomas)]
    return round(float(np.mean(v)), 2)
TROCA = [0.5, 1, 1.5, 2, 3, 5, 10, 20, 30, 50, 80, 120]
troca = {}
for nome, l in (('adotadas', FINAL), ('troca_025_por_3', TROCA)):
    m = mede(h, l, cel)
    troca[nome] = dict(GVF_log=m['GVF_log'], efetivas=m['efetivas'], herb_pampa_ma=grupo(l, 'Herbácea nativa', ('Pampa', 'Mata Atlântica')),
                       pastagens=grupo(l, 'Pastagem e mosaico'), florestas=grupo(l, 'Floresta e savana'))

# ------------------------------------------------------------ curva: número de faixas × detalhe × cores (todas as paletas)
def rampa(k, n):
    anc = PAL[k]
    return anc if len(anc) == n else rampa_uniforme(anc, n)
curva = []
for n in range(8, 17):
    l = fisher_jenks(c, w, n, log=True); m = mede(h, l, cel)
    r = dict(n=n, GVF_log=m['GVF_log'], grupos=m['grupo_bioma'])
    for k in ORDEM:
        av = avalia(rampa(k, n)); r[k] = min(av[t]['min_viz'] for t in av)
    curva.append(r)

# ------------------------------------------------------------ faixa 0,75 a 1 (por área)
s = p[(p.c > 0.75) & (p.c <= 1)]
f075 = dict(parte_area=round(100 * s.area.sum() / a.sum(), 1), mha=round(s.area.sum() / 1e6, 1),
            pastagem_mosaico=round(100 * s.area[s.g == 'Pastagem e mosaico'].sum() / s.area.sum()),
            por_bioma={b: round(float(x) / 1e6, 2) for b, x in s.groupby('bioma').area.sum().sort_values(ascending=False).items()},
            pampa_parte=round(100 * s.area[s.bioma == 'Pampa'].sum() / p.area[p.bioma == 'Pampa'].sum(), 1))

# ------------------------------------------------------------ resumo da distribuição
q = lambda qq: round(float(wquant(c, w, [qq])[0]), 2)
grupos = {g: [round(float(x), 2) for x in wquant(ss.c.values, ss.area.values / ss.area.sum(), [.1, .5, .9])] for g, ss in p.groupby('g')}
num = dict(area_total_mha=round(h.area.sum() / 1e6, 1), area_carbono_mha=round(a.sum() / 1e6, 1),
           area_zero_mha=round(h.area[h.caixa == 0].sum() / 1e6, 1), linhas_histograma=int(len(h)),
           p05=q(.005), p50=q(.5), p995=q(.995), minimo=round(float(c.min()), 2), maximo=round(float(c.max()), 1),
           abaixo_de_1=round(100 * w[c <= 1].sum(), 1), entre_1_e_3=round(100 * w[(c > 1) & (c <= 3)].sum(), 1),
           acima_de_80=round(100 * w[c > 80].sum(), 1),
           metodos=tab, sem_um_limite=sem, troca=troca, curva=curva, faixa_075=f075, grupos=grupos,
           paleta_A=PAL['logo_suave'], celulas=len(cel))
json.dump(num, open('numeros_legenda.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1, default=float)

# ------------------------------------------------------------ dados das roscas (área por valor, grupo e bioma)
BI = {'Amazônia': 1, 'Caatinga': 2, 'Cerrado': 3, 'Mata Atlântica': 4, 'Pampa': 5, 'Pantanal': 6}
r = h.assign(v=np.where(h.caixa > 0, np.maximum(1, np.round(h.c * 100)), 0).astype(int), b=h.bioma.map(BI))
r = r.groupby(['b', 'grupo', 'v'], as_index=False).area.sum()
r = r[r.area >= 0.5]
json.dump(dict(nota='Histograma de área do mapa de carbono de 2025 (Coleção 1), mapa inteiro: v = t C/ha x 100 (0 = sem carbono); '
                    'g = grupo (1 floresta e savana, 2 herbácea nativa, 3 pastagem e mosaico, 4 agricultura, 5 silvicultura, 0 outros); '
                    'b = bioma (1 Amazônia, 2 Caatinga, 3 Cerrado, 4 Mata Atlântica, 5 Pampa, 6 Pantanal); a = área em ha',
               v=r.v.tolist(), g=r.grupo.astype(int).tolist(), b=r.b.astype(int).tolist(), a=np.round(r.area).astype(int).tolist()),
          open('estudo_dados/hist.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

# tabela publicada com o estudo (a mesma base, num arquivo só)
h[['bioma', 'grupo', 'caixa', 'c', 'area']].rename(columns={'c': 't_c_ha', 'area': 'area_ha'}).round({'t_c_ha': 4, 'area_ha': 2}) \
    .to_csv('histograma_area_2025.csv', index=False)

# ------------------------------------------------------------ figuras
TK = [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]
fmt = lambda x: str(x).replace('.', ',')
def eixo_log(ax):
    ax.set_xscale('log'); ax.set_xlim(0.1, 250); ax.set_xticks(TK); ax.set_xticklabels([fmt(x) for x in TK], fontsize=8); ax.minorticks_off()

COR = [('Floresta e savana', '#3E6B5C'), ('Herbácea nativa', '#C9A227'), ('Pastagem e mosaico', '#9DB88A'), ('Agricultura', '#B07A5A'), ('Silvicultura', '#6E6E9E'), ('Outros', '#BBBBBB')]
bins = np.geomspace(0.1, 250, 80)
fig, ax = plt.subplots(figsize=(10, 3.8), dpi=150); base = np.zeros(len(bins) - 1)
for g, cor in COR:
    ss = p[p.g == g]; hh, _ = np.histogram(ss.c, bins, weights=ss.area); hh = 100 * hh / a.sum()
    ax.bar(bins[:-1], hh, width=np.diff(bins), bottom=base, align='edge', color=cor, label=g, edgecolor='white', linewidth=.2); base += hh
for x in FINAL:
    ax.axvline(x, color='#222', lw=.8, ls=(0, (3, 2)))
ax.set_ylim(0, base.max() * 1.08); eixo_log(ax)
ax.set_xlabel('t C/ha (escala logarítmica); linhas tracejadas: limites das faixas adotadas', fontsize=9); ax.set_ylabel('% da área com carbono', fontsize=9)
ax.spines[['top', 'right']].set_visible(False); ax.legend(fontsize=7.5, ncol=3, frameon=False, loc='upper left')
fig.tight_layout(); fig.savefig('legenda_faixas/distribuicao.png', facecolor='white'); plt.close(fig)

MOST = [('Faixas anteriores', ATUAL)] + list(MET.items()) + [('Faixas adotadas', FINAL)]
fig, ax = plt.subplots(len(MOST), 1, figsize=(10, 0.5 * len(MOST) + .6), dpi=150, sharex=True)
for axx, (n, l) in zip(ax, MOST):
    ad = n == 'Faixas adotadas'
    for x in l:
        axx.axvline(x, color='#1F2A44' if ad else '#444', lw=1.6 if ad else 1.1)
    axx.set_yticks([]); axx.spines[['top', 'right', 'left']].set_visible(False)
    axx.set_ylabel(n, rotation=0, ha='right', va='center', fontsize=8.5, weight='bold' if ad else None)
eixo_log(ax[-1]); ax[-1].set_xlabel('t C/ha (escala logarítmica)', fontsize=9)
fig.subplots_adjust(left=0.25, right=0.98, bottom=0.12, top=0.98, hspace=0.35); fig.savefig('legenda_faixas/metodos.png', facecolor='white'); plt.close(fig)

cv = pd.DataFrame(curva)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6), dpi=150)
a1.plot(cv.n, cv.grupos, '-o', color='#36627A', ms=4, lw=2); a1.set_title('Detalhe dos grupos de cobertura', fontsize=9, loc='left')
a1.set_ylabel('faixas usadas por grupo e bioma (média)', fontsize=8)
for k in ORDEM:
    prop = k == 'logo_suave'
    a2.plot(cv.n, cv[k], '-o' if prop else '-', color='#1F2A44' if prop else '#9AA5AE', ms=3.5, lw=2.2 if prop else 1)
    a2.text(16.15, cv[k].iloc[-1], LETRA[k], fontsize=7, va='center', color='#1F2A44' if prop else '#777', weight='bold' if prop else None)
a2.axhline(5, color='#C0532B', lw=.8, ls=':'); a2.text(8, 5.15, 'limite de 5', fontsize=7, color='#C0532B')
a2.set_title('Pior diferença entre cores vizinhas, por paleta', fontsize=9, loc='left'); a2.set_ylabel('OKLab × 100, pior das cinco visões', fontsize=8)
for axx in (a1, a2):
    axx.axvline(13, color='#C0532B', lw=1, ls='--'); axx.set_xlabel('número de faixas acima de zero', fontsize=8); axx.spines[['top', 'right']].set_visible(False); axx.tick_params(labelsize=8)
fig.tight_layout(); fig.savefig('legenda_faixas/numero_faixas.png', facecolor='white'); plt.close(fig)

BO = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
fig, ax = plt.subplots(figsize=(8, 3.2), dpi=150); esq = np.zeros(len(BO))
for g, cor in COR:
    vv = np.array([s.area[(s.bioma == b) & (s.g == g)].sum() / 1e6 for b in BO])
    ax.barh(BO, vv, left=esq, color=cor, label=g, edgecolor='white', linewidth=.4); esq += vv
ax.invert_yaxis(); ax.set_xlabel('milhões de hectares com 0,75 a 1 t C/ha em 2025', fontsize=8.5)
ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=8); ax.legend(fontsize=7, frameon=False, loc='lower right')
fig.tight_layout(); fig.savefig('legenda_faixas/onde_075.png', facecolor='white'); plt.close(fig)

from PIL import Image
for arq in ('distribuicao', 'metodos', 'numero_faixas', 'onde_075'):
    Image.open(f'legenda_faixas/{arq}.png').convert('RGB').save(f'legenda_faixas/{arq}.webp', quality=90)

print(json.dumps({k: v for k, v in num.items() if k not in ('metodos', 'curva', 'sem_um_limite')}, ensure_ascii=False, indent=0)[:2500])
for r_ in tab:
    print(r_['metodo'], r_['faixas'], r_['GVF'], r_['GVF_log'], r_['efetivas'], r_['maior'], r_['grupos'], r_['pior'])
for r_ in curva:
    print(r_)
print(os.path.getsize('estudo_dados/hist.json') // 1024, 'KB hist.json')
