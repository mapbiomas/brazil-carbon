"""
Monta o dicionário idIFN_biomas: para cada bioma (IBGE 2026), a lista de 'fid'
das parcelas IFN (polígonos) que caem dentro dele.

    idIFN_biomas = {
        'Amazônia':       [fid, fid, ...],
        'Caatinga':       [...],
        'Cerrado':        [...],
        'Mata Atlântica': [...],
        'Pampa':          [...],
        'Pantanal':       [...],
    }

Saída: Florestas/coleta/IFN/idIFN_biomas.json

Requer: earthengine-api autenticado (`earthengine authenticate`).
"""
import json
import os
import sys
import ee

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
# ── Assets ────────────────────────────────────────────────────
ASSET_BIOMAS   = 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026'
ASSET_PARCELAS = 'projects/ee-ipam/assets/IFN/IFN_2026_BR_PLOTS-v13'

# Campo do nome do bioma no asset de biomas e campo id da parcela.
BIOMA_PROP = 'Bioma'
FID_PROP   = 'fid'

BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
OUT_DIR  = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(OUT_DIR, 'idIFN_biomas.json')


def main():
    # biomas   = ee.FeatureCollection(ASSET_BIOMAS)
    parcelas = ee.FeatureCollection(ASSET_PARCELAS)

    idIFN_biomas = {}

    for nome_bioma in BIOMAS:
        print("Processando o bioma ", nome_bioma)
        # geom = biomas.filter(ee.Filter.eq(BIOMA_PROP, nome_bioma)).geometry()
        fids = (parcelas
                .filter(ee.Filter.eq('bioma', nome_bioma))
            )
        lst_FID = list(fids.reduceColumns(ee.Reducer.toList(), ['fid']).get('list').getInfo())
        idIFN_biomas[nome_bioma] = lst_FID
        print(f'{nome_bioma:<16} {len(lst_FID)} parcelas')

    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(idIFN_biomas, f, ensure_ascii=False, indent=2)

    print('salvo ->', OUT_JSON)


if __name__ == '__main__':
    main()
