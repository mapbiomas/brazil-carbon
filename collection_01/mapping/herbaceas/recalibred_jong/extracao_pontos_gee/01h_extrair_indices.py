"""Extração mensal nos pontos com TODAS as bandas e índices espectrais (para a escada de modelos).

Base do projeto: equação da Eliana com os coeficientes dela, reflectância HLS (no espaço ETM+ via Roy 2016),
carbono = 0,47 × MS (IPCC). Este script só extrai; os modelos ficam em 02_codigo/18_escada_hls.py.

--fonte hls      HLS L30 + S30 v2 (>= 2013). Máscara Fmask bits 0-3. CLOUD_COVERAGE < 40.
--fonte landsat  Landsat 5/7/8/9 C02 L2 (todas as datas). QA_PIXEL bits 1-4. CLOUD_COVER < 40.
Nas duas fontes, as bandas OLI/HLS passam pela transformação OLI->ETM+ de Roy 2016 (como no original da Eliana).

Por cena calcula: bio_eliana (fiel), e os índices NDVI, EVI, SAVI, MSAVI, NDMI, NBR, NDTI (SWIR1-SWIR2)/(SWIR1+SWIR2),
STI (SWIR1/SWIR2); depois média do mês (janela 0) ou ±1 mês se o mês não tiver cena (janela 1).

Uso:  py 01h_extrair_indices.py --fonte hls --pontos pontos_gee_599.csv
Saída: 01_dados/restrito/extracao_idx_<fonte>_<pontos>.csv
"""
import argparse, os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(D, '..', '..')
ap = argparse.ArgumentParser()
ap.add_argument('--projeto', default='mapbiomas-brazil')
ap.add_argument('--fonte', choices=['hls', 'landsat'], default='hls')
ap.add_argument('--pontos', default='pontos_gee_599.csv')
ap.add_argument('--lote', type=int, default=80)
a = ap.parse_args()
ee.Initialize(project=a.projeto)

P = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', a.pontos), encoding='utf-8')
if 'uid' not in P.columns:
    P = P.rename(columns={'id': 'uid'})
P = P.dropna(subset=['ano', 'mes', 'lat', 'lon'])
if a.fonte == 'hls':
    P = P[P.ano >= 2013]
P = P[P.ano <= 2025]

NOMES = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)   # Roy 2016
ITCPS = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)
IDX = ['bio_eliana', 'ndvi', 'evi', 'savi', 'msavi', 'ndmi', 'nbr', 'ndti', 'sti']
BANDAS = NOMES + IDX


def indices(r):
    b = {k: r.select(k) for k in NOMES}
    e = lambda s: r.expression(s, b)
    return (r.addBands(e('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)').rename('bio_eliana'))
            .addBands(e('(nir - red) / (nir + red)').rename('ndvi'))
            .addBands(e('2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1)').rename('evi'))
            .addBands(e('1.5 * (nir - red) / (nir + red + 0.5)').rename('savi'))
            .addBands(e('(2 * nir + 1 - sqrt((2 * nir + 1) ** 2 - 8 * (nir - red))) / 2').rename('msavi'))
            .addBands(e('(nir - swir1) / (nir + swir1)').rename('ndmi'))
            .addBands(e('(nir - swir2) / (nir + swir2)').rename('nbr'))
            .addBands(e('(swir1 - swir2) / (swir1 + swir2)').rename('ndti'))
            .addBands(e('swir1 / swir2').rename('sti')))


def fecha(img, refl, oli):
    if oli:
        refl = refl.subtract(ITCPS).divide(SLOPES)
    out = indices(refl.rename(NOMES).toFloat())
    return out.addBands(refl.select(0).gt(-10).rename('um')).copyProperties(img, ['system:time_start'])


def m_hls(img):
    return img.updateMask(img.select('Fmask').bitwiseAnd(0b1111).eq(0))


def m_ls(img):
    qa = img.select('QA_PIXEL')
    m = qa.bitwiseAnd(0b11110).eq(0)
    return img.updateMask(m)


def colecao(geom, ini, fim):
    if a.fonte == 'hls':
        f = lambda i: ee.ImageCollection(i).filterBounds(geom).filterDate(ini, fim).filter(ee.Filter.lt('CLOUD_COVERAGE', 40))
        l30 = f('NASA/HLS/HLSL30/v002').map(lambda i: fecha(i, m_hls(i).select(['B2', 'B3', 'B4', 'B5', 'B6', 'B7']), True))
        s30 = f('NASA/HLS/HLSS30/v002').map(lambda i: fecha(i, m_hls(i).select(['B2', 'B3', 'B4', 'B8A', 'B11', 'B12']), True))
        return l30.merge(s30)
    f = lambda i: ee.ImageCollection(i).filterBounds(geom).filterDate(ini, fim).filter(ee.Filter.lt('CLOUD_COVER', 40))
    sr = lambda i, bs: m_ls(i).select(bs).multiply(0.0000275).add(-0.2)
    tm = ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7']
    oli = ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']
    return (f('LANDSAT/LT05/C02/T1_L2').map(lambda i: fecha(i, sr(i, tm), False))
            .merge(f('LANDSAT/LE07/C02/T1_L2').map(lambda i: fecha(i, sr(i, tm), False)))
            .merge(f('LANDSAT/LC08/C02/T1_L2').map(lambda i: fecha(i, sr(i, oli), True)))
            .merge(f('LANDSAT/LC09/C02/T1_L2').map(lambda i: fecha(i, sr(i, oli), True))))


def composto(geom, ano, mes, folga):
    ini = ee.Date.fromYMD(ano, mes, 1).advance(-folga, 'month')
    fim = ee.Date.fromYMD(ano, mes, 1).advance(1 + folga, 'month')
    col = colecao(geom, ini, fim)
    return col.select(BANDAS).mean().addBands(col.select('um').count().rename('n_cenas'))


def extrai(ft):
    ft = ee.Feature(ft)
    g = ft.geometry()
    ano = ee.Number(ft.get('ano')).int()
    mes = ee.Number(ft.get('mes')).int()
    vazio = ee.Dictionary({b: None for b in BANDAS}).combine({'n_cenas': 0})
    r0 = composto(g, ano, mes, 0).reduceRegion(ee.Reducer.first(), g, 30)
    r1 = composto(g, ano, mes, 1).reduceRegion(ee.Reducer.first(), g, 30)
    nc0 = r0.get('n_cenas', 0)
    usa0 = ee.Number(ee.Algorithms.If(nc0, nc0, 0)).gt(0)
    r = ee.Dictionary(ee.Algorithms.If(usa0, vazio.combine(r0, True), vazio.combine(r1, True)))
    return ft.set(r).set({'janela': ee.Algorithms.If(usa0, 0, 1)})


cols = ['uid'] + BANDAS + ['n_cenas', 'janela']
partes = []
for i in range(0, len(P), a.lote):
    Q = P.iloc[i:i + a.lote]
    feats = [ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]),
                        {'uid': r.uid, 'ano': int(r.ano), 'mes': int(r.mes)}) for r in Q.itertuples()]
    res = [f['properties'] for f in ee.FeatureCollection(feats).map(extrai).getInfo()['features']]
    partes.append(pd.DataFrame(res).reindex(columns=cols))
    print('lote', i // a.lote + 1, 'de', -(-len(P) // a.lote), flush=True)
X = P.merge(pd.concat(partes), on='uid', how='left')
nome = 'extracao_idx_%s_%s' % (a.fonte, a.pontos.replace('pontos_gee_', ''))
X.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', nome), index=False, encoding='utf-8')
print(nome, 'linhas', len(X), '| mês exato', int((X.janela == 0).sum()), '| sem cena', int(X.bio_eliana.isna().sum()))
