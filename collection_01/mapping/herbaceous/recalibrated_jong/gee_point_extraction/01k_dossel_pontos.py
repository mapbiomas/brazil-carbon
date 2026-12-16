"""Cobertura lenhosa (dossel >= 2 m) e histórico da classe MapBiomas nos 832 pontos de campo.

Mede o dossel nos pontos da Caatinga em classe savânica. O critério (dossel abaixo de 30 %) está em 28a_base_canonica.py.
Só leitura no GEE (getInfo); nenhum export. Projeto mapbiomas-brazil.
Saída: 03_saidas/19_dossel_pontos.csv (uma linha por local único).
"""
import json, os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
ee.Initialize(project='mapbiomas-brazil')

t = open(os.path.join(RAIZ, '03_saidas', 'para_subir', 'dados_novo.js'), encoding='utf-8').read()
J = json.loads(t[t.index('{'):].rstrip().rstrip(';'))
P = pd.DataFrame(J['pontos'], columns=J['campos'])[['id', 'bioma', 'fonte', 'lat', 'lon', 'ano']]
P = P.dropna(subset=['lat', 'lon'])
L = P.groupby(['lat', 'lon'], as_index=False).agg(ids=('id', lambda s: ';'.join(s)), bioma=('bioma', 'first'),
                                                    fonte=('fonte', 'first'), n=('id', 'size'))
L['uid'] = ['L%04d' % i for i in range(len(L))]

META = ee.ImageCollection('projects/meta-forest-monitoring-okw37/assets/CanopyHeight').mosaic().select('cover_code')
ETH = ee.Image('users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1').select('b1')
COB = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')

meta = (META.gte(2).rename('meta_ge2').addBands(META.gte(1).rename('meta_ge1'))
        .addBands(META.gte(5).rename('meta_ge5')).addBands(META.rename('meta_h')))
eth = ETH.gte(2).rename('eth_ge2').addBands(ETH.gte(5).rename('eth_ge5')).addBands(ETH.rename('eth_h'))

out = {}
for i in range(0, len(L), 100):
    S = L.iloc[i:i + 100]
    box = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(45).bounds(), {'uid': r.uid})
                                for r in S.itertuples()])
    pt = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {'uid': r.uid})
                               for r in S.itertuples()])
    for img, sc, fc in [(meta, 1, box), (eth, 10, box), (COB, 30, pt)]:
        red = ee.Reducer.first() if img is COB else ee.Reducer.mean()
        for f in img.reduceRegions(fc, red, sc, tileScale=4).getInfo()['features']:
            out.setdefault(f['properties']['uid'], {}).update(f['properties'])
    print('locais', i + len(S), '/', len(L), flush=True)

R = pd.DataFrame([{**v, 'uid': k} for k, v in out.items()])
L = L.merge(R, on='uid', how='left')
cl = sorted([c for c in L.columns if c.startswith('classification_')])
L['classe_2024'] = L[cl[-1]] if cl else None
L['frac_anos_c4'] = (L[cl] == 4).mean(axis=1)
L['n_classes'] = L[cl].nunique(axis=1)
L['trajetoria'] = L[cl].apply(lambda r: '-'.join('%s' % int(v) if pd.notna(v) else 'na' for v in r), axis=1)
L = L.drop(columns=cl)
L.to_csv(os.path.join(RAIZ, '03_saidas', '19_dossel_pontos.csv'), index=False, encoding='utf-8')
print('ok', len(L))
