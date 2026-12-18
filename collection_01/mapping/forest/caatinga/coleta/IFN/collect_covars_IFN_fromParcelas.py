#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2

collect_covars_IFN_fromParcelas.py
==================================
Coletor de covariaveis sobre as PARCELAS IFN (poligonos), iterando por bioma e
depois por parcela. Reaproveita toda a pilha de covariaveis do coletor GEDI
(ClassCollectGEDICovars.buildStack) via heranca.

Diferencas em relacao a collect_covars_gedi_fromGrade.py:
  - A unidade de iteracao e a PARCELA (nao a grade). Para cada bioma, le os
    'fid' das parcelas em idIFN_biomas.json e processa uma a uma.
  - Para cada parcela:
      * gera 5 pontos aleatorios DENTRO do poligono (seed=fid, reprodutivel);
      * monta o STACK de covariaveis SO na extensao da parcela (minuscula ->
        task barata) e amostra NESSES 5 pontos (sampleRegions, 30 m);
      * calcula a composicao de uso/cobertura do poligono a partir do LULC
        remapeado (0 Antropico, 1 Floresta, 2 VegHerbArb) por reduceRegion
        (frequencyHistogram) -> pct_antropico / pct_floresta / pct_vegherbarb;
      * anexa em cada ponto: TODAS as propriedades do poligono, o fid, o bioma,
        a composicao LULC, longitude/latitude e a 'regiao' (join espacial);
      * exporta 1 FeatureCollection (5 pontos) por parcela, nomeada pelo fid.
  - Saida por bioma:
      .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/covar_gedi_IFN/covar_IFN_<fid>

Ano-alvo fixo em 2018 (banda classification_2018 do MapBiomas C11).

MODO 2 — reamostrar o IFN num ano GEDI (2019-2023), por REGIAO:
  O IFN so existe em 2018, mas entra no treino dos anos GEDI junto com as
  amostras GEDI. Para nao misturar covariaveis de anos diferentes, os pontos
  IFN ja mergeados por regiao (merge_rois_IFN_reg.py) sao amostrados de novo
  na pilha do ano:
    entrada: rois_regions/ifn_florest/rois_regiao_IFN_<id>        (2018)
    saida  : rois_regions/ifn_florest/rois_regiao_IFN_<id>_<ano>
  - mesmos pontos (geometria) e mesmas props da parcela (AGB_Mg_ha, n_ind,
    fid, is_train, regiao...); as bandas de covariavel de 2018 sao trocadas
    pelas do ano (sampleRegions na pilha do ano);
  - pct_antropico/pct_floresta/pct_vegherbarb recalculados com a LULC do ano
    (reduceRegions nos poligonos das parcelas, join por fid);
  - descarta pontos cuja LULC do ano nao e nativa (lulc_classes [3, 4, 12, 77]):
    area desmatada/convertida depois de 2018;
  - HLS na escala das amostras GEDI de treino (HLS_VERSAO_REAMOSTRA; v1 =
    .divide(10000) da coleta antiga). Nao misturar v1 e v2 no mesmo modelo.
  1 task por regiao x ano; retomada pela listagem da pasta.

  Anos sem GEDI (ANOS_EXTRA: 2017, 2024): mesmo processo, para
  os cenarios so-IFN (ifn-anos). Antes de submeter, checar_fontes() confere
  por ano (getInfo leve, na extensao da 1a regiao):
    - banda classification_<ano> do MapBiomas: sem ela o ano e PULADO;
    - PALSAR SAR_EPOCH: sem o ano, usa o ano disponivel mais proximo
      (prop 'palsar_ano' nas amostras);
    - contagem de cenas HLS L30/S30 e Sentinel-1 (so informativo).
  Sentinel-1: pixel sem cena no ano e preenchido com o composito do ano em
  S1_PREENCHER (ex.: {2016: 2017}, cobertura falha so com S1A); prop
  's1_preench_ano'. Sem isso, sampleRegions descarta o ponto sem avisar.
"""

import csv
import datetime
import glob
import json
import os
import sys

import ee

# Reaproveita a classe/funcoes do coletor GEDI (mesma pilha de covariaveis).
_HERE = os.path.dirname(os.path.abspath(__file__))
_COLETA = os.path.dirname(_HERE)            # Florestas/coleta
sys.path.append(_COLETA)

# A importacao ja dispara ee.Initialize(project='mapbiomas-brazil') no modulo.
from collect_covars_gedi_fromGrade import (  # noqa: E402
    ClassCollectGEDICovars,
    _bioma_samples_dir,
    normalize_bioma,
)

# ── Config especifica IFN ─────────────────────────────────────────────
YEAR = 2018
ASSET_PARCELAS = 'projects/ee-ipam/assets/IFN/IFN_2026_BR_PLOTS-v13'
FID_PROP = 'fid'
NUM_POINTS = 5            # pontos gerados por parcela
IDIFN_JSON = os.path.join(_HERE, 'idIFN_biomas.json')
# CSVs ja exportados do ifn_florest (1 por regiao): os fid deles NAO precisam
# ser recoletados no modo [f] (as FCs covar_IFN_<fid> foram apagadas).
DIR_CSVS_IFN = '/mnt/Almacen/mapbiomas/dados_carbon/csvs'

# LULC remapeado: 0 Antropico (default), 1 Floresta, 2 VegHerbArb.
CLASS_FROM = [3, 4, 5, 6, 7, 11, 12, 32, 49, 50, 77, 84]
CLASS_TO   = [1, 1, 1, 1, 1,  2,  2,  2,  2,  2,  1,  2]

searchFeatSaved = True

# ── Modo 2: reamostra do IFN nos anos GEDI ────────────────────────────
ANOS_GEDI = [2019, 2020, 2021, 2022, 2023]
# Anos sem GEDI, so para os cenarios so-IFN (AGB de 2018, covariaveis do ano).
# Decisao revista 2026-11-01 (regressao/README.md, "IFN em anos sem GEDI"):
# coletar os 4 anos. As limitacoes ficam marcadas nas amostras para filtrar depois:
#   - 2016: Sentinel-1 com 18 cenas (so S1A) -> pixel sem cena preenchido com
#     2017 (S1_PREENCHER; prop s1_preench_ano);
#   - 2025: sem PALSAR 2025 -> usa o mosaico mais proximo, 2024 (prop palsar_ano).
ANOS_EXTRA = [2016, 2017, 2024, 2025]
ANOS_REAMOSTRA = sorted(ANOS_GEDI + ANOS_EXTRA)
# Sentinel-1: ano -> ano usado para preencher pixel sem cena (vazio = nao preenche).
S1_PREENCHER = {2016: 2017}
IFN_PREFIX = 'rois_regiao_IFN_'
# Escala HLS das amostras GEDI de treino (train_downsampled): sem a prop
# 'hls_versao' = v1 (Red_p50 ~ 5e-6). O IFN reamostrado tem de casar com elas.
HLS_VERSAO_REAMOSTRA = 1
PCT_PROPS = ['pct_antropico', 'pct_floresta', 'pct_vegherbarb']


def covar_ifn_asset(name_bioma):
    """Pasta de saida das covariaveis IFN, por bioma (1 asset por parcela)."""
    return _bioma_samples_dir(name_bioma) + '/covar_gedi_IFN'


def rois_ifn_folder(name_bioma):
    """Pasta dos pontos IFN por regiao (merge_rois_IFN_reg.py) e do modo 2."""
    return _bioma_samples_dir(name_bioma) + '/rois_regions/ifn_florest'


class CollectCovarsIFN(ClassCollectGEDICovars):
    """Coletor de covariaveis sobre parcelas IFN. Herda todo o buildStack."""

    def __init__(self, name_bioma, year=YEAR, hls_versao=None, palsar_ano=None):
        # Monta o estado minimo sem chamar o __init__ do pai (que exige
        # year>=2019 e assets de GEDI/grade que nao usamos aqui).
        if hls_versao is not None:
            self.HLS_VERSAO = int(hls_versao)
        self.year = int(year)
        # Ano do PALSAR (fallback quando o SAR_EPOCH nao tem o ano) e ano de
        # preenchimento do Sentinel-1 (S1_PREENCHER).
        self.palsar_ano = int(palsar_ano) if palsar_ano else self.year
        self.s1_preench_ano = S1_PREENCHER.get(self.year)
        self.options = dict(ClassCollectGEDICovars.options)  # copia rasa
        self.options['YEAR'] = self.year
        self.options['asset_output'] = covar_ifn_asset(name_bioma)

        self.regions_fc = ee.FeatureCollection(self.options['regions_asset'])
        self.lulc_img = ee.Image(self.options['lulc_asset'])
        self.parcelas_fc = ee.FeatureCollection(ASSET_PARCELAS)

        # LULC remapeado (0/1/2) para a composicao por parcela.
        self.lulc_remap = (self.lulc_img
                           .select('classification_' + str(self.year))
                           .remap(CLASS_FROM, CLASS_TO, 0)
                           .rename('lulc_class'))

    def _no_ano(self, ano, fn, *args):
        """Roda um build do pai como se o ano fosse `ano` (so monta o grafo)."""
        orig = self.year
        self.year = ano
        try:
            return fn(*args)
        finally:
            self.year = orig

    def buildPalsar(self, aoi):
        if self.palsar_ano == self.year:
            return super().buildPalsar(aoi)
        return self._no_ano(self.palsar_ano, super().buildPalsar, aoi)

    def buildSentinel1(self, aoi):
        s1 = super().buildSentinel1(aoi)
        if not self.s1_preench_ano:
            return s1
        fill = self._no_ano(self.s1_preench_ano, super().buildSentinel1, aoi)
        # Sem cena nenhuma no ano (imagem sem bandas): usa o ano de preenchimento.
        return ee.Image(ee.Algorithms.If(
            s1.bandNames().size().eq(0), fill, s1.unmask(fill)))

    def maskHlsClouds(self, img):
        out = super().maskHlsClouds(img)
        if self.HLS_VERSAO == 1:   # replica a coleta antiga (bandas ~1e-5)
            out = ee.Image(out).divide(10000).copyProperties(img, ['system:time_start'])
        return out

    # ------------------------------------------------------------------
    # Composicao de uso/cobertura do poligono (% por classe 0/1/2).
    # ------------------------------------------------------------------
    def lulc_composition(self, geom):
        hist = self.lulc_remap.reduceRegion(
            reducer=ee.Reducer.frequencyHistogram(),
            geometry=geom,
            scale=self.options['SCALE'],
            maxPixels=1e13,
            tileScale=self.options['TILE_SCALE'],
        )
        d = ee.Dictionary(ee.Dictionary(hist).get('lulc_class', ee.Dictionary({})))
        c0 = ee.Number(d.get('0', 0))
        c1 = ee.Number(d.get('1', 0))
        c2 = ee.Number(d.get('2', 0))
        tot = c0.add(c1).add(c2).max(1)   # evita divisao por zero
        return ee.Dictionary({
            'pct_antropico':   c0.divide(tot).multiply(100),
            'pct_floresta':    c1.divide(tot).multiply(100),
            'pct_vegherbarb':  c2.divide(tot).multiply(100),
        })

    # ------------------------------------------------------------------
    # Processa UMA parcela: 5 pontos + covariaveis + composicao + props.
    # ------------------------------------------------------------------
    def iterate_by_parcela(self, fid, bioma_nome):
        fid = int(fid)
        parcela = ee.Feature(
            self.parcelas_fc.filter(ee.Filter.eq(FID_PROP, fid)).first())
        geom = parcela.geometry()

        # 5 pontos aleatorios dentro do poligono (reprodutivel: seed=fid).
        pts = ee.FeatureCollection.randomPoints(
            region=geom, points=NUM_POINTS, seed=fid)

        # Stack de covariaveis SO na extensao da parcela (barato) e amostragem.
        stack = self.buildStack(geom)
        samples = stack.sampleRegions(
            collection=pts,
            scale=self.options['SCALE'],
            tileScale=self.options['TILE_SCALE'],
            geometries=True,
        )

        # Props do poligono + composicao LULC, anexadas em cada ponto.
        props = parcela.toDictionary().combine(self.lulc_composition(geom))

        def _enrich(ft):
            coords = ft.geometry().coordinates()
            ft = ee.Feature(ft).set(props)
            return ft.set('fid', fid, 'bioma', bioma_nome,
                          'longitude', coords.get(0),
                          'latitude', coords.get(1),
                          'hls_versao', self.HLS_VERSAO)
        samples = samples.map(_enrich)

        # 'regiao' por join espacial (mesmo metodo do coletor GEDI).
        samples = self._attach_region(samples)

        self.save_toAsset(samples, f'covar_IFN_{fid}')

    # ------------------------------------------------------------------
    # Modo 2: pontos IFN de UMA regiao reamostrados na pilha do ano.
    # ------------------------------------------------------------------
    def lulc_composition_parcelas(self, fids):
        """pct_* da LULC do ano por parcela (poligono -> reduceRegions)."""
        parcelas = self.parcelas_fc.filter(ee.Filter.inList(FID_PROP, fids))
        hist = self.lulc_remap.reduceRegions(
            collection=parcelas.select([FID_PROP]),
            reducer=ee.Reducer.frequencyHistogram(),
            scale=self.options['SCALE'],
            tileScale=self.options['TILE_SCALE'],
        )

        def _pct(ft):
            d = ee.Dictionary(ft.get('histogram'))
            c0 = ee.Number(d.get('0', 0))
            c1 = ee.Number(d.get('1', 0))
            c2 = ee.Number(d.get('2', 0))
            tot = c0.add(c1).add(c2).max(1)
            return ee.Feature(None, {
                FID_PROP: ft.get(FID_PROP),
                'pct_antropico': c0.divide(tot).multiply(100),
                'pct_floresta': c1.divide(tot).multiply(100),
                'pct_vegherbarb': c2.divide(tot).multiply(100),
            })
        return hist.map(_pct)

    def reamostrar_regiao(self, asset_in, name_out):
        pts = ee.FeatureCollection(asset_in)
        # bounds com folga: ponto na borda do retangulo nao cai fora do clip.
        stack = self.buildStack(pts.geometry().bounds(1).buffer(100, 1))
        bandas = stack.bandNames()

        # Tira as covariaveis de 2018 (mesmos nomes das bandas) e a composicao
        # antiga; ficam geometria + props da parcela.
        descartar = bandas.cat(PCT_PROPS).cat(['hls_versao'])

        def _limpar(ft):
            return ft.select(ft.propertyNames().removeAll(descartar))
        pts = pts.map(_limpar)

        samples = stack.sampleRegions(
            collection=pts,
            scale=self.options['SCALE'],
            tileScale=self.options['TILE_SCALE'],
            geometries=True,
        )
        # So vegetacao nativa no ano (fora: desmatado/convertido depois de 2018).
        samples = samples.filter(
            ee.Filter.inList('mapbiomas_lulc', self.options['lulc_classes']))

        comp = self.lulc_composition_parcelas(pts.aggregate_array(FID_PROP).distinct())
        joined = ee.Join.saveFirst(matchKey='comp').apply(
            samples, comp, ee.Filter.equals(leftField=FID_PROP, rightField=FID_PROP))

        ano, hls = self.year, self.HLS_VERSAO
        palsar_ano, s1_ano = self.palsar_ano, self.s1_preench_ano or 0

        def _set(ft):
            c = ee.Feature(ft.get('comp'))
            return (ee.Feature(ft).set(c.toDictionary(PCT_PROPS))
                    .set('comp', None, 'year', ano, 'hls_versao', hls,
                         'palsar_ano', palsar_ano, 's1_preench_ano', s1_ano))
        samples = ee.FeatureCollection(joined).map(_set)

        task = ee.batch.Export.table.toAsset(
            collection=samples,
            description=name_out,
            assetId=self.options['asset_output'] + '/' + name_out,
        )
        try:
            task.start()
            print(f'  exportando IFN reamostrado => {name_out}')
        except ee.EEException as e:
            print(f'  [aviso] {name_out} nao submetido ({e}); seguindo.')


# ============================================================================
# Pasta de saida e retomada
# ============================================================================
def ensure_output_folder(path):
    """Cria a pasta de saida (type FOLDER) se nao existir."""
    try:
        ee.data.createAsset({'type': 'FOLDER'}, path)
        print('pasta criada ->', path)
    except ee.EEException:
        print('pasta ja existe ->', path)


def ask_saved_fids(asset_output):
    """fids ja salvos na pasta (nome covar_IFN_<fid>). listAssets paginado."""
    salvos = set()
    try:
        tok = None
        while True:
            params = {'parent': asset_output}
            if tok:
                params['pageToken'] = tok
            resp = ee.data.listAssets(params)
            for a in resp.get('assets', []):
                name = a['name'].split('/')[-1]
                try:
                    salvos.add(int(name.split('_')[-1]))
                except (ValueError, IndexError):
                    continue
            tok = resp.get('nextPageToken')
            if not tok:
                break
    except ee.EEException:
        print('saida ainda nao existe (nenhuma parcela salva).')
    return salvos


def detectar_hls_versao(asset_output, salvos):
    """hls_versao das parcelas ja salvas (1 asset basta; sem a prop = v1).
    None se nao ha parcela salva ou a leitura falha."""
    if not salvos:
        return None
    fid = sorted(salvos)[0]
    try:
        v = (ee.FeatureCollection(f'{asset_output}/covar_IFN_{fid}')
             .first().get('hls_versao').getInfo())
    except ee.EEException as e:
        print(f'  [aviso] nao leu hls_versao de covar_IFN_{fid}: {e}')
        return None
    return int(v) if v is not None else 1


def fids_dos_csvs(pasta):
    """(fids, hls_versao) dos CSVs IFN da pasta. hls_versao = maior valor da
    coluna; sem a coluna = 1 (coleta antiga). (set(), None) sem CSV."""
    fids, versoes = set(), set()
    arquivos = sorted(glob.glob(os.path.join(pasta, '*.csv')))
    for arq in arquivos:
        with open(arq, newline='', encoding='utf-8') as fp:
            for lin in csv.DictReader(fp):
                if lin.get('fid'):
                    fids.add(int(float(lin['fid'])))
                v = lin.get('hls_versao')
                versoes.add(int(float(v)) if v else 1)
    print(f'  {len(arquivos)} CSVs em {pasta}: {len(fids)} fid distintos')
    if not arquivos:
        return set(), None
    if len(versoes) > 1:
        print(f'  [aviso] CSVs com hls_versao misturada: {sorted(versoes)}')
    return fids, max(versoes) if versoes else 1


def _perguntar_int(msg, padrao):
    """Inteiro via input(); ENTER = padrao."""
    while True:
        esc = input(msg).strip()
        if not esc:
            return padrao
        try:
            return int(esc)
        except ValueError:
            print('  valor invalido; digite um inteiro.')


def ask_params(idmap):
    """Pergunta bioma, mostra o total e entao o index inicial e final."""
    biomas_disp = list(idmap.keys())
    print('Biomas disponiveis:')
    for i, b in enumerate(biomas_disp):
        print(f'  [{i}] {b}  ({len(idmap[b])} parcelas)')
    while True:
        esc = input('escolha o bioma (nome ou index): ').strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas_disp):
            bioma = biomas_disp[int(esc)]
            break
        match = [b for b in biomas_disp
                 if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            bioma = match[0]
            break
        print('  bioma invalido; tente de novo.')

    total = len(idmap[bioma])
    print('=' * 60)
    print(f'BIOMA            : {bioma}  ({normalize_bioma(bioma)})')
    print(f'ANO (LULC)       : {YEAR}')
    print(f'TOTAL de parcelas: {total}  (index 0..{total - 1})')
    print('=' * 60)

    inic = int(input('index INICIAL (INIC_P): ').strip())
    end = int(input('index FINAL (END_P): ').strip())
    print(f'FAIXA processo   : [{inic}:{end}] => '
          f'{len(range(*slice(inic, end).indices(total)))} parcelas')
    print('=' * 60)
    return bioma, inic, end


def listar_ifn_regioes(folder):
    """({id: asset 2018}, {(id, ano)} ja reamostrados) da pasta ifn_florest.
    Leaf rois_regiao_IFN_<id> (2018) ou rois_regiao_IFN_<id>_<ano>; o id pode
    ter '_' (ex.: reg_05) ou parecer ano (7411): so e ano o ULTIMO token, se
    houver outro antes dele e estiver em ANOS_REAMOSTRA."""
    bases, feitos = {}, set()
    try:
        tok = None
        while True:
            params = {'parent': folder}
            if tok:
                params['pageToken'] = tok
            resp = ee.data.listAssets(params)
            for a in resp.get('assets', []):
                leaf = a['name'].split('/')[-1]
                if not leaf.startswith(IFN_PREFIX):
                    continue
                partes = leaf[len(IFN_PREFIX):].split('_')
                if len(partes) > 1 and partes[-1].isdigit() and int(partes[-1]) in ANOS_REAMOSTRA:
                    feitos.add(('_'.join(partes[:-1]), int(partes[-1])))
                else:
                    bases['_'.join(partes)] = a['name']
            tok = resp.get('nextPageToken')
            if not tok:
                break
    except ee.EEException as e:
        print(f'[erro] nao listou {folder} ({e})')
    return bases, feitos


def escolher_bioma(idmap):
    biomas_disp = list(idmap.keys())
    print('Biomas disponiveis:')
    for i, b in enumerate(biomas_disp):
        print(f'  [{i}] {b}')
    while True:
        esc = input('escolha o bioma (nome ou index): ').strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas_disp):
            return biomas_disp[int(esc)]
        match = [b for b in biomas_disp if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match[0]
        print('  bioma invalido; tente de novo.')


def checar_fontes(aoi, anos):
    """Confere, por ano, as fontes que variam no tempo. Retorna
    {ano: palsar_ano} so com os anos que podem rodar (LULC do ano existe)."""
    opt = ClassCollectGEDICovars.options
    lulc = set(ee.Image(opt['lulc_asset']).bandNames().getInfo())
    t0 = (ee.ImageCollection(opt['palsar']).filterBounds(aoi)
          .aggregate_array('system:time_start').getInfo())
    palsar_anos = sorted({datetime.datetime.fromtimestamp(t / 1000, datetime.timezone.utc).year
                          for t in t0 or []})

    def n_cenas(col, ano):
        return (ee.ImageCollection(col).filterBounds(aoi)
                .filterDate(f'{ano}-01-01', f'{ano + 1}-01-01').size())

    print(f'PALSAR SAR_EPOCH, anos na area: {palsar_anos}')
    print(f'{"ano":>6} {"LULC":>5} {"PALSAR":>7} {"HLS L30":>8} {"HLS S30":>8} {"S1":>5}  obs')
    ok = {}
    for ano in anos:
        cont = ee.Dictionary({
            'l30': n_cenas(opt['hls_l30'], ano), 's30': n_cenas(opt['hls_s30'], ano),
            's1': n_cenas(opt['sentinel1'], ano)}).getInfo()
        tem_lulc = f'classification_{ano}' in lulc
        if ano in palsar_anos:
            p_ano = ano
        elif palsar_anos:
            p_ano = min(palsar_anos, key=lambda y: (abs(y - ano), y))
        else:
            p_ano = None
        obs = []
        if not tem_lulc:
            obs.append('SEM LULC -> ano pulado')
        if p_ano is None:
            obs.append('SEM PALSAR -> ano pulado')
        elif p_ano != ano:
            obs.append(f'PALSAR de {p_ano}')
        if S1_PREENCHER.get(ano):
            obs.append(f'S1 preenchido com {S1_PREENCHER[ano]}')
        if cont['s1'] == 0 and not S1_PREENCHER.get(ano):
            obs.append('SEM S1 -> pontos descartados; use S1_PREENCHER')
        print(f'{ano:>6} {"sim" if tem_lulc else "NAO":>5} {p_ano or "-":>7} '
              f'{cont["l30"]:>8} {cont["s30"]:>8} {cont["s1"]:>5}  {"; ".join(obs)}')
        if tem_lulc and p_ano is not None:
            ok[ano] = p_ano
    return ok


def main_reamostrar(idmap):
    """Modo 2: pontos IFN por regiao reamostrados na pilha de cada ano GEDI."""
    bioma = escolher_bioma(idmap)
    folder = rois_ifn_folder(bioma)
    bases, feitos = listar_ifn_regioes(folder)
    if not bases:
        print(f'[erro] nenhum {IFN_PREFIX}<id> em {folder}; rode o merge_rois_IFN_reg.py.')
        return
    regioes = sorted(bases)

    print(f'anos GEDI: {ANOS_GEDI} | anos so-IFN: {ANOS_EXTRA} (digite "extra" para estes)')
    txt = input(f'anos (virgula; ENTER = {",".join(map(str, ANOS_GEDI))}): ').strip()
    if txt.lower() == 'extra':
        anos = list(ANOS_EXTRA)
    else:
        anos = [int(a) for a in txt.split(',')] if txt else list(ANOS_GEDI)
    fora = [a for a in anos if a not in ANOS_REAMOSTRA]
    if fora:
        print(f'[erro] anos fora de {ANOS_REAMOSTRA}: {fora} (2018 = modo 1).')
        return

    # Fontes por ano, na extensao da 1a regiao (todas sao do mesmo bioma).
    aoi = ee.FeatureCollection(bases[regioes[0]]).geometry().bounds(1)
    palsar_por_ano = checar_fontes(aoi, anos)
    pulados = [a for a in anos if a not in palsar_por_ano]
    if pulados:
        print(f'[aviso] anos pulados (fonte faltando): {pulados}')
    anos = [a for a in anos if a in palsar_por_ano]
    if not anos:
        return
    if input('seguir com a submissao? [S/n]: ').strip().lower() == 'n':
        return

    print(f'{len(regioes)} regioes IFN (index 0..{len(regioes) - 1}): {regioes}')
    txt = input('faixa de regioes INIC:END (ENTER = todas): ').strip()
    if txt:
        inic, end = (int(x) if x else None for x in txt.split(':'))
        regioes = regioes[inic:end]

    print('=' * 60)
    print(f'BIOMA      : {bioma}')
    print(f'ANOS       : {anos}')
    print(f'REGIOES    : {len(regioes)}')
    print(f'HLS versao : {HLS_VERSAO_REAMOSTRA}')
    print(f'pasta      : {folder}')
    print('=' * 60)

    for ano in anos:
        obj = CollectCovarsIFN(bioma, year=ano, hls_versao=HLS_VERSAO_REAMOSTRA,
                               palsar_ano=palsar_por_ano[ano])
        obj.options['asset_output'] = folder
        for reg in regioes:
            name_out = f'{IFN_PREFIX}{reg}_{ano}'
            if searchFeatSaved and (reg, ano) in feitos:
                print(f'  {name_out}: ja existe; pulando.')
                continue
            obj.reamostrar_regiao(bases[reg], name_out)


def main():
    with open(IDIFN_JSON, encoding='utf-8') as fp:
        idmap = json.load(fp)

    print('  [1] coleta 2018 por parcela (covar_gedi_IFN/covar_IFN_<fid>);'
          ' refazer o 2018 ou coletar so as parcelas faltantes')
    print('  [2] reamostrar IFN nos anos GEDI ou extras (2017/2024), por regiao'
          ' (ifn_florest/rois_regiao_IFN_<id>_<ano>)')
    if input('modo [1/2] (ENTER = 2): ').strip() != '1':
        main_reamostrar(idmap)
        return

    print('  coleta por parcela:')
    print('    [f] so as parcelas FALTANTES na pasta (resgate das apagadas,'
          ' ex. pct_floresta < 100)')
    print('    [t] todas, por faixa INIC_P:END_P do idIFN_biomas.json')
    so_faltantes = input('  [f/t] (ENTER = f): ').strip().lower() != 't'

    if not so_faltantes:
        bioma_alvo, inic_p, end_p = ask_params(idmap)
    else:
        biomas_disp = list(idmap.keys())
        for i, b in enumerate(biomas_disp):
            print(f'  [{i}] {b}  ({len(idmap[b])} parcelas)')
        while True:
            esc = input('escolha o bioma (nome ou index): ').strip()
            if esc.isdigit() and 0 <= int(esc) < len(biomas_disp):
                bioma_alvo = biomas_disp[int(esc)]
                break
            match = [b for b in biomas_disp
                     if normalize_bioma(b) == normalize_bioma(esc)]
            if match:
                bioma_alvo = match[0]
                break
            print('  bioma invalido; tente de novo.')
    lst_fids = idmap[bioma_alvo]
    out = covar_ifn_asset(bioma_alvo)
    ensure_output_folder(out)
    salvos = ask_saved_fids(out) if (searchFeatSaved or so_faltantes) else set()
    print('parcelas ja salvas no GEE:', len(salvos))

    # fid ja presentes nos CSVs do ifn_florest (exportados antes de apagar
    # as covar_IFN_<fid>): ficam fora da recoleta.
    fids_csv, hls_csv = set(), None
    if so_faltantes:
        pasta_csv = os.path.join(DIR_CSVS_IFN, normalize_bioma(bioma_alvo) + '_IFN')
        pasta_csv = input(f'pasta dos CSVs IFN ja coletados (ENTER = {pasta_csv};'
                          ' "-" = nao usar): ').strip() or pasta_csv
        if pasta_csv != '-':
            if not os.path.isdir(pasta_csv):
                sys.exit(f'[erro] pasta nao existe: {pasta_csv}')
            fids_csv, hls_csv = fids_dos_csvs(pasta_csv)

    # Escala HLS: as parcelas novas tem de casar com as que ja existem (nunca
    # misturar v1 e v2). Prioridade: CSVs (sao o grosso das amostras) e
    # depois uma parcela salva no GEE.
    hls_salvo = detectar_hls_versao(out, salvos)
    padrao_hls = hls_csv or hls_salvo or HLS_VERSAO_REAMOSTRA
    print(f'hls_versao: CSVs {hls_csv or "-"} | parcelas no GEE {hls_salvo or "-"}')
    if hls_csv and hls_salvo and hls_csv != hls_salvo:
        print('  [aviso] CSVs e parcelas no GEE com hls_versao diferente;'
              ' padrao = a dos CSVs.')
    hls = _perguntar_int(f'hls_versao da coleta [1/2] (ENTER = {padrao_hls}): ',
                         padrao_hls)
    if hls != padrao_hls:
        print(f'  [aviso] hls_versao {hls} diferente das amostras existentes'
              f' ({padrao_hls}): o merge vai misturar escalas.')

    obj = CollectCovarsIFN(bioma_alvo, hls_versao=hls)
    print('parcelas (entrada) ==> ', ASSET_PARCELAS)
    print('saida (covars)     ==> ', obj.options['asset_output'])

    if so_faltantes:
        ja_tem = salvos | fids_csv
        faltam = [f for f in lst_fids if int(f) not in ja_tem]
        print('=' * 60)
        print(f'no json: {len(lst_fids)} | nos CSVs: {len(fids_csv & set(map(int, lst_fids)))}'
              f' | no GEE: {len(salvos)}')
        print(f'faltantes: {len(faltam)} de {len(lst_fids)} (index 0..{len(faltam) - 1})')
        print('=' * 60)
        if not faltam:
            print('nada a coletar.')
            return
        inic_p = _perguntar_int('index INICIAL nos faltantes (ENTER = 0): ', 0)
        end_p = _perguntar_int(f'index FINAL nos faltantes (ENTER = {len(faltam)}): ',
                               len(faltam))
        recorte = faltam[inic_p:end_p]
    else:
        recorte = lst_fids[inic_p:end_p]

    print(f'processando {len(recorte)} parcelas [{inic_p}:{end_p}]')
    for cc, fid in enumerate(recorte):
        print(f'# {cc + 1 + inic_p} parcela fid {fid}')
        if int(fid) in salvos:
            print(f'  fid {fid}: ja salvo; pulando.')
            continue
        obj.iterate_by_parcela(fid, bioma_alvo)


if __name__ == '__main__':
    main()
