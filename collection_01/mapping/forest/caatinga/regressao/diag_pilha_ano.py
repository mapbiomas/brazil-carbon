#!/usr/bin/env python
"""diag_pilha_ano.py

Diagnostico: qual parte da pilha (buildStack) fica SEM BANDAS numa bacia x ano.
Erro que motivou: export do 4F em 2016 ->
  "Image.multiply: If one image has no bands, the other must also have no bands."

Testa cada build* separado na geometria da bacia e imprime o n de bandas (ou o
erro). Usa o PALSAR do ano escolhido por checar_fontes (como o 4F).

Uso (de dentro de Florestas/regressao/):
  python diag_pilha_ano.py 772 2016
"""
import importlib
import sys

import ee

c4 = importlib.import_module('4C_estimar_agb_gee')
f4 = importlib.import_module('4F_predizer_agb_ifn_macro')
from collect_covars_IFN_fromParcelas import CollectCovarsIFN, checar_fontes  # noqa: E402


def main():
    reg = sys.argv[1] if len(sys.argv) > 1 else '772'
    ano = int(sys.argv[2]) if len(sys.argv) > 2 else 2016
    f4.iniciar_conta()
    prop = c4.REGIOES_PROP
    base = ee.FeatureCollection(c4.REGIOES_ASSET)
    info = ee.Dictionary({
        'tipo': ee.Algorithms.ObjectType(base.first().get(prop)),
        'exemplo': base.first().get(prop),
        'n_eq_int': base.filter(ee.Filter.eq(prop, int(reg))).size(),
        'n_eq_str': base.filter(ee.Filter.eq(prop, str(reg))).size(),
    }).getInfo()
    print(f'prop {prop}: tipo {info["tipo"]} (ex. {info["exemplo"]!r}) | '
          f'feicoes eq({int(reg)}) = {info["n_eq_int"]}, eq("{reg}") = {info["n_eq_str"]}')
    geom = f4.geom_bacia(reg)
    palsar = checar_fontes(geom, [ano]).get(ano)
    print(f'bacia {reg} | ano {ano} | palsar_ano {palsar}')
    obj = CollectCovarsIFN(c4.BIOMA_NOME, year=ano, hls_versao=1, palsar_ano=palsar)

    partes = {
        'HlsStack': lambda: obj.buildHlsStack(geom),
        'SmaNdfi': lambda: obj.buildSmaNdfi(geom),
        'Palsar': lambda: obj.buildPalsar(geom),
        'Sentinel1': lambda: obj.buildSentinel1(geom),
        'Hand': obj.buildHand,
        'TopoAdv': obj.buildTopoAdv,
        'Climate': lambda: obj.buildClimate(geom),
        'Lulc': obj.buildLulc,
        'MapbiomasProps': obj.buildMapbiomasProps,
        'LulcHistory': obj.buildLulcHistory,
        'Fito': obj.buildFito,
        'STACK': lambda: obj.buildStack(geom),
    }
    for nome, fn in partes.items():
        try:
            n = fn().bandNames().size().getInfo()
            print(f'  {nome:15s} {n} bandas')
        except ee.EEException as e:
            print(f'  {nome:15s} ERRO: {e}')


if __name__ == '__main__':
    main()
