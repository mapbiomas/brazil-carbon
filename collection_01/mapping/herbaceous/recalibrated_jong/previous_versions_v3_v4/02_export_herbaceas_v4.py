"""02 v4: export nacional por carta 1:250.000 das herbáceas v4.

Base de calibração: canônica v4 (02_codigo/28a_base_canonica.py, regras R1–R9); coeficientes em
03_saidas/28_coeficientes_v4.csv (28b), por ESTRATO = bioma IBGE 2026 ou 'Úmido' (pixels 7/11 do ano), Duan por estrato.
Testes exportados (uma task por carta, 26 bandas, HLS lido uma vez -> coleção dois_testes):
  eq3b_bYYYY   exp(a_estrato + b_estrato * ln E0_mês) * Duan, média anual dos meses
  ndvi_bYYYY   exp(a_estrato + b * NDVI_mês) * Duan, média anual dos meses
Mediana (N0 x Duan por estrato): 1 imagem nacional direta (--teste mediana), sem satélite.
Jong original: não muda; usar BRASIL_v3/eliana_original_brasil.
Nada é zerado aqui (zerar classe é papel da integração). Máscara: união 2013-2025 de 7/11/12/29/50/77/84.
Saída float32 em t C/ha (C = 0,47 * MS). Destino: .../HERBACEAS/BRASIL_v4. Tasks: WS_IPAM_herbaceas_v4_*.

Uso:
  py 02_export_herbaceas_v4.py --checar --carta SF-23-V-A
  py 02_export_herbaceas_v4.py --enviar --carta SF-23-V-A
  py 02_export_herbaceas_v4.py --enviar                  (todas as cartas; pula as que já existem)
  py 02_export_herbaceas_v4.py --nacional                (os 2 mosaicos nacionais, depois das cartas)
  py 02_export_herbaceas_v4.py --teste mediana           (imagem nacional da mediana)
"""
import argparse, datetime as dt, os, sys
import ee
import numpy as np
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
S = os.path.join(RAIZ, '03_saidas')
TESTES = ['eq_3b', 'ndvi_bioma']  # o Jong original não muda: usa o do v3
BASE_COEF = 'v4 canônica'
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v4'
ANOS = list(range(2013, 2026))
CLASSES = [7, 11, 12, 29, 50, 77, 84]  # máscara frouxa (lista final): 7 savana alagada, 77 = antiga 13, 84 marisma; 4, 15, 32 fora
FC = 0.47

ap = argparse.ArgumentParser()
ap.add_argument('--teste', choices=TESTES + ['todos', 'dois_testes', 'mediana'], default='dois_testes')
ap.add_argument('--carta')
ap.add_argument('--checar', action='store_true')
ap.add_argument('--enviar', action='store_true')
ap.add_argument('--nacional', action='store_true', help='depois das cartas: 1 imagem multibanda nacional por teste (mosaic da coleção)')
a = ap.parse_args()

ee.Initialize(project='mapbiomas-brazil')

# ------------------------------------------------------------------ entradas
COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
PROJ = COL11.select(0).projection()
CRS_T = PROJ.getInfo()['transform']
CARTAS = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas')
BIOMAS = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
NOMES_BIOMA = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

CO = pd.read_csv(os.path.join(S, '28_coeficientes_v4.csv'), encoding='utf-8')
CO = CO[CO.base == BASE_COEF]


def coefs(degrau, col_b):
    """{estrato: (a + ln Duan do estrato, b)}; estratos = 6 biomas, 'Úmido' e '(global)' (fora dos biomas)."""
    t = CO[CO.degrau == degrau].set_index('bioma')
    g = t.loc['(global)'] if '(global)' in t.index else None
    def par(r):
        return float(r.intercepto) + np.log(float(r.duan)), (float(r[col_b]) if col_b else 0.0)
    out = {b: par(t.loc[b]) for b in NOMES_BIOMA + ['Úmido'] if b in t.index}
    out['(global)'] = par(g) if g is not None else (float(np.mean([v[0] for v in out.values()])), 0.0)
    return out


C3B = coefs('3b bioma: a+β·E0 (pp)', 'b_lnE0')
CNDVI = coefs('4 ndvi+bioma', 'b_ndvi')
CN0 = coefs('N0', None)
CLASSES_UMIDO = [7, 11]  # R6: pixels de savana alagada / campo alagado recebem o coeficiente do estrato úmido

NOMES = ['blue', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)  # Roy 2016 (mesmas do 01h)
ITCPS = ee.Image.constant([0.0003, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)


def cena(bandas):
    def f(img):
        img = img.updateMask(img.select('Fmask').bitwiseAnd(0b1111).eq(0))
        r = img.select(bandas, NOMES).toFloat().subtract(ITCPS).divide(SLOPES)
        bio = r.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                           {k: r.select(k) for k in ['red', 'swir1', 'swir2']}).rename('bio')
        ndvi = r.normalizedDifference(['nir', 'red']).rename('ndvi')
        return bio.addBands(ndvi).toFloat().copyProperties(img, ['system:time_start'])
    return f


def imagem_bioma(geom, tabela, idx, ano=None):
    img = ee.Image.constant(tabela['(global)'][idx])  # fora dos biomas: coeficiente global
    for b, v in tabela.items():
        if b in ('(global)', 'Úmido'):
            continue
        img = img.where(ee.Image(0).paint(BIOMAS.filter(ee.Filter.eq('Bioma', b)).filterBounds(geom), 1).eq(1), v[idx])
    if ano is not None and 'Úmido' in tabela:  # estrato úmido pela classe do próprio ano
        um = COL11.select(f'classification_{ano}').remap(CLASSES_UMIDO, [1] * len(CLASSES_UMIDO), 0)
        img = img.where(um.eq(1), tabela['Úmido'][idx])
    return img.toFloat()


def mascara_frouxa():
    ims = [COL11.select(f'classification_{y}').remap(CLASSES, [1] * len(CLASSES), 0).rename('m').toByte() for y in ANOS]
    return ee.ImageCollection(ims).max().selfMask()


def anual_dois(geom):
    """3b e NDVI+estrato numa imagem só (26 bandas), composto mensal do HLS calculado uma vez.
    Coeficientes por estrato (bioma IBGE 2026; pixels 7/11 do ano = estrato úmido), Duan do estrato já embutido no intercepto."""
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate('2013-01-01', '2026-01-01')
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', 40)))
    col = (f('NASA/HLS/HLSL30/v002').map(cena(['B2', 'B4', 'B5', 'B6', 'B7']))
           .merge(f('NASA/HLS/HLSS30/v002').map(cena(['B2', 'B4', 'B8A', 'B11', 'B12']))))
    vazio = ee.Image.constant([0, 0]).rename(['bio', 'ndvi']).toFloat().updateMask(0)
    bandas = {'eq3b': [], 'ndvi': []}
    for y in ANOS:
        A3, B3 = imagem_bioma(geom, C3B, 0, y), imagem_bioma(geom, C3B, 1, y)
        AN, BN = imagem_bioma(geom, CNDVI, 0, y), imagem_bioma(geom, CNDVI, 1, y)
        meses = []
        for mm in range(1, 13):
            ini = ee.Date.fromYMD(y, mm, 1)
            m = col.filterDate(ini, ini.advance(1, 'month')).merge(ee.ImageCollection([vazio])).mean()
            meses.append(ee.Image.cat([A3.add(B3.multiply(m.select('bio').log())).exp(),
                                       AN.add(BN.multiply(m.select('ndvi'))).exp()]).rename(['eq3b', 'ndvi']).toFloat())
        tc = ee.ImageCollection(meses).mean().divide(1000).multiply(FC).toFloat()
        for k in bandas:
            bandas[k].append(tc.select(k).rename(f'{k}_b{y}'))
    return ee.Image.cat(bandas['eq3b'] + bandas['ndvi']).updateMask(mascara_frouxa()).clip(geom)


def mediana_nacional():
    """N0: mediana do estrato × Duan, constante por estrato e ano (pixels 7/11 do ano = úmido). Sem satélite."""
    geom = BIOMAS.geometry()
    bandas = []
    for y in ANOS:
        A = imagem_bioma(geom, CN0, 0, y)
        bandas.append(A.exp().divide(1000).multiply(FC).toFloat().updateMask(mascara_frouxa()).rename(f'b{y}'))
    return ee.Image.cat(bandas)


def geom_carta(carta):
    return CARTAS.filter(ee.Filter.eq('grid_name', carta)).geometry()


def asset_de(teste, carta):
    return f'{PASTA}/{teste}/{teste}_{carta.replace("-", "_")}'


def cria_pastas():
    for p, t in [(PASTA, 'FOLDER')] + [(f'{PASTA}/{x}', 'IMAGE_COLLECTION') for x in TESTES + ['dois_testes']]:
        try:
            ee.data.getAsset(p)
        except ee.EEException:
            ee.data.createAsset({'type': t}, p)
            print('criado', t, p)


def existe(asset):
    try:
        ee.data.getAsset(asset); return True
    except ee.EEException:
        return False


def task_de(teste, carta):
    g = geom_carta(carta)
    img = anual_dois(g).set({'carta': carta, 'teste': teste, 'versao': 'v4', 'unidade': 't C/ha',
                              'fator_C': FC, 'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF}',
                              'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11', 'criado': dt.date.today().isoformat()})
    return ee.batch.Export.image.toAsset(
        image=img, description=f'WS_IPAM_herbaceas_v4_{teste}_{carta.replace("-", "_")}', assetId=asset_de(teste, carta),
        region=g.bounds(), crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
        pyramidingPolicy={'.default': 'mean'})


# ------------------------------------------------------------------ main
testes = TESTES if a.teste == 'todos' else [a.teste]
cartas = [a.carta] if a.carta else [l.strip() for l in open(os.path.join(S, '20_cartas_lista.txt'), encoding='utf-8') if l.strip()]

if a.checar:
    c = cartas[0]
    g = geom_carta(c)
    pt = g.centroid(1)
    for t in testes:
        img = anual_dois(g)
        sel = [b for b in img.bandNames().getInfo() if b.endswith('b2020')]
        print(t, len(img.bandNames().getInfo()), 'bandas', {b: img.bandTypes().getInfo()[b]['precision'] for b in sel})
        st = img.select(sel).reduceRegion(ee.Reducer.percentile([5, 50, 95]), g, 300, bestEffort=True, tileScale=4).getInfo()
        print('  ', {k: round(v, 2) for k, v in st.items() if v is not None})
    sys.exit(0)

if a.teste == 'mediana':
    cria_pastas()
    aid = f'{PASTA}/mediana_brasil'
    if existe(aid):
        sys.exit('já existe ' + aid)
    img = mediana_nacional().set({'teste': 'mediana', 'versao': 'v4', 'unidade': 't C/ha', 'fator_C': FC,
                                  'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF} | N0 x Duan por estrato',
                                  'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11'})
    task = ee.batch.Export.image.toAsset(image=img, description='WS_IPAM_herbaceas_v4_mediana_brasil', assetId=aid,
                                         region=BIOMAS.geometry().bounds(), crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
                                         pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
    task.start(); print('enviada mediana ->', aid, task.id, flush=True)
    sys.exit(0)

if a.nacional:
    regiao = BIOMAS.geometry().bounds()
    # coleção dois_testes (26 bandas) -> 2 imagens nacionais separadas (uma por teste, bandas bYYYY)
    PREF = {'eq_3b': 'eq3b', 'ndvi_bioma': 'ndvi'}
    for t in TESTES:
        col = ee.ImageCollection(f'{PASTA}/dois_testes')
        col = col.map(lambda i, p=PREF[t]: i.select([f'{p}_b{y}' for y in ANOS], [f'b{y}' for y in ANOS]))
        n = col.size().getInfo()
        aid = f'{PASTA}/{t}_brasil'
        if existe(aid):
            print('já existe', aid); continue
        img = col.mosaic().toFloat().set({'teste': t, 'versao': 'v4', 'unidade': 't C/ha', 'fator_C': FC,
                                          'n_cartas': n, 'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF}',
                                          'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11'})
        task = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v4_{t}_brasil', assetId=aid,
                                             region=regiao, crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
                                             pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
        task.start()
        print('enviada nacional', t, n, 'cartas ->', aid, task.id, flush=True)
    sys.exit(0)

if a.enviar:
    cria_pastas()
    for t in testes:
        for c in cartas:
            if existe(asset_de(t, c)):  # nunca sobrescreve
                print('já existe', t, c); continue
            task = task_de(t, c); task.start()
            print('enviada', t, c, task.id, flush=True)
