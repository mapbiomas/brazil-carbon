#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
@author: geodatin

diag_points_GEDI.py
===================
Diagnostico do funil de build_points_GEDI_fromGrade.py: por (bioma, grade, ano),
mostra ONDE os footprints somem, para entender por que uma grade nao salvou
pontos em certo ano.

Etapas reportadas (contagens via getInfo, lento porem informativo):
  n_img_4A / n_img_2A  : imagens GEDI mensais no filtro bounds+data;
  n_raw                : footprints com agbd (mosaico SEM mascara de qualidade);
  n_qc                 : footprints apos qualityMask (buildGediMosaic);
  n_classe             : footprints apos MASK_TO_CLASSES (o que seria exportado);
  classes_na_grade     : histograma de classes MapBiomas <ano> dentro da grade.

Se n_qc>0 mas n_classe==0  -> a mascara de classes esta descartando tudo.
Se n_raw>0  mas n_qc==0    -> o QC (quality/degrade/beam/sens/treecover) descarta.
Se n_raw==0               -> nao ha footprint GEDI no ano naquela grade.

Uso: ajuste CASOS abaixo (lista de (bioma, idGrade, ano)) e rode.
"""

import ee

from build_points_GEDI_fromGrade import ClassPointsGEDI

# --- Casos a diagnosticar: (bioma, idGrade, ano) ---------------------------
CASOS = [
    ('Caatinga', 2220, 2022),
    ('Caatinga', 2220, 2023),
]


def _size(fc):
    return int(fc.size().getInfo())


def diag_um(bioma, idGrade, ano):
    obj = ClassPointsGEDI(bioma, ano)
    grade = (obj.grid_fc
             .filter(ee.Filter.eq(obj.options['grid_id_field'], int(idGrade)))
             .geometry())
    dStart = f'{ano}-01-01'
    dEnd = f'{ano + 1}-01-01'

    col4A = (ee.ImageCollection(obj.options['gedi_col_4A'])
             .filterBounds(grade).filterDate(dStart, dEnd))
    col2A = (ee.ImageCollection(obj.options['gedi_col_2A'])
             .filterBounds(grade).filterDate(dStart, dEnd))
    n_img_4A = int(col4A.size().getInfo())
    n_img_2A = int(col2A.size().getInfo())

    classe = obj.buildClasse()

    # n_raw: footprints com agbd, mosaico SEM mascara de qualidade.
    raw = col4A.select('agbd').mosaic()
    pts_raw = raw.sample(region=grade, scale=obj.options['SCALE'],
                         dropNulls=True, geometries=True,
                         tileScale=obj.options['TILE_SCALE'])
    n_raw = _size(pts_raw)

    # n_qc: footprints apos qualityMask (mesmo mosaico do build_points).
    gedi = obj.buildGediMosaic(grade)
    sample_qc = gedi.addBands(classe)
    pts_qc = sample_qc.sample(region=grade, scale=obj.options['SCALE'],
                             dropNulls=True, geometries=True,
                             tileScale=obj.options['TILE_SCALE'])
    n_qc = _size(pts_qc)

    # n_classe: apos MASK_TO_CLASSES (o que build_points de fato exporta).
    classMask = ee.Image(0)
    for c in obj.options['lulc_classes']:
        classMask = classMask.Or(classe.eq(c))
    pts_cls = sample_qc.updateMask(classMask).sample(
        region=grade, scale=obj.options['SCALE'], dropNulls=True,
        geometries=True, tileScale=obj.options['TILE_SCALE'])
    n_classe = _size(pts_cls)

    # Histograma de classes dentro da grade (para ver se ha classes alvo).
    hist = (classe.reduceRegion(
        reducer=ee.Reducer.frequencyHistogram(),
        geometry=grade, scale=obj.options['SCALE'],
        maxPixels=1e13, tileScale=obj.options['TILE_SCALE'])
        .get('classe').getInfo())

    print("=" * 60)
    print(f"BIOMA {bioma} | grade {idGrade} | ano {ano}")
    print(f"  n_img_4A         : {n_img_4A}")
    print(f"  n_img_2A         : {n_img_2A}")
    print(f"  n_raw (sem QC)   : {n_raw}")
    print(f"  n_qc  (pos QC)   : {n_qc}")
    print(f"  n_classe (export): {n_classe}   (classes {obj.options['lulc_classes']})")
    print(f"  classes na grade : {hist}")
    if n_raw == 0:
        print("  => sem footprint GEDI no ano/grade.")
    elif n_qc == 0:
        print("  => QC descarta todos (quality/degrade/beam/sens/treecover/leaf/water).")
    elif n_classe == 0:
        print("  => MASK_TO_CLASSES zera: nenhuma classe alvo na grade nesse ano.")
    else:
        print("  => deveria salvar; se nao salvou, ver retomada/nome/task.")


def main():
    for bioma, idGrade, ano in CASOS:
        diag_um(bioma, idGrade, ano)


if __name__ == "__main__":
    main()
