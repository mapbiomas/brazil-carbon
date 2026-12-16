"""v5_03: teste em janelas pequenas (~11 x 11 km, interior de cada bioma), sem exportar nada.

Compara, no mesmo ano e nos pixels de campo do ano (7/11/12/50/77/84 da Col. 11):
  Jong original v5 | Jong recalibrado v5 mensal (a) | Jong recalibrado v5 estação (b) | v4 eq_3b_brasil | v3 eliana_original_brasil
e conta as cenas HLS da estação na janela. Saída: 03_saidas/33_v5_checar_janelas.csv.

Uso: py v5_03_checar_janelas.py [--anos 2016,2020,2024]
"""
import os, sys
import ee
import pandas as pd
import v5_00_e0_comum as C
import v5_01_jong_bage as BAGE
import v5_02_jong_cd as CD

anos = [2020]
if '--anos' in sys.argv:
    anos = [int(x) for x in sys.argv[sys.argv.index('--anos') + 1].split(',')]

H = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS'
V4 = ee.Image(f'{H}/BRASIL_v4/eq_3b_brasil')
V3 = ee.Image(f'{H}/BRASIL_v3/eliana_original_brasil')
JANELAS = [('Mata Atlântica', 'Campos Gerais PR', -50.00, -25.20), ('Mata Atlântica', 'Mantiqueira', -44.70, -22.40),
           ('Pampa', 'Campanha', -55.00, -30.80), ('Pampa', 'Taim', -52.50, -32.60),
           ('Cerrado', 'Veadeiros', -47.50, -14.10), ('Cerrado', 'Jalapão', -46.60, -10.40),
           ('Caatinga', 'Chapada Diamantina', -41.45, -12.55), ('Amazônia', 'Lavrado de Roraima', -60.70, 2.90),
           ('Pantanal', 'Nhecolândia', -56.90, -19.00)]
CAMPO = [7, 11, 12, 50, 77, 84]
R = (ee.Reducer.mean().combine(ee.Reducer.percentile([5, 50, 95]), sharedInputs=True)
     .combine(ee.Reducer.max(), sharedInputs=True).combine(ee.Reducer.count(), sharedInputs=True))
OUT = os.path.join(C.S, '33_v5_checar_janelas.csv')
if '--janelas' in sys.argv:  # subconjunto; grava em arquivo à parte (--saida sufixo)
    sel = sys.argv[sys.argv.index('--janelas') + 1].split(',')
    JANELAS = [j for j in JANELAS if j[1] in sel]
if '--saida' in sys.argv:
    OUT = os.path.join(C.S, f'33_v5_checar_janelas_{sys.argv[sys.argv.index("--saida") + 1]}.csv')

linhas = []
for y in anos:
    for bioma, nome, x, yy in JANELAS:
        g = ee.Geometry.Rectangle([x - 0.05, yy - 0.05, x + 0.05, yy + 0.05])
        bs = ([bioma], bioma)  # janela no interior do bioma
        campo = C.COL11.select(f'classification_{y}').remap(CAMPO, [1] * len(CAMPO), 0).eq(1)
        img = ee.Image.cat(BAGE.imagem(g, biomas=bs).select(f'b{y}').rename('original'),
                           CD.imagem(g, biomas=bs, modo='mensal').select(f'b{y}').rename('recal_mensal'),
                           CD.imagem(g, biomas=bs, modo='estacao').select(f'b{y}').rename('recal_estacao'),
                           V4.select(f'b{y}').rename('v4_eq3b'), V3.select(f'b{y}').rename('v3_original')).updateMask(campo)
        try:
            r = img.reduceRegion(R, g, 30, maxPixels=1e9, tileScale=4).getInfo()
        except Exception as e:
            print('ERRO', nome, y, e, flush=True); continue
        ini, fim = C.periodo(y, C.ESTACAO[bioma])
        n80 = C.hls_e0(g, ini, fim, 80).size().getInfo()
        n40 = C.hls_e0(g, ini, fim, 40).size().getInfo()
        for k in ['original', 'recal_mensal', 'recal_estacao', 'v4_eq3b', 'v3_original']:
            linhas.append(dict(ano=y, bioma=bioma, janela=nome, estacao=C.ESTACAO[bioma], produto=k,
                               n_px=r.get(f'{k}_count'), media=r.get(f'{k}_mean'), p5=r.get(f'{k}_p5'),
                               p50=r.get(f'{k}_p50'), p95=r.get(f'{k}_p95'), max=r.get(f'{k}_max'),
                               cenas_nuvem80=n80, cenas_nuvem40=n40))
        d = pd.DataFrame([l for l in linhas if l['janela'] == nome and l['ano'] == y]).set_index('produto')
        print(f'\n{y} {bioma} | {nome} | estação {C.ESTACAO[bioma]} | cenas <80: {n80}  <40: {n40}', flush=True)
        print(d[['n_px', 'media', 'p5', 'p50', 'p95', 'max']].round(3).to_string(), flush=True)
        pd.DataFrame(linhas).to_csv(OUT, index=False, encoding='utf-8')
print('\nsalvo', OUT)
