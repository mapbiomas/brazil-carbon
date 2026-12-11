"""[09/12/2026] Mapa provisório 2024 da Bagé-HLS (v3) para o deck, a partir do asset já exportado BRASIL_v3/tres_testes
(banda eliana_b2024, t C/ha). Só cálculo interativo (getThumbURL); nenhuma task.
Saída: 03_saidas/29_deck_v4/mapa_bage_hls_v3_2024.png
Uso: py 29e_mapa_bage_hls_v3.py [--pct]   (--pct só imprime percentis para escolher a escala)
"""
import os, sys, json, urllib.request
import ee
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
OUT = os.path.join(R, '03_saidas', '29_deck_v4')
ee.Initialize(project='mapbiomas-brazil')
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v3'
im = ee.ImageCollection(f'{PASTA}/tres_testes').mosaic().select('eliana_b2024')
BB = [-74.0, -34.0, -34.5, 5.5]  # lon0, lat0, lon1, lat1
REG = ee.Geometry.Rectangle(BB, None, False)

if '--pct' in sys.argv:
    print(im.reduceRegion(ee.Reducer.percentile([5, 25, 50, 75, 95, 99]), REG, 5000, maxPixels=1e10, bestEffort=True).getInfo())
    sys.exit(0)

VMAX = float(os.environ.get('VMAX', '1.5'))
PAL = ['f7f4e8', 'd9e7a8', '9cc96b', '4f9a45', '1d5e33', '0b3320']
# pixels de campo com valor em cor; resto transparente; fundo cinza claro do Brasil desenhado no matplotlib
vis = im.visualize(min=0, max=VMAX, palette=PAL)
url = vis.getThumbURL({'region': REG, 'dimensions': '1600x1600', 'format': 'png', 'crs': 'EPSG:4326'})
tmp = os.path.join(OUT, '_thumb_v3.png')
urllib.request.urlretrieve(url, tmp)

import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from PIL import Image

A = np.asarray(Image.open(tmp).convert('RGBA'))
gj = json.load(open(os.path.join(R, 'dados_externos', 'biomas_ibge2026_simpl.geojson'), encoding='utf-8'))

fig, ax = plt.subplots(figsize=(8.2, 8.2))
def aneis(g):
    if g['type'] == 'Polygon':
        return g['coordinates']
    if g['type'] == 'MultiPolygon':
        return [r for p in g['coordinates'] for r in p]
    if g['type'] == 'GeometryCollection':
        return [r for gg in g['geometries'] for r in aneis(gg)]
    return []
for f in gj['features']:
    for r in aneis(f['geometry']):
        r = np.asarray(r); ax.fill(r[:, 0], r[:, 1], color='#ececec', lw=0, zorder=0)
ax.imshow(A, extent=[BB[0], BB[2], BB[1], BB[3]], zorder=1, interpolation='nearest')
for f in gj['features']:
    for r in aneis(f['geometry']):
        r = np.asarray(r); ax.plot(r[:, 0], r[:, 1], color='#333333', lw=0.7, zorder=2)
ax.set_xlim(-74.2, -34.5); ax.set_ylim(-34.0, 5.5); ax.set_aspect('equal'); ax.axis('off')
cm = LinearSegmentedColormap.from_list('p', ['#' + c for c in PAL])
sm = plt.cm.ScalarMappable(norm=Normalize(0, VMAX), cmap=cm)
cb = fig.colorbar(sm, ax=ax, orientation='horizontal', fraction=0.04, pad=0.02, shrink=0.6, extend='max')
cb.set_label('Carbono na biomassa herbácea, média dos meses de 2024 (t C/ha)', fontsize=10)
ax.set_title('Bagé-HLS (v3), 2024 · PROVISÓRIO', loc='left', fontsize=14, fontweight='bold', color='#b3261e', pad=22)
ax.text(0.0, 1.005, 'mapa nacional Carbon Data em processamento', transform=ax.transAxes, va='bottom', fontsize=11, color='#b3261e')
cb.ax.text(0.5, -3.2, 'Pixels da máscara (classes 7, 11, 12, 29, 50, 77, 84); cinza = fora da máscara ou sem cena. Linhas: biomas IBGE 2026.',
        transform=cb.ax.transAxes, ha='center', fontsize=8, color='#444444')
out = os.path.join(OUT, 'mapa_bage_hls_v3_2024.png')
fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white'); plt.close(fig)
os.remove(tmp)
print(out)
