"""Teste em memória da beta_v1_0 e da _ft01, em janelas pequenas. Não salva nada no GEE.

Usa o Jong recalibrado v4 como substituto das herbáceas (teste anterior à v5). Para cada janela e ano, mostra:
quantos pixels caíram em cada fonte, quantos ficaram sem dado na beta e quantos o _ft01 preencheu.
Uso: py integ_00_teste_memoria.py [--anos 2013 2020 2025]
"""
import argparse, os, sys
import ee
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ee.Initialize(project='mapbiomas-brazil')
import integ_01_beta_v1_0 as I1
import integ_02_ft01_gapfill as I2

ap = argparse.ArgumentParser()
ap.add_argument('--anos', type=int, nargs='+', default=[2013, 2020, 2025])
a = ap.parse_args()

JANELAS = {  # cerca de 0,1° × 0,1°, no interior de cada recorte
    'Cerrado / borda BAP (MT)': [-54.95, -15.95, -54.85, -15.85],
    'Amazônia / Novo Progresso': [-55.40, -7.10, -55.30, -7.00],
    'Caatinga / sertão BA': [-40.50, -9.20, -40.40, -9.10],
    'Mata Atlântica / Campos Gerais': [-50.10, -25.20, -50.00, -25.10],
    'Pampa / Campanha': [-55.60, -30.90, -55.50, -30.80],
    'Pantanal / Nhecolândia': [-57.00, -18.50, -56.90, -18.40],
}
NOME = {v: k for k, v in I1.COD.items()} | {0: 'sem dado'}

beta = I1.montar(herb_teste=True)
ft01 = I2.preencher(beta)


def rotulo(c):
    c = int(c)
    if c >= 300:
        return NOME.get(c - 300, c) + ' ←futuro'
    if c >= 200:
        return NOME.get(c - 200, c) + ' ←passado'
    return NOME.get(c, str(c))


for nome, bb in JANELAS.items():
    g = ee.Geometry.Rectangle(bb)
    bandas = []
    for y in a.anos:
        bandas += [beta.select(f'fonte_{y}').rename(f'b_{y}'), ft01.select(f'fonte_{y}').rename(f'f_{y}')]
    h = ee.Image.cat(bandas).reduceRegion(ee.Reducer.frequencyHistogram(), g, 30, maxPixels=1e9, tileScale=4).getInfo()
    m = ee.Image.cat([beta.select([f'agb_{y}' for y in a.anos]), ft01.select([f'agb_{y}' for y in a.anos])
                      .rename([f'ft_{y}' for y in a.anos])]).reduceRegion(
        ee.Reducer.mean(), g, 30, maxPixels=1e9, tileScale=4).getInfo()
    print(f'\n== {nome}')
    for y in a.anos:
        hb, hf = h[f'b_{y}'], h[f'f_{y}']
        tot = sum(hb.values())
        fontes = ', '.join(f'{rotulo(k)} {v / tot:.0%}' for k, v in sorted(hb.items(), key=lambda t: -t[1]) if v / tot >= 0.005)
        prench = sum(v for k, v in hf.items() if int(k) >= 200)
        print(f'  {y}: {fontes}')
        print(f'        média agb beta {m.get(f"agb_{y}") or 0:.2f} | ft01 {m.get(f"ft_{y}") or 0:.2f} t C/ha'
              f' | preenchidos pelo ft01 {prench / tot:.1%}')
