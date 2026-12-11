"""[10/12/2026] Amostra o BAP herbáceo (entrega do GT Pantanal) nas 198 unidades da base canônica v4. Só leitura, sem export.

Asset: COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1, banda agb_carbon_YYYY (t C/ha), pixel de 30 m no ponto.
Ano: o da medição, limitado a 2013-2025 (marca em obs). Também marca se a unidade cai dentro do limite da BAP
(public_final_assets/auxiliares/bap_pantanal_planalto, FEATURE_ID 3) e o valor do pixel vizinho 3x3 (média), para pontos na borda.
Saída: 03_saidas/34c_bap_unidades.csv
"""
import os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.normpath(os.path.join(D, '..', '..'))
ee.Initialize(project='mapbiomas-brazil')
B = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
BAP = ee.Image(B + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1')
LIM = ee.FeatureCollection(B + 'public_final_assets/auxiliares/bap_pantanal_planalto').filter(ee.Filter.eq('FEATURE_ID', 3))
U = pd.read_csv(os.path.join(R, '01_dados', 'restrito', '28_base_canonica_unidades.csv'))
U = U[U.entra].copy()
bandas = BAP.bandNames().getInfo()
U['ano_bap'] = U.ano.astype(int).clip(2013, 2025)
lim_img = ee.Image(0).paint(LIM, 1).rename('dentro_bap')
out = []
for a, Q in U.groupby('ano_bap'):
    b = f'agb_carbon_{a}'
    if b not in bandas:
        print('sem banda', b); continue
    img = BAP.select(b).rename('bap').addBands(BAP.select(b).reduceNeighborhood(ee.Reducer.mean(), ee.Kernel.square(1)).rename('bap3x3')).addBands(lim_img)
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {'chave': r.chave}) for r in Q.itertuples()])
    for f in img.reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']:
        p = f['properties']
        out.append(dict(chave=p['chave'], ano_bap=a, bap_tC=p.get('bap'), bap3x3_tC=p.get('bap3x3'), dentro_bap=p.get('dentro_bap')))
O = U[['chave', 'bioma', 'estrato', 'ano', 'mes', 'g150']].merge(pd.DataFrame(out), on='chave', how='left')
O['obs'] = ['ano limitado' if a != b else '' for a, b in zip(O.ano, O.ano_bap)]
O.to_csv(os.path.join(R, '03_saidas', '34c_bap_unidades.csv'), index=False, encoding='utf-8')
print(O.groupby('bioma').agg(n=('chave', 'size'), dentro_bap=('dentro_bap', 'sum'), com_valor=('bap_tC', lambda s: s.notna().sum()),
                             com_valor_3x3=('bap3x3_tC', lambda s: s.notna().sum())).to_string())
