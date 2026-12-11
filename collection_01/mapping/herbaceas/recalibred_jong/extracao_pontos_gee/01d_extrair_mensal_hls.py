"""Extração mensal nos pontos com HLS (Harmonized Landsat Sentinel-2) — equação da Eliana fiel.
Única troca em relação ao original: a fonte de reflectância (HLS L30 + S30 no lugar de Landsat C02 + Roy).
Mantido: biomassa por CENA -> média do mês; cobertura de nuvem < 40; máscara de nuvem/sombra; sem teto.

Duas variantes (registradas antes de ver o resultado):
  bio_hls_roy  PRINCIPAL. HLS está no espaço do OLI; aplica a mesma transformação OLI->ETM+ (Roy 2016)
               que o original aplicava ao L8/L9, para a equação operar no espaço de reflectância em que foi feita.
  bio_hls_raw  sensibilidade. HLS sem transformação.
Máscara Fmask (HLS v2): bit0 cirrus, bit1 nuvem, bit2 adjacente a nuvem/sombra, bit3 sombra -> todos = 0
  (equivale aos bits 1-4 do QA_PIXEL usados no original).
HLS L30 existe desde 2013-04, S30 desde 2015-11: só pontos com ano >= 2013.

Uso:  py 01d_extrair_mensal_hls.py [--projeto mapbiomas-brazil] [--pontos pontos_gee_599.csv]
Saída: 01_dados/restrito/extracao_hls_<pontos>.csv
"""
import argparse, os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(D, '..', '..')
ap = argparse.ArgumentParser()
ap.add_argument('--projeto', default='mapbiomas-brazil')
ap.add_argument('--pontos', default='pontos_gee_599.csv')
a = ap.parse_args()
ee.Initialize(project=a.projeto)

P = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', a.pontos), encoding='utf-8')
if 'uid' not in P.columns:
    P = P.rename(columns={'id': 'uid'})
P = P.dropna(subset=['ano', 'mes', 'lat', 'lon'])
P = P[P.ano >= 2013]

NOMES = ['red', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.9047, 0.8937, 0.9071]).rename(NOMES)   # Roy 2016 OLI->ETM+, mesmas do original
ITCPS = ee.Image.constant([0.0061, 0.0254, 0.0172]).rename(NOMES)


def mascara(img):
    fm = img.select('Fmask')
    m = fm.bitwiseAnd(0b1111).eq(0)
    return img.updateMask(m)


def prep(bandas):
    def f(img):
        img = mascara(img)
        raw = img.select(bandas, NOMES).toFloat()
        roy = raw.subtract(ITCPS).divide(SLOPES)
        bio = lambda r: r.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                                     {'red': r.select('red'), 'swir1': r.select('swir1'), 'swir2': r.select('swir2')})
        return (roy.rename(['red', 'swir1', 'swir2'])
                .addBands(bio(roy).rename('bio_hls_roy'))
                .addBands(bio(raw).rename('bio_hls_raw'))
                .addBands(raw.select('red').gt(-10).rename('um'))   # 1 onde o pixel é válido (herda a máscara)
                .copyProperties(img, ['system:time_start']))
    return f


def hls(geom, ini, fim):
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate(ini, fim)
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', 40)))
    l30 = f('NASA/HLS/HLSL30/v002').map(prep(['B4', 'B6', 'B7']))
    s30 = f('NASA/HLS/HLSS30/v002').map(prep(['B4', 'B11', 'B12']))
    return l30, s30


BANDAS = ['bio_hls_roy', 'bio_hls_raw', 'red', 'swir1', 'swir2']


def composto(geom, ano, mes, folga):
    ini = ee.Date.fromYMD(ano, mes, 1).advance(-folga, 'month')
    fim = ee.Date.fromYMD(ano, mes, 1).advance(1 + folga, 'month')
    l30, s30 = hls(geom, ini, fim)
    col = l30.merge(s30)
    return (col.select(BANDAS).mean()
            .addBands(col.select('um').count().rename('n_cenas'))
            .addBands(l30.select('um').count().rename('n_l30'))
            .addBands(s30.select('um').count().rename('n_s30')))


def extrai(ft):
    ft = ee.Feature(ft)
    g = ft.geometry()
    ano = ee.Number(ft.get('ano')).int()
    mes = ee.Number(ft.get('mes')).int()
    vazio = ee.Dictionary({b: None for b in BANDAS}).combine({'n_cenas': 0, 'n_l30': 0, 'n_s30': 0})
    r0 = composto(g, ano, mes, 0).reduceRegion(ee.Reducer.first(), g, 30)
    r1 = composto(g, ano, mes, 1).reduceRegion(ee.Reducer.first(), g, 30)
    nc0 = r0.get('n_cenas', 0)
    usa0 = ee.Number(ee.Algorithms.If(nc0, nc0, 0)).gt(0)
    r = ee.Dictionary(ee.Algorithms.If(usa0, vazio.combine(r0, True), vazio.combine(r1, True)))
    return ft.set(r).set({'janela': ee.Algorithms.If(usa0, 0, 1)})


cols = ['uid'] + BANDAS + ['n_cenas', 'n_l30', 'n_s30', 'janela']
partes = []
for i in range(0, len(P), 100):                      # lotes de 100 para não estourar o getInfo
    Q = P.iloc[i:i + 100]
    feats = [ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]),
                        {'uid': r.uid, 'ano': int(r.ano), 'mes': int(r.mes)}) for r in Q.itertuples()]
    res = [f['properties'] for f in ee.FeatureCollection(feats).map(extrai).getInfo()['features']]
    partes.append(pd.DataFrame(res).reindex(columns=cols))
    print('lote', i // 100 + 1, 'ok', flush=True)
X = P.merge(pd.concat(partes), on='uid', how='left')
nome = 'extracao_hls_' + a.pontos.replace('pontos_gee_', '')
X.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', nome), index=False, encoding='utf-8')
print('linhas', len(X), '| mês exato', int((X.janela == 0).sum()), '| sem cena', int(X.bio_hls_roy.isna().sum()))
