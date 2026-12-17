"""Confere a cópia float32 da agricultura Embrapa contra a origem em float64.

Σ carbono (t C = t C/ha × área do pixel em ha) por bioma IBGE 2026, em alguns anos, na grade da origem.
Critério: |dif. relativa| <= 0,1%. A soma a 30 m estoura o tempo interativo, então vai em lote:
Export.table -> gs://mapbiomas-fire/temp/AGRI_EMBRAPA_F32/ -> baixa -> compara.
Saída: 03_saidas/agri_02_conferir_copia_float32.csv
Uso: python agri_02_conferir_copia_float32.py [--so-baixar]
"""
import ee, csv, io, os, sys, time, google.oauth2.credentials
from google.auth.transport.requests import AuthorizedSession

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', '03_saidas')
os.makedirs(SAIDA, exist_ok=True)

SRC = 'projects/ee-ipam/assets/MAPBIOMAS/CARBON/AGRICULTURE/C_agriculture_c11_2013_2025'
DST = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/agricultura_brasil_embrapa_v1'
B = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
BIOMAS = ['Amazônia', 'Cerrado', 'Mata Atlântica', 'Pantanal', 'Caatinga', 'Pampa']
ANOS = [2013, 2019, 2025]
BUCKET, PREF = 'mapbiomas-fire', 'temp/AGRI_EMBRAPA_F32/'
ARQ = 'agri_02_somas_bioma'
TASK = 'WS_IPAM_CARBONO_agri_02_conferir_copia_float32'

if '--so-baixar' not in sys.argv:
    g = ee.data.getAsset(SRC)['bands'][0]['grid']
    t = g['affineTransform']
    CT = [t['scaleX'], t.get('shearX', 0), t['translateX'], t.get('shearY', 0), t['scaleY'], t['translateY']]
    area = ee.Image.pixelArea().divide(1e4)
    o = ee.Image(SRC).select([f'carbon_stock_{y}' for y in ANOS], [f'o{y}' for y in ANOS])
    c = ee.Image(DST).select([f'b{y}' for y in ANOS], [f'c{y}' for y in ANOS])
    img = o.addBands(c).multiply(area)
    fc = img.reduceRegions(B.filter(ee.Filter.inList('Bioma', BIOMAS)).select(['Bioma']),
                           ee.Reducer.sum(), crs=g['crsCode'], crsTransform=CT, tileScale=16)
    fc = fc.map(lambda f: f.setGeometry(None))
    task = ee.batch.Export.table.toCloudStorage(
        collection=fc, description=TASK, bucket=BUCKET, fileNamePrefix=PREF + ARQ, fileFormat='CSV',
        selectors=['Bioma'] + [f'{p}{y}' for p in 'oc' for y in ANOS])
    task.start()
    print('task', task.id, flush=True)
    while True:
        s = task.status()
        if s['state'] in ('COMPLETED', 'FAILED', 'CANCELLED'):
            print(s['state'], s.get('error_message', ''), flush=True)
            break
        time.sleep(60)
    if s['state'] != 'COMPLETED':
        sys.exit(1)

sess = AuthorizedSession(google.oauth2.credentials.Credentials(None, **ee.oauth.get_credentials_arguments()))
nome = (PREF + ARQ + '.csv').replace('/', '%2F')
r = sess.get(f'https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/{nome}', params={'alt': 'media'})
r.raise_for_status()
linhas = []
for row in csv.DictReader(io.StringIO(r.content.decode('utf-8-sig'))):
    for y in ANOS:
        so, sc = float(row[f'o{y}']), float(row[f'c{y}'])
        d = (sc - so) / so if so else 0.0
        linhas.append(dict(bioma=row['Bioma'], ano=y, soma_origem_tC=round(so, 1), soma_copia_tC=round(sc, 1),
                           dif_rel_pct=f'{100 * d:.6f}', ok=abs(d) <= 0.001))
        print(linhas[-1], flush=True)

with open(os.path.join(SAIDA, 'agri_02_conferir_copia_float32.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(linhas[0])); w.writeheader(); w.writerows(linhas)
print('TUDO OK' if all(l['ok'] for l in linhas) and len(linhas) == 6 * len(ANOS) else 'FALHOU')
