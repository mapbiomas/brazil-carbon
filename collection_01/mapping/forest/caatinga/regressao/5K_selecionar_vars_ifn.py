#!/usr/bin/env python
"""5K_selecionar_vars_ifn.py

Seleciona as N vars mais importantes (padrao 80) da lista gravada no JSON do
5C (final/<tag>.json) e grava um JSON novo para o 5I/5J usarem:
final/<tag>_top<N>.json (mesmo 'tag' -> mesmas amostras no GEE; 'vars' = as
N escolhidas; 'sufixo_mapa' = '_v<N>' vai no nome dos mapas e dos modelos,
para nao misturar com os mapas de todas as vars).

Importancia (sem GEE, nos CSVs locais do 5C: <tag>_train.csv + _test.csv):
  RF com os PARAMS do 5B; validacao cruzada agrupada por UA (GroupKFold,
  padrao 5 dobras); em cada dobra, importancia por permutacao (aumento do
  RMSE na dobra de validacao ao embaralhar a var; n_repeats 5). Ranking =
  media nas dobras. Vars muito correlacionadas dividem a importancia, por
  isso o resultado e comparado com o modelo de todas as vars.

Saidas em final/:
  <tag>_importancia.csv     var, grupo (grupos_pilha), importancia media/dp, rank
  <tag>_top<N>.json         copia do JSON do 5C com vars = top N
Tela: RMSE/R2 da validacao cruzada (todas x top N x outros N de teste) e os
grupos de bandas que SAEM INTEIROS (so esses aliviam o calculo da pilha no GEE).

Uso (de dentro de Florestas/regressao/):
  python 5K_selecionar_vars_ifn.py       # responde as perguntas
"""
from __future__ import annotations

import glob
import importlib
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupKFold

import grupos_pilha as GP

B = importlib.import_module('5B_avaliar_cenarios_ifn')    # PARAMS, make_modelo, perg (sem GEE)
perg = B.perg
ALVO = 'agb_Mg_ha'
N_PADRAO = 80


def ler_amostras(fin, info):
    base = os.path.join(fin, info['tag'])
    tr = pd.read_csv(base + '_train.csv', low_memory=False)
    te_path = base + '_test.csv'
    if os.path.exists(te_path):
        te = pd.read_csv(te_path, low_memory=False)
        # igual ao 5I 'todas': test com ano_covar <= ano do treino
        te = te[pd.to_numeric(te['ano_covar']) <= int(info['ano_y'])]
        tr = pd.concat([tr, te], ignore_index=True)
    tr = tr.dropna(subset=[ALVO])
    tr['ua'] = tr['ua'].astype(str)
    return tr


def cv(d, vars_, sigla, dobras, n_jobs, perm=False, n_rep=5, seed=42):
    """RMSE/R2 da CV agrupada por UA; com perm, importancia por permutacao."""
    gkf = GroupKFold(n_splits=dobras)
    X, y, g = d[vars_].values, d[ALVO].values, d['ua'].values
    pred = np.full(len(d), np.nan)
    imps = []
    for k, (itr, iva) in enumerate(gkf.split(X, y, g)):
        mod = B.make_modelo(sigla, n_jobs).fit(X[itr], y[itr])
        pred[iva] = mod.predict(X[iva])
        if perm:
            r = permutation_importance(mod, X[iva], y[iva], n_repeats=n_rep, random_state=seed + k,
                                       scoring='neg_root_mean_squared_error', n_jobs=n_jobs)
            imps.append(r.importances_mean)
        print(f'\r    dobra {k + 1}/{dobras}', end='', flush=True)
    print()
    rmse = float(np.sqrt(np.mean((pred - y) ** 2)))
    r2 = float(1 - np.sum((pred - y) ** 2) / np.sum((y - y.mean()) ** 2))
    return rmse, r2, (np.vstack(imps) if perm else None)


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    fin = os.path.join(B.SAIDA_BASE, bioma_u, 'final')
    js = [j for j in sorted(glob.glob(os.path.join(fin, '*.json')))
          if '_top' not in os.path.basename(j) and not os.path.basename(j).startswith(('_', 'plano'))]
    if not js:
        sys.exit(f'[erro] nenhum JSON do 5C em {fin}')
    for i, j in enumerate(js):
        print(f'  [{i}] {os.path.basename(j)[:-5]}')
    padrao = ','.join(str(i) for i, j in enumerate(js) if '_px100_bioma_' in j and
                      os.path.basename(j)[:2] in ('c1', 'c2')) or '0'
    sel = [js[int(i)] for i in perg('JSONs (indices)', padrao).split(',')]
    n_top = int(perg('quantas vars manter (N)', N_PADRAO))
    outros = [int(x) for x in perg('outros N so para comparar (lista; "-" = nenhum)', '60,100').split(',')
              if x.strip().isdigit()]
    sigla = perg('modelo [RF/GTB] (PARAMS do 5B)', 'RF').upper()
    dobras = int(perg('dobras da validacao cruzada (por UA)', 5))
    n_jobs = int(perg('n_jobs', -1))

    for jp in sel:
        with open(jp, encoding='utf-8') as fp:
            info = json.load(fp)
        if info.get('modelos'):
            print(f'\n{info["tag"]}: modelo por ano (c3/c4); pulado.')
            continue
        vars_ = info['vars']
        if n_top >= len(vars_):
            print(f'\n{info["tag"]}: {len(vars_)} vars <= N={n_top}; nada a selecionar.')
            continue
        d = ler_amostras(fin, info)
        print(f'\n== {info["tag"]} | {len(vars_)} vars | {len(d)} amostras | {d["ua"].nunique()} UAs')

        print('  importancia (permutacao na CV) ...')
        rmse_all, r2_all, imps = cv(d, vars_, sigla, dobras, n_jobs, perm=True)
        imp = pd.DataFrame({'var': vars_, 'grupo': [GP.grupo_da_var(v) for v in vars_],
                            'imp_media': imps.mean(0), 'imp_dp': imps.std(0)})
        imp = imp.sort_values('imp_media', ascending=False).reset_index(drop=True)
        imp['rank'] = np.arange(1, len(imp) + 1)
        imp.to_csv(os.path.join(fin, f'{info["tag"]}_importancia.csv'), index=False)

        print(f'  CV todas ({len(vars_)}): RMSE {rmse_all:.2f} | R2 {r2_all:.3f}')
        res = {}
        for n in sorted({n_top, *[o for o in outros if o < len(vars_)]}):
            top = imp['var'].head(n).tolist()
            ordem = [v for v in vars_ if v in top]          # ordem original do 5C
            print(f'  CV top {n} ...')
            r, q, _ = cv(d, ordem, sigla, dobras, n_jobs)
            res[n] = (ordem, r, q)
            print(f'  CV top {n}: RMSE {r:.2f} ({r - rmse_all:+.2f}) | R2 {q:.3f} ({q - r2_all:+.3f})')

        top, r, q = res[n_top]
        g_all = GP.grupos_das_vars(vars_)
        g_top = GP.grupos_das_vars(top)
        print(f'\n  grupos de bandas (todas -> top {n_top}; custo no GEE):')
        for g, vs in g_all.items():
            k = len(g_top.get(g, []))
            marca = '  SAI INTEIRO' if k == 0 else ''
            print(f'    {g:8s} {len(vs):3d} -> {k:3d}  ({GP.PESO.get(g, "?")}){marca}')
        sai = [g for g in g_all if g not in g_top]
        if not any(GP.PESO.get(g) == 'alto' for g in sai):
            print('  [aviso] nenhum grupo caro sai inteiro: o mapa no GEE fica pouco mais leve.')

        novo = {**info, 'vars': top, 'n_vars': len(top), 'vars_todas': vars_,
                'sufixo_mapa': f'_v{n_top}',
                'selecao': {'metodo': f'permutacao (CV {dobras} dobras por UA, {sigla})',
                            'N': n_top, 'RMSE_cv_todas': round(rmse_all, 3), 'R2_cv_todas': round(r2_all, 4),
                            'RMSE_cv_top': round(r, 3), 'R2_cv_top': round(q, 4),
                            'grupos_fora': sai,
                            'importancia_csv': f'{info["tag"]}_importancia.csv'}}
        # gee com o n de vars novo (o 5I recalcula; o 5D usa este)
        novo['gee'] = B.mc.traduzir_gee(B.NOME_MC[info['modelo']], B.PARAMS[info['modelo']], len(top))
        out = os.path.join(fin, f'{info["tag"]}_top{n_top}.json')
        with open(out, 'w', encoding='utf-8') as fp:
            json.dump(novo, fp, indent=1)
        print(f'  -> {out}')


if __name__ == '__main__':
    main()
