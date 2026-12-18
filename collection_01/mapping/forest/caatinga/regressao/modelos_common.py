"""modelos_common.py

Modulo comum da etapa de REGRESSAO (pasta Florestas/regressao/).
Fase 0 do plano em README.md (esta pasta).

Concentra:
  - carga train/test por regiao (reaproveita covars_common: filtros, montar_Xy);
  - CV ESPACIAL: GroupKFold por grid_id (o test ja e separado por grade);
  - conjuntos de variaveis candidatos (todas, rfecv, rfecv_shap, consenso do bioma);
  - modelos e grades RESTRITOS ao que o GEE executa, com a traducao
    sklearn -> ee.Classifier (fonte unica; o 7_config_gee.py deve migrar para ca);
  - metricas no test (gerais, por classe e por faixa do alvo).

Nada aqui executa efeitos colaterais no import.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

# covars_common mora em Florestas/feature_analises/ (filtros, X/y, rfecv).
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_AQUI), 'feature_analises'))
import covars_common as cc  # noqa: E402

RANDOM_STATE = 42
# Saidas da regressao ficam na propria pasta (Florestas/regressao/saidas/).
# Entradas (rfecv/, rfecv_shap/, filtros) continuam em feature_analises/saidas/.
SAIDAS_REG_DIR = os.path.join(_AQUI, 'saidas')
MODELOS_DIR = os.path.join(SAIDAS_REG_DIR, 'modelos')
VARS_CONSENSO_JSON = os.path.join(cc.RFECV_DIR, '_vars_top_por_bioma.json')
COL_GRUPO = 'grid_id'
COL_CLASSE = 'classe'


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------
def arquivos_por_regiao(dados: str, bioma: str, regiao: str | None = None) -> dict[str, dict]:
    """Mapa regiao -> {'train': [csvs], 'test': [csvs]} (so regioes com os dois).

    Casa pelo id exato do arquivo (cc.region_id), nao por substring.
    """
    mapa: dict[str, dict] = {}
    for split in ('train', 'test'):
        for p in cc.listar_csvs(os.path.join(dados, f'{bioma}_{split}')):
            reg = cc.region_id(p)
            if regiao and reg != regiao:
                continue
            mapa.setdefault(reg, {'train': [], 'test': []})[split].append(p)
    return {r: d for r, d in sorted(mapa.items()) if d['train'] and d['test']}


def carregar_regiao(paths: dict, mapa_regras: dict, reg: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """train e test da regiao, com a cadeia de filtros calibrada DESTA regiao."""
    regras = cc.resolver_regras(mapa_regras, reg)
    out = []
    for split in ('train', 'test'):
        df = pd.concat([cc.carregar_arquivo(p) for p in paths[split]], ignore_index=True)
        if regras:
            df, _ = cc.aplicar_filtros(df, regras, verbose=False)
        out.append(df)
    return out[0], out[1]


def preparar_xy(df_tr: pd.DataFrame, df_te: pd.DataFrame, alvo: str) -> SimpleXY:
    """X/y alinhados (whitelist PREDITORAS_X) + grupos (grid_id) e classe."""
    Xtr_raw, ytr = cc.montar_Xy(df_tr, target=alvo, keep_cols=cc.PREDITORAS_X)
    Xte_raw, yte = cc.montar_Xy(df_te, target=alvo, keep_cols=cc.PREDITORAS_X)
    ytr = pd.to_numeric(ytr, errors='coerce')
    yte = pd.to_numeric(yte, errors='coerce')
    Xtr, ytr, Xte, yte, feats = cc.alinhar_train_test(Xtr_raw, ytr, Xte_raw, yte)
    grupos = (df_tr.loc[Xtr.index, COL_GRUPO] if COL_GRUPO in df_tr.columns
              else pd.Series(np.arange(len(Xtr)), index=Xtr.index))
    classe_te = (df_te.loc[Xte.index, COL_CLASSE] if COL_CLASSE in df_te.columns else None)
    return SimpleXY(Xtr, ytr, Xte, yte, list(feats), grupos, classe_te)


class SimpleXY:
    """Container simples dos dados de uma (regiao, alvo)."""

    def __init__(self, Xtr, ytr, Xte, yte, feats, grupos, classe_te):
        self.Xtr, self.ytr, self.Xte, self.yte = Xtr, ytr, Xte, yte
        self.feats, self.grupos, self.classe_te = feats, grupos, classe_te

    def subamostrar_train(self, n_max: int | None, seed: int = RANDOM_STATE) -> 'SimpleXY':
        """Teto de amostras de treino (espelha o teto por regiao do GEE)."""
        if not n_max or len(self.Xtr) <= n_max:
            return self
        idx = self.Xtr.sample(n_max, random_state=seed).index
        return SimpleXY(self.Xtr.loc[idx], self.ytr.loc[idx], self.Xte, self.yte,
                        self.feats, self.grupos.loc[idx], self.classe_te)


# ---------------------------------------------------------------------------
# CV espacial
# ---------------------------------------------------------------------------
def splits_espaciais(X: pd.DataFrame, grupos: pd.Series, n_splits: int) -> tuple[list, str]:
    """Folds pre-computados. GroupKFold por grid_id; KFold se faltam grades."""
    n_grupos = grupos.nunique()
    if n_grupos >= n_splits:
        cv, nome = GroupKFold(n_splits=n_splits), f'GroupKFold({n_splits}) por {COL_GRUPO}'
        return list(cv.split(X, groups=grupos.values)), nome
    cv = KFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)
    return list(cv.split(X)), f'KFold({n_splits}) aleatorio (so {n_grupos} grades)'


# ---------------------------------------------------------------------------
# Conjuntos de variaveis candidatos
# ---------------------------------------------------------------------------
def _sel_json(path: str, alvo: str) -> tuple[list[str], bool]:
    if not os.path.exists(path):
        return [], False
    d = cc.carregar_json(path)
    sel = ((d.get('alvos') or {}).get(alvo) or {}).get('selected') or []
    return list(sel), bool(d.get('usou_train_e_test'))


def conjuntos_vars(bioma: str, reg: str, alvo: str, feats: list[str],
                   fontes: list[str]) -> dict[str, dict]:
    """{nome: {'vars': [...], 'viu_test': bool}} so com conjuntos nao vazios.

    fontes: subconjunto de ['todas', 'rfecv', 'rfecv_shap', 'consenso'].
    """
    out = {}
    b = bioma.lower()
    for fonte in fontes:
        viu = False
        if fonte == 'todas':
            vs = list(feats)
        elif fonte == 'rfecv':
            vs, viu = _sel_json(os.path.join(cc.RFECV_DIR, f'{b}_{reg}.json'), alvo)
        elif fonte == 'rfecv_shap':
            vs, viu = _sel_json(os.path.join(cc.RFECV_SHAP_DIR, f'{b}_{reg}.json'), alvo)
        elif fonte == 'consenso':
            d = cc.carregar_json(VARS_CONSENSO_JSON) if os.path.exists(VARS_CONSENSO_JSON) else {}
            vs = (d.get(bioma.upper()) or {}).get(alvo) or []
        else:
            raise ValueError(f'fonte de variaveis desconhecida: {fonte}')
        vs = [v for v in vs if v in feats]
        if vs:
            out[fonte] = {'vars': vs, 'viu_test': viu}
    return out


# ---------------------------------------------------------------------------
# Modelos e grades (so o que o GEE executa) + baselines
# ---------------------------------------------------------------------------
def grades(teto_arvores: int, y_std: float) -> dict[str, dict]:
    """Espacos de busca. n_estimators limitado ao teto de arvores do GEE.

    max_leaf_nodes <-> maxNodes do GEE (equivalencia exata; max_depth nao tem).
    SVR: epsilon relativo ao desvio do alvo (agbd em Mg/ha, rh98 em m).
    """
    arv = sorted({min(n, teto_arvores) for n in (50, 100, 150, 200, 300)})
    return {
        'RandomForest': {
            'n_estimators': arv,
            'max_features': ['sqrt', 0.2, 0.33, 0.5],
            'min_samples_leaf': [1, 3, 5, 10],
            'max_samples': [0.5, 0.7, None],
            'max_leaf_nodes': [None, 256, 1024, 4096],
        },
        'GradBoost': {
            'n_estimators': arv,
            'learning_rate': [0.03, 0.05, 0.1],
            'subsample': [0.7, 0.85, 1.0],
            'max_leaf_nodes': [8, 16, 32, 64],
        },
        'SVR': {
            'model__C': [1, 10, 100, 1000],
            'model__gamma': ['scale', 0.003, 0.01, 0.03],
            'model__epsilon': [round(f * y_std, 4) for f in (0.01, 0.05, 0.1)],
        },
    }


def make_modelo(nome: str):
    if nome == 'RandomForest':
        return RandomForestRegressor(bootstrap=True, random_state=RANDOM_STATE, n_jobs=1)
    if nome == 'GradBoost':
        # max_leaf_nodes definido -> max_depth e ignorado pelo sklearn.
        return GradientBoostingRegressor(loss='squared_error', random_state=RANDOM_STATE)
    if nome == 'SVR':
        # GEE: bandas padronizadas no script (padronizar=True), como o StandardScaler.
        return Pipeline([('scaler', StandardScaler()), ('model', SVR(kernel='rbf'))])
    raise ValueError(nome)


def make_baselines() -> dict:
    """Pisos de referencia (nao vao para o GEE)."""
    return {
        'nulo_media': DummyRegressor(strategy='mean'),
        'ridge': Pipeline([('scaler', StandardScaler()), ('model', Ridge(alpha=10.0))]),
    }


def rf_padrao() -> RandomForestRegressor:
    """RF fixo e barato para comparar conjuntos de variaveis (etapa A)."""
    return RandomForestRegressor(n_estimators=100, max_features=0.33, max_samples=0.7,
                                 min_samples_leaf=3, random_state=RANDOM_STATE, n_jobs=1)


# ---------------------------------------------------------------------------
# Traducao sklearn -> ee.Classifier
# ---------------------------------------------------------------------------
def _sem_prefixo(params: dict) -> dict:
    return {k.split('__', 1)[-1]: v for k, v in params.items()}


def traduzir_gee(nome: str, params: dict, p: int) -> dict:
    """Hiperparametros sklearn -> argumentos do ee.Classifier (setOutputMode REGRESSION).

    Notas de equivalencia:
      - max_leaf_nodes -> maxNodes (exato). None -> null (sem limite).
      - max_features fracao f -> variablesPerSplit = round(f*p); 'sqrt' -> round(sqrt(p));
        inteiro n -> n (limitado a p).
      - max_samples -> bagFraction. Smile: 1.0 = com reposicao, < 1.0 = sem
        reposicao; o sklearn sempre sorteia com reposicao (diferenca pequena).
      - SVR gamma 'scale' -> 1/p (vale porque X e padronizado nos dois lados).
    """
    pr = _sem_prefixo(params)
    if nome == 'RandomForest':
        mf = pr.get('max_features', 1.0)
        if mf == 'sqrt':
            vps = max(1, round(math.sqrt(p)))
        elif mf == 'log2':
            vps = max(1, round(math.log2(p)))
        elif isinstance(mf, int) and not isinstance(mf, bool):
            vps = max(1, min(mf, p))          # inteiro = numero de vars (sklearn)
        else:
            vps = max(1, round(float(mf) * p))
        return {'tipo': 'smileRandomForest', 'padronizar': False, 'args': {
            'numberOfTrees': int(pr.get('n_estimators', 100)),
            'variablesPerSplit': vps,
            'minLeafPopulation': int(pr.get('min_samples_leaf', 1)),
            'bagFraction': float(pr.get('max_samples') or 1.0),
            'maxNodes': pr.get('max_leaf_nodes'),
            'seed': RANDOM_STATE}}
    if nome == 'GradBoost':
        return {'tipo': 'smileGradientTreeBoost', 'padronizar': False, 'args': {
            'numberOfTrees': int(pr.get('n_estimators', 100)),
            'shrinkage': float(pr.get('learning_rate', 0.1)),
            'samplingRate': float(pr.get('subsample', 1.0)),
            'maxNodes': pr.get('max_leaf_nodes'),
            'loss': 'LeastSquares',
            'seed': RANDOM_STATE}}
    if nome == 'SVR':
        gamma = pr.get('gamma', 'scale')
        return {'tipo': 'libsvm', 'padronizar': True, 'args': {
            'svmType': 'EPSILON_SVR', 'kernelType': 'RBF',
            'gamma': 1.0 / p if gamma == 'scale' else float(gamma),
            'cost': float(pr.get('C', 1.0)),
            'lossEpsilon': float(pr.get('epsilon', 0.1))}}
    raise ValueError(f'modelo sem traducao para o GEE: {nome}')


# ---------------------------------------------------------------------------
# Metricas
# ---------------------------------------------------------------------------
def metricas(y, p) -> dict:
    y, p = np.asarray(y, float), np.asarray(p, float)
    rmse = float(np.sqrt(mean_squared_error(y, p)))
    media = float(np.mean(y))
    return {'n': int(len(y)),
            'R2': round(float(r2_score(y, p)), 4) if len(y) > 1 else None,
            'RMSE': round(rmse, 4),
            'MAE': round(float(mean_absolute_error(y, p)), 4),
            'vies': round(float(np.mean(p - y)), 4),
            'RMSE_rel_pct': round(100 * rmse / media, 2) if media else None}


def metricas_por_classe(y, p, classe, n_min: int = 20) -> dict:
    if classe is None:
        return {}
    df = pd.DataFrame({'y': np.asarray(y), 'p': np.asarray(p), 'c': np.asarray(classe)})
    return {str(c): metricas(g['y'], g['p']) for c, g in df.groupby('c') if len(g) >= n_min}


def metricas_por_faixa(y, p, n_faixas: int = 5) -> list[dict]:
    """Quantis do OBSERVADO: mostra saturacao (vies negativo nas faixas altas)."""
    df = pd.DataFrame({'y': np.asarray(y), 'p': np.asarray(p)})
    df['faixa'] = pd.qcut(df['y'], q=n_faixas, duplicates='drop')
    out = []
    for f, g in df.groupby('faixa', observed=True):
        m = metricas(g['y'], g['p'])
        out.append({'faixa': f'{f.left:.1f}-{f.right:.1f}', 'n': m['n'],
                    'vies': m['vies'], 'RMSE': m['RMSE']})
    return out


def to_native(obj):
    """numpy -> tipos nativos (JSON)."""
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, np.floating):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, float) and math.isnan(obj):
        return None
    return obj


# ---------------------------------------------------------------------------
# Perguntas interativas (input com default) — padrao dos scripts da analise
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


def perg_num(msg: str, default, tipo=int, vazio_none: bool = False):
    """Pergunta um numero. ENTER mantem o default; vazio_none: '0'/'none' -> None."""
    show = 'todas' if default is None else default
    while True:
        r = input(f'{msg} [default={show}]: ').strip().replace(',', '.')
        if r == '':
            return default
        if vazio_none and r.lower() in ('0', 'none', 'todas'):
            return None
        try:
            return tipo(r)
        except ValueError:
            print(f'  valor invalido, digite um {tipo.__name__}.')


def perg_txt(msg: str, default):
    """Pergunta um texto. ENTER mantem o default (mostra 'TODAS' se None)."""
    show = default if default not in (None, '') else 'TODAS'
    r = input(f'{msg} [default={show}]: ').strip()
    return r or default


def perg_lista(msg: str, default: list[str], validos: list[str]) -> list[str]:
    """Lista separada por virgula, restrita a `validos`."""
    while True:
        r = input(f'{msg} {validos} [default={",".join(default)}]: ').strip()
        if r == '':
            return default
        itens = [v.strip() for v in r.replace(';', ',').split(',') if v.strip()]
        if itens and all(v in validos for v in itens):
            return itens
        print(f'  use apenas: {", ".join(validos)}')
