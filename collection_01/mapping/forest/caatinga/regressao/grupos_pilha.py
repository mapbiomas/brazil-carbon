"""grupos_pilha.py

Grupos de bandas da pilha de covariaveis (por nome da var), sem GEE:
usado pelo 5J (1 asset por grupo) e pelo 5K (familias que saem inteiras
na selecao de vars). Peso = custo relativo de calcular o grupo no GEE.
"""
import re

GRUPOS = [   # (nome, regex); ordem importa, o 1o que casa leva a var
    ('hlsidx', re.compile(r'^(NDVI|EVI|NDMI|BAI|SAVI|BSI)_(p\d+|amp)$')),
    ('hlsraw', re.compile(r'^(Blue|Green|Red|NIR|SWIR1|SWIR2)_p\d+$')),
    ('hlsx', re.compile(r'^((NDVI|EVI|NDMI)_seca|gv|npv|soil|shade|ndfi|ndfia)$')),
    ('landsat', re.compile(r'^ls_')),
    ('radar', re.compile(r'^(HH_db|HV_db|HV_HH_ratio|RVI_palsar|s1_.*)$')),
    ('clima', re.compile(r'^(CWD_.*|Tmean_C|Prec_.*|VPD_.*|PET_mm|Dry_months_.*|aridity)$')),
    ('lulc', re.compile(r'^(mb_.*|Native_.*|Current_class_.*|LULC_changes_.*|'
                        r'floresta_perc|savana_perc|arbustiva_perc|antropico_perc)$')),
]


def grupo_da_var(v):
    return next((g for g, rx in GRUPOS if rx.match(v)), 'resto')


def grupos_das_vars(vars_):
    """{grupo: [vars]} na ordem de GRUPOS + resto; grupos vazios fora."""
    out = {}
    for v in vars_:
        out.setdefault(grupo_da_var(v), []).append(v)
    ordem = [g for g, _ in GRUPOS] + ['resto']
    return {g: out[g] for g in ordem if g in out}


# custo relativo de calcular cada grupo no mapa (colecoes de cenas = caro)
PESO = {'hlsidx': 'alto', 'hlsraw': 'alto', 'hlsx': 'alto', 'landsat': 'alto',
        'radar': 'alto', 'clima': 'baixo', 'lulc': 'medio', 'resto': 'baixo'}
