"""[09/12/2026] Mapa dos grupos de validação (LOGO 150 km) da base F nativas (11/12/50), usada no export v3.
Cada sítio ganha um raio de 150 km; sítios cujos raios se encadeiam formam um grupo (ligação simples).
Um ponto novo FORA das manchas forma um grupo independente novo.
Saídas: 03_saidas/25_mapa_grupos.png, 25_grupos_tabela.csv, 25_grupos_tabela.png
"""
import os, importlib.util, json, numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.ops import unary_union

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); S = os.path.join(R, '03_saidas')
spec = importlib.util.spec_from_file_location('m18d', os.path.join(D, '18d_escada_nativas.py'))
md = importlib.util.module_from_spec(spec); spec.loader.exec_module(md)
F = md.F.copy()
F['fonte'] = F.fonte.fillna(F.sitio_id.str.split(':').str[0])
# FF = base do projeto Fogo FAPESP: cada sítio é um trabalho de campo próprio
F['trabalho'] = np.where(F.fonte == 'FF', 'FF:' + F.sitio_id.str.split(':').str[1], F.fonte)

LOCAL = {3: 'Boa Vista (RR)', 5: 'Monte Alegre (PA), várzea', 7: 'Maracanã (PA)', 19: 'Norte do Pantanal (MT)',
         21: 'PN das Emas (GO)', 22: 'Jalapão (TO)', 26: 'Chapada das Mesas (MA)', 27: 'Campanha / Fronteira Oeste (RS)',
         28: 'Taim (RS)', 29: 'Encruzilhada do Sul (RS)', 30: 'Campos Gerais (PR)', 32: 'Itirapina (SP)', 34: 'Serra da Canastra (MG)'}
BIOMAS = ['Amazônia', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']  # ordem fixa -> cor fixa
COR = dict(zip(BIOMAS, ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']))

sit = F.groupby(['g150', 'sitio_id']).agg(lat=('lat', 'first'), lon=('lon', 'first'), bioma=('bioma', 'first'), n=('y', 'size')).reset_index()
g = F.groupby('g150').agg(bioma=('bioma', 'first'), unidades=('y', 'size'), sitios=('sitio_id', 'nunique'),
                          trabalhos=('trabalho', 'nunique'), a0=('ano', 'min'), a1=('ano', 'max'),
                          umido=('umido_any', 'sum'), lat=('lat', 'mean'), lon=('lon', 'mean'),
                          bm=('y', lambda v: float(np.exp(v).median()))).reset_index()
g['local'] = g.g150.map(LOCAL)
g = g.sort_values(['lat'], ascending=False).reset_index(drop=True); g['G'] = ['G%d' % (i + 1) for i in range(len(g))]
g['anos'] = np.where(g.a0 == g.a1, g.a0.astype(str), g.a0.astype(str) + '–' + g.a1.astype(str))
g['tons_ms_ha'] = (g.bm / 1000).round(1)
lista = F.groupby('g150').trabalho.apply(lambda s: '; '.join(sorted(set(s))))
g['lista_trabalhos'] = g.g150.map(lista)
g[['G', 'g150', 'bioma', 'local', 'sitios', 'trabalhos', 'unidades', 'umido', 'anos', 'tons_ms_ha', 'lista_trabalhos']].to_csv(
    os.path.join(S, '25_grupos_tabela.csv'), index=False, encoding='utf-8-sig')

# ---------- mapa ----------
CRS = 'EPSG:5880'  # SIRGAS 2000 policônica (metros)
bio = gpd.read_file(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson')).to_crs(CRS)
bio['nome'] = bio.get('Bioma', bio.get('NM_BIOMA'))
bio = bio[~bio.nome.str.contains('Costeiro', na=False)]
bio = bio.explode(index_parts=False); bio = bio[bio.area > 2e9].dissolve('nome').reset_index()  # tira ilhas
pts = gpd.GeoDataFrame(sit, geometry=gpd.points_from_xy(sit.lon, sit.lat), crs='EPSG:4326').to_crs(CRS)
manchas = pts.assign(geometry=pts.buffer(150_000)).dissolve('g150').reset_index()
manchas['bioma'] = manchas.g150.map(g.set_index('g150').bioma)
cen = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs='EPSG:4326').to_crs(CRS)

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
bio.plot(ax=ax, color='#f6f6f6', edgecolor='none')
gs = gpd.read_file(os.path.join(R, 'dados_externos', 'gsyn_simplificado_002.gpkg')).to_crs(CRS)
gs.plot(ax=ax, color='#8fae7a', edgecolor='none', alpha=0.55, zorder=1)  # ecossistemas campestres (gsyn)
bio.boundary.plot(ax=ax, color='#4d4d4d', linewidth=0.9, zorder=2)  # limite IBGE 2026
DESL_BIO = {'Pampa': (-650_000, -120_000), 'Pantanal': (-150_000, -120_000)}
for _, r in bio.iterrows():
    p = r.geometry.representative_point(); dx, dy = DESL_BIO.get(r.nome, (0, 0))
    ax.text(p.x + dx, p.y + dy, r.nome, color='#4d4d4d', fontsize=10, ha='center', va='center', style='italic', zorder=6,
            bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.7))
for b in BIOMAS:
    m = manchas[manchas.bioma == b]
    if len(m):
        m.plot(ax=ax, color=COR[b], alpha=0.22, edgecolor='none', zorder=3)
        m.boundary.plot(ax=ax, color=COR[b], linewidth=1.8, zorder=4)
for b in BIOMAS:
    p = pts[pts.bioma == b]
    if len(p):
        p.plot(ax=ax, color=COR[b], markersize=(14 + 6 * p.n).values, edgecolor='white', linewidth=0.8, zorder=5, label=b)
# rótulos dos grupos, deslocados para fora da mancha
DESL = {'G11': (230_000, 120_000), 'G12': (-330_000, -260_000), 'G13': (230_000, -120_000), 'G9': (230_000, -40_000)}
for _, r in cen.iterrows():
    dx, dy = DESL.get(r.G, (190_000, 60_000))
    ax.annotate(r.G, (r.geometry.x, r.geometry.y), xytext=(r.geometry.x + dx, r.geometry.y + dy),
                fontsize=10, fontweight='bold', color='#191919', zorder=6,
                arrowprops=dict(arrowstyle='-', color='#666666', lw=0.6))
ax.set_axis_off()
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
h = [Line2D([], [], marker='o', ls='', color=COR[b], markeredgecolor='white', markersize=8, label=b) for b in BIOMAS]
h += [Patch(facecolor='white', edgecolor='#666666', linewidth=1.8, label='até 150 km de um sítio: ponto novo\nentra no grupo que já existe'),
      Patch(facecolor='#8fae7a', alpha=0.55, edgecolor='none', label='ecossistemas campestres (gsyn)'),
      Line2D([], [], color='#4d4d4d', lw=0.9, label='limite dos biomas (IBGE 2026)')]
ax.legend(handles=h, loc='lower left', frameon=False, fontsize=10, title='Sítios de campo (tamanho = nº de medições)',
          title_fontsize=10, alignment='left')
ax.set_title('%d medições em %d sítios formam só %d grupos independentes' % (len(F), F.sitio_id.nunique(), len(g)),
             loc='left', fontsize=14, fontweight='bold', color='#191919')
ax.text(0, 1.0, 'Fora das manchas, um ponto novo vira um grupo novo. A Caatinga não tem nenhum.',
        transform=ax.transAxes, fontsize=11, color='#666666', va='bottom')
fig.savefig(os.path.join(S, '25_mapa_grupos.png'), bbox_inches='tight', facecolor='white')

# ---------- tabela ao lado ----------
T = g[['G', 'local', 'bioma', 'sitios', 'trabalhos', 'unidades', 'anos']].copy()
T.columns = ['Grupo', 'Local', 'Bioma', 'Sítios', 'Trabalhos', 'Medições', 'Anos']
fig2, ax2 = plt.subplots(figsize=(10, 0.36 * (len(T) + 1)), dpi=200); ax2.set_axis_off()
tb = ax2.table(cellText=T.values, colLabels=T.columns, loc='center', cellLoc='left', colLoc='left',
               colWidths=[0.07, 0.31, 0.16, 0.08, 0.12, 0.12, 0.14], bbox=[0, 0, 1, 1])
tb.auto_set_font_size(False); tb.set_fontsize(10); tb.scale(1, 1.45)
for (i, j), c in tb.get_celld().items():
    c.set_edgecolor('#e6e6e6'); c.set_linewidth(0.6)
    if i == 0:
        c.set_text_props(fontweight='bold', color='#191919'); c.set_facecolor('#f9f9f9')
    else:
        c.set_text_props(color='#191919')
        if j == 4 and T.iloc[i - 1]['Trabalhos'] == 1:
            c.set_text_props(color='#191919', fontweight='bold')
        if j == 2:
            c.set_facecolor(COR[T.iloc[i - 1]['Bioma']] + '33')
um = int((g.trabalhos == 1).sum())
ax2.set_title('%d de %d grupos vêm de um trabalho só' % (um, len(g)), loc='left', fontsize=13, fontweight='bold')
fig2.savefig(os.path.join(S, '25_grupos_tabela.png'), bbox_inches='tight', facecolor='white')
print(g[['G', 'g150', 'bioma', 'local', 'sitios', 'trabalhos', 'unidades', 'umido', 'anos', 'tons_ms_ha']].to_string(index=False))
print('pontos:', len(F), 'sitios:', F.sitio_id.nunique(), 'trabalhos:', F.trabalho.nunique())
