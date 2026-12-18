#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2

rename_assets_add_year.py
=========================
Renomeia (in place) os FeatureCollection das ROIs por regiao (pastas
rois_regions/train e rois_regions/test), anexando o ano ao final do nome. Ex.:

    rois_regiao_7411       ->  rois_regiao_7411_2023

Marca as ROIs da primeira coleta (sem ano no nome) como 2023, para que o merge
por ano (merge_rois_from_Grade_Basin_to_bacias.py) possa conviver com as novas
ROIs de 2019..2022 na mesma pasta.

Deteccao de ano robusta (igual rename_samples_add_2023.py): conta os TOKENS
NUMERICOS no fim do leaf. '..._<id>' = 1 numerico (sem ano) -> anexa;
'..._<id>_<ano>' = 2 numericos (ja tem ano) -> pula. Assim um id_regiao que
por acaso pareca ano (ex.: rois_regiao_2020) NAO e confundido.

Usa ee.data.renameAsset (mesma pasta, so muda o leaf). Idempotente. Roda em
DRY-RUN por padrao: mostra o plano e NAO renomeia ate confirmar.

Uso:
    python rename_assets_add_year.py            # dry-run + pergunta ano/confirmar
"""

import collections
import sys
import unicodedata

import ee

collections.Callable = collections.abc.Callable

projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException:
    print('The Earth Engine package failed to initialize!')
    raise

# Biomas para o menu (nome acentuado). O normalizado vira o prefixo da pasta.
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

# Subpastas de rois_regions cujos FeatureCollection recebem o ano. covar_gedi ja
# nasce com ano no nome (covars_grid_<id>_<ano>), entao NAO entra aqui.
SUBFOLDERS = ['rois_regions/train', 'rois_regions/test']

# So renomeia estes tipos (FeatureCollection). Pastas/imagens ficam intactas.
TABLE_TYPES = {'TABLE', 'FeatureCollection', 'FEATURE_COLLECTION'}


def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def folders_do_bioma(name_bioma):
    """Pastas alvo em .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/<sub>."""
    biomaU = normalize_bioma(name_bioma)
    base = (f"projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
            f"{biomaU}_FOREST/SAMPLES")
    return [f"{base}/{sub}" for sub in SUBFOLDERS]


def ask_bioma():
    """Pergunta o bioma (menu por index, nome exato ou nome livre)."""
    print("Biomas disponiveis:")
    for i, b in enumerate(BIOMAS):
        print(f"  [{i}] {b}")
    while True:
        esc = input("escolha o bioma (nome ou index): ").strip()
        if esc.isdigit() and 0 <= int(esc) < len(BIOMAS):
            return BIOMAS[int(esc)]
        match = [b for b in BIOMAS if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match[0]
        if esc:
            return esc  # aceita nome livre (sera normalizado na pasta)
        print("  bioma invalido; tente de novo.")


def _has_year_suffix(leaf, min_year=2019, max_year=2030):
    """True se o leaf JA termina em '_<ano>' (ano = 4 digitos no intervalo).

    Serve para qualquer id de regiao (numerico como 7411 ou textual como reg0):
    o id fica confinado ao intervalo de anos da colecao (2019..2030), entao um id
    7411 nao e confundido com ano. Exige um token antes do ano (nao o leaf todo)."""
    tokens = leaf.split('_')
    if len(tokens) < 2:
        return False
    ult = tokens[-1]
    return ult.isdigit() and len(ult) == 4 and min_year <= int(ult) <= max_year


def listar_filhos(parent):
    """Lista todos os assets filhos de 'parent' (com paginacao)."""
    filhos = []
    page_token = None
    while True:
        req = {'parent': parent}
        if page_token:
            req['pageToken'] = page_token
        try:
            resp = ee.data.listAssets(req)
        except ee.EEException as e:
            print(f"  [erro] nao consegui listar {parent}: {e}")
            return filhos
        filhos.extend(resp.get('assets', []))
        page_token = resp.get('nextPageToken')
        if not page_token:
            break
    return filhos


def planejar(folders, year):
    """Monta a lista (src, dst) de renomeacoes. Pula quem ja tem ano no fim."""
    sufixo = f'_{year}'
    plano = []
    for folder in folders:
        filhos = listar_filhos(folder)
        print(f"\n{folder}")
        print(f"  {len(filhos)} asset(s) encontrado(s)")
        for it in filhos:
            tipo = it.get('type', '')
            aid = it.get('id') or it.get('name')
            leaf = aid.split('/')[-1]

            if tipo not in TABLE_TYPES:
                print(f"    [skip tipo {tipo}] {leaf}")
                continue

            if _has_year_suffix(leaf):
                print(f"    [ja tem ano]  {leaf}")
                continue

            plano.append((aid, aid + sufixo))
    return plano


def main():
    bioma = ask_bioma()
    folders = folders_do_bioma(bioma)
    print(f"\nBIOMA: {bioma}  ({normalize_bioma(bioma)})")
    print("pastas alvo:")
    for f in folders:
        print(f"  {f}")

    ano = input("\nano a anexar no fim do nome [2023]: ").strip() or "2023"
    if not ano.isdigit():
        print("ano invalido.")
        return 1

    plano = planejar(folders, ano)

    print("\n" + "=" * 64)
    print(f"PLANO: {len(plano)} asset(s) a renomear (sufixo _{ano})")
    print("=" * 64)
    for src, dst in plano:
        print(f"  {src.split('/')[-1]}  ->  {dst.split('/')[-1]}")

    if not plano:
        print("\nnada a fazer.")
        return 0

    resp = input(f"\nConfirmar renomeacao de {len(plano)} asset(s)? [y/N]: ").strip().lower()
    if resp not in ('y', 'yes', 's', 'sim'):
        print("cancelado (nada foi alterado).")
        return 0

    ok, err = 0, 0
    for src, dst in plano:
        try:
            ee.data.renameAsset(src, dst)
            ok += 1
            print(f"  [OK]  {src.split('/')[-1]} -> {dst.split('/')[-1]}")
        except ee.EEException as e:
            err += 1
            print(f"  [ERRO] {src.split('/')[-1]}: {e}")

    print(f"\nconcluido | renomeados={ok} | erros={err}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
