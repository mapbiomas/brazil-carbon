#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Exporta as ROIs IFN por REGIAO de um bioma para o Google Drive, como estao.
Produzido por Geodatin - Dados e Geoinformacao. DISTRIBUIDO COM GPLv2.

Versao IFN do coleta/exportRoi_bacias_GEDI.py. Entra na pasta do bioma
  .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/rois_regions/ifn_florest/
e exporta TODAS as FeatureCollections dela (rois_regiao_IFN_<id>) para o Drive,
1 CSV por regiao, sem filtrar nem separar: train e test vem juntos e o lado de
cada ponto esta na coluna `is_train` (gravada pelo merge_rois_IFN_reg.py).

O Export.toDrive NAO aceita subpasta aninhada, entao o bioma vai no NOME
ACHATADO da pasta:  {BIOMA}_IFN   (ex.: CAATINGA_IFN, PANTANAL_IFN)
Separado das pastas do GEDI ({BIOMA}_train / {BIOMA}_test) para nao misturar
parcelas IFN com footprints GEDI nos scripts de analise.

Ao rodar, pergunta o bioma (menu numerado, nome, index ou 'todos').

  python exportRoi_IFN.py
"""

import json
import os
import time
import unicodedata

import ee

_HERE = os.path.dirname(os.path.abspath(__file__))
_DADOS = os.path.join(os.path.dirname(os.path.dirname(_HERE)), 'dados', 'grids')  # Florestas/dados/grids

projAccount = 'mapbiomas-brazil'

# Parametros fixos (edite aqui se precisar).
ASSET_SUBFOLDER = 'rois_regions/ifn_florest'   # dentro de {BIOMA}_FOREST/SAMPLES/
DRIVE_SUFIXO = 'IFN'                           # pasta no Drive: {BIOMA}_IFN
FILE_FORMAT = 'CSV'
MONITOR = True

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException as e:
    print('The Earth Engine package failed to initialize!', e)
    raise


# ---------------------------------------------------------------------------
# Nomes / caminhos
# ---------------------------------------------------------------------------
def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def pasta_ifn(name_bioma):
    biomaU = normalize_bioma(name_bioma)
    return (f"projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
            f"{biomaU}_FOREST/SAMPLES/{ASSET_SUBFOLDER}")


def drive_folder_name(name_bioma):
    """Pasta achatada no Drive: {BIOMA}_IFN."""
    return f"{normalize_bioma(name_bioma)}_{DRIVE_SUFIXO}"


# ---------------------------------------------------------------------------
# Listagem de assets (tolerante a versao da API)
# ---------------------------------------------------------------------------
def _list_assets(folder, token=None):
    params = {'pageToken': token} if token else {}
    try:
        return ee.data.listAssets({'parent': folder, **params})
    except TypeError:
        return ee.data.listAssets(folder, params)


def listar(folder):
    """Filhos diretos (paginado): lista de (name, type)."""
    out = []
    token = None
    while True:
        try:
            resp = _list_assets(folder, token)
        except ee.EEException as e:
            print(f"  [aviso] nao listou {folder}: {e}")
            break
        for a in resp.get('assets', []):
            out.append((a['name'], a.get('type', '')))
        token = resp.get('nextPageToken')
        if not token:
            break
    return out


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
def exportar_toDrive(roisFeat, nameB, nfolder, file_format):
    ee.batch.Export.table.toDrive(
        collection=roisFeat,
        description=nameB,
        folder=nfolder,
        fileNamePrefix=nameB,
        fileFormat=file_format,
    ).start()
    print(f"  -> {nameB} => Drive/{nfolder}")


def exportar_bioma(bioma, file_format):
    """Exporta todas as FCs da pasta IFN do bioma, como estao. Retorna n de tasks."""
    base = pasta_ifn(bioma)
    dfolder = drive_folder_name(bioma)
    filhos = [name for name, typ in listar(base) if typ != 'FOLDER']
    print(f"\n########## {bioma}  ({base})")
    if not filhos:
        print("  nenhuma FeatureCollection; pulando.")
        return 0
    print(f"  === {len(filhos)} regioes -> Drive/{dfolder} ===")
    for asset_path in filhos:
        nome = asset_path.split('/')[-1]
        exportar_toDrive(ee.FeatureCollection(asset_path), nome, dfolder, file_format)
    return len(filhos)


# ---------------------------------------------------------------------------
# Selecao de bioma
# ---------------------------------------------------------------------------
def escolher_biomas(gj):
    """Menu numerado; aceita nome, index ou 'todos'. Retorna lista de biomas."""
    biomas = list(gj['grids_by_biome'].keys())
    alvo = os.environ.get('BIOMA')
    if alvo:
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(alvo)]
        assert match, f"bioma {alvo!r} nao esta em grids_by_biome.json ({biomas})"
        return match
    print("Biomas disponiveis:")
    for i, b in enumerate(biomas):
        print(f"  [{i}] {b}")
    print("  [t] todos")
    while True:
        esc = input("escolha o bioma (nome, index ou t): ").strip()
        if esc.lower() in ('t', 'todos'):
            return biomas
        if esc.isdigit() and 0 <= int(esc) < len(biomas):
            return [biomas[int(esc)]]
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match
        print("  bioma invalido; tente de novo.")


def monitorar_tarefas():
    while True:
        tarefas = ee.batch.Task.list()
        ativas = [t for t in tarefas if t.state in ['READY', 'RUNNING']]
        if not ativas:
            print("\nTODAS AS TAREFAS CONCLUIDAS (ou falharam). Verifique o Drive!")
            break
        print(f"\n[{time.strftime('%X')}] ativas: {len(ativas)}")
        for t in ativas[:10]:
            print(f" -> {t.config.get('description')}: {t.state}")
        time.sleep(30)


# ============================================================================
# MAIN
# ============================================================================
def main():
    with open(os.path.join(_DADOS, 'grids_by_biome.json'), encoding='utf-8') as fp:
        gj = json.load(fp)

    biomas = escolher_biomas(gj)
    print(f"bioma(s): {', '.join(biomas)} | origem: SAMPLES/{ASSET_SUBFOLDER}")

    total = sum(exportar_bioma(b, FILE_FORMAT) for b in biomas)

    print("\n=================================================")
    print(f"Total de tarefas agendadas: {total}")
    print("Acompanhe na aba 'Tasks'. Baixe as pastas do Drive manualmente.")
    print("=================================================")

    if MONITOR and total:
        print("\nIniciando monitoramento das tarefas...")
        monitorar_tarefas()


if __name__ == "__main__":
    main()
