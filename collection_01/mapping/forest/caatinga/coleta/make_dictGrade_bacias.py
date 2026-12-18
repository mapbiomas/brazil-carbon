#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
@author: geodatin

make_dictGrade_bacias.py
========================
Gera o dicionario {id_regiao: [indices de grade]} de um bioma, cruzando a grade
nacional com o asset de REGIOES do bioma. Saida consumida por
merge_rois_from_Grade_Basin_to_bacias.py.

Generico por bioma: basta ter (asset de regioes, propriedade que distingue as
regioes). O bioma e escolhido por --bioma (ou env BIOMA, ou menu numerado).

Entrada:
  - dados/grids_by_biome.json (de build_grids_by_biome.py): restringe a grade aos
    indices do bioma (evita cruzar o Brasil inteiro).
  - asset de regioes do bioma (config REGIONS abaixo).
Saida:
  - dados/dict_regions_<bioma>.json : {id_regiao: [indice,...]}.

Uma grade na borda de duas regioes entra nas duas listas (filterBounds).
"""

import argparse
import json
import os
import sys
import unicodedata

import ee

_HERE = os.path.dirname(os.path.abspath(__file__))
_DADOS = os.path.join(os.path.dirname(_HERE), 'dados', 'grids')  # Florestas/dados/grids
os.makedirs(_DADOS, exist_ok=True)

projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException:
    print('The Earth Engine package failed to initialize!')
    raise


# ---------------------------------------------------------------------------
# Config: asset de regioes + propriedade que distingue as regioes, por bioma.
# Preencha aqui ao habilitar um novo bioma.
# ---------------------------------------------------------------------------
REGIONS = {
    'Caatinga': {
        'asset': 'projects/mapbiomas-workspace/AMOSTRAS/col9/CAATINGA/'
                 'bacias_hidrografica_caatinga_49_regions',
        'prop': 'nunivotto4',   # 49 regioes
    },
    'Mata Atlântica': {
        'asset': 'projects/mapbiomas-workspace/AUXILIAR/Mata_Atlantica_Regioes2025',
        'prop': 'reg_id',       # 30 regioes
    },
    'Cerrado': {
        'asset': 'projects/ee-ipam-cerrado/assets/ancillary/'
                 'collection_11_classification_regions_vector',
        'prop': 'mapb',         # valores 1..38
    },
    'Pantanal': {
        'asset': 'projects/ee-arcplan-df/assets/col11/regions_buffer',
        'prop': 'id_reg',
    },
    'Pampa': {
        # Sem asset de sub-regioes: o proprio limite do bioma e a unica regiao.
        'whole_biome': True,
    },
    # 'Amazônia': {'asset': '...', 'prop': '...'},
}

GRID_ASSET = 'projects/nexgenmap/SAD_MapBiomas/DL/SHP_grades_BR_35pathces_AllBrV3'
GRID_ID = 'indice'


def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def slug_file(name):
    """Slug p/ nome de arquivo (casa com grids_split_/dict_regions_)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return '_'.join(sem_acento.split())


def escolher_bioma(gj, cli_bioma):
    """Bioma via --bioma/env; senao menu numerado (nome ou index)."""
    biomas = list(gj['grids_by_biome'].keys())
    alvo = cli_bioma or os.environ.get('BIOMA')
    if alvo:
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(alvo)]
        assert match, f"bioma {alvo!r} nao esta em grids_by_biome.json ({biomas})"
        return match[0]
    print("Biomas disponiveis:")
    for i, b in enumerate(biomas):
        tem = "ok" if any(normalize_bioma(b) == normalize_bioma(k) for k in REGIONS) else "SEM config"
        print(f"  [{i}] {b}  ({len(gj['grids_by_biome'][b])} grades) [{tem}]")
    while True:
        esc = input("escolha o bioma (nome ou index): ").strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas):
            return biomas[int(esc)]
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match[0]
        print("  bioma invalido; tente de novo.")


def cfg_regioes(bioma):
    """Retorna a config REGIONS do bioma (casa por nome normalizado)."""
    for nome, cfg in REGIONS.items():
        if normalize_bioma(nome) == normalize_bioma(bioma):
            return cfg
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bioma', default=None, help='bioma alvo (padrao: env BIOMA ou menu)')
    args = ap.parse_args()

    with open(os.path.join(_DADOS, 'grids_by_biome.json'), encoding='utf-8') as fp:
        gj = json.load(fp)
    bioma = escolher_bioma(gj, args.bioma)
    cfg = cfg_regioes(bioma)
    if not cfg:
        sys.exit(f"[erro] bioma {bioma!r} sem config em REGIONS. "
                 f"Adicione asset+prop no dicionario REGIONS e rode de novo.")
    print(f"bioma: {bioma}")

    # Grade restrita aos indices do bioma (evita cruzar o Brasil todo).
    indices = [int(i) for i in gj['grids_by_biome'][bioma]]
    print(f"grades do bioma: {len(indices)}")

    if cfg.get('whole_biome'):
        # Sem sub-regioes: o bioma inteiro e uma unica regiao. O split train/test
        # (grids_split_<bioma>.json) separa as amostras dentro dessa regiao unica.
        rid = slug_file(bioma)
        dictGrades = {rid: indices}
        print(f"regiao unica '{rid}': {len(indices)} grades (limite do bioma)")
    else:
        print(f"regioes: {cfg['asset']} (prop '{cfg['prop']}')")
        grid = ee.FeatureCollection(GRID_ASSET).filter(ee.Filter.inList(GRID_ID, indices))
        regioes = ee.FeatureCollection(cfg['asset'])
        ids = regioes.aggregate_array(cfg['prop']).distinct().sort().getInfo()
        print(f"regioes distintas ('{cfg['prop']}'): {len(ids)}")
        dictGrades = {}
        for cc, rid in enumerate(ids):
            reg = regioes.filter(ee.Filter.eq(cfg['prop'], rid))
            gr = grid.filterBounds(reg.geometry())
            lst = gr.reduceColumns(ee.Reducer.toList(), [GRID_ID]).get('list').getInfo()
            lst = [int(x) for x in lst]
            dictGrades[str(rid)] = lst
            print(f"  #{cc + 1} regiao {rid}: {len(lst)} grades")

    sl = slug_file(bioma)
    out = os.path.join(_DADOS, f'dict_regions_{sl}.json')
    with open(out, 'w', encoding='utf-8') as fp:
        json.dump(dictGrades, fp, ensure_ascii=False, indent=2)
    total = sum(len(v) for v in dictGrades.values())
    print(f"salvo: {out}  ({len(dictGrades)} regioes, {total} grades somadas)")


if __name__ == "__main__":
    main()
