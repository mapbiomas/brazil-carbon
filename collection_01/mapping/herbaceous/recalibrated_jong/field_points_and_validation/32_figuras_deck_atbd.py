"""[10/12/2026] Figuras do deck-base do ATBD (herbáceas nativas, Jong Carbon Data).

Cópias adaptadas de 29_figuras_deck_v4.py (escada), 29c_pontos_v4_deck.py (ponto a ponto, tabela por estrato, Cerrado),
29d_fig_bage_deck.py (Bagé), 29f_tabela_equacoes_v4.py (coeficientes), 29g_tabela_versoes.py (versões),
29h_fig_pontius_deck.py (Pontius) e 29e_mapa_bage_hls_v3.py (mapa, agora v4).
Mudanças: 'Bagé' (equação) -> 'Jong (Bagé)'; 'CD·Bagé' -> 'Jong (Carbon Data)'; 'CD·mediana' -> 'Mediana do estrato' (régua N0);
tudo de NDVI removido. Bagé como lugar (sítio da tese) continua 'Bagé'.
Só lê CSVs já gerados (28_metricas_v4, 28_coeficientes_v4, 29c_previsoes_v4, 29c_por_estrato_v4, 30_pontius_metricas)
e o asset BRASIL_v4/dois_testes (getThumbURL, sem task). Não refaz contas nem sobrescreve saídas antigas.
Saídas: 03_saidas/32_deck_atbd/*.png
Uso: py 32_figuras_deck_atbd.py [--sem-mapa]
"""
import os, sys, json, urllib.request
import numpy as np, pandas as pd
import matplotlib, matplotlib.ticker
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
O = os.path.join(S, '32_deck_atbd'); os.makedirs(O, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
TX, CIN = '#191919', '#666666'
J, JCD, MED = 'Jong (Bagé)', 'Jong (Carbon Data)', 'Mediana do estrato'
COR = {J: '#ec4647', JCD: '#f47230', MED: '#9a9a9a'}
CORB = {'Amazônia': '#257de0', 'Caatinga': '#b5651d', 'Cerrado': '#f47230', 'Mata Atlântica': '#00b894',
        'Pampa': '#f2a600', 'Pantanal': '#ee7fac', 'Úmido': '#6a4ce2'}
f2 = lambda v: f'{v:.2f}'.replace('.', ',')
f1 = lambda v: f'{v:.1f}'.replace('.', ',')
salva = lambda fig, nome, **k: (fig.savefig(os.path.join(O, nome), bbox_inches='tight', facecolor='white', **k), plt.close(fig), print(nome))

# ---------------- escada da recalibração (só degraus da Jong) ----------------
M = pd.read_csv(os.path.join(S, '28_metricas_v4.csv'))
SEL = [('1 E0 fiel', '1 · Jong (Bagé)\n(coeficientes publicados)', '#ec4647'),
       ('2a Brasil: nível', '2a · Brasil: só nível', '#c9a3a3'),
       ('2b Brasil: a+β·E0', '2b · Brasil: a + β·ln Jong (Bagé)', '#c9a3a3'),
       ('3a bioma: intercepto', '3a · Bioma: só intercepto', '#e8b58f'),
       ('3b bioma: a+β·E0 (pp)', '3b · Jong (Carbon Data)\n(bioma: a + β·ln Jong (Bagé))', '#f47230')]
fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=200)
ax.axvspan(0, 1, color='#E3EDE0', zorder=0); ax.axvline(1, color=TX, lw=1)
for i, (k, lab, cor) in enumerate(SEL):
    r = M[M.degrau == k].iloc[0]; y = len(SEL) - 1 - i
    ax.plot([r.ic_lo, r.ic_hi], [y, y], color=cor, lw=3, solid_capstyle='round')
    ax.plot(r.razao_N0, y, 'o', color=cor, ms=11, markeredgecolor='white')
    ax.text(r.ic_hi + 0.08, y, f'{r.razao_N0:.2f}  [{r.ic_lo:.2f}–{r.ic_hi:.2f}]'.replace('.', ','), va='center', fontsize=10.5, color=TX)
ax.set_yticks(range(len(SEL))); ax.set_yticklabels([s[1] for s in SEL][::-1], fontsize=11)
ax.set_xscale('log'); ax.set_xlim(0.7, 9)
ax.set_xticks([0.8, 1, 1.5, 2, 3, 5]); ax.set_xticklabels(['0,8', '1', '1,5', '2', '3', '5'])
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_xlabel('erro em região nova ÷ erro da mediana do estrato (log)   ·   1 = empata com a mediana', color=CIN)
for s in ['top', 'right', 'left']: ax.spines[s].set_visible(False)
ax.tick_params(axis='y', length=0)
salva(fig, 'escada_jong.png')

# ---------------- ponto a ponto, tabela por estrato, Cerrado (lê 29c) ----------------
pr = pd.read_csv(os.path.join(S, '29c_previsoes_v4.csv')).rename(columns={'Bagé': J, 'CD·Bagé': JCD, 'CD·mediana': MED})
T = pd.read_csv(os.path.join(S, '29c_por_estrato_v4.csv'))
EST = ['Cerrado', 'Úmido', 'Pampa', 'Pantanal', 'Mata Atlântica', 'Caatinga', 'Amazônia']

TT = pd.DataFrame({'Estrato': T.estrato, 'Medições': T.medicoes, 'Grupos': T.grupos,
                   'Campo\nt MS/ha': T.obs_med.map(f1), 'Campo ÷\nJong (Bagé)': T.campo_sobre_eliana.map(lambda v: f1(v) + '×'),
                   'Erro\nJong (Bagé)': T['erro_Bagé'].map(lambda v: f2(v) + '×'),
                   'Erro\nJong (Carbon Data)': T['erro_CD·Bagé'].map(lambda v: f2(v) + '×'),
                   'Erro mediana\ndo estrato': T['erro_CD·mediana'].map(lambda v: f2(v) + '×')})
fig, ax = plt.subplots(figsize=(15.5, 0.42 * (len(TT) + 2)), dpi=200); ax.set_axis_off()
tb = ax.table(cellText=TT.values, colLabels=TT.columns, loc='center', cellLoc='left', colLoc='left',
              colWidths=[0.15, 0.1, 0.08, 0.1, 0.13, 0.13, 0.18, 0.13], bbox=[0, 0, 1, 1])
for jj in range(len(TT.columns)): tb[0, jj].set_height(tb[1, jj].get_height() * 1.9)
tb.auto_set_font_size(False); tb.set_fontsize(11)
for (i, j), c in tb.get_celld().items():
    c.set_edgecolor('#e6e6e6'); c.set_linewidth(0.6)
    if i == 0 or i == len(TT): c.set_text_props(fontweight='bold', color=TX); c.set_facecolor('#f9f9f9')
    elif j == 0: c.set_facecolor(CORB[TT.iloc[i - 1]['Estrato']] + '33')
    if j == 6 and i > 0: c.set_facecolor('#fde3d3')
salva(fig, 'tabela_estrato_jong.png')

fig, axs = plt.subplots(2, 4, figsize=(16, 7.2), dpi=170); axs = axs.ravel()
for a, e in zip(axs, EST):
    q = pr[pr.estrato == e].sort_values('obs_tMS').reset_index(drop=True); x = np.arange(len(q))
    a.plot(x, q[MED], color=COR[MED], lw=1.2, zorder=1)
    a.vlines(x, np.minimum(q.obs_tMS, q[J]), np.maximum(q.obs_tMS, q[J]), color='#e0e0e0', lw=0.7, zorder=0)
    a.scatter(x, q[J], s=14, c=COR[J], zorder=3)
    a.scatter(x, q[JCD], s=14, c=COR[JCD], marker='D', zorder=3)
    a.scatter(x, q.obs_tMS, s=16, c=TX, zorder=4)
    r = T[T.estrato == e].iloc[0]
    a.set_title(f'{e}: {len(q)} medições, {r.grupos} grupo' + ('' if r.grupos == 1 else 's') +
                f'\ncampo ÷ Jong (Bagé): {f1(r.campo_sobre_eliana)}×', fontsize=10.5, loc='left')
    a.set_xticks([]); a.set_ylim(bottom=0)
    for s in ['top', 'right']: a.spines[s].set_visible(False)
axs[0].set_ylabel('t MS/ha'); axs[4].set_ylabel('t MS/ha'); axs[7].set_axis_off()
axs[7].legend(handles=[Line2D([], [], marker='o', ls='', color=TX, label='campo (medido)'),
                       Line2D([], [], marker='o', ls='', color=COR[J], label=J),
                       Line2D([], [], marker='D', ls='', color=COR[JCD], label=JCD),
                       Line2D([], [], color=COR[MED], lw=1.2, label=MED)],
              loc='center', frameon=False, fontsize=11, title='Cada ponto previsto sem o\nseu grupo de 150 km', title_fontsize=10.5)
fig.tight_layout(); salva(fig, 'ponto_a_ponto_jong.png')

q = pr[pr.estrato == 'Cerrado'].copy(); q['mes'] = q.mes.astype(int)
rng = np.random.default_rng(2); jit = rng.uniform(-0.25, 0.25, len(q))
fig, ax = plt.subplots(figsize=(10, 4.6), dpi=200)
ax.axvspan(4.5, 9.5, color='#F7EADB', zorder=0)
ax.scatter(q.mes + jit - 0.12, q.obs_tMS, s=22, c=TX, zorder=4, label='campo')
ax.scatter(q.mes + jit, q[JCD], s=20, c=COR[JCD], marker='D', zorder=3, label=JCD)
ax.scatter(q.mes + jit + 0.12, q[J], s=18, c=COR[J], zorder=3, label=J)
ax.set_xticks(range(1, 13)); ax.set_xticklabels(list('JFMAMJJASOND')); ax.set_xlim(0.5, 12.5); ax.set_ylim(bottom=0)
ax.set_ylabel('t MS/ha')
for s in ['top', 'right']: ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc='upper left', fontsize=10)
salva(fig, 'cerrado_jong.png')

# ---------------- Bagé (sítio da tese), curva da Jong ----------------
U = pd.read_csv(os.path.join(S, 'unidades.csv')); U['uid'] = ['U%03d' % i for i in range(len(U))]
X = pd.read_csv(os.path.join(DR, 'extracao_mensal_86.csv'))
d = U.merge(X[['uid', 'bio_eliana']], on='uid')
d['campo_t_ha'] = np.exp(d.ln); d['orig_t_ha'] = d.bio_eliana / 1000; d['teste_antigo_t_ha'] = d.v01
B = d[d.sitio_id.str.startswith('FONSECA_2004_TESE')].copy()
B['data'] = pd.to_datetime(dict(year=B.ano, month=B.mes, day=15))
fig, axs = plt.subplots(1, B.sitio_id.nunique(), figsize=(11, 3.8), sharey=True)
for ax, (s, g) in zip(np.atleast_1d(axs), B.groupby('sitio_id')):
    g = g.sort_values('data')
    ax.plot(g.data, g.campo_t_ha, 'ko-', label='campo (tese)')
    ax.plot(g.data, g.orig_t_ha, 's-', c='#66a61e', label='Jong (Bagé), mensal (GEE)')
    ax.plot(g.data, g.teste_antigo_t_ha, '^--', c='#999', label='teste antigo (constante)')
    ax.set_title('Potreiro ' + ':'.join(s.split(':')[1:]), fontsize=9)
    ax.tick_params(axis='x', labelsize=8); ax.set_ylim(0, 3.4)
    for t in ['top', 'right']: ax.spines[t].set_visible(False)
np.atleast_1d(axs)[0].set_ylabel('t MS/ha'); np.atleast_1d(axs)[0].legend(fontsize=8, frameon=False)
fig.suptitle('Bagé-RS (sítio da tese): out/2002 → mar/2003', fontsize=10)
fig.tight_layout(); salva(fig, 'bage_jong.png', dpi=150)

# ---------------- coeficientes por estrato (sem NDVI) ----------------
C = pd.read_csv(os.path.join(S, '28_coeficientes_v4.csv'), encoding='utf-8')
C['a2'] = C.intercepto + np.log(C.duan)
ORD = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'Úmido', '(global)']
v = lambda x, n=2: '—' if pd.isna(x) else f'{x:.{n}f}'.replace('.', ',').replace('-', '−')
def pega(deg, b, col):
    qq = C[(C.degrau == deg) & (C.bioma == b)]
    return qq[col].iloc[0] if len(qq) else np.nan
lin = []
for b in ORD:
    k = '3b bioma: a+β·E0 (pp)'
    lin.append([('Fora dos biomas' if b == '(global)' else b), v(pega(k, b, 'a2')), v(pega(k, b, 'b_lnE0'), 3),
                v(pega(k, b, 'duan'))])
cols = ['Estrato', "a′\n(com Duan)", 'β\n(ln Jong (Bagé))', 'Duan']
fig, ax = plt.subplots(figsize=(5.6, 3.9)); ax.axis('off')
t = ax.table(cellText=lin, colLabels=cols, loc='center', cellLoc='center', colWidths=[0.30, 0.22, 0.32, 0.16])
t.auto_set_font_size(False); t.set_fontsize(11); t.scale(1, 1.75)
for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor('#d8d8d0'); cell.set_linewidth(0.6)
    if r == 0:
        cell.set_facecolor('#1d5e33'); cell.get_text().set_color('white'); cell.get_text().set_fontweight('bold')
        cell.set_height(cell.get_height() * 1.7); cell.get_text().set_fontsize(10)
    else:
        cell.set_facecolor('#f6f6f1' if r % 2 else 'white')
        if c == 0: cell.get_text().set_ha('left'); cell.PAD = 0.04
salva(fig, 'coef_jong_cd.png', dpi=220)
print(pd.DataFrame(lin, columns=cols).to_string(index=False))

# ---------------- versões (v3 Jong-HLS x v4 Jong Carbon Data) ----------------
linhas = [
    ['Equação', 'Jong (Bagé), coeficientes\npublicados', 'Jong (Carbon Data):\na e β por estrato'],
    ['Fonte espectral', 'HLS L30+S30,\nOLI→ETM+ (Roy 2016)', 'HLS + Roy; Landsat ±1 mês\nsó em pontos antigos'],
    ['Carbono', '0,47 × MS', '0,47 × MS'],
    ['Base de pontos', '65 unidades, 13 grupos\n(classes 11, 12, 50)', 'Carbon Data: 198 unid.,\n27 grupos (+ classe 4)'],
    ['Estratos', '6 biomas; Caatinga sem\ndados; sem Úmido', 'Biomas IBGE 2026\n+ Úmido (7/11 no ano)'],
    ['Máscara', '7, 11, 12, 29, 50, 77, 84', '7, 11, 12, 29, 50, 77, 84'],
    ['Erro ÷ mediana\n(região nova)', 'Jong (Bagé)\n2,46 [1,18–6,17]', 'Jong (Carbon Data)\n1,02 [0,82–1,23]'],
]
fig, ax = plt.subplots(figsize=(8.4, 5.2)); ax.axis('off')
t = ax.table(cellText=linhas, colLabels=['', 'v3 · Jong (Bagé) + HLS', 'v4 · Jong (Carbon Data)'], loc='center', cellLoc='center',
             colWidths=[0.24, 0.38, 0.38])
t.auto_set_font_size(False); t.set_fontsize(10.5); t.scale(1, 2.75)
for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor('#d8d8d0'); cell.set_linewidth(0.6); tx = cell.get_text()
    if r == 0:
        cell.set_facecolor(['white', '#8a4b2a', '#1d5e33'][c]); tx.set_color('white'); tx.set_fontweight('bold')
        cell.set_height(cell.get_height() * 0.6)
        if c == 0: cell.set_edgecolor('white')
    else:
        cell.set_facecolor('#f6f6f1' if r % 2 else 'white')
        if c == 0: tx.set_fontweight('bold'); tx.set_ha('left'); cell.PAD = 0.04
        if c == 2: tx.set_color('#123d22')
salva(fig, 'versoes_jong.png', dpi=220)

# ---------------- Pontius ----------------
P = pd.read_csv(os.path.join(S, '30_pontius', '30_pontius_metricas.csv'), encoding='utf-8')
P['m'] = P.modelo.map({'Eliana original': J, 'Eliana corrigida (3b)': JCD, 'Mediana do estrato': MED})
P = P[P.m.notna()]
ORDEM = [J, JCD, MED]
CLARO = {J: '#f5bcbc', JCD: '#f9d2b4', MED: '#d6d6d6'}
CP = {J: '#e04a4a', JCD: '#ef7d2d', MED: '#8c8c8c'}
fig = plt.figure(figsize=(13.5, 5.6), dpi=150)
gs = fig.add_gridspec(2, 5, width_ratios=[1.6, 0.35, 1, 1, 1], hspace=0.75, wspace=0.95,
                      left=0.125, right=0.955, top=0.86, bottom=0.12)
def painel(ax, sub, titulo, grande=False):
    y = list(range(len(ORDEM)))[::-1]
    for yi, m in zip(y, ORDEM):
        r = sub[sub.m == m].iloc[0]
        ax.barh(yi, r.quantidade, color=CP[m], height=0.62)
        ax.barh(yi, r.alocacao, left=r.quantidade, color=CLARO[m], height=0.62)
        if grande:
            ax.plot([r.MAD_ic_lo, r.MAD_ic_hi], [yi, yi], color='#555', lw=1.1)
            ax.text(r.MAD_ic_hi + 0.05, yi, f2(r.MAD) + '  (nível ' + f2(r.quantidade) + ' + padrão ' + f2(r.alocacao) + ')',
                    va='center', fontsize=10.5)
        else:
            ax.text(r.MAD * 1.03 + 0.02, yi, f1(r.MAD), va='center', fontsize=8.5)
    ax.set_yticks(y)
    ax.set_yticklabels([s.replace('Jong (Carbon Data)', 'Jong\n(Carbon Data)').replace('Jong (Bagé)', 'Jong\n(Bagé)').replace('Mediana do estrato', 'Mediana do\nestrato')
                        if not grande else s.replace('Mediana do estrato', 'Mediana do\nestrato').replace('Jong (Carbon Data)', 'Jong\n(Carbon Data)').replace('Jong (Bagé)', 'Jong\n(Bagé)')
                        for s in ORDEM], fontsize=12 if grande else 8)
    if not grande: ax.tick_params(axis='y', length=0)
    ax.set_title(titulo, fontsize=13 if grande else 9, loc='left', fontweight='bold' if grande else None)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='x', labelsize=10 if grande else 7.5)
    ax.grid(axis='x', color='#e5e5e5', lw=0.6); ax.set_axisbelow(True)
bra = P[P.estrato.str.startswith('Brasil')]; r0 = bra.iloc[0]
axb = fig.add_subplot(gs[:, 0])
painel(axb, bra, f'Brasil sem Úmido · {r0.n} medições, {r0.grupos} grupos', grande=True)
axb.set_xlim(0, 4.2); axb.set_xlabel('Erro absoluto médio, MAD (t C/ha)', fontsize=11)
for k, e in enumerate(['Cerrado', 'Pampa', 'Caatinga', 'Amazônia', 'Pantanal', 'Mata Atlântica']):
    sub = P[P.estrato == e]; r = sub.iloc[0]
    ax = fig.add_subplot(gs[k // 3, 2 + k % 3])
    painel(ax, sub, f'{e} · {r.n} med., {r.grupos} gr.'); ax.set_xlim(0, sub.MAD.max() * 1.35)
leg = [Patch(color=CP[m]) for m in ORDEM] + [Patch(color='#555'), Patch(color='#cfcfcf')]
fig.legend(leg, ORDEM + ['escuro = erro de nível (quantidade)', 'claro = erro de padrão (alocação)'],
           loc='upper left', bbox_to_anchor=(0.06, 0.995), ncol=5, frameon=False, fontsize=11)
fig.text(0.06, 0.015, 'Barra escura = quantidade, clara = alocação; soma = MAD. Linha = IC 95% (bootstrap por grupos). '
         'Validação cruzada LOGO 150 km, base Carbon Data. Mediana do estrato = régua (N0).', fontsize=8.5, color='#666')
fig.savefig(os.path.join(O, 'pontius_jong.png'), dpi=150, facecolor='white'); plt.close(fig); print('pontius_jong.png')

# ---------------- mapa nacional 2024, Jong Carbon Data (BRASIL_v4) ----------------
if '--sem-mapa' not in sys.argv:
    import ee
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from PIL import Image
    ee.Initialize(project='mapbiomas-brazil')
    im = ee.ImageCollection('projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v4/dois_testes').mosaic().select('eq3b_b2024')
    BB = [-74.0, -34.0, -34.5, 5.5]; REG = ee.Geometry.Rectangle(BB, None, False)
    if '--pct' in sys.argv:
        print(im.reduceRegion(ee.Reducer.percentile([5, 25, 50, 75, 95, 99]), REG, 5000, maxPixels=1e10, bestEffort=True).getInfo())
    VMAX = float(os.environ.get('VMAX', '4'))
    PAL = ['f7f4e8', 'd9e7a8', '9cc96b', '4f9a45', '1d5e33', '0b3320']
    url = im.visualize(min=0, max=VMAX, palette=PAL).getThumbURL({'region': REG, 'dimensions': '1600x1600', 'format': 'png', 'crs': 'EPSG:4326'})
    tmp = os.path.join(O, '_thumb_v4.png'); urllib.request.urlretrieve(url, tmp)
    A = np.asarray(Image.open(tmp).convert('RGBA'))
    gj = json.load(open(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson'), encoding='utf-8'))
    def aneis(g):
        if g['type'] == 'Polygon': return g['coordinates']
        if g['type'] == 'MultiPolygon': return [r for p in g['coordinates'] for r in p]
        if g['type'] == 'GeometryCollection': return [r for gg in g['geometries'] for r in aneis(gg)]
        return []
    fig, ax = plt.subplots(figsize=(8.2, 8.2))
    for f in gj['features']:
        for r in aneis(f['geometry']):
            r = np.asarray(r); ax.fill(r[:, 0], r[:, 1], color='#ececec', lw=0, zorder=0)
    ax.imshow(A, extent=[BB[0], BB[2], BB[1], BB[3]], zorder=1, interpolation='nearest')
    for f in gj['features']:
        for r in aneis(f['geometry']):
            r = np.asarray(r); ax.plot(r[:, 0], r[:, 1], color='#333333', lw=0.7, zorder=2)
    ax.set_xlim(-74.2, -34.5); ax.set_ylim(-34.0, 5.5); ax.set_aspect('equal'); ax.axis('off')
    cm = LinearSegmentedColormap.from_list('p', ['#' + c for c in PAL])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, VMAX), cmap=cm), ax=ax, orientation='horizontal',
                      fraction=0.04, pad=0.02, shrink=0.6, extend='max')
    cb.set_label('Carbono na biomassa herbácea, média dos meses de 2024 (t C/ha)', fontsize=10)
    cb.ax.text(0.5, -3.2, 'Pixels da máscara (classes 7, 11, 12, 29, 50, 77, 84); cinza = fora da máscara ou sem cena. Linhas: biomas IBGE 2026.',
               transform=cb.ax.transAxes, ha='center', fontsize=8, color='#444444')
    fig.savefig(os.path.join(O, 'mapa_jong_cd_2024.png'), dpi=200, bbox_inches='tight', facecolor='white'); plt.close(fig)
    os.remove(tmp); print('mapa_jong_cd_2024.png')
