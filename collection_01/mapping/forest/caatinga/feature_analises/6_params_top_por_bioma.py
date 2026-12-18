#!/usr/bin/env python
"""6_params_top_por_bioma.py

Gera UM unico dicionario com os hiperparametros de consenso por bioma e alvo,
a partir do tuning por regiao (saidas/best_params/<bioma>_<reg>_<alvo>.json,
gerados pelo 3A_best_params.py). Analogo ao 5_vars_top_por_bioma.py.

Por (bioma, alvo):
  - best_model: o modelo mais vezes eleito (maior R2 no test) entre as regioes;
                empate -> maior R2 medio no test.
  - params_por_modelo: para CADA modelo (RF, SVM, GradBoost), o valor mais
                frequente (moda) de cada hiperparametro entre as regioes;
                empate -> valor com maior R2 medio no test.
  - params: params_por_modelo[best_model].
Os nomes saem sem o prefixo 'model__' do Pipeline (ex.: 'n_estimators').
MIN_R2_TEST (opcional) descarta regioes com ajuste ruim antes da votacao.

Saidas (em saidas/best_params/):
  _params_top_por_bioma.json          {BIOMA: {alvo: {best_model, params, params_por_modelo}}}
  _params_top_por_bioma_detalhe.json  idem + votos e contagem de cada valor

Uso:
  python 6_params_top_por_bioma.py
"""
from __future__ import annotations

import os
import sys
import glob
import json
from collections import defaultdict

import numpy as np

import covars_common as cc

MIN_R2_TEST = None   # ex.: 0.0 para ignorar regioes com R2_test < 0; None = usa todas
PREFIXO = 'model__'

BP_DIR = os.path.join(cc.SAIDAS_DIR, 'best_params')
SAIDA = os.path.join(BP_DIR, '_params_top_por_bioma.json')
SAIDA_DETALHE = os.path.join(BP_DIR, '_params_top_por_bioma_detalhe.json')


def carregar_por_bioma_alvo() -> dict[str, dict[str, list[dict]]]:
    """Le os json de regiao/alvo e agrupa em {bioma: {alvo: [json]}}."""
    grupos = defaultdict(lambda: defaultdict(list))
    for p in sorted(glob.glob(os.path.join(BP_DIR, '*.json'))):
        if os.path.basename(p).startswith('_'):
            continue
        d = cc.carregar_json(p)
        if not d.get('modelos'):
            continue
        r2 = (d.get('test') or {}).get('R2')
        if MIN_R2_TEST is not None and (r2 is None or r2 < MIN_R2_TEST):
            continue
        grupos[d['bioma']][d['alvo']].append(d)
    return {b: dict(a) for b, a in sorted(grupos.items())}


def _chave(v):
    """Valor hashavel e estavel para contar (None, str, numero)."""
    return json.dumps(v, sort_keys=True)


def moda_params(regs: list[dict], modelo: str) -> tuple[dict, dict]:
    """Moda de cada hiperparametro de UM modelo entre as regioes."""
    contagem = defaultdict(lambda: defaultdict(list))   # param -> valor -> [R2 test]
    for d in regs:
        bloco = d['modelos'].get(modelo)
        if not bloco:
            continue
        for k, v in bloco['best_params'].items():
            contagem[k.removeprefix(PREFIXO)][_chave(v)].append(bloco.get('R2', np.nan))

    params, votos = {}, {}
    for k, vals in sorted(contagem.items()):
        melhor = max(vals, key=lambda c: (len(vals[c]), np.nanmean(vals[c])))
        params[k] = json.loads(melhor)
        votos[k] = {c: len(r) for c, r in sorted(vals.items(), key=lambda x: -len(x[1]))}
    return params, votos


def consolidar(regs: list[dict]) -> dict:
    """Consenso de modelo e hiperparametros para um (bioma, alvo)."""
    r2_por_modelo = defaultdict(list)    # R2 test das regioes onde o modelo venceu
    for d in regs:
        r2_por_modelo[d['best_model']].append(d['test']['R2'])
    best_model = max(r2_por_modelo,
                     key=lambda m: (len(r2_por_modelo[m]), np.mean(r2_por_modelo[m])))

    modelos = sorted({m for d in regs for m in d['modelos']})
    params_por_modelo, votos_por_modelo = {}, {}
    for m in modelos:
        params_por_modelo[m], votos_por_modelo[m] = moda_params(regs, m)

    r2_test = [d['test']['R2'] for d in regs]
    return {
        'n_regioes': len(regs),
        'best_model': best_model,
        'params': params_por_modelo[best_model],
        'params_por_modelo': params_por_modelo,
        'votos_best_model': {m: len(v) for m, v in r2_por_modelo.items()},
        'r2_test_medio_best_model': {m: round(float(np.mean(v)), 4)
                                     for m, v in r2_por_modelo.items()},
        'r2_test_medio_geral': round(float(np.mean(r2_test)), 4),
        'votos_params': votos_por_modelo,
    }


def main():
    print('=== Hiperparametros de consenso por bioma (best_params) ===\n')
    grupos = carregar_por_bioma_alvo()
    if not grupos:
        print(f'nenhum json de regiao em {BP_DIR}. Rode o 3A_best_params.py antes.')
        return 1

    resumo, detalhe = {}, {'min_r2_test': MIN_R2_TEST, 'biomas': {}}
    for bioma, por_alvo in grupos.items():
        resumo[bioma], detalhe['biomas'][bioma] = {}, {}
        for alvo, regs in sorted(por_alvo.items()):
            res = consolidar(regs)
            resumo[bioma][alvo] = {k: res[k] for k in
                                   ('best_model', 'params', 'params_por_modelo')}
            detalhe['biomas'][bioma][alvo] = res
            print(f'{bioma:15s} {alvo:5s} {res["n_regioes"]:3d} regioes | '
                  f'best: {res["best_model"]} {res["votos_best_model"]} | '
                  f'params: {res["params"]}')

    cc.salvar_json(resumo, SAIDA)
    cc.salvar_json(detalhe, SAIDA_DETALHE)
    print(f'\nsalvo em {SAIDA}')
    print(f'salvo em {SAIDA_DETALHE}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
