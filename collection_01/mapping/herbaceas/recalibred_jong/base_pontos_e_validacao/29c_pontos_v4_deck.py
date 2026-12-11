"""[09/12/2026] Deck v4, parte 2.
(1) Mapas das 994 medições (por bioma e por rodada) com limite IBGE 2026 e gsyn -> mapa_994.png, mapa_rodadas.png
(2) Ponto a ponto na base v4 (28a), previsões LOGO 150 km do mesmo pipeline do 28b:
    ponto_a_ponto_v4.png, cerrado_v4.png, tabela_estrato_v4.png, 29c_por_estrato_v4.csv, 29c_previsoes_v4.csv
Saídas em 03_saidas/29_deck_v4/. Não altera scripts existentes.
"""
import os, re, json, importlib.util, numpy as np, pandas as pd, geopandas as gpd
import matplotlib, matplotlib.ticker; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito'); O = os.path.join(S, '29_deck_v4')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
TX, CIN = '#191919', '#666666'
CORB = {'Amazônia': '#257de0', 'Caatinga': '#b5651d', 'Cerrado': '#f47230', 'Mata Atlântica': '#00b894',
        'Pampa': '#f2a600', 'Pantanal': '#ee7fac', 'Úmido': '#6a4ce2'}
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

# ================= (1) mapas =================
txt = open(os.path.join(DR, 'dados.js'), encoding='utf-8').read()
js = json.loads(re.search(r'window\.PC\s*=\s*(\{.*\})\s*;?\s*$', txt, re.S).group(1))
P1 = pd.DataFrame(js['pontos'], columns=js['campos']).assign(rodada='1ª')[['rodada', 'bioma', 'fonte', 'sitio_id', 'lat', 'lon', 'bio']]
C = pd.read_csv(os.path.join(R, '01_dados', 'candidatos', '_CONSOLIDADO.csv'), low_memory=False)
C = C[C.usavel & ~C.fonte_codigo.str.startswith('VIZ_') & (C.bio_t_ha > 0)].copy()
C['bioma'] = C.bioma.str.replace(r'\s*\(.*\)', '', regex=True).str.strip()
C['sitio_id'] = C.fonte_codigo + ':' + C.lat.round(4).astype(str) + ':' + C.lon.round(4).astype(str)
P2 = C.rename(columns={'fonte_codigo': 'fonte', 'bio_t_ha': 'bio'}).assign(rodada='2ª')[P1.columns]
P = pd.concat([P1, P2], ignore_index=True); P = P[P.bioma.isin(BIOMAS) & (P.bio > 0)]
P['sitio'] = np.where(P.rodada == '1ª', P.sitio_id, '2:' + P.lat.round(3).astype(str) + ':' + P.lon.round(3).astype(str))
print('medições', len(P), 'sítios', P.sitio.nunique())

CRS = 'EPSG:5880'
bio = gpd.read_file(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson')).to_crs(CRS)
bio['nome'] = bio.get('Bioma', bio.get('NM_BIOMA')); bio = bio[~bio.nome.str.contains('Costeiro', na=False)]
bio = bio.explode(index_parts=False); bio = bio[bio.area > 2e9].dissolve('nome').reset_index()
gs = gpd.read_file(os.path.join(R, 'dados_externos', 'gsyn_simplificado_002.gpkg')).to_crs(CRS)
DESL_BIO = {'Pampa': (-650_000, -120_000), 'Pantanal': (-150_000, -120_000)}


def fundo(ax):
    bio.plot(ax=ax, color='#f6f6f6', edgecolor='none'); gs.plot(ax=ax, color='#8fae7a', edgecolor='none', alpha=0.5, zorder=1)
    bio.boundary.plot(ax=ax, color='#4d4d4d', linewidth=0.9, zorder=2)
    for _, r in bio.iterrows():
        p = r.geometry.representative_point(); dx, dy = DESL_BIO.get(r.nome, (0, 0))
        ax.text(p.x + dx, p.y + dy, r.nome, color='#4d4d4d', fontsize=9.5, ha='center', va='center', style='italic', zorder=6,
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.7))
    ax.set_axis_off()


st = P.groupby('sitio').agg(lat=('lat', 'first'), lon=('lon', 'first'), bioma=('bioma', lambda s: s.mode().iloc[0]),
                            rodada=('rodada', 'first'), n=('bio', 'size')).reset_index()
pt = gpd.GeoDataFrame(st, geometry=gpd.points_from_xy(st.lon, st.lat), crs='EPSG:4326').to_crs(CRS)
CAMPO = [Patch(facecolor='#8fae7a', alpha=0.5, edgecolor='none', label='ecossistemas campestres (gsyn)'),
         Line2D([], [], color='#4d4d4d', lw=0.9, label='limite dos biomas (IBGE 2026)')]
fig, ax = plt.subplots(figsize=(9, 9), dpi=200); fundo(ax)
for b in BIOMAS:
    q = pt[pt.bioma == b]
    ax.scatter(q.geometry.x, q.geometry.y, s=12 + 3 * np.sqrt(q.n) * 4, c=CORB[b], edgecolors='white', linewidths=0.6, zorder=5)
h = [Line2D([], [], marker='o', ls='', color=CORB[b], markeredgecolor='white', markersize=8,
            label=f'{b} — {int((P.bioma == b).sum())} medições, {P[P.bioma == b].sitio.nunique()} sítios') for b in BIOMAS] + CAMPO
ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0, 0.03), ncol=2, frameon=False, fontsize=9.5,
          title='Sítios de campo (tamanho = nº de medições)', title_fontsize=9.5, alignment='left')
fig.savefig(os.path.join(O, 'mapa_994.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 9), dpi=200); fundo(ax)
RC = {'1ª': ('#1b7a3a', 'o'), '2ª': ('#d9822b', 'D')}
for r_, (c_, mk) in RC.items():
    q = pt[pt.rodada == r_]
    ax.scatter(q.geometry.x, q.geometry.y, s=34, c=c_, marker=mk, edgecolors='white', linewidths=0.6, zorder=5)
h = [Line2D([], [], marker=mk, ls='', color=c_, markeredgecolor='white', markersize=8,
            label=f'{r_} rodada — {int((st.rodada == r_).sum())} sítios') for r_, (c_, mk) in RC.items()] + CAMPO
ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0, 0.03), ncol=2, frameon=False, fontsize=9.5, alignment='left')
fig.savefig(os.path.join(O, 'mapa_rodadas.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# ================= (2) ponto a ponto v4 =================
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = U[U.entra].copy(); d['bioma_orig'] = d.bioma; d['bioma'] = d.estrato
d = m.prep(d)
Pl, PT, _ = m.logo(d)
K = {'N0': 'CD·mediana', '1 E0 fiel': 'Bagé', '3b bioma: a+β·E0 (pp)': 'CD·Bagé', '4 ndvi+bioma': 'CD·NDVI'}
obs = np.exp(d.y.values) / 1000
pr = pd.DataFrame({'chave': d.chave, 'estrato': d.bioma, 'g150': d.g150, 'ano': d.ano, 'mes': d.mes, 'obs_tMS': obs,
                   **{K[k]: PT[k] for k in K}})
pr.to_csv(os.path.join(S, '29c_previsoes_v4.csv'), index=False, encoding='utf-8-sig')
ftf = m.ftf
EST = ['Cerrado', 'Úmido', 'Pampa', 'Pantanal', 'Mata Atlântica', 'Caatinga', 'Amazônia']
rows = []
for e in EST + ['Brasil']:
    i = np.arange(len(d)) if e == 'Brasil' else np.where(d.bioma.values == e)[0]
    y = d.y.values[i]
    r = dict(estrato=e, medicoes=len(i), grupos=d.g150.values[i].tolist() and len(set(d.g150.values[i])),
             obs_med=float(np.median(obs[i])), eliana_med=float(np.median(PT['1 E0 fiel'][i])),
             tb_med=float(np.median(PT['3b bioma: a+β·E0 (pp)'][i])),
             campo_sobre_eliana=float(np.median(obs[i] / PT['1 E0 fiel'][i])))
    for k in K: r['erro_' + K[k]] = ftf(y - Pl[k][i])
    rows.append(r)
T = pd.DataFrame(rows); T.to_csv(os.path.join(S, '29c_por_estrato_v4.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250); print(T.round(2).to_string(index=False))

f2 = lambda v: f'{v:.2f}'.replace('.', ',')
f1 = lambda v: f'{v:.1f}'.replace('.', ',')
TT = pd.DataFrame({'Estrato': T.estrato, 'Medições': T.medicoes, 'Grupos': T.grupos,
                   'Campo t/ha': T.obs_med.map(f1), 'Campo ÷ Bagé': T.campo_sobre_eliana.map(lambda v: f1(v) + '×'),
                   'Erro Bagé': T['erro_Bagé'].map(lambda v: f2(v) + '×'),
                   'Erro CD·mediana': T['erro_CD·mediana'].map(lambda v: f2(v) + '×'),
                   'Erro CD·Bagé': T['erro_CD·Bagé'].map(lambda v: f2(v) + '×')})
fig, ax = plt.subplots(figsize=(15.5, 0.42 * (len(TT) + 1)), dpi=200); ax.set_axis_off()
tb = ax.table(cellText=TT.values, colLabels=TT.columns, loc='center', cellLoc='left', colLoc='left',
              colWidths=[0.15, 0.09, 0.07, 0.1, 0.14, 0.13, 0.17, 0.15], bbox=[0, 0, 1, 1])
tb.auto_set_font_size(False); tb.set_fontsize(11)
for (i, j), c in tb.get_celld().items():
    c.set_edgecolor('#e6e6e6'); c.set_linewidth(0.6)
    if i == 0 or i == len(TT): c.set_text_props(fontweight='bold', color=TX); c.set_facecolor('#f9f9f9')
    elif j == 0: c.set_facecolor(CORB[TT.iloc[i - 1]['Estrato']] + '33')
fig.savefig(os.path.join(O, 'tabela_estrato_v4.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# ponto a ponto: 7 painéis
fig, axs = plt.subplots(2, 4, figsize=(16, 7.2), dpi=170); axs = axs.ravel()
for a, e in zip(axs, EST):
    q = pr[pr.estrato == e].sort_values('obs_tMS').reset_index(drop=True); x = np.arange(len(q))
    a.plot(x, q['CD·mediana'], color='#9a9a9a', lw=1.2, zorder=1)
    a.vlines(x, np.minimum(q.obs_tMS, q['Bagé']), np.maximum(q.obs_tMS, q['Bagé']), color='#e0e0e0', lw=0.7, zorder=0)
    a.scatter(x, q['Bagé'], s=14, c='#ec4647', zorder=3)
    a.scatter(x, q['CD·Bagé'], s=14, c='#f47230', marker='D', zorder=3)
    a.scatter(x, q.obs_tMS, s=16, c=TX, zorder=4)
    r = T[T.estrato == e].iloc[0]
    a.set_title(f'{e}: {len(q)} medições, {r.grupos} grupo' + ('' if r.grupos == 1 else 's') + f'\ncampo ÷ Bagé: {f1(r.campo_sobre_eliana)}×', fontsize=10.5, loc='left')
    a.set_xticks([]); a.set_ylim(bottom=0)
    for s in ['top', 'right']: a.spines[s].set_visible(False)
axs[0].set_ylabel('t MS/ha'); axs[4].set_ylabel('t MS/ha')
axs[7].set_axis_off()
axs[7].legend(handles=[Line2D([], [], marker='o', ls='', color=TX, label='campo (medido)'),
                       Line2D([], [], marker='o', ls='', color='#ec4647', label='Bagé'),
                       Line2D([], [], marker='D', ls='', color='#f47230', label='CD·Bagé'),
                       Line2D([], [], color='#9a9a9a', lw=1.2, label='CD·mediana')],
              loc='center', frameon=False, fontsize=11, title='Cada ponto previsto sem o\nseu grupo de 150 km', title_fontsize=10.5)
fig.tight_layout(); fig.savefig(os.path.join(O, 'ponto_a_ponto_v4.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# Cerrado por mês
q = pr[pr.estrato == 'Cerrado'].copy(); q['mes'] = q.mes.astype(int)
rng = np.random.default_rng(2); jit = rng.uniform(-0.25, 0.25, len(q))
fig, ax = plt.subplots(figsize=(10, 4.6), dpi=200)
ax.axvspan(4.5, 9.5, color='#F7EADB', zorder=0)
ax.scatter(q.mes + jit - 0.12, q.obs_tMS, s=22, c=TX, zorder=4, label='campo')
ax.scatter(q.mes + jit, q['CD·Bagé'], s=20, c='#f47230', marker='D', zorder=3, label='CD·Bagé')
ax.scatter(q.mes + jit + 0.12, q['Bagé'], s=18, c='#ec4647', zorder=3, label='Bagé')
ax.set_xticks(range(1, 13)); ax.set_xticklabels(list('JFMAMJJASOND')); ax.set_xlim(0.5, 12.5); ax.set_ylim(bottom=0)
ax.set_ylabel('t MS/ha')
for s in ['top', 'right']: ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc='upper left', fontsize=10)
sec = q.mes.between(5, 9)
txtc = []
for nome, msk in [('seca', sec), ('chuva', ~sec)]:
    z = q[msk]; txtc.append(f"{nome}: {len(z)} · campo {f1(z.obs_tMS.median())} · CD·Bagé {f1(z['CD·Bagé'].median())} · Bagé {f2(z['Bagé'].median())}")
print(txtc)
fig.savefig(os.path.join(O, 'cerrado_v4.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)
open(os.path.join(O, 'cerrado_v4_resumo.txt'), 'w', encoding='utf-8').write('\n'.join(txtc))
