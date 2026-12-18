#!/usr/bin/env python
"""3A_best_params.py

Copia em LOTE do 3_modelos.ipynb: para cada REGIAO e cada ALVO (agbd, rh98),
compara RandomForest x SVM x GradientBoosting, faz o fine-tuning com
HalvingGridSearchCV (successive halving: mesma grade do GridSearch, mais rapido),
ELEGE o melhor modelo pelo R2 no test/ da bacia e SALVA os hiperparametros
otimos em JSON.

Mesma cadeia dos outros fluxos:
  carregar train+test (por regiao) -> aplicar filtros (saidas/filtros.json)
  -> montar X/y (whitelist PREDITORAS_X) -> restringir as features do RFECV
  (saidas/rfecv/<bioma>_<regiao>.json, por alvo) -> tuning por modelo
  -> escolhe o de maior R2 no test -> grava saidas/best_params/<bioma>_<reg>_<alvo>.json

Saida JSON (por regiao/alvo):
  {bioma, regiao, alvo, n_train, n_test, n_features, features,
   best_model, best_params, cv_r2, test:{R2,RMSE,MAE},
   modelos:{<nome>:{best_params, cv_r2, R2, RMSE, MAE}}}

A configuracao e por PERGUNTAS interativas (input), como o 2_rfecv_parallel.py:
cada parametro mostra o default e ENTER mantem. As regioes sao processadas em
serie, uma de cada vez.

Uso:
  python 3A_best_params.py        # responde as perguntas
"""
from __future__ import annotations

import os
import sys
import warnings

import numpy as np

warnings.filterwarnings('ignore')

from sklearn.model_selection import KFold
from sklearn.experimental import enable_halving_search_cv  # noqa: F401
from sklearn.model_selection import HalvingGridSearchCV, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

import covars_common as cc

RANDOM_STATE = 42
CV = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
SCORING = 'r2'

# Abaixo disso o HalvingGridSearchCV fica instavel (poucas amostras por fold);
# cai para GridSearchCV exaustivo.
MIN_PARA_HALVING = 80
MIN_TREINO = 30  # abaixo disso nao vale treinar/tunar

OUT_DIR = os.path.join(cc.SAIDAS_DIR, 'best_params')


# ---------------------------------------------------------------------------
# Modelos e grades (espelham a celula 6 do notebook)
# ---------------------------------------------------------------------------
def make_models():
    return {
        'RandomForest': RandomForestRegressor(
            n_estimators=400, random_state=RANDOM_STATE, n_jobs=-1),
        'SVM': SVR(kernel='rbf'),
        'GradBoost': GradientBoostingRegressor(random_state=RANDOM_STATE),
    }


PARAM_GRIDS = {
    # RF no GEE: no maximo 270 arvores.
    'RandomForest': {'model__n_estimators': [90, 180, 270],
                     'model__max_depth': [None, 20, 40],
                     'model__max_features': ['sqrt', 0.5, 1.0],
                     'model__min_samples_leaf': [1, 2, 5]},
    'SVM': {'model__C': [1, 10, 100],
            'model__gamma': ['scale', 0.01, 0.1],
            'model__kernel': ['rbf']},
    # GTB no GEE fica caro: no maximo 90 arvores. Com poucas arvores o
    # learning_rate precisa subir (0.2) para compensar.
    'GradBoost': {'model__n_estimators': [30, 60, 90],
                  'model__learning_rate': [0.05, 0.1, 0.2],
                  'model__max_depth': [2, 3, 5],
                  'model__subsample': [0.8, 1.0]},
}


def evaluate(y_true, y_pred):
    return {'R2': float(r2_score(y_true, y_pred)),
            'RMSE': float(np.sqrt(mean_squared_error(y_true, y_pred))),
            'MAE': float(mean_absolute_error(y_true, y_pred))}


def _to_native(obj):
    """Converte tipos numpy -> nativos p/ serializar em JSON."""
    if isinstance(obj, dict):
        return {k: _to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_native(v) for v in obj]
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    return obj


# ---------------------------------------------------------------------------
# Busca de hiperparametros
# ---------------------------------------------------------------------------
def buscar(pipe, grid, n_train):
    """HalvingGridSearchCV (successive halving); fallback GridSearchCV se pouco dado."""
    if n_train >= MIN_PARA_HALVING:
        return HalvingGridSearchCV(
            pipe, grid, cv=CV, scoring=SCORING, factor=3,
            random_state=RANDOM_STATE, n_jobs=-1)
    return GridSearchCV(pipe, grid, cv=CV, scoring=SCORING, n_jobs=-1)


# ---------------------------------------------------------------------------
# Um (regiao, alvo)
# ---------------------------------------------------------------------------
def processar(bioma, regiao, alvo, dados, mapa_regras, overwrite):
    out_path = os.path.join(OUT_DIR, f'{bioma.lower()}_{regiao}_{alvo}.json')
    if not overwrite and os.path.exists(out_path):
        print(f'  [ja existe] {os.path.basename(out_path)}; pulando.')
        return

    # Carga train+test da regiao + cadeia de filtros calibrada DESTA regiao.
    try:
        df_train, _ = cc.carregar(f'{dados}/{bioma}_train', regiao)
        df_test, _ = cc.carregar(f'{dados}/{bioma}_test', regiao)
    except AssertionError as e:
        print(f'  [aviso] {regiao}/{alvo}: {e}; pulando.')
        return
    regras = cc.resolver_regras(mapa_regras, regiao)   # regiao -> default
    if regras:
        df_train, _ = cc.aplicar_filtros(df_train, regras, verbose=False)
        df_test, _ = cc.aplicar_filtros(df_test, regras, verbose=False)

    if alvo not in df_train.columns or alvo not in df_test.columns:
        print(f'  [aviso] alvo {alvo!r} ausente em {regiao}; pulando.')
        return

    # X/y (whitelist), alinhamento train/test.
    Xtr_raw, y_train = cc.montar_Xy(df_train, target=alvo, keep_cols=cc.PREDITORAS_X)
    Xte_raw, y_test = cc.montar_Xy(df_test, target=alvo, keep_cols=cc.PREDITORAS_X)
    X_train, y_train, X_test, y_test, feats = cc.alinhar_train_test(
        Xtr_raw, y_train, Xte_raw, y_test)

    # Features do RFECV para este alvo (json com bioma no nome).
    rf_json = os.path.join(cc.RFECV_DIR, f'{bioma.lower()}_{regiao}.json')
    if os.path.exists(rf_json):
        dados_rf = cc.carregar_json(rf_json)
        sel = (dados_rf.get('alvos', {}).get(alvo, {}) or {}).get('selected', [])
        selected = [c for c in sel if c in X_train.columns]
    else:
        selected = []
    if not selected:
        selected = list(feats)
        print(f'  [aviso] {regiao}/{alvo}: sem RFECV; usando {len(selected)} features.')

    if len(X_train) < MIN_TREINO or len(X_test) < 1 or not selected:
        print(f'  [aviso] {regiao}/{alvo}: dados insuficientes '
              f'(train={len(X_train)}, test={len(X_test)}, feats={len(selected)}); pulando.')
        return

    X_train_sel, X_test_sel = X_train[selected], X_test[selected]
    print(f'  {regiao}/{alvo}: train={X_train_sel.shape} test={X_test_sel.shape} '
          f'feats={len(selected)}')

    # Tuning por modelo.
    modelos = {}
    for name, est in make_models().items():
        pipe = Pipeline([('scaler', StandardScaler()), ('model', est)])
        gs = buscar(pipe, PARAM_GRIDS[name], len(X_train_sel))
        gs.fit(X_train_sel, y_train)
        y_pred = gs.best_estimator_.predict(X_test_sel)
        met = evaluate(y_test, y_pred)
        modelos[name] = {'best_params': gs.best_params_,
                         'cv_r2': float(gs.best_score_), **met}
        print(f'    {name}: R2={met["R2"]:.4f} RMSE={met["RMSE"]:.3f} '
              f'(cv_r2={gs.best_score_:.4f})')

    # Melhor modelo = maior R2 no test.
    best_name = max(modelos, key=lambda k: modelos[k]['R2'])
    b = modelos[best_name]
    resultado = {
        'bioma': bioma, 'regiao': regiao, 'alvo': alvo,
        'n_train': len(X_train_sel), 'n_test': len(X_test_sel),
        'n_features': len(selected), 'features': selected,
        'best_model': best_name, 'best_params': b['best_params'],
        'cv_r2': b['cv_r2'],
        'test': {'R2': b['R2'], 'RMSE': b['RMSE'], 'MAE': b['MAE']},
        'modelos': modelos,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    cc.salvar_json(_to_native(resultado), out_path)
    print(f'  >>> melhor: {best_name} (R2_test={b["R2"]:.4f}) '
          f'-> {os.path.basename(out_path)}')


# ---------------------------------------------------------------------------
# Descoberta de regioes
# ---------------------------------------------------------------------------
def listar_regioes(dados, bioma):
    """Ids de regiao presentes em <BIOMA>_train (unicos, ordenados)."""
    arqs = cc.listar_csvs(f'{dados}/{bioma}_train')
    regs = sorted({cc.region_id(f) for f in arqs})
    return regs


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def perg_sn(msg: str, default: bool = True) -> bool:
    """Pergunta Y/N. ENTER mantem o default."""
    d = 'Y' if default else 'N'
    while True:
        r = input(f'{msg} [{d}]: ').strip().lower()
        if r == '':
            return default
        if r in ('y', 'yes', 's', 'sim'):
            return True
        if r in ('n', 'nao', 'não', 'no'):
            return False
        print('  responda Y (sim) ou N (nao).')


def perg_txt(msg: str, default):
    """Pergunta um texto. ENTER mantem o default (mostra 'TODAS' se None)."""
    show = default if default not in (None, '') else 'TODAS'
    r = input(f'{msg} [default={show}]: ').strip()
    return r or default


def main():
    print('=== Config do 3A_best_params (ENTER mantem o default) ===\n')
    dados = cc.achar_dados()

    bioma = cc.escolher_bioma(dados)
    # Fonte unica por bioma, formato por-regiao: _repr (0B_) se existir, senao 0_.
    filtros_json = cc.caminho_filtros(bioma)
    mapa_regras = cc.carregar_mapa_regras(filtros_json)
    regiao = perg_txt('Filtrar por qual regiao? (vazio = TODAS)', None)
    alvos_txt = perg_txt('Alvos (separados por virgula)', ','.join(cc.ALVOS))
    alvos = [a.strip() for a in alvos_txt.split(',') if a.strip()]
    overwrite = perg_sn('Reprocessar jsons ja existentes?', default=False)

    regioes = [regiao] if regiao else listar_regioes(dados, bioma)
    if not regioes:
        sys.exit(f'[erro] nenhuma regiao encontrada em {dados}/{bioma}_train')

    print(f'\nbioma={bioma} | {len(regioes)} regiao(oes) | alvos={alvos} | '
          f'filtros: {os.path.basename(filtros_json)} '
          f'(default {len(mapa_regras["default"])} regra/s, '
          f'{len(mapa_regras["por_regiao"])} regiao/oes calibradas) | saida={OUT_DIR}')

    for i, reg in enumerate(regioes):
        print(f'\n# {i + 1}/{len(regioes)} regiao {reg}')
        for alvo in alvos:
            processar(bioma, reg, alvo, dados, mapa_regras, overwrite)

    print('\nconcluido.')


if __name__ == '__main__':
    main()
