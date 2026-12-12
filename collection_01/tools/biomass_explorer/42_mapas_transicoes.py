"""Mapas dos grupos de transição da página Transições, um por recorte dos filtros (bioma, bacia, estado e as combinações).
Junta os códigos de integ_35 (transicoes_grupos/<recorte>_0.png) com o contorno e os limites da miniatura do carbono do mesmo recorte.
Uso: python 42_mapas_transicoes.py <pasta integracao_v1> <pasta explorador-biomassa>; depois rode o 40, que lista os mapas em dados.json."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
V1, SITE = sys.argv[1:3]
h = lambda L: np.array([[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in L.split()])
CARB = h('d9d9d4 fdf0c3 f3e684 d5e343 9ed037 5bbf3d 26b666 059f80 048f8b 037987 02617c 024569 1b2f5b')
COD = h('ffffff ff0000 00ff00 0000ff ffff00 ff00ff 00ffff 808080')
COR = h('F6F8F6 B9C6C0 C4561E C4561E E3B23C E3B23C 5A4A9C 5A4A9C')        # grupos 1–7 nas 4 cores da página; 0 = sem dado
P = V1 + '/figuras/explorador_mapas/'; out = SITE + '/transicoes/mapas'; os.makedirs(out, exist_ok=True)
for f in sorted(os.listdir(P + 'transicoes_grupos')):
    r = f[:-6]; g = np.array(Image.open(P + 'transicoes_grupos/' + f).convert('RGBA')).astype(int); g[g[..., 3] < 128] = 255; g = g[..., :3]
    b = np.array(Image.open(f'{P}integrado_beta_v1_0_ft03/{r}_2025.png').convert('RGBA')); assert g.shape[:2] == b.shape[:2], r
    d = np.abs(g[..., None, :] - COD).max(-1); assert d.min(-1).max() <= 3, r; k = d.argmin(-1)
    lin = np.abs(b[..., None, :3].astype(int) - CARB).max(-1).min(-1) > 6; m = b[..., 3] > 127
    c, n = ndimage.label(m, np.ones((3, 3))); z = ndimage.sum(m, c, range(1, n + 1)); m = np.isin(c, [i + 1 for i in range(n) if z[i] > (.0002 if r[:3] == 'lma' else .01) * z.max()])
    x = np.where(lin[..., None], (42, 33, 25), COR[k]).astype('uint8'); ys, xs = np.where(m); s = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
    Image.fromarray(np.dstack([x, np.where(m, 255, 0).astype('uint8')])[s]).save(f'{out}/grupos_{r}.webp', lossless=True, quality=80, method=4)
    print(r, {int(i): int(v) for i, v in zip(*np.unique(k[m & ~lin], return_counts=True))})
