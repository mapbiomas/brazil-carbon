"""Extração GEE dos pontos de países vizinhos (PRE_REGISTRO_adendo_vizinhos.md).
Para cada 01_dados/restrito/pontos_gee_viz_<ISO>.csv (gerado pelo 12a), roda 01c com a coleção MapBiomas do país,
01f (fogo: MapBiomas Fogo do país; sem coleção -> MODIS MCD64A1)
e 01e (12 meses). Saídas: extracao_mensal_viz_<ISO>.csv, fogo_viz_<ISO>.csv, extracao_12meses_viz_<ISO>.csv
"""
import os, glob, subprocess, sys

D = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(D, 'gee'); DR = os.path.join(D, '..', '01_dados', 'restrito')
MP = 'projects/mapbiomas-public/assets/'
MB = {'UY': (MP + 'uruguay/lulc/collection4/mapbiomas_uruguay_collection4_coverage_v1', 2025),
      'AR': (MP + 'argentina/lulc/collection3/mapbiomas_argentina_collection3_coverage_v1', 2025),
      'PY': (MP + 'paraguay/lulc/collection3/mapbiomas_paraguay_collection3_coverage_v1', 2025),
      'BO': (MP + 'bolivia/lulc/collection4/mapbiomas_bolivia_collection4_coverage_v1', 2025),
      'VE': (MP + 'venezuela/lulc/collection4/mapbiomas_venezuela_collection4_coverage_v1', 2025),
      'CO': (MP + 'colombia/lulc/collection3/mapbiomas_colombia_collection3_coverage_v2', 2024),
      'SR': (MP + 'suriname/lulc/collection1/mapbiomas_suriname_collection1_coverage_v1', 2025),
      'GY': (MP + 'amazon/lulc/collection7/mapbiomas_amazon_collection7_coverage_v1', 2025),
      'GF': (MP + 'amazon/lulc/collection7/mapbiomas_amazon_collection7_coverage_v1', 2025)}
# MapBiomas Fogo dos países (annual_burned); onde não há coleção, MODIS MCD64A1 (abaixo).
FP = MP + '{0}/fire/collection{1}/mapbiomas_{0}_fire_collection{1}_annual_burned_v1'
FOGO = {'AR': (FP.format('argentina', 1), 'burned_area_', 1999), 'BO': (FP.format('bolivia', 1), 'burned_area_', 1995),
        'CO': (FP.format('colombia', 1), 'burned_area_', 2000), 'PY': (FP.format('paraguay', 2), 'burned_area_', 1985),
        'VE': (FP.format('venezuela', 1), 'classification_', 2015)}
# sem MapBiomas Fogo: MODIS MCD64A1 (500 m, 2001+; 2000 incompleto, começa em nov)
for iso in ['UY', 'SR', 'GY', 'GF']: FOGO[iso] = ('MCD64A1', '-', 2001)
for f in sorted(glob.glob(os.path.join(DR, 'pontos_gee_viz_*.csv'))):
    iso = os.path.basename(f)[len('pontos_gee_viz_'):-4]
    if iso not in MB: print('sem coleção MapBiomas para', iso, '-> pontos não entram'); continue
    asset, ano = MB[iso]
    for cmd in ([sys.executable, '-W', 'ignore', '01c_extrair_mensal_python.py', '--pontos', os.path.basename(f), '--mb', asset, '--mb-ano', str(ano)],
                [sys.executable, '-W', 'ignore', '01f_extrair_fogo.py', f'viz_{iso}'] + ([FOGO[iso][0], FOGO[iso][1], str(FOGO[iso][2])] if iso in FOGO else []),
                [sys.executable, '-W', 'ignore', '01e_extrair_12meses.py', f'viz_{iso}']):
        r = subprocess.run(cmd, cwd=G, capture_output=True, text=True)
        print(iso, cmd[3], 'ok' if r.returncode == 0 else 'ERRO\n' + r.stderr[-800:])

