"""Converte os recortes (grades/*.npy, t C/ha, mapa de carbono da Coleção 1, 2025) em PNG para a página de estudo.
Cada pixel: R*256+G = round(t C/ha * 100); B = 255 sem dado, 128 limite de bioma (só no Brasil), 0 dado."""
import numpy as np, os, json
from PIL import Image
OUT = 'estudo_dados'; os.makedirs(OUT, exist_ok=True)
REG = ['brasil_02', 'amazonia_central', 'amazonia_arco', 'mata_atlantica_serra_do_mar', 'mata_atlantica_campos_altitude',
       'cerrado_chapada', 'caatinga_sertao', 'pantanal_nhecolandia', 'pampa_campanha', 'roraima_lavrado']
info = {}
for r in REG:
    a = np.load(f'grades/{r}.npy').astype('float64')
    if r == 'brasil_02':
        a = a[:, :1960]
    sem = ~np.isfinite(a) | (a < 0)
    v = np.clip(np.round(np.where(sem, 0, a) * 100), 0, 65534).astype(np.uint32)
    B = np.where(sem, 255, 0).astype(np.uint8)
    if r == 'brasil_02':
        G = np.load('grades/biomas_002.npy')[:a.shape[0], :a.shape[1]]
        borda = np.zeros_like(G, bool)
        borda[:-1] |= G[:-1] != G[1:]; borda[:, :-1] |= G[:, :-1] != G[:, 1:]
        borda &= ~sem
        B[borda] = 128
    im = np.dstack([(v >> 8).astype(np.uint8), (v & 255).astype(np.uint8), B])
    Image.fromarray(im, 'RGB').save(f'{OUT}/{r}.png', optimize=True)
    info[r] = dict(w=a.shape[1], h=a.shape[0], kb=os.path.getsize(f'{OUT}/{r}.png') // 1024, max=round(float(a[~sem].max()), 1))
    print(r, info[r], flush=True)
