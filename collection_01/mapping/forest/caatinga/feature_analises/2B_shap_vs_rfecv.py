#!/usr/bin/env python
"""2B_shap_vs_rfecv.py

Compara SHAP x RFECV como metodos de RANKING de variaveis, por regiao e por
alvo (agbd, rh98). Pergunta respondida: "qual ranking escolhe as variaveis que
melhor predizem o alvo em dado que o modelo nunca viu?".

Fluxo por regiao:
  carregar train + test (pastas <BIOMA>_train / <BIOMA>_test)
  -> aplicar filtros calibrados da regiao (filtros_<BIOMA>[_repr].json)
  -> montar X/y (whitelist PREDITORAS_X) e alinhar train/test
  -> ranking RFECV: lido de saidas/rfecv/<bioma>_<regiao>.json (campo 'ranking')
  -> ranking SHAP : lido de saidas/rfecv_shap/<bioma>_<regiao>.json (RFECV com
                    importancia SHAP, rodado no 2_rfecv_parallel.py com as
                    MESMAS amostras). Sem esse json: RF treinado SO no train,
                    TreeExplainer numa amostra do train, media |SHAP|.
  -> curva top-k: para cada k, o MESMO RandomForest (avaliador) e treinado no
     train com as k primeiras variaveis de cada ranking e avaliado no TEST
     (R2, RMSE, MAE). Linha de base: k variaveis sorteadas.
  -> grava saidas/shap_vs_rfecv/<bioma>_<regiao>.json

Como ler o resultado:
  - auc_r2   : media do R2 no test ao longo dos k da curva (ranking inteiro).
  - r2_k_rfecv: R2 no test com k = n de variaveis que o RFECV escolheu
               (conjunto otimo do RFECV x top-k do SHAP do mesmo tamanho).
  - vencedor : metodo com maior auc_r2 (empate se diferenca < EMPATE_R2).
  - jaccard / spearman: quanto os dois rankings concordam.

ATENCAO (vazamento): se o RFECV daquela regiao rodou com train+test
('usou_train_e_test': true), o test ja participou da selecao do RFECV e a
comparacao fica viciada a favor dele. O script avisa e marca o campo
'rfecv_viu_test'. Para comparacao justa, rode o 2_rfecv_parallel.py com
"usar os DOIS" = N.

Requer: pip install shap

Uso:
  python 2B_shap_vs_rfecv.py        # responde as perguntas
"""
from __future__ import annotations

import os
import sys
import time
import traceback
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.utils.parallel import Parallel, delayed
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

import covars_common as cc

RANDOM_STATE = 42
OUT_DIR = os.path.join(cc.SAIDAS_DIR, 'shap_vs_rfecv')
EMPATE_R2 = 0.005    # diferenca de auc_r2 abaixo disso = empate


# ---------------------------------------------------------------------------
# Perguntas interativas (input com default)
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


def perg_num(msg: str, default, tipo=int):
    """Pergunta um numero. ENTER mantem o default."""
    while True:
        r = input(f'{msg} [default={default}]: ').strip().replace(',', '.')
        if r == '':
            return default
        try:
            return tipo(r)
        except ValueError:
            print(f'  valor invalido, digite um {tipo.__name__}.')


def perg_txt(msg: str, default):
    """Pergunta um texto. ENTER mantem o default (mostra 'TODAS' se None)."""
    show = default if default not in (None, '') else 'TODAS'
    r = input(f'{msg} [default={show}]: ').strip()
    return r or default


def perg_lista_k(msg: str, default: list[int]) -> list[int]:
    """Lista de k separados por virgula (ex.: 5,10,20)."""
    while True:
        r = input(f'{msg} [default={",".join(map(str, default))}]: ').strip()
        if r == '':
            return default
        try:
            ks = sorted({int(v) for v in r.replace(';', ',').split(',') if v.strip()})
            if ks and ks[0] >= 1:
                return ks
        except ValueError:
            pass
        print('  valor invalido: inteiros >= 1 separados por virgula.')


def coletar_config() -> SimpleNamespace:
    """Monta a config perguntando cada parametro ao usuario."""
    print('=== Config SHAP x RFECV (ENTER mantem o default) ===\n')

    bioma = cc.escolher_bioma()
    regiao = perg_txt('Filtrar por qual regiao? (vazio = TODAS as regioes)', None)

    print('\n-- Ranking SHAP (RF explicado, treinado so no train) --')
    shap_trees = perg_num('Arvores do RF explicado pelo SHAP', 100)
    shap_leaf = perg_num('min_samples_leaf do RF do SHAP (maior = arvores menores, '
                         'SHAP mais rapido)', 5)
    n_shap = perg_num('Amostras do train usadas no calculo do SHAP', 1000)

    print('\n-- Avaliador (mesmo RF para os dois rankings, medido no test) --')
    aval_trees = perg_num('Arvores do RF avaliador', 200)
    aval_mf = perg_num('max_features do RF avaliador (fracao 0-1)', 0.33, tipo=float)
    ks = perg_lista_k('Valores de k (top-k variaveis) da curva', [5, 10, 15, 20, 30, 40, 60])
    baseline = perg_sn('Incluir linha de base com k variaveis ALEATORIAS?', default=True)

    min_amostras = perg_num('Minimo de amostras no train e no test', 50)
    plots = perg_sn('Salvar grafico SHAP (beeswarm) por regiao/alvo?', default=False)
    jobs = perg_num('Quantos workers paralelos (jobs, -1 = todos os nucleos)', -1)
    pular_existentes = perg_sn(
        'Pular regioes cujo .json ja existe na pasta de saida?', default=True)

    return SimpleNamespace(
        bioma=bioma, regiao=regiao,
        shap_trees=shap_trees, shap_leaf=shap_leaf, n_shap=n_shap,
        aval_trees=aval_trees, aval_mf=aval_mf, ks=ks, baseline=baseline,
        min_amostras=min_amostras, plots=plots, jobs=jobs,
        pular_existentes=pular_existentes,
        alvos=list(cc.ALVOS),
        filtros=cc.caminho_filtros(bioma))


# ---------------------------------------------------------------------------
# Arquivos por regiao (train + test correspondente)
# ---------------------------------------------------------------------------
def arquivos_por_regiao(dados: str, cfg: SimpleNamespace) -> dict[str, dict]:
    """Mapa regiao -> {'train': [csvs], 'test': [csvs]} (so regioes com os dois)."""
    mapa: dict[str, dict] = {}
    for split in ('train', 'test'):
        for p in cc.listar_csvs(os.path.join(dados, f'{cfg.bioma}_{split}'), cfg.regiao):
            mapa.setdefault(cc.region_id(p), {'train': [], 'test': []})[split].append(p)
    return {r: d for r, d in mapa.items() if d['train'] and d['test']}


# ---------------------------------------------------------------------------
# Rankings
# ---------------------------------------------------------------------------
def ranking_rfecv(dados_rf: dict, alvo: str, feats: list[str]) -> tuple[list[str], int]:
    """Ranking do RFECV (campo 'ranking', ja ordenado) restrito as feats presentes."""
    a = (dados_rf.get('alvos') or {}).get(alvo) or {}
    rank = [d['var'] for d in sorted(a.get('ranking', []), key=lambda d: d['ordem'])]
    rank = [v for v in rank if v in feats]
    return rank, int(a.get('n_features_selecionadas') or 0)


def ranking_shap(X: pd.DataFrame, y: pd.Series, cfg: SimpleNamespace):
    """RF no train -> media |SHAP| numa amostra do train. Retorna (ranking, imp, shap, Xs)."""
    import shap

    rf = RandomForestRegressor(n_estimators=cfg.shap_trees,
                               min_samples_leaf=cfg.shap_leaf,
                               random_state=RANDOM_STATE, n_jobs=1)
    rf.fit(X, y)
    Xs = X.sample(min(cfg.n_shap, len(X)), random_state=RANDOM_STATE)
    sv = shap.TreeExplainer(rf).shap_values(Xs, check_additivity=False)
    imp = pd.Series(np.abs(sv).mean(axis=0), index=X.columns).sort_values(ascending=False)
    return list(imp.index), imp, sv, Xs


# ---------------------------------------------------------------------------
# Avaliacao top-k no test
# ---------------------------------------------------------------------------
def avaliar(Xtr, ytr, Xte, yte, cols: list[str], cfg: SimpleNamespace) -> dict:
    rf = RandomForestRegressor(n_estimators=cfg.aval_trees, max_features=cfg.aval_mf,
                               random_state=RANDOM_STATE, n_jobs=1)
    rf.fit(Xtr[cols], ytr)
    p = rf.predict(Xte[cols])
    return {'R2': round(float(r2_score(yte, p)), 4),
            'RMSE': round(float(np.sqrt(mean_squared_error(yte, p))), 4),
            'MAE': round(float(mean_absolute_error(yte, p)), 4)}


def comparar_alvo(df_tr, df_te, alvo, dados_rf, dados_sh, reg, cfg) -> dict:
    """SHAP x RFECV para UM alvo de uma regiao."""
    Xtr_raw, ytr = cc.montar_Xy(df_tr, target=alvo, keep_cols=cc.PREDITORAS_X)
    Xte_raw, yte = cc.montar_Xy(df_te, target=alvo, keep_cols=cc.PREDITORAS_X)
    ytr = pd.to_numeric(ytr, errors='coerce')
    yte = pd.to_numeric(yte, errors='coerce')
    Xtr, ytr, Xte, yte, feats = cc.alinhar_train_test(Xtr_raw, ytr, Xte_raw, yte)
    if len(Xtr) < cfg.min_amostras or len(Xte) < cfg.min_amostras:
        raise ValueError(f'amostras insuficientes: train={len(Xtr)}, test={len(Xte)}')

    rank_rf, k_rfecv = ranking_rfecv(dados_rf, alvo, feats)
    if not rank_rf:
        raise ValueError('ranking RFECV vazio para este alvo')

    t0 = time.time()
    rank_sh, k_shap = (ranking_rfecv(dados_sh, alvo, feats) if dados_sh else ([], 0))
    if rank_sh:
        fonte_shap, imp_sh = 'rfecv_shap', None
    else:
        fonte_shap = 'calculado_no_train'
        rank_sh, imp_sh, sv, Xs = ranking_shap(Xtr, ytr, cfg)
        if cfg.plots:
            salvar_plot_shap(sv, Xs, os.path.join(
                OUT_DIR, 'plots', f'{cfg.bioma.lower()}_{reg}_{alvo}_shap.png'))
    seg_shap = time.time() - t0

    # k validos: limitados ao menor ranking; inclui o k otimo do RFECV.
    p_max = min(len(rank_rf), len(rank_sh))
    ks = sorted({k for k in cfg.ks + [k_rfecv, k_shap] if 0 < k <= p_max})

    rng = np.random.default_rng(RANDOM_STATE)
    curva = []
    for k in ks:
        linha = {'k': k,
                 'rfecv': avaliar(Xtr, ytr, Xte, yte, rank_rf[:k], cfg),
                 'shap': avaliar(Xtr, ytr, Xte, yte, rank_sh[:k], cfg)}
        if cfg.baseline:
            aleat = list(rng.choice(feats, size=k, replace=False))
            linha['aleatorio'] = avaliar(Xtr, ytr, Xte, yte, aleat, cfg)
        a, b = set(rank_rf[:k]), set(rank_sh[:k])
        linha['jaccard'] = round(len(a & b) / len(a | b), 3)
        curva.append(linha)

    metodos = ['rfecv', 'shap'] + (['aleatorio'] if cfg.baseline else [])
    auc = {m: round(float(np.mean([c[m]['R2'] for c in curva])), 4) for m in metodos}
    melhor_k = {m: max(curva, key=lambda c: c[m]['R2'])['k'] for m in metodos}
    no_k = next((c for c in curva if c['k'] == k_rfecv), None)
    no_k_sh = next((c for c in curva if c['k'] == k_shap), None)

    diff = auc['shap'] - auc['rfecv']
    vencedor = 'empate' if abs(diff) < EMPATE_R2 else ('shap' if diff > 0 else 'rfecv')

    comuns = [v for v in rank_rf if v in rank_sh]
    rho = spearmanr([rank_rf.index(v) for v in comuns],
                    [rank_sh.index(v) for v in comuns])[0]

    return {
        'n_train': len(Xtr), 'n_test': len(Xte), 'n_features': len(feats),
        'k_rfecv': k_rfecv, 'k_shap': k_shap or None,
        'fonte_ranking_shap': fonte_shap,
        'auc_r2': auc,
        'melhor_k': melhor_k,
        'r2_k_rfecv': ({m: no_k[m]['R2'] for m in metodos} if no_k else None),
        'r2_k_shap': ({m: no_k_sh[m]['R2'] for m in metodos} if no_k_sh else None),
        'vencedor': vencedor,
        'spearman_rankings': round(float(rho), 3),
        'jaccard_k_rfecv': no_k['jaccard'] if no_k else None,
        'curva': curva,
        'ranking_shap': [{'ordem': i + 1, 'var': v,
                          'mean_abs_shap': (round(float(imp_sh[v]), 6)
                                            if imp_sh is not None else None)}
                         for i, v in enumerate(rank_sh)],
        'ranking_rfecv': rank_rf,
        'segundos_shap': round(seg_shap, 1),
    }


def salvar_plot_shap(sv, Xs, path: str, max_display: int = 20) -> None:
    """Beeswarm (summary plot) do SHAP em PNG."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import shap

    os.makedirs(os.path.dirname(path), exist_ok=True)
    shap.summary_plot(sv, Xs, max_display=max_display, show=False)
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close('all')


# ---------------------------------------------------------------------------
# Uma regiao
# ---------------------------------------------------------------------------
def processar_regiao(reg: str, paths: dict, mapa_regras: dict,
                     cfg: SimpleNamespace) -> dict:
    t0 = time.time()
    out_path = os.path.join(OUT_DIR, f'{cfg.bioma.lower()}_{reg}.json')
    if cfg.pular_existentes and os.path.exists(out_path):
        print(f'[SKIP] regiao {reg:>8s} (json ja existe)', flush=True)
        return cc.carregar_json(out_path) | {'skip': True}

    rf_json = os.path.join(cc.RFECV_DIR, f'{cfg.bioma.lower()}_{reg}.json')
    try:
        if not os.path.exists(rf_json):
            raise FileNotFoundError(f'sem RFECV: {os.path.basename(rf_json)}')
        dados_rf = cc.carregar_json(rf_json)
        sh_json = os.path.join(cc.RFECV_SHAP_DIR, f'{cfg.bioma.lower()}_{reg}.json')
        dados_sh = cc.carregar_json(sh_json) if os.path.exists(sh_json) else None

        regras = cc.resolver_regras(mapa_regras, reg)
        df_tr = pd.concat([cc.carregar_arquivo(p) for p in paths['train']], ignore_index=True)
        df_te = pd.concat([cc.carregar_arquivo(p) for p in paths['test']], ignore_index=True)
        if regras:
            df_tr, _ = cc.aplicar_filtros(df_tr, regras, verbose=False)
            df_te, _ = cc.aplicar_filtros(df_te, regras, verbose=False)

        alvos = {}
        for alvo in cfg.alvos:
            if alvo not in df_tr.columns or alvo not in df_te.columns:
                alvos[alvo] = {'erro': f'coluna alvo {alvo!r} ausente'}
                continue
            try:
                alvos[alvo] = comparar_alvo(df_tr, df_te, alvo, dados_rf, dados_sh, reg, cfg)
            except Exception as e:  # noqa: BLE001 - falha so deste alvo
                alvos[alvo] = {'erro': str(e)}

        res = {
            'bioma': cfg.bioma, 'regiao': reg,
            'rfecv_viu_test': bool(dados_rf.get('usou_train_e_test')),
            'shap_viu_test': bool((dados_sh or {}).get('usou_train_e_test')),
            'params': {'shap_trees': cfg.shap_trees, 'shap_leaf': cfg.shap_leaf,
                       'n_shap': cfg.n_shap, 'aval_trees': cfg.aval_trees,
                       'aval_max_features': cfg.aval_mf, 'ks': cfg.ks},
            'alvos': alvos,
            'segundos': round(time.time() - t0, 1),
            'ok': True,
        }
    except Exception as e:  # noqa: BLE001 - registra a falha e segue
        res = {'bioma': cfg.bioma, 'regiao': reg, 'ok': False, 'erro': str(e),
               'trace': traceback.format_exc(limit=3),
               'segundos': round(time.time() - t0, 1)}

    cc.salvar_json(res, out_path)
    if res['ok']:
        extra = ' | '.join(
            f"{a}: {v['vencedor']} (auc rfecv={v['auc_r2']['rfecv']} shap={v['auc_r2']['shap']})"
            if 'vencedor' in v else f"{a}: ERRO {v.get('erro')}"
            for a, v in res['alvos'].items())
        aviso = ''.join(f'  [!] {m} viu o test' for m, f in
                        (('RFECV', res['rfecv_viu_test']), ('SHAP', res['shap_viu_test'])) if f)
        print(f'[OK ] regiao {reg:>8s} ({res["segundos"]:6.1f}s) {extra}{aviso}', flush=True)
    else:
        print(f'[ERRO] regiao {reg:>8s} {res["erro"]}', flush=True)
    return res


# ---------------------------------------------------------------------------
# Resumo por bioma
# ---------------------------------------------------------------------------
def resumo(resultados: list[dict], cfg: SimpleNamespace) -> pd.DataFrame:
    linhas = []
    for r in resultados:
        for alvo, v in (r.get('alvos') or {}).items():
            if 'vencedor' not in v:
                continue
            k = v['r2_k_rfecv'] or {}
            linhas.append({
                'regiao': r['regiao'], 'alvo': alvo,
                'rfecv_viu_test': r.get('rfecv_viu_test'),
                'shap_viu_test': r.get('shap_viu_test'),
                'fonte_shap': v['fonte_ranking_shap'], 'k_shap': v['k_shap'],
                'n_train': v['n_train'], 'n_test': v['n_test'], 'k_rfecv': v['k_rfecv'],
                'auc_rfecv': v['auc_r2']['rfecv'], 'auc_shap': v['auc_r2']['shap'],
                'auc_aleatorio': v['auc_r2'].get('aleatorio'),
                'r2_rfecv_k': k.get('rfecv'), 'r2_shap_k': k.get('shap'),
                'r2_rfecv_kshap': (v['r2_k_shap'] or {}).get('rfecv'),
                'r2_shap_kshap': (v['r2_k_shap'] or {}).get('shap'),
                'spearman': v['spearman_rankings'], 'jaccard_k': v['jaccard_k_rfecv'],
                'vencedor': v['vencedor']})
    return pd.DataFrame(linhas)


def main():
    cfg = coletar_config()
    try:
        import shap  # noqa: F401
    except ImportError:
        print('\nshap nao instalado. Rode: pip install shap')
        return 1

    dados = cc.achar_dados()
    mapa = arquivos_por_regiao(dados, cfg)
    if not mapa:
        print(f'\nnenhuma regiao com train E test em {dados} (bioma={cfg.bioma}, '
              f'regiao={cfg.regiao!r})')
        return 1

    mapa_regras = cc.carregar_mapa_regras(cfg.filtros)
    sem_rfecv = [r for r in mapa
                 if not os.path.exists(os.path.join(cc.RFECV_DIR, f'{cfg.bioma.lower()}_{r}.json'))]

    print('\n' + '=' * 52)
    print('  PARAMETROS ESCOLHIDOS')
    print('=' * 52)
    print(f'  bioma              : {cfg.bioma}')
    print(f'  regiao             : {cfg.regiao or "TODAS"}  ({len(mapa)} regiao/oes)')
    com_shap = [r for r in mapa
                if os.path.exists(os.path.join(cc.RFECV_SHAP_DIR, f'{cfg.bioma.lower()}_{r}.json'))]
    print(f'  sem json RFECV     : {len(sem_rfecv)} (serao marcadas como erro)')
    print(f'  com json RFECV-SHAP: {len(com_shap)} (demais: SHAP calculado no train)')
    print(f'  alvos (y)          : {", ".join(cfg.alvos)}')
    print(f'  SHAP               : RF {cfg.shap_trees} arvores, min_samples_leaf='
          f'{cfg.shap_leaf}, {cfg.n_shap} amostras')
    print(f'  avaliador          : RF {cfg.aval_trees} arvores, max_features={cfg.aval_mf}')
    print(f'  k da curva         : {cfg.ks} (+ k otimo do RFECV)')
    print(f'  linha de base      : {"aleatorio" if cfg.baseline else "nao"}')
    print(f'  graficos SHAP      : {cfg.plots}')
    print(f'  jobs (paralelo)    : {cfg.jobs}')
    print(f'  pular existentes   : {cfg.pular_existentes}')
    print(f'  filtros            : {os.path.basename(cfg.filtros)}')
    print(f'  saidas em          : {OUT_DIR}')
    print('=' * 52)

    try:
        input('\nPressione ENTER para iniciar (Ctrl+C para cancelar)... ')
    except KeyboardInterrupt:
        print('\ncancelado.')
        return 0
    print()

    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    resultados = Parallel(n_jobs=cfg.jobs, backend='loky')(
        delayed(processar_regiao)(reg, paths, mapa_regras, cfg)
        for reg, paths in sorted(mapa.items()))

    df = resumo(resultados, cfg)
    falhas = [r['regiao'] for r in resultados if not r.get('ok')]
    print(f'\nconcluido em {time.time() - t0:.1f}s | regioes={len(resultados)} '
          f'| falhas={len(falhas)}')
    if falhas:
        print('falhas:', falhas)
    if df.empty:
        return 0

    csv_path = os.path.join(OUT_DIR, f'_resumo_{cfg.bioma.lower()}.csv')
    df.to_csv(csv_path, index=False)

    print('\n=== Placar (vencedor por auc_r2 no test) ===')
    print(df.groupby('alvo')['vencedor'].value_counts().unstack(fill_value=0).to_string())
    print('\n=== Media por alvo ===')
    cols = ['auc_rfecv', 'auc_shap', 'auc_aleatorio', 'r2_rfecv_k', 'r2_shap_k',
            'r2_rfecv_kshap', 'r2_shap_kshap', 'spearman', 'jaccard_k']
    print(df.groupby('alvo')[cols].mean().round(4).to_string())
    for col, nome in (('rfecv_viu_test', 'RFECV'), ('shap_viu_test', 'RFECV-SHAP')):
        if df[col].any():
            n = int(df.loc[df[col], 'regiao'].nunique())
            print(f'\n[!] {n} regiao/oes com {nome} rodado em train+test: o test ja '
                  f'participou da selecao (comparacao no test fica viciada).')
    print(f'\nresumo: {csv_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
