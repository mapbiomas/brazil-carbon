#!/usr/bin/env python
"""5I_fila_tasks.py

Diagnostico e limpeza da fila do GEE para os mapas do 5D/5I.

Por que existe: os exports h1/h2_px100 submetidos ANTES da mudanca do 5I
(sem shardSize, com o RF treinado em cada worker) gastam 300-700 mil
EECU-segundos cada, rodam por dias, falham por memoria ('User memory limit
exceeded', 'out of memory') e voltam para a fila (Attempt #2..#5). Enquanto
ocupam os slots de execucao da conta, as tasks novas (mapas e os modelos
'mod_...' que o 5I espera) ficam paradas em READY / 'Submitted to server'.

O que faz (menu, ENTER = padrao):
  1. resume a fila por prefixo: estado x quantidade, EECU-s gasto, tentativas;
  2. lista as RUNNING mais caras / mais antigas;
  3. cancela (com confirmacao):
       [v] velhas: tasks do prefixo criadas antes de uma data (ENTER = a da
           mudanca do 5I, 2026-11-24) e ainda ativas;
       [f] fila  : as READY/PENDING do prefixo (para resubmeter com prioridade);
       [m] modelos 'mod_' ativos (o 5I/5D resubmete com prioridade alta);
       [n] nada.
Cancelado nao vira asset: rode o 5I de novo; ele retoma o que falta.

Uso (de dentro de Florestas/regressao/):
  python 5I_fila_tasks.py
"""
from __future__ import annotations

import importlib
from collections import Counter
from datetime import datetime, timezone

D5 = importlib.import_module('5D_mapa_cenario_final')   # faz ee.Initialize
ee = D5.ee
perg = D5.perg

PREFIXOS = 'h1_px100,h2_px100,h1_px30,h2_px30,mod_,mod5D_'
DATA_MUDANCA = '2026-11-24'   # 5I com shardSize + modelo salvo
FILA = {'READY', 'PENDING'}


def _dt(txt):
    return datetime.fromisoformat(txt.replace('Z', '+00:00')) if txt else None


def operacoes(prefixos):
    out = []
    for op in ee.data.listOperations():
        m = op.get('metadata', {})
        desc = m.get('description') or ''
        if any(desc.startswith(p) for p in prefixos):
            out.append({'name': op['name'], 'desc': desc, 'estado': m.get('state'),
                        'criada': _dt(m.get('createTime')), 'inicio': _dt(m.get('startTime')),
                        'eecu': float(m.get('batchEecuUsageSeconds') or 0),
                        'tentativa': int(m.get('attempt') or 1),
                        'prioridade': m.get('priority'),
                        'erro': (op.get('error') or {}).get('message', '')})
    return out


def resumo(ops):
    agora = datetime.now(timezone.utc)
    print(f'\n{len(ops)} tasks com esses prefixos')
    print('  por estado:', dict(Counter(o['estado'] for o in ops)))
    erros = Counter(o['erro'][:60] for o in ops if o['estado'] == 'FAILED')
    if erros:
        print('  erros (FAILED):')
        for e, n in erros.most_common(5):
            print(f'    {n:4d}  {e}')
    rod = sorted((o for o in ops if o['estado'] == 'RUNNING'), key=lambda o: -o['eecu'])
    if rod:
        print(f'\n  RUNNING ({len(rod)}), mais caras primeiro:')
        for o in rod[:15]:
            h = (agora - o['inicio']).total_seconds() / 3600 if o['inicio'] else 0
            print(f'    {o["desc"][:45]:45s} {h:6.1f} h  {o["eecu"]:>10.0f} EECU-s'
                  f'  tentativa {o["tentativa"]}  criada {o["criada"]:%Y-%m-%d}')
    fila = [o for o in ops if o['estado'] in FILA]
    if fila:
        velha = min(o['criada'] for o in fila)
        print(f'\n  na fila (READY/PENDING): {len(fila)}; a mais antiga criada {velha:%Y-%m-%d %H:%M}')
        mods = [o for o in fila if o['desc'].startswith('mod')]
        if mods:
            print(f'  modelos na fila: {len(mods)} -> o 5I espera por eles; '
                  'cancele ([m]) e rode o 5I de novo (resubmete com prioridade alta)')
    ok = [o for o in ops if o['estado'] == 'SUCCEEDED' and o['eecu']]
    if ok:
        e = sorted(o['eecu'] for o in ok)
        print(f'\n  SUCCEEDED com EECU: {len(ok)}; mediana {e[len(e) // 2]:.0f} EECU-s por task')


def cancelar(ops, rotulo):
    if not ops:
        print(f'  nada a cancelar ({rotulo}).')
        return
    for o in ops[:10]:
        print(f'    {o["estado"]:8s} {o["desc"]}')
    if len(ops) > 10:
        print(f'    ... +{len(ops) - 10}')
    if perg(f'  cancelar {len(ops)} tasks ({rotulo})? [s/n]', 'n').lower() != 's':
        return
    n = 0
    for o in ops:
        try:
            ee.data.cancelOperation(o['name'])
            n += 1
        except ee.EEException as e:
            print(f'    [aviso] {o["desc"]}: {e}')
    print(f'  {n} canceladas.')


def main():
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    prefixos = [p.strip() for p in perg('prefixos das tasks', PREFIXOS).split(',') if p.strip()]
    print('lendo a fila ...')
    ops = operacoes(prefixos)
    resumo(ops)
    ativas = [o for o in ops if o['estado'] in D5.ATIVAS - {'CANCELLING'}]

    acao = perg('\ncancelar: [v] velhas (antes de uma data) / [f] fila READY / [m] modelos / [n] nada',
                'n').lower()[:1]
    if acao == 'v':
        lim = datetime.fromisoformat(perg('  criadas antes de (AAAA-MM-DD)', DATA_MUDANCA)).replace(
            tzinfo=timezone.utc)
        cancelar([o for o in ativas if o['criada'] and o['criada'] < lim], f'criadas antes de {lim:%Y-%m-%d}')
    elif acao == 'f':
        cancelar([o for o in ativas if o['estado'] in FILA], 'READY/PENDING')
    elif acao == 'm':
        cancelar([o for o in ativas if o['desc'].startswith('mod')], "modelos 'mod'")


if __name__ == '__main__':
    main()
