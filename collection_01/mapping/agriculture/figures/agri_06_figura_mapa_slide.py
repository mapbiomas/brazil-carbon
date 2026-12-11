"""Figura do slide de agricultura: mapa MapBiomas Col. 11 (2025) em 4 grupos + limite dos biomas IBGE 2026 + legenda.
Entrada: 03_saidas/figuras/agri_mapa_2025_bruto.png (agri_05). Saída: 03_saidas/figuras/agri_mapa_2025_slide.png
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from PIL import Image

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '03_saidas', 'figuras')
im = np.array(Image.open(os.path.join(F, 'agri_mapa_2025_bruto.png')).convert('RGBA'))
ys, xs = np.where(im[..., 3] > 0)
im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

fig = plt.figure(figsize=(4.6, 6.0), dpi=250)
ax = fig.add_axes([0.0, 0.27, 1.0, 0.73])
ax.imshow(im)
ax.axis('off')
itens = [Patch(color='#e974ed', label='Lavouras temporárias'),
         Patch(color='#d082de', label='Lavouras perenes'),
         Patch(color='#db7093', label='Cana-de-açúcar'),
         Patch(color='#7a5900', label='Silvicultura'),
         Line2D([0], [0], color='#333333', lw=1, label='Limite dos biomas\n(IBGE 2026)')]
fig.legend(handles=itens, loc='upper center', bbox_to_anchor=(0.5, 0.27), frameon=False, fontsize=9,
           handlelength=1.4, labelspacing=0.6, ncol=2, columnspacing=1.2)
fig.text(0.5, 0.115, 'MapBiomas Coleção 11 · ano de 2025', fontsize=8, color='#666666', ha='center')
out = os.path.join(F, 'agri_mapa_2025_slide.png')
fig.savefig(out, facecolor='white', bbox_inches='tight', pad_inches=0.05)
print(out)

