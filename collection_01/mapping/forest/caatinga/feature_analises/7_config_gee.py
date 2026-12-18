#!/usr/bin/env python
"""7_config_gee.py

Gera o script GEE (Code Editor) de predicao on-the-fly de agbd e rh98 de UM
bioma, pronto para colar: injeta a CONFIG no template
Florestas/maps_gee/predicao/predicao_onthefly_template.js.

CONFIG vem de:
  - saidas/rfecv/_vars_top_por_bioma_detalhe.json          (5_vars_top_por_bioma.py)
      -> variaveis selecionadas por alvo;
  - saidas/best_params/_params_top_por_bioma_detalhe.json  (6_params_top_por_bioma.py)
      -> modelo + hiperparametros por alvo, traduzidos sklearn -> ee.Classifier;
  - saidas/filtros_<BIOMA>_repr.json (ou filtros_<BIOMA>.json, cc.caminho_filtros)
      -> cadeia de regras de limpeza das amostras (default + por regiao).

Amostras (USAR_DOWNSAMPLED):
  True  -> rois_regions/{train,test}_downsampled (saida do 2A_downsamples_ROIs.py,
           JA FILTRADA pelo EDA + limpa por residuo). O template NAO reaplica os
           filtros (ja_filtrado=true): regras iqr/percentil cortariam de novo.
  False -> rois_regions/{train,test} originais; o template aplica os filtros.

Traducao sklearn -> GEE:
  RandomForest -> smileRandomForest: n_estimators->numberOfTrees,
      max_features->variablesPerSplit ('sqrt'->null, fracao f->round(f*p)),
      min_samples_leaf->minLeafPopulation, max_depth->maxNodes (2**depth, null se
      None ou > MAX_NODES_LIVRE), bagFraction=1.0 (bootstrap, como o sklearn).
  GradBoost    -> smileGradientTreeBoost: n_estimators->numberOfTrees,
      learning_rate->shrinkage, subsample->samplingRate, max_depth->maxNodes.
  SVM          -> libsvm EPSILON_SVR/RBF: C->cost, gamma ('scale'->1/p, valido
      porque o script padroniza as bandas, como o StandardScaler do Pipeline).

Saida: Florestas/maps_gee/predicao/predicao_<bioma>.js

Uso:
  python 7_config_gee.py
"""
from __future__ import annotations

import os
import sys
import json
import math

import covars_common as cc

BIOMA = 'PANTANAL'
ANO = 2023
MAX_NODES_LIVRE = 10000   # max_depth com 2**depth acima disso vira arvore livre (null)
MAX_ARVORES_GTB = 90      # teto de numberOfTrees do smileGradientTreeBoost (custo no GEE)
MAX_ARVORES_RF = 270      # teto de numberOfTrees do smileRandomForest (custo no GEE)
MODELO_GEE = None         # None: best_model do consenso; ou 'GradBoost'/'RandomForest'/'SVM'
USAR_DOWNSAMPLED = True   # True: amostras do 2A (ja filtradas); False: originais + filtros

# Nome do bioma na prop 'Bioma' do asset limite_biomas_IBGE_2026.
NOME_IBGE = {'AMAZONIA': 'Amazônia', 'CAATINGA': 'Caatinga', 'CERRADO': 'Cerrado',
             'MATAATLANTICA': 'Mata Atlântica', 'PAMPA': 'Pampa', 'PANTANAL': 'Pantanal'}

VARS_JSON = os.path.join(cc.RFECV_DIR, '_vars_top_por_bioma_detalhe.json')
PARAMS_JSON = os.path.join(cc.SAIDAS_DIR, 'best_params', '_params_top_por_bioma_detalhe.json')

PREDICAO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'maps_gee', 'predicao')
TEMPLATE = os.path.join(PREDICAO_DIR, 'predicao_onthefly_template.js')
MARCADOR = '/*@@CONFIG@@*/'

CHAVES_REGRA = ('var', 'min', 'max', 'method', 'k', 'p_low', 'p_high', 'side', 'scope')


def _max_nodes(depth):
    if depth is None or 2 ** int(depth) > MAX_NODES_LIVRE:
        return None
    return 2 ** int(depth)


def traduzir_modelo(nome: str, params: dict, p: int) -> dict:
    """Hiperparametros sklearn (sem prefixo model__) -> argumentos do ee.Classifier."""
    if nome == 'RandomForest':
        mf = params.get('max_features', 'sqrt')
        if mf in ('sqrt', 'auto'):
            vps = None
        elif mf == 'log2':
            vps = max(1, round(math.log2(p)))
        else:
            vps = max(1, round(float(mf) * p))
        n = int(params.get('n_estimators', 100))
        if n > MAX_ARVORES_RF:
            print(f'  [aviso] RF com {n} arvores cortado para {MAX_ARVORES_RF}')
            n = MAX_ARVORES_RF
        return {'tipo': 'smileRandomForest', 'args': {
            'numberOfTrees': n,
            'variablesPerSplit': vps,
            'minLeafPopulation': int(params.get('min_samples_leaf', 1)),
            'bagFraction': 1.0,
            'maxNodes': _max_nodes(params.get('max_depth')),
            'seed': 42}, 'padronizar': False}
    if nome == 'GradBoost':
        n = int(params.get('n_estimators', 100))
        if n > MAX_ARVORES_GTB:
            print(f'  [aviso] GTB com {n} arvores cortado para {MAX_ARVORES_GTB}; '
                  f'o learning_rate {params.get("learning_rate")} foi escolhido para '
                  f'mais arvores (rode o 3A com a grade nova)')
            n = MAX_ARVORES_GTB
        return {'tipo': 'smileGradientTreeBoost', 'args': {
            'numberOfTrees': n,
            'shrinkage': float(params.get('learning_rate', 0.1)),
            'samplingRate': float(params.get('subsample', 1.0)),
            'maxNodes': _max_nodes(params.get('max_depth', 3)),
            'loss': 'LeastSquares',
            'seed': 42}, 'padronizar': False}
    if nome == 'SVM':
        gamma = params.get('gamma', 'scale')
        gamma = 1.0 / p if gamma == 'scale' else float(gamma)
        return {'tipo': 'libsvm', 'args': {
            'svmType': 'EPSILON_SVR', 'kernelType': 'RBF',
            'gamma': gamma, 'cost': float(params.get('C', 1.0))}, 'padronizar': True}
    raise ValueError(f'modelo sem traducao para o GEE: {nome}')


def limpar_regra(regra: dict) -> dict | None:
    """So o que o JS usa; inf -> null (JSON valido). None = regra ignorada."""
    if not regra.get('enabled', True):
        return None
    if regra.get('tipo') or regra.get('action', 'drop') != 'drop':
        print(f'  [aviso] regra nao suportada no GEE, ignorada: {regra}')
        return None
    out = {}
    for k in CHAVES_REGRA:
        if k in regra:
            v = regra[k]
            out[k] = None if isinstance(v, float) and not math.isfinite(v) else v
    return out


def regras_js(regras: list[dict]) -> list[dict]:
    return [r for r in map(limpar_regra, regras) if r is not None]


def main():
    vars_b = cc.carregar_json(VARS_JSON)['biomas'].get(BIOMA)
    params_b = cc.carregar_json(PARAMS_JSON)['biomas'].get(BIOMA)
    faltam = [n for n, x in (('variaveis', vars_b), ('parametros', params_b)) if not x]
    if faltam:
        print(f'[erro] {BIOMA} sem {" e ".join(faltam)}: rode o '
              f'{"5_vars_top_por_bioma.py" if not vars_b else "6_params_top_por_bioma.py"} '
              f'(e antes o 2_/3A_ do bioma).')
        return 1

    caminho_filtros = cc.caminho_filtros(BIOMA)
    filtros = cc.carregar_json(caminho_filtros)

    alvos = {}
    for alvo in cc.ALVOS:
        vs = vars_b['alvos'][alvo]['selecionadas']
        pa = params_b[alvo]
        nome = MODELO_GEE or pa['best_model']
        params = pa['params_por_modelo'][nome] if MODELO_GEE else pa['params']
        alvos[alvo] = {'vars': vs,
                       'modelo_sklearn': nome,
                       'params_sklearn': params,
                       'modelo': traduzir_modelo(nome, params, len(vs))}
        print(f'{alvo}: {len(vs)} vars | {nome} -> '
              f'{alvos[alvo]["modelo"]["tipo"]} {alvos[alvo]["modelo"]["args"]}')

    config = {
        'bioma': BIOMA,
        'bioma_ibge': NOME_IBGE[BIOMA],
        'ano': ANO,
        'samples_dir': ('projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/'
                        f'{BIOMA}_FOREST/SAMPLES/rois_regions'),
        'pastas': ({'train': 'train_downsampled', 'test': 'test_downsampled'}
                   if USAR_DOWNSAMPLED else {'train': 'train', 'test': 'test'}),
        'ja_filtrado': USAR_DOWNSAMPLED,
        'filtros_origem': os.path.basename(caminho_filtros),
        'alvos': alvos,
        'filtros': {'default': regras_js(filtros['default']),
                    'por_regiao': {reg: regras_js(r)
                                   for reg, r in filtros['por_regiao'].items()}},
    }

    with open(TEMPLATE, encoding='utf-8') as f:
        tpl = f.read()
    assert tpl.count(MARCADOR) == 1, f'marcador {MARCADOR} ausente no template'
    bloco = 'var CONFIG = ' + json.dumps(config, ensure_ascii=False, indent=2,
                                          allow_nan=False) + ';'
    saida = os.path.join(PREDICAO_DIR, f'predicao_{BIOMA.lower()}.js')
    with open(saida, 'w', encoding='utf-8') as f:
        f.write(tpl.replace(MARCADOR, bloco))

    print(f'\namostras: rois_regions/{config["pastas"]["train"]} e '
          f'{config["pastas"]["test"]}')
    if USAR_DOWNSAMPLED:
        print('filtros: ja aplicados pelo 2A (o script GEE nao reaplica)')
    else:
        print(f'filtros: {os.path.basename(caminho_filtros)} '
              f'({len(config["filtros"]["por_regiao"])} regioes)')
    print(f'salvo em {saida}\nCole o arquivo inteiro no GEE Code Editor e rode.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
