"""[09/12/2026] Figuras do deck v4 (base canônica 28a, coeficientes 28b).
Todos os mapas com o limite IBGE 2026 em linha; nos de grupos, a mancha do gsyn.
Saídas em 03_saidas/29_deck_v4/:
  mapa_grupos.png, tabela_estratos.png, mapa_funil.png, escada_v4.png, dossel_v4.png, grupos_tabela.csv
"""
import os, numpy as np, pandas as pd, geopandas as gpd
import matplotlib, matplotlib.ticker; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito'); O = os.path.join(S, '29_deck_v4')
os.makedirs(O, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
TX, CIN = '#191919', '#666666'

P = pd.read_csv(os.path.join(DR, '28_base_canonica_pontos.csv'))
U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
F = U[U.entra == True].copy()
F['trabalho'] = F.fonte.fillna(F.sitio_id.str.split(':').str[0])

EST = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'Úmido']
COR = dict(zip(EST, ['#257de0', '#b5651d', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#6a4ce2']))

CRS = 'EPSG:5880'
bio = gpd.read_file(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson')).to_crs(CRS)
bio['nome'] = bio.get('Bioma', bio.get('NM_BIOMA'))
bio = bio[~bio.nome.str.contains('Costeiro', na=False)]
bio = bio.explode(index_parts=False); bio = bio[bio.area > 2e9].dissolve('nome').reset_index()
gs = gpd.read_file(os.path.join(R, 'dados_externos', 'gsyn_simplificado_002.gpkg')).to_crs(CRS)
DESL_BIO = {'Pampa': (-650_000, -120_000), 'Pantanal': (-150_000, -120_000)}


def fundo(ax, gsyn=True):
    bio.plot(ax=ax, color='#f6f6f6', edgecolor='none')
    if gsyn:
        gs.plot(ax=ax, color='#8fae7a', edgecolor='none', alpha=0.5, zorder=1)
    bio.boundary.plot(ax=ax, color='#4d4d4d', linewidth=0.9, zorder=2)
    for _, r in bio.iterrows():
        p = r.geometry.representative_point(); dx, dy = DESL_BIO.get(r.nome, (0, 0))
        ax.text(p.x + dx, p.y + dy, r.nome, color='#4d4d4d', fontsize=9.5, ha='center', va='center', style='italic',
                zorder=6, bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.7))
    ax.set_axis_off()


# ---------------- grupos ----------------
sit = F.groupby(['g150', 'sitio_id']).agg(lat=('lat', 'first'), lon=('lon', 'first'), estrato=('estrato', 'first'),
                                          n=('y', 'size')).reset_index()
g = F.groupby('g150').agg(estrato=('estrato', lambda s: s.mode().iloc[0]), unidades=('y', 'size'),
                          sitios=('sitio_id', 'nunique'), trabalhos=('trabalho', 'nunique'),
                          a0=('ano', 'min'), a1=('ano', 'max'), lat=('lat', 'mean'), lon=('lon', 'mean')).reset_index()
g = g.sort_values('lat', ascending=False).reset_index(drop=True); g['G'] = ['G%d' % (i + 1) for i in range(len(g))]
g.to_csv(os.path.join(O, 'grupos_tabela.csv'), index=False, encoding='utf-8-sig')

pts = gpd.GeoDataFrame(sit, geometry=gpd.points_from_xy(sit.lon, sit.lat), crs='EPSG:4326').to_crs(CRS)
man = pts.assign(geometry=pts.buffer(150_000)).dissolve('g150').reset_index()
fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
fundo(ax)
man.plot(ax=ax, color='#4d4d4d', alpha=0.10, edgecolor='none', zorder=3)
man.boundary.plot(ax=ax, color='#4d4d4d', linewidth=1.2, zorder=4)
for e in EST:
    p = pts[pts.estrato == e]
    if len(p):
        p.plot(ax=ax, color=COR[e], markersize=(14 + 4 * p.n).values, edgecolor='white', linewidth=0.8, zorder=5)
h = [Line2D([], [], marker='o', ls='', color=COR[e], markeredgecolor='white', markersize=8,
            label='%s — %d medições, %d grupo%s' % (e, (F.estrato == e).sum(), F[F.estrato == e].g150.nunique(), '' if F[F.estrato == e].g150.nunique() == 1 else 's'))
     for e in EST]
h += [Patch(facecolor='#4d4d4d', alpha=0.15, edgecolor='#4d4d4d', label='até 150 km de um sítio (um grupo)'),
      Patch(facecolor='#8fae7a', alpha=0.5, edgecolor='none', label='ecossistemas campestres (gsyn)'),
      Line2D([], [], color='#4d4d4d', lw=0.9, label='limite dos biomas (IBGE 2026)')]
ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0, 0.03), ncol=2, frameon=False, fontsize=9.5, title='Sítios de campo (tamanho = nº de medições)',
          title_fontsize=9.5, alignment='left')
ax.set_title('%d medições em %d sítios formam %d grupos independentes' % (len(F), F.sitio_id.nunique(), len(g)),
             loc='left', fontsize=14, fontweight='bold', color=TX)
ax.text(0, 1.0, 'Fora das manchas, um ponto novo vira um grupo novo.', transform=ax.transAxes, fontsize=11,
        color=CIN, va='bottom')
fig.savefig(os.path.join(O, 'mapa_grupos.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# tabela por estrato
T = F.groupby('estrato').agg(Grupos=('g150', 'nunique'), Sítios=('sitio_id', 'nunique'), Trabalhos=('trabalho', 'nunique'),
                             Medições=('y', 'size'), a0=('ano', 'min'), a1=('ano', 'max'),
                             med=('y', lambda v: float(np.exp(v).median() / 1000))).reindex(EST).reset_index()
T['Anos'] = T.a0.astype(int).astype(str) + '–' + T.a1.astype(int).astype(str)
T['t MS/ha'] = T.med.map(lambda v: f'{v:.1f}'.replace('.', ','))
T = T.sort_values('Grupos', ascending=False)
T = T[['estrato', 'Grupos', 'Medições', 'Sítios', 'Trabalhos', 'Anos', 't MS/ha']].rename(columns={'estrato': 'Estrato'})
tot = pd.DataFrame([['Total', F.g150.nunique(), len(F), F.sitio_id.nunique(), F.trabalho.nunique(),
                     '%d–%d' % (F.ano.min(), F.ano.max()), '']], columns=T.columns)
T = pd.concat([T, tot])
fig2, ax2 = plt.subplots(figsize=(10.5, 0.42 * (len(T) + 1)), dpi=200); ax2.set_axis_off()
tb = ax2.table(cellText=T.values, colLabels=T.columns, loc='center', cellLoc='left', colLoc='left',
               colWidths=[0.2, 0.1, 0.13, 0.09, 0.13, 0.19, 0.12], bbox=[0, 0, 1, 1])
tb.auto_set_font_size(False); tb.set_fontsize(11)
for (i, j), c in tb.get_celld().items():
    c.set_edgecolor('#e6e6e6'); c.set_linewidth(0.6)
    if i == 0 or i == len(T):
        c.set_text_props(fontweight='bold', color=TX); c.set_facecolor('#f9f9f9')
    elif j == 0:
        c.set_facecolor(COR[T.iloc[i - 1]['Estrato']] + '33')
fig2.savefig(os.path.join(O, 'tabela_estratos.png'), bbox_inches='tight', facecolor='white'); plt.close(fig2)

# ---------------- funil ----------------
P['cat'] = np.where(P.entra == True, 'entra na calibração', P.motivo)
CAT = [('entra na calibração', TX, 'o', 30),
       ('pixel misturado / classe não aceita', '#f47230', 'o', 22),
       ('sem imagem limpa (nem ±1 mês)', '#257de0', 'o', 20),
       ('coordenada de sede/estação', '#9a9a9a', 'x', 20),
       ('carga de combustível (CAFE)', '#6a4ce2', 'x', 20),
       ('inválida na planilha', '#ec4647', 'x', 20)]
pp = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.lon, P.lat), crs='EPSG:4326').to_crs(CRS)
fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
fundo(ax)
for nome, cor, mk, sz in reversed(CAT):
    q = pp[pp.cat == nome].drop_duplicates('sitio_id')
    ax.scatter(q.geometry.x, q.geometry.y, s=sz * 2, c=cor, marker=mk, linewidths=1.2 if mk == 'x' else 0.6,
               edgecolors='white' if mk != 'x' else None, zorder=5)
h = [Line2D([], [], marker=mk, ls='', color=cor, markeredgecolor='white' if mk != 'x' else cor, markersize=7,
            label=f'{nome} — {int((P.cat == nome).sum())} pontos') for nome, cor, mk, sz in CAT]
h += [Patch(facecolor='#8fae7a', alpha=0.5, edgecolor='none', label='ecossistemas campestres (gsyn)'),
      Line2D([], [], color='#4d4d4d', lw=0.9, label='limite dos biomas (IBGE 2026)')]
ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0, 0.03), ncol=2, frameon=False, fontsize=9.5, title='Um marcador por sítio', title_fontsize=9.5,
          alignment='left')
ax.set_title(f'{len(P)} pontos de campo: {int(P.entra.sum())} entram na base Carbon Data', loc='left', fontsize=14,
             fontweight='bold', color=TX)
ax.text(0, 1.0, 'Os maiores cortes: carga de combustível (CAFE) e pixel misturado.', transform=ax.transAxes,
        fontsize=10.5, color=CIN, va='bottom')
fig.savefig(os.path.join(O, 'mapa_funil.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# ---------------- escada ----------------
M = pd.read_csv(os.path.join(S, '28_metricas_v4.csv'))
SEL = [('1 E0 fiel', 'Bagé\n(coeficientes publicados)', '#ec4647'), ('3b bioma: a+β·E0 (pp)', 'Carbon Data ·\nBagé recalibrada', '#f47230'),
       ('4 ndvi+bioma', 'Carbon Data · NDVI', '#257de0'), ('4 NH nível bioma pooling', 'Nível por estrato\n(sem satélite, teste)', '#9a9a9a')]
fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=200)
ax.axvspan(0, 1, color='#E3EDE0', zorder=0); ax.axvline(1, color=TX, lw=1)
for i, (k, lab, cor) in enumerate(SEL):
    r = M[M.degrau == k].iloc[0]; y = len(SEL) - 1 - i
    ax.plot([r.ic_lo, r.ic_hi], [y, y], color=cor, lw=3, solid_capstyle='round')
    ax.plot(r.razao_N0, y, 'o', color=cor, ms=11, markeredgecolor='white')
    ax.text(r.ic_hi + 0.08, y, f'{r.razao_N0:.2f}  [{r.ic_lo:.2f}–{r.ic_hi:.2f}]   ganha em {r.grupos_melhor_N0}'
            .replace('.', ','), va='center', fontsize=10.5, color=TX)
ax.set_yticks(range(len(SEL))); ax.set_yticklabels([s[1] for s in SEL][::-1], fontsize=11)
ax.set_xscale('log'); ax.set_xlim(0.7, 9)
ax.set_xticks([0.8, 1, 1.5, 2, 3, 5]); ax.set_xticklabels(['0,8', '1', '1,5', '2', '3', '5']); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_xlabel('erro em região nova ÷ erro da mediana do estrato (log)   ·   < 1 = satélite ajuda', color=CIN)
for s in ['top', 'right', 'left']: ax.spines[s].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.set_title('198 medições, 27 grupos: Bagé erra 2,6× mais; as calibradas na base Carbon Data empatam com a mediana',
             loc='left', fontsize=12.5, fontweight='bold', color=TX)
fig.savefig(os.path.join(O, 'escada_v4.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

# ---------------- dossel (classe 4 e Caatinga) ----------------
U['c4'] = U.n_c4 / U.n_tot
Q = U[(U.c4 >= 0.5) & U.dossel2.notna()].copy()  # pixels majoritariamente classe 4
Q['grp'] = np.where(Q.bioma == 'Caatinga', 'Caatinga, classe 4', np.where(Q.bioma == 'Cerrado', 'Cerrado, classe 4', 'Outros, classe 4'))
C = U[(U.entra == True) & U.bioma.isin(['Pampa', 'Cerrado']) & (U.c4 < 0.5)].copy(); C['grp'] = 'Campo (Pampa e Cerrado)'
Z = pd.concat([C, Q]).drop_duplicates('sitio_id' if False else 'uid')
ORD = ['Campo (Pampa e Cerrado)', 'Cerrado, classe 4', 'Caatinga, classe 4']
ORD = [o for o in ORD if (Z.grp == o).any()]
fig, ax = plt.subplots(figsize=(10.5, 4.2), dpi=200)
ax.axvspan(0, 30, color='#E3EDE0', zorder=0); ax.axvline(30, color=TX, lw=1, ls='--')
ax.text(30.8, len(ORD) - 0.6, 'corte: dossel < 30 %', fontsize=10, color=TX, va='center'); ax.set_ylim(-0.5, len(ORD) - 0.35)
rng = np.random.default_rng(1)
for i, o in enumerate(ORD):
    z = Z[Z.grp == o]; y = len(ORD) - 1 - i
    cor = np.where(z.entra == True, '#191919', '#bdbdbd')
    ax.scatter(z.dossel2 * 100, y + rng.uniform(-0.18, 0.18, len(z)), s=26, c=cor, edgecolors='white', linewidths=0.4)
    ax.text(101, y, f'mediana {z.dossel2.median() * 100:.0f} %  ·  {int((z.entra == True).sum())} de {len(z)} entram',
            va='center', fontsize=10, color=TX)
ax.set_yticks(range(len(ORD))); ax.set_yticklabels(ORD[::-1]); ax.set_xlim(-2, 100)
ax.set_xlabel('cobertura de dossel ≥ 2 m no pixel (Meta, 1 m)  ·  preto = entra na base Carbon Data', color=CIN)
for s in ['top', 'right', 'left']: ax.spines[s].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.set_title('Classe 4 com dossel baixo é campo para o satélite: a Caatinga passa a entrar',
             loc='left', fontsize=12.5, fontweight='bold', color=TX)
fig.savefig(os.path.join(O, 'dossel_v4.png'), bbox_inches='tight', facecolor='white'); plt.close(fig)

print(T.to_string(index=False))
print(Z.groupby('grp').agg(n=('uid', 'size'), entra=('entra', 'sum'), dossel=('dossel2', 'median')))
print('trabalho único:', int((g.trabalhos == 1).sum()), 'de', len(g))
