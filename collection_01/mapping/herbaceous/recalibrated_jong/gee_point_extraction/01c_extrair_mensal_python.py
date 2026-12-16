"""Extração mensal nos pontos (porta Python de 01_extrair_mensal_pontos.js).
Mesmo pré-processamento do Jong original: Landsat 5/7/8/9 C02 L2, máscara QA bits 1-4,
OLI harmonizado (Roy 2016), CLOUD_COVER < 40, biomassa por CENA e média do mês. Sem teto.
gsyn não é feito aqui (rótulo feito no PC com geopandas).

Uso:  py 01c_extrair_mensal_python.py [--projeto mapbiomas-brazil] [--so-bage]
Saída: 01_dados/restrito/extracao_mensal_86.csv (ou extracao_bage.csv com --so-bage)
"""
import argparse, os
import ee
import pandas as pd
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'field_points_and_validation'))
import selecao_fontes as SF  # noqa: E402

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(D, '..', '..')
ap = argparse.ArgumentParser()
ap.add_argument('--projeto', default='mapbiomas-brazil')
ap.add_argument('--so-bage', action='store_true')
ap.add_argument('--pontos', default='pontos_gee_86.csv', help='arquivo em 01_dados/restrito (ex.: pontos_gee_599.csv)')
ap.add_argument('--mb', default=None, help='asset de cobertura MapBiomas de outro país (pontos vizinhos)')
ap.add_argument('--mb-ano', type=int, default=2024, help='último ano disponível na coleção')
ap.add_argument('--saida', default=None)
a = ap.parse_args()
ee.Initialize(project=a.projeto)

P = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', a.pontos), encoding='utf-8')
if a.so_bage:
    P = P[P.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))]
if 'uid' not in P.columns:
    P = P.rename(columns={'id': 'uid'})
P = P.dropna(subset=['ano', 'mes', 'lat', 'lon'])

COBERTURA = ee.Image(a.mb or 'projects/mapbiomas-public/assets/brazil/lulc/collection10_1/mapbiomas_brazil_collection10_1_coverage_v1')
NOMES = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)
ITCPS = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)


def mascara(img):
    qa = img.select('QA_PIXEL')
    m = qa.bitwiseAnd(1 << 1).eq(0)
    for b in (2, 3, 4):
        m = m.And(qa.bitwiseAnd(1 << b).eq(0))
    return img.updateMask(m)


def prep_tm(img):
    return (mascara(img).select(['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7'], NOMES)
            .multiply(0.0000275).add(-0.2).toFloat().copyProperties(img, img.propertyNames()))


def prep_oli(img):
    return (mascara(img).select(['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'], NOMES)
            .multiply(0.0000275).add(-0.2).subtract(ITCPS).divide(SLOPES).toFloat()
            .copyProperties(img, img.propertyNames()))


def add_bio(img):
    img = ee.Image(img)
    bio = img.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                         {'red': img.select('red'), 'swir1': img.select('swir1'),
                          'swir2': img.select('swir2')}).rename('bio_jong')
    return img.addBands(bio)


def landsat(geom, ini, fim):
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate(ini, fim)
                   .filter(ee.Filter.lt('CLOUD_COVER', 40)))
    return (f('LANDSAT/LT05/C02/T1_L2').map(prep_tm)
            .merge(f('LANDSAT/LE07/C02/T1_L2').map(prep_tm))
            .merge(f('LANDSAT/LC08/C02/T1_L2').map(prep_oli))
            .merge(f('LANDSAT/LC09/C02/T1_L2').map(prep_oli))
            .map(add_bio))


BANDAS = ['bio_jong', 'red', 'swir1', 'swir2']


def composto(geom, ano, mes, folga):
    ini = ee.Date.fromYMD(ano, mes, 1).advance(-folga, 'month')
    fim = ee.Date.fromYMD(ano, mes, 1).advance(1 + folga, 'month')
    col = landsat(geom, ini, fim).select(BANDAS)
    return col.mean().addBands(col.select('red').count().rename('n_cenas'))


def extrai(ft):
    ft = ee.Feature(ft)
    g = ft.geometry()
    ano = ee.Number(ft.get('ano')).int()
    mes = ee.Number(ft.get('mes')).int()
    vazio = ee.Dictionary({'bio_jong': None, 'red': None, 'swir1': None, 'swir2': None, 'n_cenas': 0})
    r0 = composto(g, ano, mes, 0).reduceRegion(ee.Reducer.first(), g, 30)
    r1 = composto(g, ano, mes, 1).reduceRegion(ee.Reducer.first(), g, 30)
    nc0 = r0.get('n_cenas', 0)
    usa0 = ee.Number(ee.Algorithms.If(nc0, nc0, 0)).gt(0)   # ausente OU nulo -> 0
    r = ee.Dictionary(ee.Algorithms.If(usa0, vazio.combine(r0, True), vazio.combine(r1, True)))
    ano_mb = ano.max(1985).min(a.mb_ano)
    cls = COBERTURA.select(ee.String('classification_').cat(ano_mb.format()))
    campo = cls.eq(11).Or(cls.eq(12)).Or(cls.eq(50))
    campo4 = campo.Or(cls.eq(4))
    k = ee.Kernel.square(1, 'pixels')
    pur = (campo.reduceNeighborhood(ee.Reducer.mean(), k).rename('pureza')
           .addBands(campo4.reduceNeighborhood(ee.Reducer.mean(), k).rename('pureza_c4'))
           .reduceRegion(ee.Reducer.first(), g, 30))
    return ft.set(r).set(pur).set({'janela': ee.Algorithms.If(usa0, 0, 1)})


feats = [ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]),
                    {'uid': r.uid, 'ano': int(r.ano), 'mes': int(r.mes)}) for r in P.itertuples()]
fc = ee.FeatureCollection(feats).map(extrai)
cols = ['uid'] + BANDAS + ['n_cenas', 'janela', 'pureza', 'pureza_c4']
res = [f['properties'] for f in fc.getInfo()['features']]   # getInfo mantém pontos sem cena (nulls)
X = pd.DataFrame(res).reindex(columns=cols)
X = P.merge(X, on='uid', how='left')
X['gsyn'] = pd.NA
nome = a.saida if a.saida else 'extracao_bage.csv' if a.so_bage else 'extracao_mensal_' + a.pontos.replace('pontos_gee_', '')
X.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', nome), index=False, encoding='utf-8')
print(X[['uid', 'sitio_id', 'ano', 'mes', 'bio_jong', 'n_cenas', 'janela', 'pureza']].to_string(index=False))

