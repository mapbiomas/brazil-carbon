"""Para cada pixel-mês dos 86 (pontos_gee_86.csv): biomassa da Eliana (Landsat original, fiel) nos 12 meses do ANO da coleta.
Serve à razão sazonal do híbrido H1 (degrau 2 do PRE_REGISTRO). Saída: 01_dados/restrito/extracao_12meses_86.csv (formato longo).
"""
import os
import ee
import pandas as pd, sys
SUF = sys.argv[1] if len(sys.argv) > 1 else '86'   # ex.: cand -> pontos_gee_cand.csv

ee.Initialize(project='mapbiomas-brazil')
D = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(D, '..', '..')
P = pd.read_csv(os.path.join(RAIZ, '01_dados', 'restrito', f'pontos_gee_{SUF}.csv'))
P = P.drop_duplicates(['lat', 'lon', 'ano'])          # um pixel-ano basta

NOMES = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)
ITCPS = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)


def mascara(img):
    qa = img.select('QA_PIXEL'); m = qa.bitwiseAnd(1 << 1).eq(0)
    for b in (2, 3, 4): m = m.And(qa.bitwiseAnd(1 << b).eq(0))
    return img.updateMask(m)


def prep_tm(img):
    return mascara(img).select(['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7'], NOMES).multiply(0.0000275).add(-0.2).toFloat().copyProperties(img, ['system:time_start'])


def prep_oli(img):
    return (mascara(img).select(['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'], NOMES)
            .multiply(0.0000275).add(-0.2).subtract(ITCPS).divide(SLOPES).toFloat().copyProperties(img, ['system:time_start']))


def bio(img):
    return img.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                          {'red': img.select('red'), 'swir1': img.select('swir1'), 'swir2': img.select('swir2')}).rename('bio')


def ano_pixel(ft):
    ft = ee.Feature(ft); g = ft.geometry(); ano = ee.Number(ft.get('ano')).int()
    f = lambda i: ee.ImageCollection(i).filterBounds(g).filterDate(ee.Date.fromYMD(ano, 1, 1), ee.Date.fromYMD(ano.add(1), 1, 1)).filter(ee.Filter.lt('CLOUD_COVER', 40))
    col = (f('LANDSAT/LT05/C02/T1_L2').map(prep_tm).merge(f('LANDSAT/LE07/C02/T1_L2').map(prep_tm))
           .merge(f('LANDSAT/LC08/C02/T1_L2').map(prep_oli)).merge(f('LANDSAT/LC09/C02/T1_L2').map(prep_oli)))
    col = ee.ImageCollection(col.map(lambda im: bio(ee.Image(im)).copyProperties(im, ['system:time_start'])))
    def mes(m):
        m = ee.Number(m)
        c = col.filter(ee.Filter.calendarRange(m, m, 'month'))
        r = c.mean().addBands(c.count().rename('n')).reduceRegion(ee.Reducer.first(), g, 30)
        return ee.Feature(None, {'lat': ft.get('lat'), 'lon': ft.get('lon'), 'ano': ano, 'mes': m,
                                 'bio_eliana': r.get('bio', -9999), 'n_cenas': r.get('n', 0)})
    return ee.FeatureCollection(ee.List.sequence(1, 12).map(mes))


partes = []
for i in range(0, len(P), 20):
    Q = P.iloc[i:i + 20]
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]),
                                          {'lat': float(r.lat), 'lon': float(r.lon), 'ano': int(r.ano)}) for r in Q.itertuples()])
    res = fc.map(ano_pixel).flatten().getInfo()['features']
    partes.append(pd.DataFrame([f['properties'] for f in res])); print('lote', i // 20 + 1, flush=True)
X = pd.concat(partes)
X.loc[(X.bio_eliana == -9999) | (X.n_cenas.fillna(0) == 0), 'bio_eliana'] = float('nan')
X.to_csv(os.path.join(RAIZ, '01_dados', 'restrito', f'extracao_12meses_{SUF}.csv'), index=False)
print('linhas', len(X), '| pixel-ano', len(P), '| meses com cena', int(X.bio_eliana.notna().sum()))

