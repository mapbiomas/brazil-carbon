"""Checagem em memória (sem export) da explosão do v4 eq_3b_brasil na Mata Atlântica em 2025, janela dos Campos Gerais (PR).
Aviso da sessão de integração (10/12/2026). Compara v4 × v5 (Jong CD, Jong Bagé) e o E0 de entrada (com e sem o teto por cena).
Saída: 03_saidas/33_v5_campos_gerais.csv
"""
import os
import ee
import pandas as pd
import v5_00_e0_comum as C
import v5_01_jong_bage as BG
import v5_02_jong_cd as CD

JAN = ee.Geometry.Rectangle([-50.1, -25.2, -50.0, -25.1])
ANOS = [2018, 2020, 2022, 2023, 2024, 2025]
GR = C.ESTACAO['Mata Atlântica']
V4 = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v4/eq_3b_brasil'
RED = ee.Reducer.percentile([50, 99]).combine(ee.Reducer.max(), '', True).combine(ee.Reducer.count(), '', True)
MASC = C.mascara_frouxa()


def stats(img):
    d = img.updateMask(MASC).reduceRegion(RED, JAN, 30, crs='EPSG:4326', maxPixels=1e9, bestEffort=True).getInfo()
    return {k.split('_')[-1]: v for k, v in d.items()}


MA = (['Mata Atlântica'], 'Mata Atlântica')
bg = BG.imagem(JAN, biomas=MA)
cd = CD.imagem(JAN, biomas=MA)
v4 = ee.Image(V4)
out = []
for a in ANOS:
    ini, fim = C.periodo(a, GR)
    n = {}
    for col in ['NASA/HLS/HLSL30/v002', 'NASA/HLS/HLSS30/v002']:
        for nv in (40, 80):
            n[f'{col[-6:-5]}30_n{nv}'] = (ee.ImageCollection(col).filterBounds(JAN).filterDate(ini, fim)
                                         .filter(ee.Filter.lt('CLOUD_COVERAGE', nv)).size().getInfo())
    e0_sem = C.media(C.hls_e0(JAN, ini, fim, 40)).divide(1000).multiply(C.FC)   # E0 sem teto, em t C/ha (×0,47)
    e0_cena_max = C.hls_e0(JAN, ini, fim, 40).max().divide(1000).multiply(C.FC)
    linha = dict(ano=a, estacao=f'{GR} começando em {a}', **n)
    for nome, img in [('e0_sem_teto', e0_sem), ('e0_max_cena', e0_cena_max), ('v4_cd', v4.select(f'b{a}')),
                      ('v5_cd', cd.select(f'b{a}')), ('v5_bage', bg.select(f'b{a}'))]:
        s = stats(img)
        for k in ('p50', 'p99', 'max', 'count'):
            linha[f'{nome}_{k}'] = s.get(k)
    out.append(linha); print(linha, flush=True)
T = pd.DataFrame(out)
T.to_csv(os.path.join(C.S, '33_v5_campos_gerais.csv'), index=False, encoding='utf-8')
pd.set_option('display.width', 250)
print(T.round(2).to_string())
