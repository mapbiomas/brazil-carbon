"""Validação das florestas e savanas para a guia Florestas do explorador (pedido do usuário 11/12).

Refaz a validação com o integrado v1 (base bruta agora; _ft02 quando existir) e acrescenta a
decomposição de Pontius (erro de quantidade × alocação). Sem IFN+EBA e sem v0_2_pre.

Duas extrações (tabelas no Earth Engine, via mbsa, lote WS_IPAM_CARBONO_validacao_florestas_v1, prioridade 100):
  ifn   subparcelas do IFN (polígonos), média de cada produto no ano da medição (ano mais próximo disponível),
        lida a 10 m (média ponderada pela área do pixel nativo) + fração de floresta/savana da Col. 11.
  gedi  pixels de 100 m com GEDI L4A (2020–2022, qualidade boa), ≥60% floresta/savana na Col. 11 no ano e em 2016,
        até 1.500 por bioma e ano; produtos agregados para 100 m.
As tabelas NÃO levam coordenadas: só ids de células (~55, ~110 e ~150 km) para mapas agregados e blocos espaciais.

Uso:
  python integ_23_validacao_florestas.py --teste              # contagens rápidas, sem exportar
  python integ_23_validacao_florestas.py --enviar [--etapa base|ft02]
  python integ_23_validacao_florestas.py --baixar [--etapa ...]   # baixa as tabelas prontas para CSV local
  python integ_23_validacao_florestas.py --metricas [--etapa ...] # métricas, figuras e CSV agregado
"""
import os, sys, json, math
import ee
ee.Initialize(project='mapbiomas-brazil')
import integ_01_beta_v1_0 as I1
import integ_12_preliminar_2013_2025 as M

R = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
REF = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/'
PFA = R + 'public_final_assets/'
INTEG = {'base': PFA + 'integrado/carbono_agb_integrado_beta_v1_0',
         'ft02': PFA + 'integrado/carbono_agb_integrado_beta_v1_0_ft02'}
DEST = PFA + '_trabalho/estatisticas_explorador_fontes/'   # pasta já liberada para o pool da mbsa
LOTE = 'WS_IPAM_CARBONO_validacao_florestas_v1'
PRIORIDADE = 100
NEUTRO = ee.Geometry.Point([0, 0])   # export p/ asset não aceita geometria nula; ponto neutro, sem coordenada real
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', 'figuras', 'validacao_florestas')
RESTRITO = os.path.join(AQUI, '..', 'figuras', '_dados', 'validacao_florestas_restrito')  # nunca publicar

IFN_SUB = R + 'IFN_dataset/ifn_subunidades_cruz_malta_v3_1'
COL11 = I1.COL11
FL, SAV = [3, 5, 6, 49], [4]
ANOS_V1 = list(range(2013, 2026))

# produto: (asset, padrão da banda ou None p/ estático, anos disponíveis)
PROD = {
    'gt_amazonia': (I1.FLORESTA['Amazônia'][0], I1.FLORESTA['Amazônia'][1], ANOS_V1),
    'gt_cerrado': (I1.FLORESTA['Cerrado'][0], I1.FLORESTA['Cerrado'][1], ANOS_V1),
    'gt_caatinga': (I1.FLORESTA['Caatinga'][0], I1.FLORESTA['Caatinga'][1], ANOS_V1),
    'gt_mata_atlantica': (I1.FLORESTA['Mata Atlântica'][0], I1.FLORESTA['Mata Atlântica'][1], ANOS_V1),
    'gt_pampa': (I1.FLORESTA['Pampa'][0], I1.FLORESTA['Pampa'][1], ANOS_V1),
    'bap_florestal': (I1.BAP_FL[0], I1.BAP_FL[1], ANOS_V1),
    'esa_v6': (REF + 'ESA_CCI_V6/esa_cci_carbono_tCha', 'carbono_agb_{y}', [2010, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]),
    'avitabile': (REF + 'AVITABILE_2016/avitabile_carbono_tCha', 'carbono_agb', None),
    'zimbres': (REF + 'ZIMBRES_2021/zimbres_carbono_tCha', 'carbono_agb', None),
    'ometto': (REF + 'OMETTO_2023/ometto_carbono_tCha', 'carbono_agb', None),
    'ifn_cerrado_v1': (REF + 'IFN_CERRADO_V1/ifn_cerrado_carbono_tCha', 'carbono_agb_{y}', ANOS_V1),
    'qcn_4cn': ('projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/qcn_brazil_historical_biomass_carbon_v1', 'AGB', None),
}


def ano_mais_proximo(y, anos):
    return min(anos, key=lambda a: (abs(a - y), -a))


def img_produto(nome, y):
    a, pad, anos = PROD[nome]
    b = pad if anos is None else pad.format(y=ano_mais_proximo(y, anos))
    return ee.Image(a).select([b], [nome]).toFloat()


def img_integ(etapa, y):
    return ee.Image(INTEG[etapa]).select([f'agb_{ano_mais_proximo(y, ANOS_V1)}'], ['integrado']).toFloat()


def pilha(etapa, y):
    c = COL11.select(f'classification_{min(max(y, 1985), 2025)}')
    im = img_integ(etapa, y)
    for n in PROD:
        im = im.addBands(img_produto(n, y))
    return im.addBands(c.remap(FL, [1] * len(FL), 0).rename('frac_fl')) \
             .addBands(c.remap(SAV, [1], 0).rename('frac_sav'))


def celulas(f):
    c = f.geometry().centroid(1).coordinates()
    lon, lat = ee.Number(c.get(0)), ee.Number(c.get(1))
    def cid(t):
        return lon.divide(t).floor().multiply(1000).add(lat.divide(t).floor().add(500))
    return f.set('cel55', cid(0.5)).set('cel110', cid(1.0)).set('bloco150', cid(1.35))


def tabela_ifn(etapa):
    sub = ee.FeatureCollection(IFN_SUB).filter(ee.Filter.notNull(['ano', 'agb_Mgha']))
    anos = sorted(sub.aggregate_array('ano').distinct().getInfo())
    partes = []
    for y in anos:
        s = sub.filter(ee.Filter.eq('ano', y)).map(celulas) \
               .select(['ua', 'id_sub', 'ano', 'bioma', 'agb_Mgha', 'cel55', 'cel110', 'bloco150'])
        partes.append(pilha(etapa, int(y)).reduceRegions(s, ee.Reducer.mean(), scale=10, tileScale=4))
    return ee.FeatureCollection(partes).flatten().map(lambda f: f.setGeometry(NEUTRO))


def gedi_ano(y):
    c = ee.ImageCollection('LARSE/GEDI/GEDI04_A_002_MONTHLY').filterDate(f'{y}-01-01', f'{y + 1}-01-01')
    pr = ee.Projection('EPSG:4326').atScale(25)
    g = c.map(lambda i: i.select('agbd').updateMask(i.select('l4_quality_flag').eq(1).And(i.select('degrade_flag').eq(0))))
    return g.mean().multiply(0.47).rename('gedi').setDefaultProjection(pr)   # biomassa → carbono (t C/ha)


PROJ100 = ee.Projection('EPSG:4326').atScale(100)


def a100(im, red=None):
    """Agrega para a grade de 100 m pela média (cada banda na sua projeção nativa)."""
    return im.reduceResolution(red or ee.Reducer.mean(), maxPixels=1024).reproject(PROJ100)


def pilha_gedi(etapa, y):
    c = COL11.select(f'classification_{min(max(y, 1985), 2025)}')
    bandas = [a100(img_integ(etapa, y))] + [a100(img_produto(n, y)) for n in PROD]
    bandas += [a100(c.remap(FL, [1] * len(FL), 0).rename('frac_fl')), a100(c.remap(SAV, [1], 0).rename('frac_sav'))]
    nat = a100(c.remap(FL + SAV, [1] * 5, 0).multiply(COL11.select('classification_2016').remap(FL + SAV, [1] * 5, 0)))
    g = a100(gedi_ano(y), ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True))
    bio = M.BIO.rename('bioma_cod').reproject(PROJ100)
    m = nat.gte(0.6).And(g.select('gedi_count').gt(0.5)).And(bio.gt(0))
    return ee.Image.cat(bandas + [g.select(['gedi_mean', 'gedi_count'], ['gedi', 'gedi_n']), bio]).updateMask(m)


def tabela_gedi(etapa):
    partes = []
    for y in (2020, 2021, 2022):
        s = pilha_gedi(etapa, y).stratifiedSample(numPoints=1500, classBand='bioma_cod', region=ee.FeatureCollection(M.BIO_ASSET).geometry().bounds(),
                                                  scale=100, seed=y, geometries=True, tileScale=8, dropNulls=False)
        partes.append(s.map(lambda f, y=y: celulas(f).set('ano', y).setGeometry(NEUTRO)))
    return ee.FeatureCollection(partes).flatten()


def enviar(etapa, so=('ifn', 'gedi')):
    import mbsa
    from mbsa.errors import NotFound
    sa = mbsa.Client()
    try:
        lote = sa.get_batch(name=LOTE)
    except NotFound:
        lote = sa.batch(LOTE, tags=['ipam', 'carbono', 'validacao'])
    for nome in so:
        fc = tabela_ifn(etapa) if nome == 'ifn' else tabela_gedi(etapa)
        aid = DEST + f'valid_florestas_{nome}_{etapa}'
        desc = f'WS_IPAM_CARBONO_valid_florestas_{nome}_{etapa}'
        t = ee.batch.Export.table.toAsset(collection=fc, description=desc, assetId=aid)
        h = sa.submit(t, batch=lote, priority=PRIORIDADE)
        print('ENVIADA', desc, getattr(h, 'id', h), flush=True)


def baixar(etapa, so=('ifn', 'gedi')):
    import pandas as pd
    os.makedirs(RESTRITO, exist_ok=True)
    for nome in so:
        fc = ee.FeatureCollection(DEST + f'valid_florestas_{nome}_{etapa}')
        n = fc.size().getInfo()
        lin = []
        for i in range(0, n, 4000):
            lin += [f['properties'] for f in fc.toList(4000, i).getInfo()]
        pd.DataFrame(lin).to_csv(os.path.join(RESTRITO, f'{nome}_{etapa}.csv'), index=False)
        print(nome, n, 'linhas', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    etapa = a[a.index('--etapa') + 1] if '--etapa' in a else 'base'
    if '--teste' in a:
        sub = ee.FeatureCollection(IFN_SUB).filter(ee.Filter.eq('ano', 2017)).limit(20).map(celulas)
        r = pilha(etapa, 2017).reduceRegions(sub, ee.Reducer.mean(), scale=10).limit(3).getInfo()
        for f in r['features']:
            print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in f['properties'].items()
                   if k not in ('lat_cent', 'lon_cent', 'lat_pc', 'lon_pc')})
        reg = ee.Geometry.Rectangle([-47.95, -15.75, -47.85, -15.65])   # DF (recorte pequeno)
        s = pilha_gedi(etapa, 2021).sample(reg, scale=100, numPixels=2000, seed=1, tileScale=8, dropNulls=False).limit(3).getInfo()
        for f in s['features']:
            print({k: round(v, 2) if isinstance(v, float) else v for k, v in f['properties'].items()})
    elif '--enviar' in a:
        enviar(etapa, a[a.index('--so') + 1].split(',') if '--so' in a else ('ifn', 'gedi'))
    elif '--baixar' in a:
        baixar(etapa, a[a.index('--so') + 1].split(',') if '--so' in a else ('ifn', 'gedi'))
