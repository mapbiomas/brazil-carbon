#!/usr/bin/env python
"""5I_limpar_antigos.py

Limpa os mapas do 5I feitos com o fluxo ANTIGO, que bloqueiam a retomada do 5I
novo (mesmo nome -> 'ja existe / rodando; ano pulado'):

  1. tasks ATIVAS (READY/RUNNING) com o prefixo, criadas ANTES de uma data
     (ENTER = 2026-11-25, dia da pilha minima + mascara nativa sempre);
  2. assets PRONTOS na colecao com o prefixo e SEM a prop 'pilha' (so o 5I
     novo grava 'pilha' = minima/5J).
So nos ANOS escolhidos (ENTER = 2016-2025): os h1_px100_RF ate 2015 ja
prontos (fluxo antigo) ficam.
Lista tudo primeiro e so cancela/apaga depois da confirmacao [s].
Depois rode o 5I de novo: ele refaz so o que falta.

Uso (de dentro de Florestas/regressao/):
  python 5I_limpar_antigos.py
"""
from __future__ import annotations

import importlib
from collections import Counter
from datetime import datetime, timezone

D5 = importlib.import_module('5D_mapa_cenario_final')   # faz ee.Initialize
ee = D5.ee
perg = D5.perg

DATA_NOVO = '2026-11-25'
ANOS_LIMPAR = '2016-2025'      # ate 2015 ficam (prontos no fluxo antigo)
FILA = D5.ATIVAS - {'CANCELLING'}


def ano_do_nome(nome, pref):
    """h1_px100_RF_2016_7591 -> 2016 (None se nao casa)."""
    tok = nome[len(pref):].split('_')[0]
    return int(tok) if tok.isdigit() else None


def tasks_antigas(pref, limite):
    out = []
    for op in ee.data.listOperations():
        m = op.get('metadata', {})
        desc = m.get('description') or ''
        cria = m.get('createTime')
        if (m.get('state') in FILA and desc.startswith(pref) and cria
                and datetime.fromisoformat(cria.replace('Z', '+00:00')) < limite):
            out.append({'name': op['name'], 'desc': desc, 'estado': m.get('state'), 'criada': cria[:16]})
    return out


def assets_antigos(ic, pref):
    col = ee.ImageCollection(ic).filter(ee.Filter.stringStartsWith('system:index', pref))
    todos = col.aggregate_array('system:index').getInfo()
    novos = set(col.filter(ee.Filter.notNull(['pilha'])).aggregate_array('system:index').getInfo())
    return [n for n in todos if n not in novos], len(novos)


def mostrar(nomes, rotulo):
    anos = Counter(n.split('_')[-2] if n.count('_') >= 2 else '?' for n in nomes)
    print(f'\n{len(nomes)} {rotulo} | por ano: {dict(sorted(anos.items()))}')
    for n in nomes[:8]:
        print(f'    {n}')
    if len(nomes) > 8:
        print(f'    ... +{len(nomes) - 8}')


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    ic = perg('colecao', f'{D5._bioma_samples_dir(bioma_u)}/AGB_ifn_px100')
    pref = perg('prefixo dos nomes', 'h1_px100_RF_')
    anos = set(D5.ler_anos(perg('anos a limpar (lista ou faixa)', ANOS_LIMPAR)))
    limite = datetime.fromisoformat(perg('tasks criadas antes de (AAAA-MM-DD)', DATA_NOVO)).replace(
        tzinfo=timezone.utc)

    print('lendo as tasks ...')
    tk = [t for t in tasks_antigas(pref, limite) if ano_do_nome(t['desc'], pref) in anos]
    mostrar([t['desc'] for t in tk], f'tasks ativas criadas antes de {limite:%Y-%m-%d}')
    print(f'  por estado: {dict(Counter(t["estado"] for t in tk))}')
    if tk and perg(f'CANCELAR essas {len(tk)} tasks? [s/n]', 'n').lower() == 's':
        n = 0
        for t in tk:
            try:
                ee.data.cancelOperation(t['name'])
                n += 1
            except ee.EEException as e:
                print(f'    [aviso] {t["desc"]}: {e}')
        print(f'  {n} canceladas.')

    print('\nlendo a colecao ...')
    velhos, n_novos = assets_antigos(ic, pref)
    fora = [n for n in velhos if ano_do_nome(n, pref) not in anos]
    velhos = [n for n in velhos if ano_do_nome(n, pref) in anos]
    print(f'  {len(fora)} assets antigos fora dos anos escolhidos ficam.')
    print(f'  {n_novos} assets novos (com prop pilha) ficam.')
    mostrar(velhos, 'assets antigos (sem prop pilha)')
    if velhos and perg(f'APAGAR esses {len(velhos)} assets? [s/n]', 'n').lower() == 's':
        n = 0
        for nome in velhos:
            try:
                ee.data.deleteAsset(f'{ic}/{nome}')
                n += 1
                print(f'\r  apagados {n}/{len(velhos)}', end='', flush=True)
            except ee.EEException as e:
                print(f'\n    [aviso] {nome}: {e}')
        print()
    print('\nfeito. Rode o 5I de novo (ENTER em tudo) para refazer o que falta.')


if __name__ == '__main__':
    main()
