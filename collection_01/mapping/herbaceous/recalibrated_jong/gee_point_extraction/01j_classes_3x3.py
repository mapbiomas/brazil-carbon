"""Composição de classes MapBiomas (Col. 11 cobertura v3) na janela 3×3 (90 m) de cada unidade da base.

Serve para redefinir a "pureza" com outros conjuntos de classes além de 11/12/50 (e 4):
ex.: 29 afloramento rochoso (campo rupestre), 15 pastagem (campo nativo pastejado no Pantanal), 33 água (campo alagável).
Saída: 01_dados/restrito/classes_3x3_unidades.csv com uid, ano_cob e n_c<classe> (contagem de 0 a 9).
Uso:  py 01j_classes_3x3.py
"""
import os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
ee.Initialize(project='mapbiomas-brazil')
B = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', '14_base_auditoria.csv'))
B['ano_cob'] = B.ano.clip(1985, 2025).astype(int)
COB = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
lin = []
for a, Q in B.groupby('ano_cob'):
    img = COB.select('classification_%d' % a).rename('c')
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(45).bounds(), {'uid': r.uid})
                               for r in Q.itertuples()])
    res = img.reduceRegions(fc, ee.Reducer.frequencyHistogram().unweighted(), 30).getInfo()['features']
    for f in res:
        h = f['properties'].get('histogram') or {}
        d = {'uid': f['properties']['uid'], 'ano_cob': a}
        d.update({'n_c%s' % k: int(v) for k, v in h.items()})
        lin.append(d)
X = pd.DataFrame(lin).fillna(0)
nc = [c for c in X.columns if c.startswith('n_c')]
X[nc] = X[nc].astype(int)
X['n_tot'] = X[nc].sum(axis=1)
X.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', 'classes_3x3_unidades.csv'), index=False, encoding='utf-8')
print(len(X), 'unidades; total de pixels por janela:', X.n_tot.value_counts().to_dict())
print(X[nc].gt(0).sum().sort_values(ascending=False).to_dict())
