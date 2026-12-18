#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2

split_IFN_anual.py
==================
2o passo da coleta IFN por ano (collect_covars_IFN_anual.py): junta os lotes
de cada pasta e marca train/test com o split de grades ja existente do bioma.

Entrada (por bioma):
  .../SAMPLES/ifn_anual/px<res>_<asset>/covar_IFN<res>_<asset>_<lote>
Saida:
  .../SAMPLES/ifn_anual/split/rois_IFN<res>_<asset>        (1 asset por pasta)
  opcional: CSV no Drive com o mesmo nome + _<BIOMA>

Lado train/test POR UA, pelo centro da cruz de malta (ifn_centroids_v3_1):
  - grades do split: dados/grids/grids_split_<bioma>.json (+ grades de borda
    herdadas do bioma vizinho, completar_split_borda do merge_rois_IFN_reg.py);
  - centro dentro de grade train -> is_train = True; dentro de grade test (e
    fora das train) -> False; ponto na divisa fica no train (igual ao merge IFN);
  - a mesma is_train vai para as subunidades (px30) e para o centroide (px100):
    a UA nunca fica dividida e as duas resolucoes tem o mesmo split;
  - UA com centro fora de todas as grades do split: descartada (contada no log).

Duplicatas: se o mesmo grupo foi exportado em lotes diferentes (ex.: 'all' e
por regiao), fica 1 amostra por (id_amostra, ano_covar).

So le assets materializados; avisa se ainda ha task da pasta rodando.
"""

import json
import os
import sys

import ee

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(_HERE)

# Importacoes disparam ee.Initialize(project='mapbiomas-brazil').
from collect_covars_IFN_anual import (  # noqa: E402
    CAMPO_UA, _escolher, carregar_split, criar_pastas, lado_por_ua, listar_nomes,
)
from collect_covars_gedi_fromGrade import _bioma_samples_dir, normalize_bioma  # noqa: E402
from merge_rois_IFN_reg import _DADOS  # noqa: E402

PASTA_SPLIT = 'split'
DRIVE_PADRAO = 'IFN_anual'


def base_ifn_anual(bioma):
    return f'{_bioma_samples_dir(bioma)}/ifn_anual'


def listar_pastas(base):
    """Subpastas px<res>_<asset> existentes em ifn_anual."""
    out, tok = [], None
    try:
        while True:
            params = {'parent': base}
            if tok:
                params['pageToken'] = tok
            resp = ee.data.listAssets(params)
            out += [a['name'].split('/')[-1] for a in resp.get('assets', [])
                    if a.get('type') == 'FOLDER']
            tok = resp.get('nextPageToken')
            if not tok:
                break
    except ee.EEException as e:
        sys.exit(f'[erro] nao listou {base}: {e}')
    return sorted(p for p in out if p.startswith('px') and '_' in p)


def tasks_ativas(prefixo):
    """Descricoes das tasks READY/RUNNING que comecam com `prefixo`."""
    try:
        lst = ee.data.getTaskList()
    except Exception as e:  # noqa: BLE001
        print(f'  [aviso] nao listou as tasks ({e})')
        return []
    return [t['description'] for t in lst
            if t.get('state') in ('READY', 'RUNNING')
            and str(t.get('description', '')).startswith(prefixo)]


def montar(folder, nomes, gr_train, gr_test):
    """Merge dos lotes + dedupe + is_train por UA."""
    fc = ee.FeatureCollection([ee.FeatureCollection(f'{folder}/{n}')
                               for n in sorted(nomes)]).flatten()
    fc = fc.distinct(['id_amostra', 'ano_covar'])
    lado = lado_por_ua(fc.aggregate_array(CAMPO_UA).distinct(), gr_train, gr_test)
    joined = ee.Join.saveFirst(matchKey='lado').apply(
        fc, lado, ee.Filter.equals(leftField=CAMPO_UA, rightField=CAMPO_UA))
    return fc, ee.FeatureCollection(joined).map(
        lambda ft: ft.set('is_train', ee.Feature(ft.get('lado')).get('is_train'),
                          'lado', None))


def main():
    with open(os.path.join(_DADOS, 'grids_by_biome.json'), encoding='utf-8') as fp:
        biomas = list(json.load(fp)['grids_by_biome'])
    for i, b in enumerate(biomas):
        print(f'  [{i}] {b}')
    esc = input('bioma (nome ou index): ').strip()
    bioma = biomas[int(esc)] if esc.isdigit() else esc
    gr_train, gr_test = carregar_split(bioma)

    base = base_ifn_anual(bioma)
    pastas = [p for p in listar_pastas(base) if p != PASTA_SPLIT]
    if not pastas:
        sys.exit(f'[erro] nenhuma pasta px<res>_<asset> em {base}')
    for i, p in enumerate(pastas):
        print(f'  [{i}] {p}')
    txt = input('pastas (index separados por virgula; ENTER = todas): ').strip()
    if txt:
        pastas = [pastas[int(i)] for i in txt.split(',')]

    contar = _escolher('contar train/test (getInfo)? [s/n]', ['s', 'n'], 's') == 's'
    drive = _escolher('exportar CSV para o Drive tambem? [s/n]', ['s', 'n'], 'n') == 's'
    pasta_drive = ''
    if drive:
        pasta_drive = input(f'pasta do Drive (ENTER = {DRIVE_PADRAO}): ').strip() or DRIVE_PADRAO

    out_dir = f'{base}/{PASTA_SPLIT}'
    criar_pastas(out_dir)
    feitos = listar_nomes(out_dir)
    sufixo_bioma = normalize_bioma(bioma)

    for pasta in pastas:
        folder = f'{base}/{pasta}'
        res_asset = pasta[2:]                       # '30_full2017'
        prefixo = f'covar_IFN{res_asset}_'
        nomes = [n for n in listar_nomes(folder) if n.startswith(prefixo)]
        print(f'\n=== {pasta}: {len(nomes)} lotes ===')
        if not nomes:
            continue
        ativas = tasks_ativas(prefixo)
        if ativas:
            print(f'  [aviso] {len(ativas)} tasks ainda rodando ({ativas[:3]} ...)')
            if _escolher('  seguir mesmo assim? [s/n]', ['s', 'n'], 'n') == 'n':
                continue

        nome_out = f'rois_IFN{res_asset}'
        if nome_out in feitos:
            print(f'  {nome_out}: ja existe em {PASTA_SPLIT}/; pulando '
                  '(apague para refazer).')
            continue

        fc_in, fc = montar(folder, nomes, gr_train, gr_test)
        if contar:
            info = ee.Dictionary({
                'entrada': fc_in.size(),
                'lado': fc.aggregate_histogram('is_train'),
                'ua': fc.aggregate_count_distinct(CAMPO_UA),
                'ua_train': fc.filter(ee.Filter.eq('is_train', True))
                              .aggregate_count_distinct(CAMPO_UA),
                'anos': fc.aggregate_histogram('ano_amostra'),
            }).getInfo()
            n_out = sum(info['lado'].values())
            print(f'  amostras: {info["entrada"]} (sem duplicata) -> {n_out} com lado'
                  f' | descartadas sem grade: {info["entrada"] - n_out}')
            print(f'  is_train: {info["lado"]} | UAs: {info["ua"]}'
                  f' ({info["ua_train"]} train)')
            print(f'  por ano_amostra: {info["anos"]}')

        task = ee.batch.Export.table.toAsset(
            collection=fc, description=f'{nome_out}_{sufixo_bioma}',
            assetId=f'{out_dir}/{nome_out}')
        task.start()
        print(f'  exportando => {PASTA_SPLIT}/{nome_out}')
        if drive:
            ee.batch.Export.table.toDrive(
                collection=fc, description=f'{nome_out}_{sufixo_bioma}_csv',
                folder=pasta_drive, fileNamePrefix=f'{nome_out}_{sufixo_bioma}',
                fileFormat='CSV').start()
            print(f'  exportando CSV => Drive/{pasta_drive}/{nome_out}_{sufixo_bioma}.csv')


if __name__ == '__main__':
    main()
