"""[09/12/2026] Funil: dos 832 pontos de campo até as 65 medições da base F (calibração do export v3).
Cada ponto recebe a etapa em que caiu. Pontos novos = busca de 08–09/12 (ids a partir de AMZ-146, CAA-019,
CER-272, MA-021, PAM-063, PAN-084).
Saídas: 03_saidas/26_funil_pontos.csv (um ponto por linha), 26_funil_resumo.csv
"""
import os, json, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')

t = open(os.path.join(S, 'para_subir', 'dados_novo.js'), encoding='utf-8').read()
o, _ = json.JSONDecoder().raw_decode(t[t.find('{'):])
P = pd.DataFrame(o['pontos'], columns=o['campos'])
PRIM = {'AMZ': 146, 'CAA': 19, 'CER': 272, 'MA': 21, 'PAM': 63, 'PAN': 84}
pre, num = P.id.str.split('-').str[0], P.id.str.split('-').str[1].astype(int)
P['novo'] = [n >= PRIM.get(p, 10**9) for p, n in zip(pre, num)]
P['ano'] = pd.to_numeric(P.ano, errors='coerce'); P['mes'] = pd.to_numeric(P.mes, errors='coerce')
P['chave'] = P.sitio_id + '|' + P.ano.astype('Int64').astype(str) + '|' + P.mes.astype('Int64').astype(str)

# extrações (alguma cena limpa no mês exato = janela 0 com n_cenas >= 1)
X = []
for f in ['extracao_idx_landsat_599.csv', 'extracao_idx_landsat_cand.csv', 'extracao_idx_hls_599.csv', 'extracao_idx_hls_cand.csv']:
    p = os.path.join(DR, f)
    if os.path.exists(p):
        x = pd.read_csv(p); X.append(x[['sitio_id', 'ano', 'mes', 'n_cenas', 'janela']])
X = pd.concat(X)
X['chave'] = X.sitio_id + '|' + X.ano.astype(str) + '|' + X.mes.astype(str)
X['cena_mes'] = (X.janela == 0) & (X.n_cenas >= 1)
cena = X.groupby('chave').cena_mes.max()

A = pd.read_csv(os.path.join(DR, '14_base_auditoria.csv'))
A['chave'] = A.sitio_id + '|' + A.ano.astype(str) + '|' + A.mes.astype(str)
spec = importlib.util.spec_from_file_location('m18d', os.path.join(D, '18d_escada_nativas.py'))
md = importlib.util.module_from_spec(spec); spec.loader.exec_module(md)
E, F = md.E, md.F
for d in (E, F): d['chave'] = d.sitio_id + '|' + d.ano.astype(str) + '|' + d.mes.astype(str)
K = pd.read_csv(os.path.join(DR, 'classes_3x3_unidades.csv'))
A = A.merge(K, on='uid', how='left')

# filtros da base antiga (01_funil_e_barra.py), na mesma ordem
av = pd.read_csv(os.path.join(DR, 'avaliacao.csv'))[['id', 'aval']]
P = P.merge(av, on='id', how='left')
txt = (P.metodo.fillna('') + ' ' + P.obs.fillna('') + ' ' + P.sitio.fillna('')).str.lower()
PQ = ['CAA_ALVES2013_SOBRAL', 'CAA_PEREIRAFILHO2007_SOBRAL', 'CHIARI_2014_TOMBADOR', 'PAN_CRISPIM2017_COT107_VAZANTE',
      'PAN_CRISPIM2021_CT114_NHUMIRIM', 'PAN_SANTOS2002_BP27_NHUMIRIM']
P['m_inval'] = P.aval.eq('invalido')
P['m_cafe'] = P.fonte.str.contains('CAFE_CAMPOS', na=False)
P['m_sede'] = P.fonte.isin(PQ) | txt.str.contains('coordenada aproximada do parque')
P['m_trat'] = txt.str.contains('adub|fertiliz|roçad|ceifa|nitrog')
P['m_classe'] = ~pd.to_numeric(P.classe, errors='coerce').isin([11, 12, 4])

def etapa(r):
    if pd.isna(r.ano) or pd.isna(r.mes) or pd.isna(r.bio): return '1 sem ano/mês ou valor'
    if r.ano < 1985: return '2 antes de 1985 (sem Landsat)'
    if r.chave not in set(A.chave) and not r.novo:
        if r.m_inval: return '5a avaliada como inválida na planilha'
        if r.m_cafe: return '5b carga de combustível (CAFE), não biomassa em pé'
        if r.m_sede: return '5c coordenada da sede/estação, não da parcela'
        if r.m_trat: return '5d tratamento com adubo/corte'
        if r.m_classe: return '5e classe antiga fora de 11/12/4 (pastagem, água, floresta...)'
    if r.chave not in cena.index: return '3 sem extração'
    if not cena[r.chave]: return '4 sem imagem limpa no mês'
    if r.chave not in set(A.chave):
        # a base 14a exigiu cena limpa no mês na extração Landsat antiga, antes de anexar o HLS
        return '5f perdido: Landsat sem cena no mês, mas o HLS tinha' if not r.novo else '5g ressalva da fonte (12a)'
    if r.chave not in set(E.chave): return '6 pixel misturado (pureza < 8/9)'
    if r.chave not in set(F.chave): return '7 classe não campestre (4, 15...)'
    return '8 usado na calibração'
P['etapa'] = P.apply(etapa, axis=1)
P[['id', 'bioma', 'sitio_id', 'fonte', 'ano', 'mes', 'lat', 'lon', 'classe', 'novo', 'etapa']].to_csv(
    os.path.join(S, '26_funil_pontos.csv'), index=False, encoding='utf-8-sig')
res = P.pivot_table(index='etapa', columns='bioma', values='id', aggfunc='count', fill_value=0, margins=True, margins_name='Total')
resn = P[P.novo].pivot_table(index='etapa', columns='bioma', values='id', aggfunc='count', fill_value=0, margins=True, margins_name='Total')
pd.set_option('display.width', 250)
print('== todos'); print(res.to_string()); print('== só novos (busca 08–09/12)'); print(resn.to_string())
pd.concat({'todos': res, 'novos': resn}).to_csv(os.path.join(S, '26_funil_resumo.csv'), encoding='utf-8-sig')
# na classe 4 com pureza ok (base E) mas fora de F
print(E[~E.chave.isin(F.chave)].groupby('bioma').size())

# ---------- mapa: todos os pontos, cor = onde caiu ----------
import geopandas as gpd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
CAT = [('usado na calibração', lambda e: e.startswith('8'), '#191919', 'o', 34),
       ('pixel limpo, mas classe 4 (savana) ou 15', lambda e: e.startswith('7'), '#f47230', 'o', 22),
       ('pixel misturado (pureza < 8/9)', lambda e: e.startswith('6'), '#6a4ce2', 'o', 22),
       ('perdido: só o Landsat foi checado', lambda e: e.startswith('5f'), '#ec4647', 'D', 26),
       ('sem imagem limpa no mês da coleta', lambda e: e.startswith('4'), '#257de0', 'o', 18),
       ('coordenada de sede, carga de combustível\nou classe fora de campo', lambda e: e[:2] in ('5a', '5b', '5c', '5e', '5g'), '#9a9a9a', 'x', 18)]
P['cat'] = None
for nome, f, *_ in CAT:
    P.loc[P.cat.isna() & P.etapa.map(f), 'cat'] = nome
CRS = 'EPSG:5880'
bio = gpd.read_file(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson')).to_crs(CRS)
bio['nome'] = bio.get('Bioma', bio.get('NM_BIOMA')); bio = bio[~bio.nome.str.contains('Costeiro', na=False)]
bio = bio.explode(index_parts=False); bio = bio[bio.area > 2e9].dissolve('nome').reset_index()
gs = gpd.read_file(os.path.join(R, 'dados_externos', 'gsyn_simplificado_002.gpkg')).to_crs(CRS)
pts = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.lon, P.lat), crs='EPSG:4326').to_crs(CRS)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})
fig, ax = plt.subplots(figsize=(9, 9), dpi=200)
bio.plot(ax=ax, color='#f6f6f6', edgecolor='none'); gs.plot(ax=ax, color='#8fae7a', alpha=0.45, edgecolor='none')
bio.boundary.plot(ax=ax, color='#4d4d4d', linewidth=0.9)
for _, r in bio.iterrows():
    p = r.geometry.representative_point()
    ax.text(p.x, p.y, r.nome, color='#4d4d4d', fontsize=9, ha='center', va='center', style='italic',
            bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.7))
h = []
for nome, f, cor, mk, sz in reversed(CAT):  # os usados por cima
    q = pts[pts.cat == nome]
    q = q.drop_duplicates('sitio_id')  # um marcador por sítio
    ax.scatter(q.geometry.x, q.geometry.y, s=sz * 2, c=cor, marker=mk, linewidths=1.2 if mk == 'x' else 0.6,
               edgecolors='white' if mk != 'x' else None, zorder=5)
for nome, f, cor, mk, sz in CAT:
    n, ns = int((P.cat == nome).sum()), P[P.cat == nome].sitio_id.nunique()
    h.append(Line2D([], [], marker=mk, ls='', color=cor, markeredgecolor='white' if mk != 'x' else cor, markersize=7,
                    label=f'{nome} — {n} pontos, {ns} sítios'))
ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0, 0.02), ncol=1, frameon=False, fontsize=9.5, title='Um marcador por sítio', title_fontsize=9, alignment='left')
ax.set_axis_off()
ax.set_title(f'{len(P)} pontos de campo: {int((P.cat == CAT[0][0]).sum())} entram na calibração do export', loc='left',
             fontsize=14, fontweight='bold')
ax.text(0, 1.0, 'O maior corte é a classe 4 (savana) e a falta de imagem limpa no mês da coleta.', transform=ax.transAxes,
        fontsize=10.5, color='#666666', va='bottom')
fig.savefig(os.path.join(S, '26_mapa_funil.png'), bbox_inches='tight', facecolor='white')
