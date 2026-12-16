"""Rotula as 599 medições com os tipos de campo do GrassSyn (Overbeck et al. 2022; arquivo 20220601_gsyn_major_grassy_ecosystems).
Coluna do rótulo: `grasssyn` (com 3 s). Também guarda ibge_leg e legenda_2 (fisionomia IBGE de origem).
Pontos fora de qualquer polígono: rótulo do polígono mais próximo até 2 km (dist_km), senão 'fora_do_mapa'.
Saídas: 01_dados/restrito/gsyn_pontos_599.csv; 03_saidas/gsyn_classes.csv (área por classe) e gsyn_resumo_pontos.csv.
"""
import os, numpy as np, pandas as pd, geopandas as gpd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
g = gpd.read_file(os.path.join(R, 'dados_externos', '20220601_gsyn_major_grassy_ecosystems.shp'), engine='pyogrio')
g['ar_poli_km'] = pd.to_numeric(g.ar_poli_km.astype(str).str.replace(',', '.'), errors='coerce')
cls = (g.groupby(['bioma', 'grasssyn'], dropna=False).agg(poligonos=('id', 'size'), area_km2=('ar_poli_km', 'sum'))
       .reset_index().sort_values(['bioma', 'area_km2'], ascending=[True, False]))
cls.to_csv(os.path.join(R, '03_saidas', 'gsyn_classes.csv'), index=False)

P = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'pontos_gee_599.csv'))
pts = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.lon, P.lat), crs='EPSG:4674')
keep = ['grasssyn', 'ibge_leg', 'legenda_2', 'bioma', 'geometry']
j = gpd.sjoin(pts, g[keep].rename(columns={'bioma': 'bioma_gsyn'}), how='left', predicate='within')
j = j[~j.index.duplicated()]
j['dist_km'] = np.where(j.grasssyn.notna(), 0.0, np.nan)
falta = j.grasssyn.isna()
if falta.any():
    a = pts[falta].to_crs(5880); b = g[keep].rename(columns={'bioma': 'bioma_gsyn'}).to_crs(5880)
    n = gpd.sjoin_nearest(a, b, how='left', max_distance=2000, distance_col='dist_m')
    n = n[~n.index.duplicated()]
    for c in ['grasssyn', 'ibge_leg', 'legenda_2', 'bioma_gsyn']:
        j.loc[n.index, c] = n[c]
    j.loc[n.index, 'dist_km'] = (n.dist_m / 1000).round(2)
j['grasssyn'] = j.grasssyn.fillna('fora_do_mapa')
out = pd.DataFrame(j.drop(columns=['geometry', 'index_right'], errors='ignore'))
out.to_csv(os.path.join(R, '01_dados', 'restrito', 'gsyn_pontos_599.csv'), index=False)
res = out.groupby(['bioma', 'grasssyn']).agg(medicoes=('uid' if 'uid' in out else 'id', 'size'),
                                              sitios=('sitio_id', 'nunique')).reset_index()
res.to_csv(os.path.join(R, '03_saidas', 'gsyn_resumo_pontos.csv'), index=False)
pd.set_option('display.width', 220); pd.set_option('display.max_colwidth', 70)
print('=== classes do gsyn (área km²) ==='); print(cls.to_string(index=False))
print('\n=== medições por bioma × tipo ==='); print(res.to_string(index=False))
print('\nfora do mapa:', int((out.grasssyn == 'fora_do_mapa').sum()), '| pelo vizinho <=2 km:', int((out.dist_km > 0).sum()))
