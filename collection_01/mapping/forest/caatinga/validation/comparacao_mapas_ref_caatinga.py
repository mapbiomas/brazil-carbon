#!/usr/bin/env python3
"""
comparacao_mapas_ref_caatinga.py
================================
Versao Python, para a CAATINGA, do comparacao_mapas_ref_MA.js (GT Carbono).
Objetivo principal: medir o erro e o vies do carbono dos mapas (Colecao 1 Beta
e mapas de referencia) contra o AGB das parcelas do IFN.

PARTE B (padrao) - IFN: ponto central de cada parcela (media dos centros das
  subunidades, campos lon_cent/lat_cent), carbono da parcela = media do
  agb_Mgha das subunidades x 0,47. Extrai no ponto (pixel de 30 m):
  Colecao 1 Beta de todos os anos (2013-2025), os mapas de referencia
  escolhidos no menu (REF_SPEC: ESA CCI v6 por ano, CTrees 2020, Avitabile, Spawn, 4CN
  retificada e original, Ferreira, Baccini, Saatchi, 3CN; Ometto e Zimbres so
  se pedir, porque sao da Amazonia e do Cerrado), a classe da Colecao 11 nos anos usados e se o ponto cai na area comum.
  Metricas por mapa (todas as parcelas, sem casar ano, AGB IFN de 2018 em
  todos os anos): n, medias, vies, RMSE (e em %), R2 1:1 (1 - SQres/SQtot),
  r2 de Pearson, inclinacao e intercepto (mapa = a + b * IFN).
  Recortes: 'todas' e 'nativa' (ponto em vegetacao nativa no ano do mapa).
  Lado (novo em relacao ao JS): split train/test da coleta IFN, por UA
  (collect_covars_IFN_anual.carregar_split / lado_por_ua): todos, train, test,
  fora. As parcelas train entraram no treino, entao as metricas honestas sao
  as do 'test'. Mapas grossos (ESA 100 m, Spawn ~300 m, Saatchi 1 km, 4CN) comparam a
  parcela com a media de uma area maior.
  Calculo: amostra no GEE (getInfo em lotes) e metricas locais com numpy, em
  vez das tarefas de Drive do JS.

PARTE A (opcional) - estoques na vegetacao nativa, um par por mapa de
  referencia: C1 Beta no ano do mapa (limitado a 2013-2025) x mapa, nativa
  nos dois anos (ex.: C1 Beta 2013 x Spawn 2010, nativa em 2010 e 2013).
  Mascara = area comum (todos os mapas que cobrem o bioma tem valor) e
  vegetacao nativa na Colecao 11 nos anos do par.
  [1] estimativa a 1 km no console + links PNG; [2] idem + tarefas a 30 m no
  Drive (uma por par, como no JS).

Diferencas para a MA:
  - mascara do bioma = classe 2 no raster biome_2025_buf5k_10m (perguntado);
  - caixa da Caatinga;
  - 4CN nacional (retificada e original, banda AGB) no lugar da QCN da MA;
  - Baccini, Saatchi e 3CN (banda b1): confira a unidade (fator em REF_SPEC;
    Baccini supoe biomassa e multiplica por 0,47);
  - mapa de referencia sem asset acessivel fica fora (aviso);
  - mapa que cobre menos de COBERTURA_MIN do bioma nao entra na area comum
    (senao a area comum fica vazia, ex.: mapa feito so para a MA).

Saidas (Florestas/validation/area/dados/ifn_vs_mapas/):
  <nome>_ifn_pontos.csv     1 linha por parcela (valores IFN: NAO publicar)
  <nome>_ifn_metricas.csv   mapa x recorte x lado
  <nome>_estoques_1km.csv   parte A, estimativa a 1 km
CSV com sep ';' e decimal ',' (como os outros de dados/).

Uso (de dentro de Florestas/validation/area/):
  python comparacao_mapas_ref_caatinga.py      # ENTER = default
"""

import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
_FLOR = os.path.abspath(os.path.join(_HERE, '..', '..'))
for _p in (os.path.join(_FLOR, 'coleta'), os.path.join(_FLOR, 'coleta', 'IFN')):
    if _p not in sys.path:
        sys.path.append(_p)

import ee  # noqa: E402

try:
    # A importacao dispara ee.Initialize(project='mapbiomas-brazil').
    import collect_covars_IFN_anual as CI  # noqa: E402
except Exception as _e:  # noqa: BLE001
    CI = None
    print(f'[aviso] nao importou collect_covars_IFN_anual ({_e}); sem split train/test')
    ee.Initialize(project='mapbiomas-brazil')

# ---------------------------------------------------------------------------
# Parametros
# ---------------------------------------------------------------------------
PARAM = {
    'biomas': 'projects/mapbiomas-workspace/AUXILIAR/biome_2025_buf5k_10m',
    'classe_bioma': 2,                              # 2 = Caatinga (confira no menu)
    'caixa': [-45.5, -17.0, -34.7, -2.5],
    'mapbiomas': 'projects/mapbiomas-public/assets/brazil/lulc/collection11/'
                 'mapbiomas_brazil_collection11_coverage_v3',
    'classes_floresta': [3, 4, 5, 49],
    'classes_herb': [11, 12, 29, 32, 50, 84],       # 32 apicum, 84 marisma (beta)

    'c1': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/'
          'mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1',
    'prefixo_c1': 'aboveground_biomass_carbon_',
    'anos_c1': list(range(2013, 2026)),

    'ifn_subunidades': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/IFN_dataset/'
                       'ifn_subunidades_cruz_malta_v3_1',
    'campo_agb': 'agb_Mgha',
    'campo_bioma': 'bioma',
    'bioma_ifn': 'Caatinga',
    'bioma_split': 'CAATINGA',
    'fator_c': 0.47,
    'nodata': -999,

    'largura_mapa': 900,
    'vmax': 30,                                     # Caatinga: escala menor que a da MA (50)
    'paleta': ['#ffffe5', '#f7fcb9', '#d9f0a3', '#addd8e', '#78c679',
               '#41ab5d', '#238443', '#006837', '#004529'],
    'cor_fora': 'd9d9d9',
    'tile_scale': 16,
    'pasta_drive': 'GT_Carbono',
    'nome': 'comparacao_referencias_nativa_ifn_CAATINGA',
}
COBERTURA_MIN = 0.9          # fracao do bioma com valor para o mapa entrar na area comum
LOTE = 300                   # parcelas por getInfo na parte B
N_THREADS = 4
SAIDA = os.path.join(_HERE, 'dados', 'ifn_vs_mapas')

REF_BASE = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/CARBONO/'
REF_ORIG = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/'
ANOS_ESA = [2007, 2010] + list(range(2015, 2023))   # bandas carbono_agb_<ano> do ESA CCI v6
# Mapas de referencia (todos com leitura publica). Tudo vira t C/ha:
#   fator = multiplicador do valor do asset; ano_nat = ano da vegetacao nativa
#   da Colecao 11 que vale para o mapa (recorte 'nativa' e par da parte A).
#   esacci_<ano> e criado no menu, um por ano pedido.
REF_SPEC = {
    # usados no explorador (carbono acima do solo, t C/ha)
    'avitabile': {'rotulo': 'Avitabile et al. 2016', 'ano_nat': 2010,
                  'ids': [REF_BASE + 'AVITABILE_2016/avitabile_carbono_tCha'], 'banda': 'carbono_agb'},
    'spawn': {'rotulo': 'Spawn et al. 2020 (2010)', 'ano_nat': 2010,
              'ids': [REF_BASE + 'SPAWN_2020/spawn2020_carbono_agb_2010'], 'banda': 'carbono_agb'},
    'qcn_ret': {'rotulo': '4CN retificada (veg. pretérita)', 'ano_nat': 2020,
                'ids': [REF_ORIG + 'QCN_4A_COMUNICACAO/qcn_brazil_historical_biomass_carbon_qcn_rect_v1'],
                'banda': 'AGB'},
    'qcn_orig': {'rotulo': '4CN original (veg. pretérita)', 'ano_nat': 2020,
                 'ids': [REF_ORIG + 'QCN_4A_COMUNICACAO/qcn_brazil_historical_biomass_carbon_v1'],
                 'banda': 'AGB'},
    'ometto': {'rotulo': 'Ometto et al. 2023 (Amazônia)', 'ano_nat': 2020,
               'ids': [REF_BASE + 'OMETTO_2023/ometto_carbono_tCha'], 'banda': 'carbono_agb'},
    'zimbres': {'rotulo': 'Zimbres et al. 2021 (Cerrado)', 'ano_nat': 2018,
                'ids': [REF_BASE + 'ZIMBRES_2021/zimbres_carbono_tCha'], 'banda': 'carbono_agb'},
    # Ferreira et al. 2026 (AGDC 30 m, 2024): inteiro x 10, no-data 65535
    'ferreira': {'rotulo': 'Ferreira et al. 2026 (2024)', 'ano_nat': 2024,
                 'ids': [REF_BASE + 'MATHEUS_2026/AGDCnoMask_30m'], 'ano_banda': 2024,
                 'fator': 0.1, 'nodata': 65535},
    # CTrees global AGB 100 m (awesome-gee-community-catalog): colecao anual de
    # biomassa (Mg/ha x 10, ver fator). Usa a imagem do ano 'ano_img'.
    # Confira no console os anos e a banda que o script imprime.
    'ctrees': {'rotulo': 'CTrees (2020)', 'ano_nat': 2020, 'ano_img': 2020, 'ano_banda': 2020,
               'ids': ['projects/sat-io/open-datasets/CTREES-GLOBAL-AGB-100M'],
               # asset em INTEIRO = biomassa (Mg/ha) x 10 -> x 0,1 x 0,47 = t C/ha.
               # Com 0,47 so, a media nas parcelas dava ~140 t C/ha (10x o ESA);
               # com 0,047 a pastagem fica ~5 t C/ha, como no carbono_ano_a_ano
               'fator': 0.047},
    # originais fora do explorador, banda b1: CONFIRA A UNIDADE (fator) antes de usar
    'baccini': {'rotulo': 'Baccini et al. 2012', 'ano_nat': 2008,
                'ids': [REF_ORIG + 'BACCINI_2012/Z_baccini_30_agb'], 'banda': 'b1',
                'fator': 0.47},            # supondo biomassa (Mg/ha) -> carbono
    'saatchi': {'rotulo': 'Saatchi et al. 2011 (1 km)', 'ano_nat': 2000,
                'ids': [REF_ORIG + 'SAATCHI_2011/Saatchi_2011_america_carbon_1km'], 'banda': 'b1'},
    'tcn': {'rotulo': '3CN (veg. pretérita)', 'ano_nat': 2020,
            'ids': [REF_ORIG + 'TCN_3A_COMUNICACAO/TCN_AGC_comAgua_wgs84'], 'banda': 'b1'},
}
# Ometto (Amazonia) e Zimbres (Cerrado) quase nao cobrem a Caatinga: fora do padrao.
REFS_PADRAO = 'esacci,ctrees,avitabile,spawn,qcn_ret,qcn_orig,ferreira,baccini,saatchi,tcn'
ESA_PADRAO = '2010,2020'
REFS_USO = {}                # preenchido no menu


def spec_esa(ano):
    return {'rotulo': f'ESA CCI v6 ({ano})', 'ano_nat': ano,
            'ids': [REF_BASE + 'ESA_CCI_V6/esa_cci_carbono_tCha'], 'banda': f'carbono_agb_{ano}'}


def par_de(chave, spec):
    """Par da parte A: C1 Beta no ano do mapa (limitado a 2013-2025), nativa nos dois anos."""
    a = spec['ano_nat']
    ano_c1 = min(max(a, PARAM['anos_c1'][0]), PARAM['anos_c1'][-1])
    return {'ref': chave, 'ano_c1': ano_c1, 'anos_nat': sorted({a, ano_c1})}


GRUPOS_A = ['tot', 'flo', 'herb']
COLS_A = ['par', 'referencia', 'ano_c1', 'anos_nativa'] + [
    f'{v}_{g}' for g in GRUPOS_A for v in
    ['area_Mha', 'estoque_GtC_c1', 'estoque_GtC_ref', 'media_tC_ha_c1', 'media_tC_ha_ref', 'dif_ref_pct']]


def perguntar(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or str(padrao)


def salvar_csv(df, nome):
    os.makedirs(SAIDA, exist_ok=True)
    path = os.path.join(SAIDA, nome)
    df.to_csv(path, sep=';', decimal=',', index=False, encoding='utf-8-sig')
    print(f'  -> {path}')
    return path


# ---------------------------------------------------------------------------
# Mapas
# ---------------------------------------------------------------------------
def _info_asset(aid):
    try:
        return ee.data.getAsset(aid)
    except Exception:  # noqa: BLE001 - inexistente ou sem acesso
        return None


def imagem_da_colecao(chave, aid, ano):
    """Mosaico da colecao; com ano, so as imagens daquele ano (data ou nome com o ano)."""
    col = ee.ImageCollection(aid)
    if ano is None:
        return col.mosaic()
    por_data = col.filterDate(f'{ano}-01-01', f'{ano + 1}-01-01')
    por_nome = col.filter(ee.Filter.stringContains('system:index', str(ano)))
    n = ee.Dictionary({'data': por_data.size(), 'nome': por_nome.size(),
                       'ids': col.aggregate_array('system:index').slice(0, 40)}).getInfo()
    print(f'  {chave}: colecao com imagens {n["ids"]}')
    if n['data']:
        print(f'  {chave}: {n["data"]} imagem(ns) com data em {ano}')
        return por_data.mosaic()
    if n['nome']:
        print(f'  {chave}: {n["nome"]} imagem(ns) com {ano} no nome')
        return por_nome.mosaic()
    print(f'  [aviso] {chave}: nenhuma imagem de {ano} em {aid}')
    return None


def carrega_ref(chave, spec):
    """ee.Image (1 banda, t C/ha, float) do 1o asset acessivel; None se nenhum."""
    ids = spec['ids']
    for aid in ids:
        info = _info_asset(aid)
        if not info:
            continue
        tipo = str(info.get('type', '')).upper().replace('_', '')
        if tipo == 'IMAGECOLLECTION':
            img = imagem_da_colecao(chave, aid, spec.get('ano_img'))
            if img is None:
                continue
        else:
            img = ee.Image(aid)
        bandas = img.bandNames().getInfo()
        b = spec.get('banda')
        if b not in bandas:
            cands = [x for x in bandas if str(spec.get('ano_banda', '')) in x] if spec.get('ano_banda') else []
            b = (cands or bandas)[0]
        img = img.select(b)
        if spec.get('nodata') is not None:
            img = img.updateMask(img.neq(spec['nodata']))
        if spec.get('fator', 1) != 1:
            img = img.multiply(spec['fator'])
        # -Infinity / NaN (no-data de alguns originais, ex.: 3CN) viram mascara;
        # NaN falha em qualquer comparacao, entao abs < 1e30 tira os dois
        img = img.updateMask(img.abs().lt(1e30))
        print(f'  {chave}: {aid.split("/")[-1]} [{b}]')
        return img.toFloat()
    print(f'  [aviso] {chave}: nenhum asset acessivel em {ids}; fica fora')
    return None


def tem_valor(img):
    return img.mask().reduce(ee.Reducer.min()).gt(0).unmask(0, False)


class Base:
    """Mascara do bioma, Colecao 11, C1 Beta, referencias e area comum."""

    def __init__(self, classe_bioma):
        self.caixa = ee.Geometry.Rectangle(PARAM['caixa'], None, False)
        self.bio = ee.Image(PARAM['biomas']).select(0).eq(classe_bioma).selfMask()
        self.area = ee.Image.pixelArea().divide(1e4)          # ha
        self.mb = ee.Image(PARAM['mapbiomas'])
        self.proj30 = self.mb.projection().getInfo()
        anos = [int(b.replace('classification_', '')) for b in self.mb.bandNames().getInfo()]
        self.ultimo_mb = max(anos)
        self.nativas = PARAM['classes_floresta'] + PARAM['classes_herb']
        self.c1_img = ee.Image(PARAM['c1'])
        print(f'Ultimo ano da Colecao 11: {self.ultimo_mb}')

        print('Mapas de referencia:')
        self.refs = {}
        for k, spec in REFS_USO.items():
            img = carrega_ref(k, spec)
            if img is not None:
                self.refs[k] = dict(spec, img=img)

        cob = self.cobertura()
        print(f'Fracao do bioma com valor (5 km), minimo {COBERTURA_MIN} para entrar na area comum:')
        self.na_comum = []
        for k, f in cob.items():
            ok = f is not None and f >= COBERTURA_MIN
            print(f'  {k:10s} {f if f is None else round(f, 3)}  {"entra" if ok else "FORA da area comum"}')
            if ok and k != 'c1':
                self.na_comum.append(k)
        comum = tem_valor(self.c1(2020))
        for k in self.na_comum:
            comum = comum.And(tem_valor(self.refs[k]['img']))
        self.comum = comum.updateMask(self.bio).rename('comum')

    def c1(self, ano):
        return self.c1_img.select(PARAM['prefixo_c1'] + str(ano)).toFloat()

    def ano_mb(self, a):
        return min(a, self.ultimo_mb)            # Colecao 11 sem o ano -> ultimo disponivel

    def em_classes(self, ano, classes):
        return self.mb.select(f'classification_{self.ano_mb(ano)}').remap(classes, [1] * len(classes), 0)

    def nativa(self, anos):
        img = ee.Image(1)
        for a in anos:
            img = img.And(self.em_classes(a, self.nativas))
        return img

    def cobertura(self):
        mapas = {'c1': self.c1(2020)}
        mapas.update({k: r['img'] for k, r in self.refs.items()})
        img = ee.Image.cat([tem_valor(m).rename(k) for k, m in mapas.items()]).updateMask(self.bio)
        try:
            return img.reduceRegion(reducer=ee.Reducer.mean(), geometry=self.caixa,
                                    scale=5000, maxPixels=1e10).getInfo()
        except ee.EEException as e:
            print(f'  [aviso] cobertura nao calculada ({e}); todos entram na area comum')
            return {k: 1.0 for k in mapas}

    def histograma_classes(self, ano=2020):
        h = (self.mb.select(f'classification_{ano}').updateMask(self.bio)
             .reduceRegion(reducer=ee.Reducer.frequencyHistogram(), geometry=self.caixa,
                           scale=2000, maxPixels=1e9).getInfo())
        print(f'Classes da Colecao 11 no bioma em {ano} (pixels a 2 km):')
        for k, v in sorted(next(iter(h.values())).items(), key=lambda x: -x[1]):
            marca = 'nativa' if int(k) in self.nativas else ''
            print(f'  {k:>3s} {int(v):8d} {marca}')


# ---------------------------------------------------------------------------
# PARTE A - estoques na vegetacao nativa, por par
# ---------------------------------------------------------------------------
def estat_par(B, p, grade):
    ref = B.refs[p['ref']]
    nat = B.comum.And(B.nativa(p['anos_nat'])).selfMask()
    flo = nat.updateMask(B.em_classes(p['ano_c1'], PARAM['classes_floresta']))
    m_c1 = B.c1(p['ano_c1']).multiply(B.area)
    m_ref = ref['img'].multiply(B.area)
    img = ee.Image.cat([
        B.area.updateMask(nat).rename('a_tot'), B.area.updateMask(flo).rename('a_flo'),
        m_c1.updateMask(nat).rename('c_tot'), m_c1.updateMask(flo).rename('c_flo'),
        m_ref.updateMask(nat).rename('r_tot'), m_ref.updateMask(flo).rename('r_flo')])
    r = ee.Dictionary(img.reduceRegion(reducer=ee.Reducer.sum(), geometry=B.caixa, maxPixels=1e13,
                                       tileScale=PARAM['tile_scale'], **grade))

    def n(b):
        return ee.Number(r.get(b))
    a = {'tot': n('a_tot'), 'flo': n('a_flo')}
    c = {'tot': n('c_tot'), 'flo': n('c_flo')}
    f = {'tot': n('r_tot'), 'flo': n('r_flo')}
    for d in (a, c, f):
        d['herb'] = d['tot'].subtract(d['flo'])
    out = ee.Dictionary({'par': f'C1Beta_{p["ano_c1"]}x{p["ref"]}', 'referencia': ref['rotulo'],
                         'ano_c1': p['ano_c1'], 'anos_nativa': '+'.join(map(str, p['anos_nat']))})
    for g in GRUPOS_A:
        out = out.combine(ee.Dictionary.fromLists(
            [f'area_Mha_{g}', f'estoque_GtC_c1_{g}', f'estoque_GtC_ref_{g}',
             f'media_tC_ha_c1_{g}', f'media_tC_ha_ref_{g}', f'dif_ref_pct_{g}'],
            [a[g].divide(1e6), c[g].divide(1e9), f[g].divide(1e9), c[g].divide(a[g]),
             f[g].divide(a[g]), f[g].subtract(c[g]).divide(c[g]).multiply(100)]))
    return out


def links_png(B):
    vis = {'min': 0, 'max': PARAM['vmax'], 'palette': PARAM['paleta']}
    nat2020 = B.comum.And(B.nativa([2020])).selfMask()
    fundo = ee.Image(1).updateMask(B.bio).visualize(palette=[PARAM['cor_fora']])
    thumb = {'dimensions': PARAM['largura_mapa'], 'region': B.caixa, 'crs': 'EPSG:4326', 'format': 'png'}
    mapas = [('Colecao 1 Beta (2020)', B.c1(2020))] + [(r['rotulo'], r['img']) for r in B.refs.values()]
    print('\nPNGs - nativa 2020 na area comum (cinza = resto do bioma):')
    for rot, img in mapas:
        v = ee.ImageCollection([fundo, img.updateMask(nat2020).visualize(**vis)]).mosaic()
        print(f'  {rot}: {v.getThumbURL(thumb)}')
    masc = ee.ImageCollection([fundo, nat2020.visualize(palette=['1f8d49'])]).mosaic()
    print(f'  Mascara (verde = nativa na area comum): {masc.getThumbURL(thumb)}')
    barra = ee.Image.pixelLonLat().select('longitude').multiply(PARAM['vmax'] / 10).visualize(**vis)
    print(f'  Barra de cores (0 a >{PARAM["vmax"]} t C/ha): '
          + barra.getThumbURL({'dimensions': '600x30', 'crs': 'EPSG:4326', 'format': 'png',
                               'region': ee.Geometry.Rectangle([0, 0, 10, 0.5], None, False)}))


def parte_a(B, exportar):
    pares = [par_de(k, r) for k, r in B.refs.items()]
    if not pares:
        print('[parte A] nenhum mapa de referencia disponivel')
        return
    links_png(B)
    print('\nEstimativa a 1 km (tot = nativa; flo = florestal; herb = nao florestal)...')
    try:
        fc = ee.FeatureCollection([ee.Feature(None, estat_par(B, p, {'scale': 1000})) for p in pares])
        lin = fc.reduceColumns(ee.Reducer.toList(len(COLS_A)), COLS_A).get('list').getInfo()
        df = pd.DataFrame(lin, columns=COLS_A)
        with pd.option_context('display.max_columns', None, 'display.width', 200):
            print(df[['par'] + [c for c in COLS_A if c.endswith('_tot')]].round(3).to_string(index=False))
        salvar_csv(df, f'{PARAM["nome"]}_estoques_1km.csv')
    except ee.EEException as e:
        print(f'  [aviso] estimativa a 1 km falhou ({e}); use as tarefas a 30 m')
    if exportar:
        grade = {'crs': B.proj30['crs'], 'crsTransform': B.proj30['transform']}
        for p in pares:
            d = f'{PARAM["nome"]}_C1Beta{p["ano_c1"]}_x{p["ref"]}'
            t = ee.batch.Export.table.toDrive(
                collection=ee.FeatureCollection([ee.Feature(None, estat_par(B, p, grade))]),
                description=d, folder=PARAM['pasta_drive'], fileNamePrefix=d,
                fileFormat='CSV', selectors=COLS_A)
            t.start()
            print(f'  tarefa {d} -> Drive/{PARAM["pasta_drive"]}')


# ---------------------------------------------------------------------------
# PARTE B - IFN: ponto central de cada parcela
# ---------------------------------------------------------------------------
def _ua(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def parcelas_ifn():
    """DataFrame 1 linha por UA: media do AGB e do centro das subunidades."""
    agb = PARAM['campo_agb']
    # todas as UAs do bioma, de qualquer ano de medicao (sem filtro de ano)
    todas = (ee.FeatureCollection(PARAM['ifn_subunidades'])
             .filter(ee.Filter.eq(PARAM['campo_bioma'], PARAM['bioma_ifn'])))
    subs = todas.filter(ee.Filter.notNull(['ano', agb, 'lon_cent', 'lat_cent', 'ua']))
    n_todas = ee.Dictionary({'uas': todas.aggregate_array('ua').distinct().size(),
                             'subs': todas.size()}).getInfo()

    def _preenche(f):     # toList pula linha com null: uf / coord_prec viram -1
        for c in ('uf', 'coord_prec'):
            f = f.set(c, ee.Algorithms.If(ee.Algorithms.IsEqual(f.get(c), None), -1, f.get(c)))
        return f
    cols = ['ua', 'uf', 'ano', 'coord_prec', agb, 'lon_cent', 'lat_cent']
    lin = subs.map(_preenche).reduceColumns(ee.Reducer.toList(len(cols)), cols).get('list').getInfo()
    if not lin:
        sys.exit(f'[erro] nenhuma subunidade com bioma = {PARAM["bioma_ifn"]}')
    s = pd.DataFrame(lin, columns=cols)
    s['ua'] = s['ua'].map(_ua)
    p = (s.groupby('ua')
         .agg(uf=('uf', 'first'), ano=('ano', 'first'), coord_prec=('coord_prec', 'first'),
              n_sub=(agb, 'size'), lon=('lon_cent', 'mean'), lat=('lat_cent', 'mean'),
              agb_Mg_ha=(agb, 'mean'))
         .reset_index())
    p['ano'] = p['ano'].astype(int)
    p['ifn_tC_ha'] = p['agb_Mg_ha'] * PARAM['fator_c']
    print(f'Parcelas do IFN ({PARAM["bioma_ifn"]}, ponto central): {len(p)} UAs, {len(s)} subunidades'
          f' (no asset: {n_todas["uas"]} UAs, {n_todas["subs"]} subunidades)')
    if len(p) < n_todas['uas']:
        print(f'  [aviso] {n_todas["uas"] - len(p)} UAs sem ano, AGB ou lon_cent/lat_cent em nenhuma subunidade')
    print('  UAs por ano de medicao:', p.groupby('ano').size().to_dict())
    return p


def lado_split():
    """{ua: 'train'/'test'} do split da coleta IFN; {} se nao houver."""
    if CI is None:
        return {}
    try:
        tr, te = CI.carregar_split(PARAM['bioma_split'])
        uas = (ee.FeatureCollection(PARAM['ifn_subunidades'])
               .filter(ee.Filter.eq(PARAM['campo_bioma'], PARAM['bioma_ifn']))
               .aggregate_array('ua').distinct())
        lin = (CI.lado_por_ua(uas, tr, te)
               .reduceColumns(ee.Reducer.toList(2), [CI.CAMPO_UA, 'is_train']).get('list').getInfo())
    except (SystemExit, Exception) as e:  # noqa: BLE001 - carregar_split usa sys.exit
        print(f'  [aviso] split train/test indisponivel ({e}); so lado = todos')
        return {}
    return {_ua(u): ('train' if t else 'test') for u, t in lin}


def pilha_ifn(B, anos_nat):
    bandas = [PARAM['prefixo_c1'] + str(a) for a in PARAM['anos_c1']]
    pilha = B.c1_img.select(bandas, [f'c1_{a}' for a in PARAM['anos_c1']]).toFloat()
    for k, r in B.refs.items():
        pilha = pilha.addBands(r['img'].rename(k))
    for a in anos_nat:
        pilha = pilha.addBands(B.mb.select(f'classification_{B.ano_mb(a)}').toFloat().rename(f'mb_{a}'))
    # sameFootprint=False: sem isso o unmask so preenche DENTRO da area de cada
    # banda, e parcela fora da area de um mapa (ex.: Ferreira, 3CN) saia inteira
    # do sampleRegions (561 de 1772 UAs na rodada com os mapas novos)
    return (pilha.addBands(B.comum.unmask(0, False).toFloat().rename('comum'))
            .unmask(PARAM['nodata'], False))


def amostrar(B, parc, anos_nat):
    pilha = pilha_ifn(B, anos_nat)
    bandas = pilha.bandNames().getInfo()
    cols = ['ua'] + bandas

    def _lote(df):
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {'ua': r.ua})
                                   for r in df.itertuples()])
        am = pilha.sampleRegions(collection=fc, properties=['ua'], projection=B.mb.projection(),
                                 scale=30, tileScale=4, geometries=False)
        # features inteiras (nao reduceColumns/toList, que pula a linha inteira
        # se qualquer banda vier null e assim perdia parcelas)
        feats = am.getInfo()['features']
        return [[f['properties'].get(c) for c in cols] for f in feats]

    lotes = [parc.iloc[i:i + LOTE] for i in range(0, len(parc), LOTE)]
    linhas = []
    with ThreadPoolExecutor(N_THREADS) as ex:
        for i, lin in enumerate(ex.map(_lote, lotes), 1):
            linhas += lin
            print(f'  lote {i}/{len(lotes)}: {len(lin)} parcelas')
    v = pd.DataFrame(linhas, columns=cols)
    num = [c for c in cols if c != 'ua']
    v[num] = (v[num].apply(pd.to_numeric, errors='coerce')
              .replace([PARAM['nodata'], np.inf, -np.inf], np.nan))
    v['ua'] = v['ua'].map(_ua)
    falta = set(parc['ua']) - set(v['ua'])
    if falta:
        print(f'  [aviso] {len(falta)} parcelas sem amostra (fora da imagem?)')
    pts = parc.merge(v, on='ua', how='inner')
    for a in anos_nat:
        pts[f'nat_{a}'] = pts[f'mb_{a}'].isin(B.nativas).astype(int)
    return pts


def metricas(o, m):
    ok = np.isfinite(o) & np.isfinite(m)
    o, m = o[ok], m[ok]
    n = len(o)
    if n < 3:
        return {'n': n}
    mo, d = o.mean(), m - o
    bias, mse = d.mean(), (d ** 2).mean()
    rmse, vo = np.sqrt(mse), ((o - mo) ** 2).mean()
    r = np.corrcoef(o, m)[0, 1]
    b, a = np.polyfit(o, m, 1)
    return {'n': n, 'media_ifn': mo, 'media_mapa': m.mean(),
            'vies': bias, 'vies_pct': 100 * bias / mo, 'rmse': rmse, 'rmse_pct': 100 * rmse / mo,
            'r2_11': 1 - mse / vo, 'r2_pearson': r ** 2, 'inclinacao': b, 'intercepto': a}


def tabela_metricas(pts, aval):
    lados = ['todos'] + [x for x in ('train', 'test', 'fora') if (pts['lado'] == x).any()]
    out = []
    for col, rot, ano_nat in aval:
        for recorte in ('todas', 'nativa'):
            sub = pts if recorte == 'todas' else pts[pts[f'nat_{ano_nat}'] == 1]
            for lado in lados:
                s = sub if lado == 'todos' else sub[sub['lado'] == lado]
                out.append({'mapa': col, 'rotulo': rot, 'recorte': recorte, 'lado': lado,
                            **metricas(s['ifn_tC_ha'].to_numpy(float), s[col].to_numpy(float))})
    return pd.DataFrame(out)


def parte_b(B):
    anos_nat = sorted(set(PARAM['anos_c1']) | {r['ano_nat'] for r in B.refs.values()})
    parc = parcelas_ifn()
    lado = lado_split()
    parc['lado'] = parc['ua'].map(lado).fillna('fora' if lado else 'todos')
    if lado:
        print('  lado:', parc['lado'].value_counts().to_dict())
    print(f'Amostrando {len(parc)} parcelas x mapas (lotes de {LOTE})...')
    pts = amostrar(B, parc, anos_nat)

    aval = ([(f'c1_{a}', f'Colecao 1 Beta {a}', a) for a in PARAM['anos_c1']]
            + [(k, r['rotulo'], r['ano_nat']) for k, r in B.refs.items()])
    tab = tabela_metricas(pts, aval)

    print('\nValores IFN: NAO publicar sem autorizacao.')
    salvar_csv(pts, f'{PARAM["nome"]}_ifn_pontos.csv')
    salvar_csv(tab, f'{PARAM["nome"]}_ifn_metricas.csv')

    lado_res = 'test' if (tab['lado'] == 'test').any() else 'todos'
    res = tab[(tab['recorte'] == 'nativa') & (tab['lado'] == lado_res)]
    cols = ['rotulo', 'n', 'media_ifn', 'media_mapa', 'vies', 'vies_pct', 'rmse', 'rmse_pct', 'r2_11', 'inclinacao']
    print(f'\nResumo: recorte nativa, lado {lado_res} (t C/ha; vies = mapa - IFN)')
    with pd.option_context('display.width', 200):
        print(res[[c for c in cols if c in res]].round(2).to_string(index=False))
    if lado_res == 'test':
        print('Obs.: C1 Beta usou as parcelas IFN no treino; o lado test e o que vale.')


# ---------------------------------------------------------------------------
def main():
    print(__doc__.split('\n\n')[0])
    PARAM['classe_bioma'] = int(perguntar('classe do bioma no raster biome_2025 (2 = Caatinga)',
                                          PARAM['classe_bioma']))
    PARAM['bioma_ifn'] = perguntar('valor do campo bioma no IFN', PARAM['bioma_ifn'])
    partes = perguntar('partes: [b] IFN (erro/vies) / [a] estoques na nativa / [ab] as duas', 'b').lower()
    print('mapas de referencia: ' + ', '.join(['esacci'] + list(REF_SPEC)))
    pedidos = [x.strip().lower() for x in perguntar('quais', REFS_PADRAO).split(',') if x.strip()]
    for x in pedidos:
        if x == 'esacci':
            anos = [int(a) for a in perguntar(f'anos do ESA CCI ({ANOS_ESA[0]}-{ANOS_ESA[-1]})',
                                              ESA_PADRAO).split(',')]
            for a in anos:
                if a in ANOS_ESA:
                    REFS_USO[f'esacci_{a}'] = spec_esa(a)
                else:
                    print(f'  [aviso] ESA CCI sem {a}; disponiveis {ANOS_ESA}')
        elif x in REF_SPEC:
            REFS_USO[x] = REF_SPEC[x]
        else:
            print(f'  [aviso] mapa "{x}" desconhecido; pulando')
    exportar = False
    if 'a' in partes:
        exportar = perguntar('parte A: [1] so 1 km + PNGs / [2] tambem tarefas 30 m no Drive', '1') == '2'

    B = Base(PARAM['classe_bioma'])
    B.histograma_classes(min(2020, B.ultimo_mb))
    if 'b' in partes:
        parte_b(B)
    if 'a' in partes:
        parte_a(B, exportar)


if __name__ == '__main__':
    main()
