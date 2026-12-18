#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
2A_downsamples_ROIs.py
======================
Produzido por Geodatin - Dados e Geoinformacao / DISTRIBUIDO COM GPLv2

Limpeza (downsample) das ROIs por regiao do componente FLORESTAS (AGB/GEDI),
adaptada do legado/downsamples_cleaning_ROIsBasin_v2.py (que era CLASSIFICACAO
LULC, GTB em modo PROBABILITY; mantido so como referencia).

Fluxo por REGIAO/ANO (tudo server-side no GEE)
-----------------------------------------------
  0. FILTROS DO EDA: aplica a cadeia de regras da regiao do
     feature_analises/saidas/filtros_<BIOMA>_repr.json (cc.caminho_filtros;
     regiao sem calibracao -> 'default'). Mesma semantica do
     covars_common.aplicar_filtros e do template GEE (limparAmostras):
     limiar absoluto (min/max) ou metodo (iqr / percentil / zmad) calculado
     DENTRO do scope (ex.: so na classe floresta). Regras isolation_forest ou
     action != drop sao ignoradas (aviso). Variavel ausente na FC -> regra pulada.
  1. Para cada CLASSE (campo `classe`), um RandomForest em modo REGRESSION por
     alvo (agbd, rh98), com as variaveis SELECIONADAS pelo RFECV da regiao
     (saidas/rfecv/ ou saidas/rfecv_shap/, --fonte-vars; fallback PREDITORAS_X).
  2. Residuo FORA DA AMOSTRA: K folds aleatorios (--folds, padrao 3); cada fold
     e predito por um RF treinado nos outros. (RF in-sample decora as amostras
     e o residuo sai quase zero; --folds 1 volta ao in-sample.)
  3. err = |pred - obs| -> z-score dentro da classe -> nota ponderada
     nota = w_agbd * z_agbd + w_rh98 * z_rh98   (ver ponderar_erro).
  4. Remove, POR CLASSE, os --drop % de maior nota (amostras que os preditores
     nao explicam). Classes pequenas passam inteiras (--min-classe).

Por que RF e nao GTB: arvores independentes (o GEE treina em paralelo), menos
sensivel a hiperparametro e mais rapido que o boosting sequencial.

Paralelismo: as regioes/anos sao montados e submetidos em paralelo no cliente
(--workers threads); o processamento pesado roda nas tasks do GEE, em paralelo.

Entrada  : .../{BIOMA}_FOREST/SAMPLES/rois_regions/{train,test}/rois_regiao_<id>_<ano>
Saida    : .../{BIOMA}_FOREST/SAMPLES/rois_regions/{train,test}_downsampled/
           rois_regiao_<id>_<ano>   (pasta nova; nao sobrescreve o original)

ATENCAO: a saida ja sai FILTRADA. Quem ler o *_downsampled nao deve reaplicar
as regras por metodo (iqr/percentil): elas recortam de novo a cada aplicacao.
Os limiares por metodo sao calculados por asset (regiao x ano); no Python os
CSVs podem juntar anos, entao os cortes podem diferir um pouco.

train + test sao limpos separadamente, cada um com seus proprios RFs.

GEDI (split 'gedi_florest', padrao) - train e test juntos, 1 asset por regiao/ano
------------------------------------------------------------------------------
Entrada: rois_regions/{train,test}/rois_regiao_<id>_<ano>
Saida  : rois_regions/gedi_florest_downsampled/rois_regiao_<id>_<ano>, com
         is_train = True (train) / False (test), igual ao IFN.
Filtros do EDA no train+test juntos (limiares por metodo calculados na uniao);
o RF de residuo treina e corta SO no train. O test passa so pelos filtros:
nao perde os pontos dificeis de prever, e as metricas de test ficam honestas.
Os splits 'train' / 'test' (1 pasta cada, RF tambem no test) seguem disponiveis.

IFN (split 'ifn_florest', uma pasta so, train e test juntos pela prop is_train)
------------------------------------------------------------------------------
Entrada: rois_regions/ifn_florest/rois_regiao_IFN_<id>          (2018)
         rois_regions/ifn_florest/rois_regiao_IFN_<id>_<ano>    (2016-2025, modo 2
         do coleta/IFN/collect_covars_IFN_fromParcelas.py; anos GEDI + so-IFN)
Saida  : rois_regions/ifn_florest_downsampled/<mesmo nome>
So o FILTRO (saidas/filtros_IFN_<BIOMA>.json, gerado pelo 0C_filtros_IFN.py),
na FC inteira da regiao, sem classe: 0.0001 <= AGB_Mg_ha <= teto IQR da Floresta.
Sem o RF de residuo: o AGB e da parcela (repetido nos ~10 pontos) e nao ha rh98.
O IFN tem anos proprios (--anos-ifn; padrao: 2018 + ANOS_NOME_IFN, 2016-2025),
independentes do --anos do GEDI. Ano sem asset de entrada so mostra 0 regioes;
a retomada pula saida que ja existe (--overwrite refaz).

A saida de todos os splits ja sai limpa: a regressao le os *_downsampled sem
reaplicar filtros.

Uso:
    python 2A_downsamples_ROIs.py --bioma Caatinga --splits gedi_florest
    python 2A_downsamples_ROIs.py --bioma Caatinga --splits ifn_florest   # IFN 2016-2025
    python 2A_downsamples_ROIs.py --bioma Caatinga --splits ifn_florest --anos-ifn 2017,2024
    python 2A_downsamples_ROIs.py --bioma Caatinga --anos 2019,2020,2021,2022,2023
    python 2A_downsamples_ROIs.py                       # pergunta o bioma
    python 2A_downsamples_ROIs.py --fonte-vars rfecv_shap --folds 5 --workers 8
    python 2A_downsamples_ROIs.py --sem-filtros         # so o downsample
"""

import argparse
import json
import math
import os
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import ee

import covars_common as cc  # PREDITORAS_X, ALVOS, RFECV_DIR, filtros

projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException:
    print('The Earth Engine package failed to initialize!')
    raise


# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
REGION_PREFIX = 'rois_regiao_'
DEFAULT_YEARS = [2019, 2020, 2021, 2022, 2023]
# Anos que podem aparecer no NOME dos assets IFN (inclui os so-IFN do coletor).
# Sem isso, rois_regiao_IFN_<id>_2016 seria lido como regiao '<id>_2016' de 2018.
ANOS_NOME_IFN = sorted(set(DEFAULT_YEARS) | set(range(2016, 2026)) - {2018})
SPLIT_IFN = 'ifn_florest'
SPLIT_GEDI = 'gedi_florest'             # train + test juntos, com is_train
DEFAULT_SPLITS = [SPLIT_GEDI, SPLIT_IFN]
IFN_PREFIX = 'rois_regiao_IFN_'
ANO_IFN = 2018                          # asset IFN sem ano no nome

# Alvos e pesos default (a nota pondera os dois erros normalizados).
ALVOS = list(cc.ALVOS)                 # ['agbd', 'rh98']
PESOS_DEFAULT = {'agbd': 0.5, 'rh98': 0.5}

# Corte e protecao de classes pequenas.
DROP_PCT_DEFAULT = 10                  # % de piores a remover por classe
MIN_CLASSE_DEFAULT = 200              # abaixo disso a classe passa inteira
MIN_TREINO = 50                        # minimo p/ treinar o RF com seguranca
MIN_FEATS = 3                          # minimo de preditoras p/ treinar
FOLDS_DEFAULT = 3                      # folds do residuo fora da amostra
WORKERS_DEFAULT = 8                    # threads que montam/submetem as tasks
ARVORES_DEFAULT = 100

# Hiperparametros do RandomForest de limpeza (rapido; nao e o modelo final).
RF_PARAMS = {
    'numberOfTrees': ARVORES_DEFAULT,
    'variablesPerSplit': None,         # None = sqrt(n variaveis), default do GEE
    'minLeafPopulation': 5,            # folhas maiores: menos decoreba, mais rapido
    'bagFraction': 0.5,
    'seed': 0,
}

# Biomas para o menu interativo.
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']


# ---------------------------------------------------------------------------
# Nomes / caminhos
# ---------------------------------------------------------------------------
def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def ask_bioma():
    """Menu de bioma (index, nome exato ou nome livre)."""
    print("Biomas disponiveis:")
    for i, b in enumerate(BIOMAS):
        print(f"  [{i}] {b}")
    while True:
        esc = input("escolha o bioma (nome ou index): ").strip()
        if esc.isdigit() and 0 <= int(esc) < len(BIOMAS):
            return BIOMAS[int(esc)]
        match = [b for b in BIOMAS if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match[0]
        if esc:
            return esc
        print("  bioma invalido; tente de novo.")


def _samples_dir(name_bioma):
    biomaU = normalize_bioma(name_bioma)
    return (f"projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
            f"{biomaU}_FOREST/SAMPLES")


def in_folder(name_bioma, split):
    return _samples_dir(name_bioma) + '/rois_regions/' + split


def out_folder(name_bioma, split):
    return _samples_dir(name_bioma) + '/rois_regions/' + split + '_downsampled'


# ---------------------------------------------------------------------------
# Listagem de assets
# ---------------------------------------------------------------------------
def _list_assets(folder):
    """Lista todos os filhos de `folder` (paginado). [] se a pasta nao existe."""
    filhos = []
    token = None
    while True:
        req = {'parent': folder}
        if token:
            req['pageToken'] = token
        try:
            resp = ee.data.listAssets(req)
        except ee.EEException:
            return filhos
        filhos.extend(resp.get('assets', []))
        token = resp.get('nextPageToken')
        if not token:
            break
    return filhos


def listar_regioes(folder, year):
    """[(region_id, asset_id)] das ROIs daquele `year` em `folder`.

    Leaf = rois_regiao_<id>_<ano>; o id fica entre o prefixo e o _<ano> final e
    pode ser numerico (7411) ou textual (reg0)."""
    sufixo = f'_{year}'
    out = []
    for a in _list_assets(folder):
        aid = a.get('id') or a.get('name')
        leaf = aid.split('/')[-1]
        if (not leaf.startswith(REGION_PREFIX) or leaf.startswith(IFN_PREFIX)
                or not leaf.endswith(sufixo)):
            continue
        region_id = leaf[len(REGION_PREFIX):-len(sufixo)]
        if region_id:
            out.append((region_id, aid))
    return out


def listar_regioes_ifn(folder, year):
    """[(region_id, asset_id)] do IFN: 2018 = rois_regiao_IFN_<id> (sem ano);
    outro ano = rois_regiao_IFN_<id>_<ano>. So e ano o ULTIMO token, se houver
    outro antes dele (id 7411 tem cara de ano; reg_05 tem '_')."""
    out = []
    for a in _list_assets(folder):
        aid = a.get('id') or a.get('name')
        leaf = aid.split('/')[-1]
        if not leaf.startswith(IFN_PREFIX):
            continue
        partes = leaf[len(IFN_PREFIX):].split('_')
        tem_ano = (len(partes) > 1 and partes[-1].isdigit()
                   and int(partes[-1]) in ANOS_NOME_IFN)
        if year == ANO_IFN and not tem_ano:
            out.append(('_'.join(partes), aid))
        elif tem_ano and int(partes[-1]) == year:
            out.append(('_'.join(partes[:-1]), aid))
    return out


def garantir_pasta(asset_id):
    """Cria FOLDER se nao existir (idempotente)."""
    try:
        ee.data.createAsset({'type': 'FOLDER'}, asset_id)
    except ee.EEException:
        pass


def asset_existe(asset_id):
    try:
        ee.data.getAsset(asset_id)
        return True
    except ee.EEException:
        return False


# ---------------------------------------------------------------------------
# Features por regiao (RFECV) + ponderacao do erro
# ---------------------------------------------------------------------------
def load_feats_region(name_bioma, region_id, fonte='rfecv'):
    """Le saidas/<fonte>/<bioma>_<id>.json -> {alvo: [features selecionadas]}.

    fonte: 'rfecv' (importancia RF) ou 'rfecv_shap' (importancia SHAP).
    Fallback (sem json ou alvo faltante): PREDITORAS_X inteira."""
    pasta = cc.RFECV_SHAP_DIR if fonte == 'rfecv_shap' else cc.RFECV_DIR
    path = os.path.join(pasta,
                        f'{normalize_bioma(name_bioma).lower()}_{region_id}.json')
    feats = {}
    try:
        with open(path, encoding='utf-8') as fp:
            data = json.load(fp)
        for alvo in ALVOS:
            sel = (data.get('alvos', {}).get(alvo, {}) or {}).get('selected')
            feats[alvo] = list(sel) if sel else list(cc.PREDITORAS_X)
    except (OSError, json.JSONDecodeError):
        print(f"    [aviso] {fonte} nao encontrado ({os.path.basename(path)}); "
              f"usando PREDITORAS_X.")
        feats = {alvo: list(cc.PREDITORAS_X) for alvo in ALVOS}
    return feats


def feats_presentes(feat_list, prop_names):
    """So as features que existem como propriedade na FeatureCollection."""
    setp = set(prop_names)
    return [f for f in feat_list if f in setp]


def ponderar_erro(z_por_alvo, pesos):
    """nota = soma(peso_alvo * z_alvo) com pesos renormalizados aos alvos usados.

    z_por_alvo: {alvo: ee.Number/prop} ja normalizado (z-score dentro da classe).
    Retorna (expr_builder, pesos_norm): mantido simples -> a combinacao real e
    feita no map server-side; aqui so devolvemos os pesos normalizados."""
    total = sum(pesos[a] for a in z_por_alvo) or 1.0
    return {a: pesos[a] / total for a in z_por_alvo}


# ---------------------------------------------------------------------------
# Filtros do EDA no GEE (espelha covars_common.aplicar_filtros / template JS)
# ---------------------------------------------------------------------------
def _num_ou_none(v):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else v


def regra_suportada(regra):
    """So regras 'drop' de limiar (absoluto/iqr/percentil/zmad) rodam no GEE."""
    if not regra.get('enabled', True):
        return False
    if regra.get('tipo') or regra.get('action', 'drop') != 'drop':
        print(f"    [aviso] regra nao suportada no GEE, ignorada: {regra}")
        return False
    return True


def filtro_escopo(scope):
    """{'mapbiomas_lulc': 3} -> ee.Filter.eq (and entre chaves). None sem scope."""
    if not scope:
        return None
    fs = [ee.Filter.eq(k, v) for k, v in scope.items()]
    return fs[0] if len(fs) == 1 else ee.Filter.And(*fs)


def limites_regra(fc, regra, escopo):
    """(low, high) da regra; limiar por metodo calculado DENTRO do escopo."""
    v = regra['var']
    sub = fc.filter(escopo) if escopo else fc
    metodo = regra.get('method')
    if metodo is None:
        return _num_ou_none(regra.get('min')), _num_ou_none(regra.get('max'))
    if metodo == 'iqr':
        k = regra.get('k', 1.5)
        q = ee.Dictionary(sub.reduceColumns(
            ee.Reducer.percentile([25, 75], ['q1', 'q3']), [v]))
        q1, q3 = ee.Number(q.get('q1')), ee.Number(q.get('q3'))
        d = q3.subtract(q1).multiply(k)
        return q1.subtract(d), q3.add(d)
    if metodo in ('percentil', 'clip'):
        lo, hi = regra.get('p_low', 0.01), regra.get('p_high', 0.99)
        p = ee.Dictionary(sub.reduceColumns(
            ee.Reducer.percentile([lo * 100, hi * 100], ['lo', 'hi']), [v]))
        return ee.Number(p.get('lo')), ee.Number(p.get('hi'))
    if metodo == 'zmad':
        kz = regra.get('k', 3.5)
        med = ee.Number(sub.reduceColumns(ee.Reducer.median(), [v]).get('median'))
        mad = ee.Number(sub.map(
            lambda f: f.set('_dev', ee.Number(f.get(v)).subtract(med).abs()))
            .reduceColumns(ee.Reducer.median(), ['_dev']).get('median')).max(1e-9)
        dz = mad.multiply(kz * 1.4826)
        return med.subtract(dz), med.add(dz)
    raise ValueError(f'method desconhecido: {metodo!r}')


def aplicar_regra(fc, regra):
    escopo = filtro_escopo(regra.get('scope'))
    low, high = limites_regra(fc, regra, escopo)
    side = regra.get('side', 'both')
    conds = []
    if side in ('both', 'lower') and low is not None:
        conds.append(ee.Filter.gte(regra['var'], low))
    if side in ('both', 'upper') and high is not None:
        conds.append(ee.Filter.lte(regra['var'], high))
    if not conds:
        return fc
    dentro = conds[0] if len(conds) == 1 else ee.Filter.And(*conds)
    # Fora do escopo a amostra passa; dentro, precisa estar entre os limites.
    return fc.filter(ee.Filter.Or(escopo.Not(), dentro) if escopo else dentro)


def aplicar_filtros_ee(fc, regras, prop_names):
    """Cadeia de regras da regiao. Pula regra cuja variavel nao existe na FC
    (no GEE o filtro em propriedade ausente descartaria tudo)."""
    props = set(prop_names)
    n_ok = 0
    for regra in regras:
        if not regra_suportada(regra):
            continue
        if regra.get('var') not in props:
            print(f"    [aviso] regra pulada: coluna {regra.get('var')!r} ausente na FC")
            continue
        fc = aplicar_regra(fc, regra)
        n_ok += 1
    return fc, n_ok


# ---------------------------------------------------------------------------
# Limpeza de uma classe: RF + residuo fora da amostra + corte por percentil
# ---------------------------------------------------------------------------
def make_rf(n_arvores):
    params = dict(RF_PARAMS, numberOfTrees=n_arvores)
    return ee.Classifier.smileRandomForest(**params).setOutputMode('REGRESSION')


def predizer_oof(fcFold, alvo, feats, pred_col, n_folds, n_arvores):
    """Predicao fora da amostra: cada fold predito por RF treinado nos demais."""
    if n_folds <= 1:
        clf = make_rf(n_arvores).train(fcFold, alvo, feats)
        return fcFold.classify(clf, pred_col)
    partes = []
    for k in range(n_folds):
        treino = fcFold.filter(ee.Filter.neq('_fold', k))
        teste = fcFold.filter(ee.Filter.eq('_fold', k))
        clf = make_rf(n_arvores).train(treino, alvo, feats)
        partes.append(teste.classify(clf, pred_col))
    return ee.FeatureCollection(partes).flatten()


def limpar_classe(fcCls, alvos_feats, pesos, drop_pct, n_folds, n_arvores):
    """RF-regressao (fora da amostra) + nota ponderada + corte por percentil.

    Retorna a FeatureCollection filtrada (com colunas temporarias, removidas
    depois no select do chamador)."""
    # Folds fixos para todos os alvos da classe.
    fcErr = (fcCls.randomColumn('_rnd', RF_PARAMS['seed'])
             .map(lambda f: f.set('_fold', ee.Number(f.get('_rnd'))
                                  .multiply(n_folds).floor())))
    z_cols = {}
    for alvo, feats in alvos_feats.items():
        pred_col = f'pred_{alvo}'
        err_col = f'err_{alvo}'
        z_col = f'z_{alvo}'
        fcErr = predizer_oof(fcErr, alvo, feats, pred_col, n_folds, n_arvores)

        def _err(ft, a=alvo, pc=pred_col, ec=err_col):
            return ft.set(ec, ee.Number(ft.get(pc)).subtract(ee.Number(ft.get(a))).abs())
        fcErr = fcErr.map(_err)

        # z-score do erro dentro da classe (media/desvio server-side).
        stats = ee.Dictionary(fcErr.reduceColumns(
            ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True),
            [err_col]))
        mean = ee.Number(stats.get('mean'))
        std = ee.Number(stats.get('stdDev'))

        def _z(ft, ec=err_col, zc=z_col, m=mean, s=std):
            e = ee.Number(ft.get(ec))
            z = ee.Algorithms.If(s.eq(0), 0, e.subtract(m).divide(s))
            return ft.set(zc, z)
        fcErr = fcErr.map(_z)
        z_cols[alvo] = z_col

    pesos_norm = ponderar_erro(z_cols, pesos)

    def _nota(ft):
        soma = ee.Number(0)
        for alvo, zc in z_cols.items():
            soma = soma.add(ee.Number(ft.get(zc)).multiply(pesos_norm[alvo]))
        return ft.set('nota_erro', soma)
    fcErr = fcErr.map(_nota)

    # Corte por percentil: mantem os (100 - drop_pct)% de MENOR nota.
    keep = int(round(100 - drop_pct))
    thr = ee.Number(ee.Dictionary(fcErr.reduceColumns(
        ee.Reducer.percentile([keep]), ['nota_erro'])).get(f'p{keep}'))
    return fcErr.filter(ee.Filter.lte('nota_erro', thr))


def limpar_asset(asset_in, asset_out, name_bioma, region_id, cfg, mapa_regras,
                 gedi_florest=False, asset_test=None):
    """Filtra (EDA) + limpa por classe uma ROI (regiao/ano) e exporta o asset.

    gedi_florest=True: asset_in = train e asset_test = test (ou None) da mesma
    regiao/ano. Marca is_train, aplica os filtros no train+test juntos, mas o RF
    de residuo so treina e corta no TRAIN; o test passa so pelos filtros (nao
    perde os pontos dificeis -> metricas de test honestas). Sai 1 asset."""
    nome = asset_out.split('/')[-1]
    log = [f"# regiao {region_id} -> {nome}"]

    def fim(msg):
        print('\n'.join(log + [f"    {msg}"]), flush=True)

    if not cfg.overwrite and asset_existe(asset_out):
        return fim('[ja existe]; pulando.')

    fc = ee.FeatureCollection(asset_in)
    try:
        prop_names = fc.first().propertyNames().getInfo()
    except ee.EEException as e:
        return fim(f'[aviso] FC vazia ou ilegivel ({e}); pulando.')

    if gedi_florest:
        fc = fc.map(lambda f: f.set('is_train', True))
        if asset_test:
            fc = fc.merge(ee.FeatureCollection(asset_test)
                          .map(lambda f: f.set('is_train', False)))
        else:
            log.append('    [aviso] sem asset de test; so train.')
        prop_names = list(dict.fromkeys(prop_names + ['is_train']))

    # 0) filtros do EDA da regiao (fallback default).
    if cfg.filtros:
        regras = cc.resolver_regras(mapa_regras, region_id)
        origem = ('regiao' if str(region_id) in mapa_regras['por_regiao'] else 'default')
        fcF, n_regras = aplicar_filtros_ee(fc, regras, prop_names)
        log.append(f"    filtros: {n_regras} regra/s ({origem})")
    else:
        fcF = fc

    # gedi_florest: o RF so ve o train; o test filtrado volta inteiro no fim.
    fcTest = None
    if gedi_florest:
        fcTest = fcF.filter(ee.Filter.eq('is_train', False))
        fcF = fcF.filter(ee.Filter.eq('is_train', True))

    # Features por alvo (RFECV), filtradas as presentes na FC.
    feats_raw = load_feats_region(name_bioma, region_id, cfg.fonte_vars)
    alvos_feats = {}
    for alvo in ALVOS:
        if alvo not in prop_names:
            log.append(f"    [aviso] alvo {alvo!r} ausente na FC; ignorando esse alvo.")
            continue
        fp = feats_presentes(feats_raw.get(alvo, []), prop_names)
        if len(fp) < MIN_FEATS:
            log.append(f"    [aviso] poucas features p/ {alvo} ({len(fp)}); ignorando.")
            continue
        alvos_feats[alvo] = fp
    if not alvos_feats:
        return fim('[aviso] nenhum alvo utilizavel; pulando.')
    log.append('    vars: ' + ', '.join(f'{a}={len(v)}' for a, v in alvos_feats.items())
               + f' ({cfg.fonte_vars})')

    # Contagens numa so ida ao servidor (bruto, filtrado, classes).
    contagens = {'n0': fc.size(), 'n1': fcF.size(),
                 'hist': fcF.aggregate_histogram('classe')}
    if gedi_florest:
        contagens.update({
            'n0': fc.filter(ee.Filter.eq('is_train', True)).size(),
            't0': fc.filter(ee.Filter.eq('is_train', False)).size(),
            't1': fcTest.size()})
    try:
        info = ee.Dictionary(contagens).getInfo()
    except ee.EEException as e:
        return fim(f'[aviso] sem campo classe ou erro nos filtros ({e}); pulando.')
    log.append(f"    {'train: ' if gedi_florest else 'amostras: '}"
               f"{info['n0']} -> {info['n1']} apos filtros")
    if gedi_florest:
        log.append(f"    test : {info['t0']} -> {info['t1']} apos filtros (sem RF)")

    lista_fc = []
    for cls_key, count in info['hist'].items():
        cls = int(float(cls_key))
        n = int(count)
        fcCls = fcF.filter(ee.Filter.eq('classe', cls))
        if n < max(cfg.min_classe, MIN_TREINO):
            log.append(f"    classe {cls}: {n} (< {cfg.min_classe}); passa inteira.")
            lista_fc.append(fcCls)
            continue
        log.append(f"    classe {cls}: {n}; RF ({cfg.folds} folds) + corte {cfg.drop}% pior.")
        lista_fc.append(limpar_classe(fcCls, alvos_feats, cfg.pesos, cfg.drop,
                                      cfg.folds, cfg.arvores))
    if fcTest is not None:
        lista_fc.append(fcTest)
    if not lista_fc:
        return fim('[aviso] nada a exportar; pulando.')

    # Achata e remove colunas temporarias (mantem so as originais).
    final = ee.FeatureCollection(lista_fc).flatten().select(prop_names)
    task = ee.batch.Export.table.toAsset(
        collection=final, description=nome, assetId=asset_out)
    task.start()
    fim(f'-> exportando {nome}')


# ---------------------------------------------------------------------------
# IFN: so o filtro de AGB, na FC inteira da regiao (sem classe)
# ---------------------------------------------------------------------------
def filtrar_ifn_asset(asset_in, asset_out, region_id, cfg, mapa_regras):
    """Filtros IFN (filtros_IFN_<BIOMA>.json) numa ROI IFN e exporta o asset."""
    nome = asset_out.split('/')[-1]
    log = [f"# IFN regiao {region_id} -> {nome}"]

    def fim(msg):
        print('\n'.join(log + [f"    {msg}"]), flush=True)

    if not cfg.overwrite and asset_existe(asset_out):
        return fim('[ja existe]; pulando.')

    fc = ee.FeatureCollection(asset_in)
    try:
        prop_names = fc.first().propertyNames().getInfo()
    except ee.EEException as e:
        return fim(f'[aviso] FC vazia ou ilegivel ({e}); pulando.')
    faltam = [p for p in ('fid', 'AGB_Mg_ha') if p not in prop_names]
    if faltam:
        return fim(f'[aviso] sem {faltam} na FC; pulando.')

    if cfg.filtros:
        regras = cc.resolver_regras(mapa_regras, region_id)
        fcF, n_regras = aplicar_filtros_ee(fc, regras, prop_names)
        log.append(f"    filtros IFN: {n_regras} regra/s")
    else:
        fcF = fc

    try:
        info = ee.Dictionary({
            'n0': fc.size(), 'n1': fcF.size(),
            'p0': fc.aggregate_count_distinct('fid'),
            'p1': fcF.aggregate_count_distinct('fid')}).getInfo()
    except ee.EEException as e:
        return fim(f'[aviso] erro nos filtros ({e}); pulando.')
    log.append(f"    pontos: {info['n0']} -> {info['n1']} | "
               f"parcelas: {info['p0']} -> {info['p1']}")
    if not info['n1']:
        return fim('[aviso] nada a exportar; pulando.')

    task = ee.batch.Export.table.toAsset(
        collection=fcF, description=nome, assetId=asset_out)
    task.start()
    fim(f'-> exportando {nome}')


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bioma', default=None, help='bioma alvo (padrao: prompt)')
    ap.add_argument('--anos', default=None,
                    help='anos separados por virgula '
                         f'(padrao: {",".join(map(str, DEFAULT_YEARS))})')
    ap.add_argument('--anos-ifn', default=None,
                    help='anos do IFN separados por virgula (2018 = asset sem ano; '
                         'padrao: 2018 + ' + ','.join(map(str, ANOS_NOME_IFN)) + ')')
    ap.add_argument('--splits', default=','.join(DEFAULT_SPLITS),
                    help=f'{SPLIT_GEDI},{SPLIT_IFN} (padrao: os dois); '
                         f'train,test = modo antigo, 1 pasta por split')
    ap.add_argument('--drop', type=float, default=DROP_PCT_DEFAULT,
                    help=f'%% piores a remover por classe (padrao {DROP_PCT_DEFAULT})')
    ap.add_argument('--min-classe', type=int, default=MIN_CLASSE_DEFAULT,
                    help=f'abaixo disso a classe passa inteira (padrao {MIN_CLASSE_DEFAULT})')
    ap.add_argument('--peso-agbd', type=float, default=PESOS_DEFAULT['agbd'],
                    help='peso do erro de agbd na nota (padrao 0.5)')
    ap.add_argument('--peso-rh98', type=float, default=PESOS_DEFAULT['rh98'],
                    help='peso do erro de rh98 na nota (padrao 0.5)')
    ap.add_argument('--fonte-vars', choices=['rfecv', 'rfecv_shap'], default='rfecv',
                    help='variaveis selecionadas usadas no RF (padrao rfecv)')
    ap.add_argument('--folds', type=int, default=FOLDS_DEFAULT,
                    help=f'folds do residuo fora da amostra (1 = in-sample; '
                         f'padrao {FOLDS_DEFAULT})')
    ap.add_argument('--arvores', type=int, default=ARVORES_DEFAULT,
                    help=f'arvores do RF de limpeza (padrao {ARVORES_DEFAULT})')
    ap.add_argument('--sem-filtros', action='store_true',
                    help='NAO aplica os filtros do EDA antes do downsample')
    ap.add_argument('--workers', type=int, default=WORKERS_DEFAULT,
                    help=f'threads montando/submetendo tasks (padrao {WORKERS_DEFAULT})')
    ap.add_argument('--overwrite', action='store_true',
                    help='reprocessa assets ja existentes na saida')
    args = ap.parse_args()

    bioma = args.bioma or ask_bioma()
    anos = ([int(a) for a in args.anos.replace(' ', '').split(',') if a]
            if args.anos else list(DEFAULT_YEARS))
    anos_ifn = (sorted({int(a) for a in args.anos_ifn.replace(' ', '').split(',') if a})
                if args.anos_ifn else sorted({ANO_IFN} | set(ANOS_NOME_IFN)))
    fora = [a for a in anos_ifn if a != ANO_IFN and a not in ANOS_NOME_IFN]
    if fora:
        sys.exit(f'[erro] --anos-ifn fora de ANOS_NOME_IFN ({ANOS_NOME_IFN}): {fora}')
    splits = [s.strip() for s in args.splits.split(',') if s.strip()]
    cfg = argparse.Namespace(
        pesos={'agbd': args.peso_agbd, 'rh98': args.peso_rh98}, drop=args.drop,
        min_classe=args.min_classe, fonte_vars=args.fonte_vars, folds=args.folds,
        arvores=args.arvores, filtros=not args.sem_filtros, overwrite=args.overwrite)

    filtros_json = cc.caminho_filtros(normalize_bioma(bioma))
    mapa_regras = cc.carregar_mapa_regras(filtros_json)
    splits_gedi = [s for s in splits if s != SPLIT_IFN]
    if cfg.filtros and splits_gedi and not (mapa_regras['default'] or mapa_regras['por_regiao']):
        sys.exit(f'[erro] filtros nao encontrados: {filtros_json} '
                 f'(rode 0_/0B_ ou use --sem-filtros)')
    filtros_ifn_json = os.path.join(cc.SAIDAS_DIR, f'filtros_IFN_{normalize_bioma(bioma)}.json')
    mapa_ifn = cc.carregar_mapa_regras(filtros_ifn_json)
    if cfg.filtros and SPLIT_IFN in splits and not mapa_ifn['default']:
        sys.exit(f'[erro] filtros IFN nao encontrados: {filtros_ifn_json} '
                 f'(rode 0C_filtros_IFN.py ou use --sem-filtros)')

    print(f"bioma: {bioma} ({normalize_bioma(bioma)}) | anos: {anos} | splits: {splits}")
    print(f"filtros: {os.path.basename(filtros_json) if cfg.filtros else 'DESLIGADOS'}"
          + (f" ({len(mapa_regras['por_regiao'])} regioes calibradas)" if cfg.filtros else ''))
    if SPLIT_IFN in splits:
        print(f"filtros IFN: {os.path.basename(filtros_ifn_json) if cfg.filtros else 'DESLIGADOS'}"
              f" | anos IFN: {anos_ifn}")
    print(f"RF: {cfg.arvores} arvores, {cfg.folds} folds | vars: {cfg.fonte_vars} | "
          f"corte: {cfg.drop}% pior por classe | min-classe: {cfg.min_classe} | "
          f"pesos: {cfg.pesos} | workers: {args.workers}")

    tarefas = []   # (funcao, args)
    for split in splits:
        fin, fout = in_folder(bioma, split), out_folder(bioma, split)
        garantir_pasta(fout)
        if split == SPLIT_GEDI:
            # train + test da mesma regiao/ano -> 1 asset com is_train.
            for year in anos:
                trs = listar_regioes(in_folder(bioma, 'train'), year)
                tes = dict(listar_regioes(in_folder(bioma, 'test'), year))
                print(f"[{split} {year}] {len(trs)} regiao(oes) train, "
                      f"{len(tes)} test")
                for region_id, asset_tr in trs:
                    asset_out = f"{fout}/{asset_tr.split('/')[-1]}"
                    tarefas.append((limpar_asset,
                                    (asset_tr, asset_out, bioma, region_id, cfg,
                                     mapa_regras, True, tes.get(region_id))))
            continue
        ifn = split == SPLIT_IFN
        for year in (anos_ifn if ifn else anos):
            regioes = listar_regioes_ifn(fin, year) if ifn else listar_regioes(fin, year)
            print(f"[{split} {year}] {len(regioes)} regiao(oes) em {fin}")
            for region_id, asset_in in regioes:
                # saida com o mesmo nome da entrada (IFN 2018 nao tem ano no nome)
                asset_out = f"{fout}/{asset_in.split('/')[-1]}"
                if ifn:
                    tarefas.append((filtrar_ifn_asset,
                                    (asset_in, asset_out, region_id, cfg, mapa_ifn)))
                else:
                    tarefas.append((limpar_asset,
                                    (asset_in, asset_out, bioma, region_id, cfg, mapa_regras)))

    print(f"\n{len(tarefas)} asset(s) para processar.\n")
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(fn, *fargs) for fn, fargs in tarefas]
        for f in futs:
            try:
                f.result()
            except Exception as e:  # noqa: BLE001 - uma regiao nao derruba as outras
                print(f"    [erro] {e}", flush=True)

    print("\nconcluido. Acompanhe as tasks no painel de Tasks do Earth Engine.")


if __name__ == "__main__":
    main()
