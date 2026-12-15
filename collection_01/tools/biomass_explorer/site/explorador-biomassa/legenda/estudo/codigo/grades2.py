"""Mais recortes (só leitura) para a página de estudo: Brasil a ~2 km em 4 pedaços, Caatinga, lavrado de Roraima e Amazônia central."""
import ee, numpy as np, os
ee.Initialize(project='mapbiomas-brazil')
FIN = ee.Image('projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1')
img = FIN.select('aboveground_biomass_carbon_2025').unmask(-1).toFloat()
def pega(x0, y0, p, w, h):
    a = ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY',
        'grid': {'dimensions': {'width': w, 'height': h},
                 'affineTransform': {'scaleX': p, 'shearX': 0, 'translateX': x0, 'shearY': 0, 'scaleY': -p, 'translateY': y0}, 'crsCode': 'EPSG:4326'}})
    return a['aboveground_biomass_carbon_2025'].astype('float32')
R = {'caatinga_sertao': (-40.3, -8.2), 'roraima_lavrado': (-61.0, 3.3), 'amazonia_central': (-60.6, -2.6)}
for n, (x0, y0) in R.items():
    f = f'grades/{n}.npy'
    if not os.path.exists(f):
        a = pega(x0, y0, 0.00054, 1100, 900); np.save(f, a); print(n, float(a.max()), flush=True)
f = 'grades/brasil_02.npy'
if not os.path.exists(f):
    p, W, H = 0.02, 1970, 1960; partes = []
    for j in range(2):
        linha = []
        for i in range(2):
            linha.append(pega(-74.0 + i * p * W / 2, 5.3 - j * p * H / 2, p, W // 2, H // 2)); print('pedaço', j, i, flush=True)
        partes.append(np.hstack(linha))
    a = np.vstack(partes); np.save(f, a); print('brasil', a.shape)
