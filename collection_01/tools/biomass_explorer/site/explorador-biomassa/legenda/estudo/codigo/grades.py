"""Baixa (só leitura, computePixels) grades do mapa de carbono da Coleção 1, ano de 2025 para desenhar as paletas.

brasil: ~5 km; recortes de detalhe a 60 m na Mata Atlântica, na Amazônia e no Cerrado. Salva em grades/*.npy.
"""
import ee, numpy as np, os
ee.Initialize(project='mapbiomas-brazil')
FIN = ee.Image('projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1')
img = FIN.select('aboveground_biomass_carbon_2025').unmask(-1).toFloat()
os.makedirs('grades', exist_ok=True)

RECORTES = {   # nome: (oeste, norte, passo em graus, largura, altura)
    'brasil': (-74.0, 5.3, 0.045, 880, 870),
    'mata_atlantica_serra_do_mar': (-48.6, -23.2, 0.00054, 1100, 900),   # SP/PR, ~60 m
    'amazonia_arco': (-56.0, -9.5, 0.00054, 1100, 900),                  # MT/PA
    'cerrado_chapada': (-48.2, -13.6, 0.00054, 1100, 900),               # GO/TO
    'pampa_campanha': (-54.75, -30.75, 0.00054, 1100, 900),              # RS, campos da Campanha (pouco carbono)
    'pantanal_nhecolandia': (-56.9, -18.75, 0.00054, 1100, 900),          # MS, campos e cordilheiras (médio)
    'mata_atlantica_campos_altitude': (-50.35, -28.2, 0.00054, 1100, 900), # SC/RS, campos de cima da serra e floresta com araucária
}
for nome, (x0, y0, p, w, h) in RECORTES.items():
    arq = f'grades/{nome}.npy'
    if os.path.exists(arq):
        continue
    a = ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY',
                               'grid': {'dimensions': {'width': w, 'height': h},
                                        'affineTransform': {'scaleX': p, 'shearX': 0, 'translateX': x0, 'shearY': 0, 'scaleY': -p, 'translateY': y0},
                                        'crsCode': 'EPSG:4326'}})
    a = a['aboveground_biomass_carbon_2025'].astype('float32')
    np.save(arq, a); print(nome, a.shape, float(np.nanmax(a)), flush=True)
