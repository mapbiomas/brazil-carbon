"""02: export nacional por carta 1:250.000 dos testes de herbáceas v3.

Três testes, cada um numa ImageCollection própria (não misturar):
  jong_original    equação da tese, biomassa por cena -> média do mês -> média anual dos meses
  eq_3b            exp(a_bioma + b_bioma * ln E0_mês) * Duan, por mês -> média anual
  ndvi_bioma       exp(a_bioma + b * NDVI_mês) * Duan, por mês -> média anual
Reflectância: HLS L30 + S30 v002, transformação OLI->ETM+ de Roy 2016, Fmask bits 0-3 = 0, CLOUD_COVERAGE < 40.
Coeficientes: 03_saidas/18d_coeficientes.csv, base 'F nativas (11/12/50)'; bioma sem linha (Caatinga) usa (global).
Saída: 13 bandas b2013..b2025, float32 em t C/ha (C = 0,47 * MS; nunca double), mascarada pela união 2013-2025 das
classes 7/11/12/29/50/77/84 da Col. 11. Grade da Col. 11 (EPSG:4326, ~30 m).
Destino: projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v3/<teste>/<teste>_<carta>
Tasks: WS_IPAM_herbaceas_v3_<teste>_<carta>.

Uso:
  py 02_export_herbaceas_v3.py --checar --carta SF-23-V-A        valores numa área pequena, sem enviar
  py 02_export_herbaceas_v3.py --enviar --carta SF-23-V-A        envia 1 carta (os 3 testes)
  py 02_export_herbaceas_v3.py --enviar                          envia todas as cartas que ainda não existem
  py 02_export_herbaceas_v3.py --nacional                        mosaicos nacionais, depois das cartas
"""
import argparse, datetime as dt, os, sys
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
S = os.path.join(RAIZ, '03_saidas')
TESTES = ['jong_original', 'eq_3b', 'ndvi_bioma']
BASE_COEF = 'F nativas (11/12/50)'
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v3'
ANOS = list(range(2013, 2026))
CLASSES = [7, 11, 12, 29, 50, 77, 84]  # máscara frouxa (lista final): 7 savana alagada, 77 = antiga 13, 84 marisma; 4, 15, 32 fora
FC = 0.47

ap = argparse.ArgumentParser()
ap.add_argument('--teste', choices=TESTES + ['todos', 'tres_testes'], default='todos')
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
BIOMAS = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old')
NOMES_BIOMA = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

CO = pd.read_csv(os.path.join(S, '18d_coeficientes.csv'), encoding='utf-8')
CO = CO[CO.base == BASE_COEF]


def coefs(degrau, col_b):
    t = CO[CO.degrau == degrau].set_index('bioma')
    g = t.loc['(global)']
    out = {b: (float(t.loc[b, 'intercepto']), float(t.loc[b, col_b])) if b in t.index else (float(g.intercepto), float(g[col_b]))
           for b in NOMES_BIOMA}
    out['(global)'] = (float(g.intercepto), float(g[col_b]))
    return out, float(t.duan.iloc[0])


C3B, DUAN_3B = coefs('3b bioma: a+β·E0 (pp)', 'b_lnE0')
CNDVI, DUAN_NDVI = coefs('4 ndvi+bioma', 'b_ndvi')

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


def imagem_bioma(geom, tabela, idx):
    img = ee.Image.constant(tabela['(global)'][idx])  # fora dos biomas: coeficiente global
    for b, v in tabela.items():
        if b == '(global)':
            continue
        img = img.where(ee.Image(0).paint(BIOMAS.filter(ee.Filter.eq('Bioma', b)).filterBounds(geom), 1).eq(1), v[idx])
    return img.toFloat()


def mascara_frouxa():
    ims = [COL11.select(f'classification_{y}').remap(CLASSES, [1] * len(CLASSES), 0).rename('m').toByte() for y in ANOS]
    return ee.ImageCollection(ims).max().selfMask()


def anual(geom, teste):
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate('2013-01-01', '2026-01-01')
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', 40)))
    col = (f('NASA/HLS/HLSL30/v002').map(cena(['B2', 'B4', 'B5', 'B6', 'B7']))
           .merge(f('NASA/HLS/HLSS30/v002').map(cena(['B2', 'B4', 'B8A', 'B11', 'B12']))))
    vazio = ee.Image.constant([0, 0]).rename(['bio', 'ndvi']).toFloat().updateMask(0)
    if teste == 'eq_3b':
        A, B, duan = imagem_bioma(geom, C3B, 0), imagem_bioma(geom, C3B, 1), DUAN_3B
    elif teste == 'ndvi_bioma':
        A, B, duan = imagem_bioma(geom, CNDVI, 0), imagem_bioma(geom, CNDVI, 1), DUAN_NDVI

    def prev_mes(ano, mes):
        ini = ee.Date.fromYMD(ano, mes, 1)
        m = col.filterDate(ini, ini.advance(1, 'month')).merge(ee.ImageCollection([vazio])).mean()
        if teste == 'jong_original':
            return m.select('bio')
        if teste == 'eq_3b':
            return A.add(B.multiply(m.select('bio').log())).exp().multiply(duan)
        return A.add(B.multiply(m.select('ndvi'))).exp().multiply(duan)

    bandas = []
    for y in ANOS:
        meses = ee.ImageCollection([prev_mes(y, mm).rename('kg').toFloat() for mm in range(1, 13)])
        kg = meses.mean()  # kg MS/ha, média dos meses com cena válida
        bandas.append(kg.divide(1000).multiply(FC).toFloat().rename(f'b{y}'))  # t C/ha, float32 (nunca double)
    return ee.Image.cat(bandas).updateMask(mascara_frouxa()).clip(geom)


def anual_tres(geom):
    """Os 3 testes numa imagem só (39 bandas), com o composto mensal do HLS calculado uma vez."""
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate('2013-01-01', '2026-01-01')
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', 40)))
    col = (f('NASA/HLS/HLSL30/v002').map(cena(['B2', 'B4', 'B5', 'B6', 'B7']))
           .merge(f('NASA/HLS/HLSS30/v002').map(cena(['B2', 'B4', 'B8A', 'B11', 'B12']))))
    vazio = ee.Image.constant([0, 0]).rename(['bio', 'ndvi']).toFloat().updateMask(0)
    A3, B3 = imagem_bioma(geom, C3B, 0), imagem_bioma(geom, C3B, 1)
    AN, BN = imagem_bioma(geom, CNDVI, 0), imagem_bioma(geom, CNDVI, 1)
    bandas = {'original': [], 'recalibrado': [], 'ndvi': []}
    for y in ANOS:
        meses = []
        for mm in range(1, 13):
            ini = ee.Date.fromYMD(y, mm, 1)
            m = col.filterDate(ini, ini.advance(1, 'month')).merge(ee.ImageCollection([vazio])).mean()
            bio = m.select('bio')
            meses.append(ee.Image.cat([bio, A3.add(B3.multiply(bio.log())).exp().multiply(DUAN_3B),
                                       AN.add(BN.multiply(m.select('ndvi'))).exp().multiply(DUAN_NDVI)])
                         .rename(['original', 'recalibrado', 'ndvi']).toFloat())
        kg = ee.ImageCollection(meses).mean()
        tc = kg.divide(1000).multiply(FC).toFloat()
        for k in bandas:
            bandas[k].append(tc.select(k).rename(f'{k}_{y}'))
    img = ee.Image.cat(bandas['original'] + bandas['recalibrado'] + bandas['ndvi'])
    return img.updateMask(mascara_frouxa()).clip(geom)


def geom_carta(carta):
    return CARTAS.filter(ee.Filter.eq('grid_name', carta)).geometry()


def asset_de(teste, carta):
    return f'{PASTA}/{teste}/{teste}_{carta.replace("-", "_")}'


def cria_pastas():
    for p, t in [(PASTA, 'FOLDER')] + [(f'{PASTA}/{x}', 'IMAGE_COLLECTION') for x in TESTES + ['tres_testes']]:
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
    img = (anual_tres(g) if teste == 'tres_testes' else anual(g, teste)).set({'carta': carta, 'teste': teste, 'versao': 'v3', 'unidade': 't C/ha',
                              'fator_C': FC, 'coeficientes': f'18d_coeficientes.csv | {BASE_COEF}',
                              'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11', 'criado': dt.date.today().isoformat()})
    return ee.batch.Export.image.toAsset(
        image=img, description=f'WS_IPAM_herbaceas_v3_{teste}_{carta.replace("-", "_")}', assetId=asset_de(teste, carta),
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
        img = anual_tres(g) if t == 'tres_testes' else anual(g, t)
        sel = [b for b in img.bandNames().getInfo() if b.endswith('_2020')]
        print(t, len(img.bandNames().getInfo()), 'bandas', {b: img.bandTypes().getInfo()[b]['precision'] for b in sel})
        st = img.select(sel).reduceRegion(ee.Reducer.percentile([5, 50, 95]), g, 300, bestEffort=True, tileScale=4).getInfo()
        print('  ', {k: round(v, 2) for k, v in st.items() if v is not None})
    sys.exit(0)

if a.nacional:
    regiao = BIOMAS.geometry().bounds()
    # com --teste tres_testes: 1 coleção de 39 bandas -> 3 imagens nacionais separadas (uma por teste, bandas bYYYY)
    PREF = {'jong_original': 'original', 'eq_3b': 'recalibrado', 'ndvi_bioma': 'ndvi'}
    for t in (TESTES if testes == ['tres_testes'] else testes):
        if testes == ['tres_testes']:
            col = ee.ImageCollection(f'{PASTA}/tres_testes')
            col = col.map(lambda i, p=PREF[t]: i.select([f'{p}_{y}' for y in ANOS], [f'b{y}' for y in ANOS]))
        else:
            col = ee.ImageCollection(f'{PASTA}/{t}')
        n = col.size().getInfo()
        aid = f'{PASTA}/{t}_brasil'
        if existe(aid):
            print('já existe', aid); continue
        img = col.mosaic().toFloat().set({'teste': t, 'versao': 'v3', 'unidade': 't C/ha', 'fator_C': FC,
                                          'n_cartas': n, 'coeficientes': f'18d_coeficientes.csv | {BASE_COEF}',
                                          'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11'})
        task = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v3_{t}_brasil', assetId=aid,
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
