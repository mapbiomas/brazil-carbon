#!/usr/bin/env python3
# -*- coding: utf-8 -*-

'''
# CONCEDE ACESSO (ACL) as FeatureCollections de uma pasta de assets do GEE
# Produzido por Geodatin - Dados e Geoinformacao
# DISTRIBUIDO COM GPLv2
#
# Adiciona EMAIL_DESTINO como LEITOR em cada asset (tabela) dentro de
# .../covariaveis_gedi, para que essa conta possa abrir e exportar as amostras
# para o Drive dela. Nao remove permissoes existentes: so acrescenta o leitor.
'''

import ee
import json
import os
import sys
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)          # raiz do repo (onde estao os modulos)
sys.path.append(_ROOT)
projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException as e:
    print('The Earth Engine package failed to initialize!', e)
    sys.exit()
except Exception as e:
    print(f"Unexpected error: {e}")
    sys.exit()

# -------------------------------------------------------------------------
CONFIG = {
    # 'folder': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/Caatinga/ROIs/covariaveis_gedi',
    'folder': 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/Caatinga/ROIs/ROIs_bacias_gedi_4A/train',
    # Conta que vai receber acesso de leitura (preencha).
    'EMAIL_DESTINO': 'solkan.cengine17@gmail.com',
    # Tambem dar acesso a propria pasta/colecao (recomendado p/ listar).
    'incluir_pasta': True,
    # Se True, deixa qualquer um com o link ler (ignora EMAIL_DESTINO).
    'publico': False,
}


def listar_pagina(folder_id):
    """Lista TODOS os filhos diretos, paginando ate o fim (retorna (name, type)).

    listAssets pagina em blocos (padrao pode ser pequeno); seguimos o
    nextPageToken ate acabar. Se nada vier, tenta o legado ee.data.getList.
    """
    out = []
    token = None
    while True:
        params = {'pageSize': 1000}
        if token:
            params['pageToken'] = token
        try:
            resp = ee.data.listAssets(folder_id, params)
        except Exception as e:
            print(f"Erro ao listar {folder_id}: {e}")
            break
        for a in resp.get('assets', []):
            out.append((a['name'], a.get('type', '')))
        token = resp.get('nextPageToken')
        if not token:
            break

    # Fallback: se listAssets nao trouxe nada, usa o legado getList.
    if not out:
        try:
            for it in ee.data.getList({'id': folder_id}):
                out.append((it.get('id'), it.get('type', '')))
        except Exception as e:
            print(f"Fallback getList falhou em {folder_id}: {e}")

    print(f"  {folder_id.split('/')[-1]}: {len(out)} filhos")
    return out


def listar_assets(folder_id):
    """Todos os assets sob a pasta, recursivo (entra em subpastas/colecoes)."""
    todos = []
    for name, typ in listar_pagina(folder_id):
        todos.append(name)
        if typ in ('FOLDER', 'IMAGE_COLLECTION'):
            todos += listar_assets(name)
    return todos


def conceder_leitura(asset_id, email, publico):
    """Adiciona o email aos leitores do asset (preserva os demais acessos)."""
    acl = ee.data.getAssetAcl(asset_id)
    readers = list(acl.get('readers', []))
    novo = {
        'owners': list(acl.get('owners', [])),
        'writers': list(acl.get('writers', [])),
    }
    if publico:
        novo['all_users_can_read'] = True
        novo['readers'] = readers
    else:
        entry = f'user:{email}'
        if email in readers or entry in readers:
            print(f"  ja tinha acesso: {asset_id.split('/')[-1]}")
            novo['readers'] = readers
        else:
            readers.append(email)
            novo['readers'] = readers
    ee.data.setAssetAcl(asset_id, json.dumps(novo))


def main():
    email = CONFIG['EMAIL_DESTINO']
    publico = CONFIG['publico']
    if not publico and (not email or 'email_destino' in email):
        print("Preencha CONFIG['EMAIL_DESTINO'] com o e-mail real.")
        sys.exit()

    alvos = []
    if CONFIG['incluir_pasta']:
        alvos.append(CONFIG['folder'])
    alvos += listar_assets(CONFIG['folder'])
    print(f"{len(alvos)} assets para conceder acesso "
          f"({'publico' if publico else email}).")

    ok = falhas = 0
    for cc, asset_id in enumerate(alvos):
        try:
            conceder_leitura(asset_id, email, publico)
            ok += 1
            if cc % 25 == 0:
                print(f"  {cc}/{len(alvos)}...")
        except Exception as e:
            falhas += 1
            print(f"  [erro] {asset_id}: {e}")

    print(f"\nconcluido: {ok} ok, {falhas} falhas.")


if __name__ == "__main__":
    main()
