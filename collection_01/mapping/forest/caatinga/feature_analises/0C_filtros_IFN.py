#!/usr/bin/env python
"""0C_filtros_IFN.py

Grava o filtro das amostras IFN de um bioma no MESMO formato de regras do
filtros_<BIOMA>_repr.json, para o 2A_downsamples_ROIs.py aplicar no GEE
(pasta rois_regions/ifn_florest -> ifn_florest_downsampled).

Uma regra so, sem classe, aplicada na FC inteira de cada regiao:
  AGB_Mg_ha >= AGB_MIN   (0.0001, mesmo 'min' de agbd do GEDI no _repr:
                          tira AGB = 0; as cercas baixas do IQR sao <= 0)
  AGB_Mg_ha <= teto do IQR da FLORESTA (k = IFN_IQR_K em log1p(AGB), limites do
                          10A_gedi_vs_ifn_lote.py, calculados por parcela no
                          BIOMA inteiro).
pct_floresta fica so como informacao (nao filtra).

Os limites sao de AGB da parcela (2018) e valem para todos os anos
reamostrados (rois_regiao_IFN_<id>_<ano>).

Le os CSVs IFN locais (DADOS do 10A). Saida: saidas/filtros_IFN_<BIOMA>.json

Uso:
  python 0C_filtros_IFN.py --bioma CAATINGA
"""
from __future__ import annotations

import argparse
import importlib
import os
import sys
from datetime import date

import covars_common as cc

# nome do modulo comeca com digito -> import via importlib
ifn10 = importlib.import_module('10A_gedi_vs_ifn_lote')

AGB_PROP = 'AGB_Mg_ha'
AGB_MIN = 0.0001
CLASSE_TETO = 'Floresta'   # classe cujo teto do IQR vira o maximo do IFN


def caminho_filtros_ifn(bioma: str) -> str:
    return os.path.join(cc.SAIDAS_DIR, f'filtros_IFN_{bioma}.json')


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bioma', default='CAATINGA')
    bioma = ap.parse_args().bioma.upper()

    parc, info = ifn10.carregar_ifn(bioma, None)
    if parc.empty:
        sys.exit(f'[erro] sem CSV IFN de {bioma} em {ifn10.DADOS}')
    lim = ifn10.limites_ifn(parc)
    if CLASSE_TETO not in lim:
        sys.exit(f'[erro] {CLASSE_TETO} sem limite IQR em {bioma} '
                 f'(< {ifn10.IFN_IQR_MIN_N} parcelas?): {lim}')
    teto = lim[CLASSE_TETO][1]

    regra = {'var': AGB_PROP, 'min': AGB_MIN, 'max': teto, 'action': 'drop',
             'origem': f'min {AGB_MIN} (= agbd GEDI); max = teto IQR'
                       f"{' log1p' if ifn10.IFN_IQR_LOG else ''} k={ifn10.IFN_IQR_K} "
                       f'da {CLASSE_TETO}, bioma inteiro'}
    saida = caminho_filtros_ifn(bioma)
    cc.salvar_json({
        'versao': date.today().isoformat(),
        'bioma': bioma,
        'origem': '0C_filtros_IFN.py (limites IQR do 10A_gedi_vs_ifn_lote.py)',
        'n_parcelas': int(len(parc)),
        'limites_iqr': lim,
        'default': [regra],
        'por_regiao': {},
    }, saida)

    print(f'{bioma}: {len(parc)} parcelas ({info.get("linhas_brutas")} pontos)')
    print(f'  limites IQR por classe: {lim}')
    print(f'  regra: {AGB_MIN} <= {AGB_PROP} <= {teto:.1f}')
    print(f'salvo em {saida}')


if __name__ == '__main__':
    main()
