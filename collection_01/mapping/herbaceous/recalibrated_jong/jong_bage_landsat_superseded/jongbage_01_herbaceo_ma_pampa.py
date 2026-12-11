"""SUPERADO em 10/12/2026: a Eliana confirmou que usa a MÉDIA, e o usuário decidiu usar o HLS.
Ver `herbacias_recalibracao/herbaceas_eliana_recal/PLANO_V5_HERBACEAS.md`. Não exportar com este script.

Jong (Bagé) revisado: herbáceas da Mata Atlântica e do Pampa para a integração v1.

Receita: README atual de `herbaceas_geral.js` (Eliana Fonseca, UFRGS; doi 10.13140/RG.2.2.27192.30723),
versão de 10/12/2026.
- Landsat C2 L2 L5/L7/L8/L9; CLOUD_COVER < 80; QA_PIXEL bits 1-4 = 0; SR = DN * 0.0000275 - 0.2.
- OLI (L8/L9) -> ETM+ por Roy 2016 invertido; L5/L7 sem ajuste.
- biomassa = exp(5.8195 + 26.1616*red + 21.6240*swir1 - 48.9521*swir2), clamp(0, 4000) ligado,
  porque o README recomenda o clamp para uso operacional.
- Composição: MÁXIMO por pixel na estação de crescimento do bioma. Mata Atlântica: out a mar.
  Pampa: set a mar. O ano da banda é o ano em que a estação começa.

Diferenças em relação ao script, por regra da integração v1:
- fator de carbono 0,47 (o README usa 0,5);
- máscara: união 2013-2025 das classes 7/11/12/29/50/77/84 da Col. 11, a mesma do eq_3b_brasil.
  A integração escolhe a classe ano a ano. O README usa 7/11/12/50 do ano de início.
- limite dos biomas: IBGE 2026, o mesmo da integração;
- grade da Col. 11; saída em float32 e t C/ha. Nunca double.

Uso:
  py jongbage_01_herbaceo_ma_pampa.py --checar             compara com o v3 em 4 janelas (2020), sem exportar
  py jongbage_01_herbaceo_ma_pampa.py --enviar [--conta]   26 tasks (2 biomas x 13 anos) para _trabalho/
"""
import argparse
import ee

ap = argparse.ArgumentParser()
ap.add_argument('--checar', action='store_true')
ap.add_argument('--enviar', action='store_true')
ap.add_argument('--ano', type=int, default=2020)
a = ap.parse_args()
ee.Initialize(project='mapbiomas-brazil')

COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
PROJ = COL11.select(0).projection()
BIOMAS = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
V3 = ee.Image('projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v3/eliana_original_brasil')
TRAB = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/_trabalho/jongbage_v2'
ANOS = list(range(2013, 2026))
CLASSES = [7, 11, 12, 29, 50, 77, 84]
FC = 0.47
TETO = 4000
ESTACAO = {'Mata Atlântica': (10, 3), 'Pampa': (9, 3)}  # mês inicial, mês final (inclusive)

NOMES = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.8483, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)
ITCPS = ee.Image.constant([0.0003, 0.0088, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)


def nuvem(img):
    qa = img.select('QA_PIXEL')
    m = qa.bitwiseAnd(0b11110).eq(0)  # bits 1 nuvem dilatada, 2 cirrus, 3 nuvem, 4 sombra
    return img.updateMask(m)


def prep(bandas, oli):
    def f(img):
        r = nuvem(img).select(bandas, NOMES).multiply(0.0000275).add(-0.2)
        if oli:
            r = r.subtract(ITCPS).divide(SLOPES)
        bio = r.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                           {k: r.select(k) for k in ['red', 'swir1', 'swir2']}).clamp(0, TETO)
        return bio.rename('bio').toFloat()
    return f


def periodo(ano, bioma):
    mi, mf = ESTACAO[bioma]
    ini = ee.Date.fromYMD(ano, mi, 1)
    fim_ano = ano + 1 if mf < mi else ano
    fim = ee.Date.fromYMD(fim_ano, mf, 1).advance(1, 'month')
    return ini, fim


def mascara():
    ims = [COL11.select(f'classification_{y}').remap(CLASSES, [1] * len(CLASSES), 0) for y in ANOS]
    return ee.ImageCollection(ims).max().selfMask()


def carbono(ano, bioma, geom):
    ini, fim = periodo(ano, bioma)
    f = lambda c: ee.ImageCollection(c).filterBounds(geom).filterDate(ini, fim).filter(ee.Filter.lt('CLOUD_COVER', 80))
    tm = ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7']
    oli = ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']
    col = (f('LANDSAT/LT05/C02/T1_L2').map(prep(tm, False))
           .merge(f('LANDSAT/LE07/C02/T1_L2').map(prep(tm, False)))
           .merge(f('LANDSAT/LC08/C02/T1_L2').map(prep(oli, True)))
           .merge(f('LANDSAT/LC09/C02/T1_L2').map(prep(oli, True))))
    lim = ee.Image(0).paint(BIOMAS.filter(ee.Filter.eq('NM_BIOMA', bioma)), 1).eq(1)
    c = col.max().multiply(FC).divide(1000)  # t C/ha
    return c.updateMask(mascara()).updateMask(lim).rename(f'b{ano}').toFloat()


if a.checar:
    Y = a.ano
    col = COL11.select(f'classification_{Y}')
    jan = [('Mata Atlântica', 'Campos Gerais PR', (-50.0, -25.2)), ('Mata Atlântica', 'Mantiqueira', (-44.7, -22.4)),
           ('Pampa', 'Campanha', (-55.0, -30.8)), ('Pampa', 'Taim/Lagoa dos Patos', (-52.4, -32.4))]
    red = ee.Reducer.mean().combine(ee.Reducer.percentile([50, 95]), sharedInputs=True).combine(ee.Reducer.count(), sharedInputs=True)
    for bioma, nome, (x, y) in jan:
        g = ee.Geometry.Rectangle([x - 0.15, y - 0.15, x + 0.15, y + 0.15])
        herb = col.remap([7, 11, 12, 50], [1] * 4, 0).eq(1)
        img = ee.Image.cat(carbono(Y, bioma, g).rename('novo'), V3.select(f'b{Y}').rename('v3')).updateMask(herb)
        r = img.reduceRegion(red, g, 30, maxPixels=1e9, tileScale=4).getInfo()
        n, v = r.get('novo_mean'), r.get('v3_mean')
        print(f"{bioma:15} {nome:22} n={r.get('novo_count')}  novo: média {n:.2f} p50 {r.get('novo_p50'):.2f} p95 {r.get('novo_p95'):.2f}"
              f"  |  v3: média {v:.2f} p50 {r.get('v3_p50'):.2f} p95 {r.get('v3_p95'):.2f}  |  razão médias {n / v:.2f}")

if a.enviar:
    for bioma in ESTACAO:
        geom = BIOMAS.filter(ee.Filter.eq('NM_BIOMA', bioma)).geometry()
        sig = 'MA' if bioma == 'Mata Atlântica' else 'PAMPA'
        for y in ANOS:
            ini, fim = periodo(y, bioma)
            img = carbono(y, bioma, geom).set({'bioma': bioma, 'ano': y, 'data_ini': ini.format('YYYY-MM-dd'),
                                               'data_fim': fim.format('YYYY-MM-dd'), 'fator_C': FC, 'teto_kg_ha': TETO,
                                               'reducer': 'max', 'unidade': 't C/ha', 'versao': 'jongbage_v2',
                                               'receita': 'README herbaceas_geral.js (Eliana Fonseca) 10/12/2026'})
            nome = f'jongbage_v2_{sig}_{y}'
            t = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_CARBONO_{nome}', assetId=f'{TRAB}/{nome}',
                                              region=geom.bounds(), crs=PROJ.getInfo()['crs'],
                                              crsTransform=PROJ.getInfo()['transform'], maxPixels=1e13,
                                              pyramidingPolicy={'.default': 'mean'})
            t.start()
            print('enviada', nome, t.id)
