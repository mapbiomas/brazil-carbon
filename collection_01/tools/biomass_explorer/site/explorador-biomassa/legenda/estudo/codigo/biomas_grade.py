import ee, numpy as np
ee.Initialize(project='mapbiomas-brazil')
B = ee.FeatureCollection('projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026')
NOMES = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
bio = ee.Image(0).byte().paint(B.map(lambda f: f.set('i', ee.List(NOMES).indexOf(f.get('NM_BIOMA')).add(1))), 'i').toByte()
p = 0.02; x0, y0, w, h = -74.0, 5.3, 1960, 1960
a = ee.data.computePixels({'expression': bio, 'fileFormat': 'NUMPY_NDARRAY', 'grid': {'dimensions': {'width': w, 'height': h},
     'affineTransform': {'scaleX': p, 'shearX': 0, 'translateX': x0, 'shearY': 0, 'scaleY': -p, 'translateY': y0}, 'crsCode': 'EPSG:4326'}})
a = a[a.dtype.names[0]]; np.save('grades/biomas_002.npy', a); print(np.bincount(a.ravel()))
