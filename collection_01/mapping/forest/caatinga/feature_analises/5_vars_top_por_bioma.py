#!/usr/bin/env python
"""5_vars_top_por_bioma.py

Gera UM unico dicionario com as variaveis mais importantes e que mais se repetem
nas selecoes do RFECV por regiao (saidas/rfecv/<bioma>_<reg>.json, geradas pelo
2_rfecv_parallel.py), para TODOS os biomas de uma vez.

Reaproveita a agregacao do 4_consenso_selecao.py (consolidar_alvo):
  - freq_pct : fracao das regioes em que a variavel foi selecionada;
  - imp_media: importancia media (nas regioes onde entrou);
  - ordem    : freq_pct desc, depois imp_media desc.
Lista de cada alvo = variaveis com freq_pct >= LIMIAR (cortada em TOP_N se definido).
'comum' = variaveis presentes nas listas de todos os alvos (ordem do 1o alvo).

Saidas (em saidas/rfecv/):
  _vars_top_por_bioma.json          {BIOMA: {agbd: [...], rh98: [...], comum: [...]}}
  _vars_top_por_bioma_detalhe.json  idem + freq/imp/rank por variavel e metadados

Uso:
  python 5_vars_top_por_bioma.py
"""
from __future__ import annotations

import os
import sys
import glob
import importlib
from collections import defaultdict

import covars_common as cc

# nome do modulo comeca com digito -> import via importlib
consenso = importlib.import_module('4_consenso_selecao')

LIMIAR = 0.6      # freq minima (0-1) para a variavel entrar na lista
TOP_N = None      # int para limitar o tamanho de cada lista; None = sem corte
PREFIXOS_IGNORAR = ('_indice', '_consenso', '_vars_')

SAIDA = os.path.join(cc.RFECV_DIR, '_vars_top_por_bioma.json')
SAIDA_DETALHE = os.path.join(cc.RFECV_DIR, '_vars_top_por_bioma_detalhe.json')


def carregar_por_bioma() -> dict[str, list[dict]]:
    """Le todos os json de regiao com ok=True e agrupa pela chave 'bioma'."""
    grupos = defaultdict(list)
    for p in sorted(glob.glob(os.path.join(cc.RFECV_DIR, '*.json'))):
        if os.path.basename(p).startswith(PREFIXOS_IGNORAR):
            continue
        d = cc.carregar_json(p)
        if not d.get('ok'):
            print(f'  ignorado (ok=False): {os.path.basename(p)} -> {d.get("erro")}')
            continue
        grupos[d['bioma']].append(d)
    return dict(sorted(grupos.items()))


def main():
    print('=== Variaveis top por bioma (consenso RFECV) ===\n')
    grupos = carregar_por_bioma()
    if not grupos:
        print(f'nenhum json de regiao com ok em {cc.RFECV_DIR}. '
              f'Rode o 2_rfecv_parallel.py antes.')
        return 1

    resumo, detalhe = {}, {
        'limiar_freq': LIMIAR, 'top_n': TOP_N, 'alvos': list(cc.ALVOS), 'biomas': {}}

    for bioma, regs in grupos.items():
        resumo[bioma] = {}
        detalhe['biomas'][bioma] = {'n_regioes': len(regs), 'alvos': {}}
        for alvo in cc.ALVOS:
            res = consenso.consolidar_alvo(regs, alvo, LIMIAR)
            lista = res['default_selecionadas'][:TOP_N] if TOP_N else res['default_selecionadas']
            resumo[bioma][alvo] = lista
            detalhe['biomas'][bioma]['alvos'][alvo] = {
                'n_regioes': res['n_regioes'],
                'selecionadas': lista,
                'ranking_consenso': res['ranking_consenso'],
            }

        listas = [set(resumo[bioma][a]) for a in cc.ALVOS]
        comum = [v for v in resumo[bioma][cc.ALVOS[0]] if all(v in s for s in listas)]
        resumo[bioma]['comum'] = comum
        detalhe['biomas'][bioma]['comum'] = comum

        print(f'{bioma:15s} {len(regs):3d} regioes | ' +
              ' | '.join(f'{a}: {len(resumo[bioma][a])}' for a in cc.ALVOS) +
              f' | comum: {len(comum)}')

    cc.salvar_json(resumo, SAIDA)
    cc.salvar_json(detalhe, SAIDA_DETALHE)
    print(f'\nsalvo em {SAIDA}')
    print(f'salvo em {SAIDA_DETALHE}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
