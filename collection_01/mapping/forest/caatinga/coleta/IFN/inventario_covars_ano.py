#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2

inventario_covars_ano.py
========================
Rodar ANTES do collect_covars_IFN_anual.py. So le metadados (getInfo leves),
nao submete task.

  1. Propriedades dos assets IFN v3_1 (para conferir CAMPO_* no coletor).
  2. Biomas e anos de medicao (numero de subunidades por ano).
  3. Fontes por ano (LULC, HLS L30/S30, S1, Landsat, PALSAR, SOC) e as
     familias que entram no pre2017.
  4. Bandas da pilha de cada ano e a INTERSECAO (covariaveis comuns a todos
     os anos = conjunto 1).

Saida: IFN/covars_por_ano_<BIOMA>.json
"""

import json
import os

import ee

from collect_covars_IFN_anual import (
    ANO_CORTE, ASSET_CEN, ASSET_SUB, CAMPO_ANO, CAMPO_BIOMA,
    CollectCovarsIFNAnual, FAMILIAS_TEMPO, _ano_int, _escolher_bioma,
    fontes_por_ano, imprimir_fontes,
)
from collect_covars_gedi_fromGrade import normalize_bioma

_HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    for asset in (ASSET_SUB, ASSET_CEN):
        props = ee.FeatureCollection(asset).first().propertyNames().getInfo()
        print(f'\n{asset}\n  props: {sorted(props)}')

    sub = ee.FeatureCollection(ASSET_SUB)
    if CAMPO_BIOMA not in sub.first().propertyNames().getInfo():
        print(f'\n[erro] CAMPO_BIOMA={CAMPO_BIOMA!r} nao existe; ajuste no coletor.')
        return
    biomas = sorted(sub.aggregate_array(CAMPO_BIOMA).distinct().getInfo())
    print('\nBiomas:')
    bioma = _escolher_bioma(biomas)

    sub_b = sub.filter(ee.Filter.eq(CAMPO_BIOMA, bioma))
    hist = sub_b.aggregate_histogram(CAMPO_ANO).getInfo()
    exemplo = sub_b.first().get(CAMPO_ANO).getInfo()
    print(f'\n{CAMPO_ANO}: tipo {type(exemplo).__name__} (ex.: {exemplo!r})')
    por_ano = {}
    for k, n in hist.items():
        por_ano[_ano_int(k)] = por_ano.get(_ano_int(k), 0) + n
    print('subunidades por ano:')
    for a in sorted(por_ano):
        print(f'  {a}: {por_ano[a]}')
    anos = sorted(por_ano)

    # Anos de covariavel: os proprios + 2017 (full2017).
    anos_cov = sorted(set(anos) | {ANO_CORTE})
    print('\nverificando fontes ...')
    fontes = fontes_por_ano(sub_b.geometry().bounds(1), anos_cov)
    imprimir_fontes(fontes)

    print('\nbandas da pilha por ano (pre2017 = so familias do ano; '
          '>= 2017 = todas):')
    aoi = sub_b.limit(1).geometry().bounds(1).buffer(500, 1)
    bandas = {}
    for a in anos_cov:
        c = fontes[a]
        if not c['lulc']:
            print(f'  {a}: sem LULC, fora')
            continue
        fam = c['familias'] if a < ANO_CORTE else list(FAMILIAS_TEMPO)
        obj = CollectCovarsIFNAnual(bioma, a, fam, palsar_ano=c['palsar_ano'],
                                    soc_ano=c['soc_ano'])
        bandas[a] = obj.buildStack(aoi).bandNames().getInfo()
        print(f'  {a}: {len(bandas[a])} bandas | familias {",".join(fam)}')

    anos_med = [a for a in anos if a in bandas]
    comum = sorted(set.intersection(*(set(bandas[a]) for a in anos_med))) if anos_med else []
    print(f'\ncovariaveis comuns a {anos_med}: {len(comum)}')
    for a in anos_med:
        fora = sorted(set(bandas[a]) - set(comum))
        if fora:
            print(f'  {a}: fora da intersecao -> {len(fora)} bandas '
                  f'({", ".join(fora[:8])}{" ..." if len(fora) > 8 else ""})')

    out = os.path.join(_HERE, f'covars_por_ano_{normalize_bioma(str(bioma))}.json')
    with open(out, 'w', encoding='utf-8') as fp:
        json.dump({
            'bioma': bioma,
            'campo_ano': CAMPO_ANO,
            'subunidades_por_ano': {str(k): v for k, v in sorted(por_ano.items())},
            'fontes': {str(k): v for k, v in sorted(fontes.items())},
            'bandas_por_ano': {str(k): v for k, v in sorted(bandas.items())},
            'comuns': comum,
        }, fp, indent=2, ensure_ascii=False)
    print(f'\nsalvo: {out}')


if __name__ == '__main__':
    main()
