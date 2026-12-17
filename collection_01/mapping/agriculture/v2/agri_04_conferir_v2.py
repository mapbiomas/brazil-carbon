"""Agricultura (entrega atual da Embrapa): espera a task de export terminar e confere o asset contra a v1.

Não reexporta nada.
1. Espera a task (ID dado como argumento). FAILED/CANCELLED -> registra e sai (código 3).
2. Estrutura: 13 bandas b2013..b2025, todas float32, mesma grade da v1.
3. Σ área (ha) e Σ t C por bioma IBGE 2026 × grupo (temporárias, perenes, cana, silvicultura) × ano, v1 e v2,
   em lote (Export.table -> gs://mapbiomas-fire/temp/AGRI_EMBRAPA_V2/), na grade da v1.
   Critérios: área v2 = área v1 (±0,1%); média temporárias 4,7 e perenes 23,85 (±0,01);
   razão média v2/v1 na cana entre 0,60 e 0,75 e na silvicultura entre 0,45 e 1,0 (grupos com ≥ 100 ha).
4. Passou: propriedades conferido=true (+ data e script) no asset e arquivo 03_saidas/agri_v2_conferido.ok.
   Reprovou: 03_saidas/agri_v2_conferencia_REPROVADA.txt, código 2.
Log: 03_saidas/agri_04_conferir_v2.log; tabela: 03_saidas/agri_04_conferir_v2.csv
"""
import ee, csv, io, os, sys, time, datetime, hashlib, google.oauth2.credentials
from google.auth.transport.requests import AuthorizedSession

if len(sys.argv) < 2:
    sys.exit('uso: agri_04_conferir_v2.py TASK_ID')
TASK_ID = sys.argv[1]
AQUI = os.path.abspath(__file__)
SAIDA = os.path.join(os.path.dirname(AQUI), '..', '03_saidas')
os.makedirs(SAIDA, exist_ok=True)
LOG = os.path.join(SAIDA, 'agri_04_conferir_v2.log')
SCRIPT = 'mapbiomas-carbono/collection_00/02_codigo/' + os.path.basename(AQUI)  # origem gravada nas propriedades dos mapas já exportados
SHA1 = hashlib.sha1(open(AQUI, 'rb').read()).hexdigest()

PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas'
V1, V2 = PASTA + '/agricultura_brasil_embrapa_v1', PASTA + '/agricultura_brasil_embrapa_v2'
C11 = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v1'
BIOMAS = ['Amazônia', 'Cerrado', 'Mata Atlântica', 'Pantanal', 'Caatinga', 'Pampa']
ANOS_TODOS = list(range(2013, 2026))
ANOS = [2013, 2018, 2022, 2025]
GRUPOS = {'temp': [39, 40, 41, 62], 'pere': [35, 46, 47, 48], 'cana': [20], 'silv': [9]}
BUCKET, PREF, ARQ = 'mapbiomas-fire', 'temp/AGRI_EMBRAPA_V2/', 'agri_04_somas_bioma_grupo'
TASK_CONF = 'WS_IPAM_CARBONO_agri_04_conferir_v2'


def log(*a):
    msg = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(msg, flush=True)
    with open(LOG, 'a', encoding='utf-8') as fh:
        fh.write(msg + '\n')


def reprovar(motivo, codigo=2):
    log('REPROVADO:', motivo)
    with open(os.path.join(SAIDA, 'agri_v2_conferencia_REPROVADA.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'{datetime.datetime.now().isoformat()}\n{motivo}\n')
    sys.exit(codigo)


def esperar(tid, rotulo):
    ultimo = None
    while True:
        try:
            s = ee.data.getTaskStatus(tid)[0]
        except Exception as e:  # rede/token: tenta de novo
            log(rotulo, 'erro ao consultar:', e)
            time.sleep(120)
            continue
        if s['state'] != ultimo:
            log(rotulo, tid, s['state'], s.get('error_message', ''))
            ultimo = s['state']
        if s['state'] in ('COMPLETED', 'FAILED', 'CANCELLED', 'CANCEL_REQUESTED'):
            return s
        time.sleep(300)


ee.Initialize(project='mapbiomas-brazil')
log('início; task', TASK_ID, 'sha1', SHA1)

# 1. task do export
s = esperar(TASK_ID, 'export v2')
if s['state'] != 'COMPLETED':
    reprovar(f'task do export terminou em {s["state"]}: {s.get("error_message", "")}', 3)

# 2. estrutura
a1, a2 = ee.data.getAsset(V1), ee.data.getAsset(V2)
ids = [b['id'] for b in a2['bands']]
if ids != [f'b{y}' for y in ANOS_TODOS]:
    reprovar(f'bandas inesperadas: {ids}')
tipos = {str(b.get('dataType')) for b in a2['bands']}
if not all(b.get('dataType', {}).get('precision') == 'FLOAT' for b in a2['bands']):
    reprovar(f'tipo não é float32: {tipos}')
if a2['bands'][0]['grid'] != a1['bands'][0]['grid']:
    reprovar(f'grade diferente da v1: {a2["bands"][0]["grid"]} x {a1["bands"][0]["grid"]}')
log('estrutura ok: 13 bandas float32, grade da v1')

# 3. somas por bioma × grupo × ano (em lote)
g = a1['bands'][0]['grid']
t = g['affineTransform']
CT = [t['scaleX'], t.get('shearX', 0), t['translateX'], t.get('shearY', 0), t['scaleY'], t['translateY']]
area = ee.Image.pixelArea().divide(1e4)
c11 = ee.Image(C11)
bandas, nomes = [], []
for y in ANOS:
    cl = c11.select(f'classification_{y}')
    v1 = ee.Image(V1).select(f'b{y}')
    v2 = ee.Image(V2).select(f'b{y}')
    for gn, cls in GRUPOS.items():
        m = cl.remap(cls, [1] * len(cls), 0).eq(1)
        for nome, im in (('a1', area.updateMask(v1.mask())), ('c1', v1.multiply(area)),
                         ('a2', area.updateMask(v2.mask())), ('c2', v2.multiply(area))):
            bandas.append(im.updateMask(m).unmask(0).rename(f'{nome}_{gn}_{y}'))
            nomes.append(f'{nome}_{gn}_{y}')
img = ee.Image.cat(bandas)
bio = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
fc = img.reduceRegions(bio.filter(ee.Filter.inList('Bioma', BIOMAS)).select(['Bioma']),
                       ee.Reducer.sum(), crs=g['crsCode'], crsTransform=CT, tileScale=16)
fc = fc.map(lambda f: f.setGeometry(None))
task = ee.batch.Export.table.toCloudStorage(
    collection=fc, description=TASK_CONF, bucket=BUCKET, fileNamePrefix=PREF + ARQ, fileFormat='CSV',
    selectors=['Bioma'] + nomes)
task.start()
log('conferência em lote:', task.id)
s = esperar(task.id, 'conferência')
if s['state'] != 'COMPLETED':
    log('conferência não terminou:', s['state'], s.get('error_message', ''))
    reprovar(f'task da conferência terminou em {s["state"]}: {s.get("error_message", "")}', 4)

sess = AuthorizedSession(google.oauth2.credentials.Credentials(None, **ee.oauth.get_credentials_arguments()))
r = sess.get(f'https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/' + (PREF + ARQ + '.csv').replace('/', '%2F'),
             params={'alt': 'media'})
r.raise_for_status()
linhas, erros = [], []
for row in csv.DictReader(io.StringIO(r.content.decode('utf-8-sig'))):
    for y in ANOS:
        for gn in GRUPOS:
            v = {k: float(row[f'{k}_{gn}_{y}']) for k in ('a1', 'c1', 'a2', 'c2')}
            m1 = v['c1'] / v['a1'] if v['a1'] else None
            m2 = v['c2'] / v['a2'] if v['a2'] else None
            razao = (m2 / m1) if (m1 and m2) else None
            ok = True
            if v['a1'] > 0 and abs(v['a2'] - v['a1']) / v['a1'] > 0.001:
                ok = False
            if v['a1'] == 0 and v['a2'] > 0:
                ok = False
            if v['a1'] >= 100:
                if gn == 'temp' and not 4.69 <= m2 <= 4.71:
                    ok = False
                if gn == 'pere' and not 23.84 <= m2 <= 23.86:
                    ok = False
                if gn == 'cana' and not 0.60 <= razao <= 0.75:
                    ok = False
                if gn == 'silv' and not 0.45 <= razao <= 1.0:
                    ok = False
            l = dict(bioma=row['Bioma'], ano=y, grupo=gn, area_v1_ha=round(v['a1'], 1), area_v2_ha=round(v['a2'], 1),
                     tC_v1=round(v['c1'], 1), tC_v2=round(v['c2'], 1),
                     media_v1=round(m1, 3) if m1 else '', media_v2=round(m2, 3) if m2 else '',
                     razao_v2_v1=round(razao, 4) if razao else '', ok=ok)
            linhas.append(l)
            if not ok:
                erros.append(l)
with open(os.path.join(SAIDA, 'agri_04_conferir_v2.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
    w.writeheader()
    w.writerows(linhas)
for y in ANOS:
    t1 = sum(l['tC_v1'] for l in linhas if l['ano'] == y)
    t2 = sum(l['tC_v2'] for l in linhas if l['ano'] == y)
    log(f'Brasil {y}: v1 {t1 / 1e6:.1f} milhões de t C | v2 {t2 / 1e6:.1f} milhões de t C | v2/v1 {t2 / t1:.3f}')
if len(linhas) != len(BIOMAS) * len(ANOS) * len(GRUPOS):
    reprovar(f'esperava {len(BIOMAS) * len(ANOS) * len(GRUPOS)} linhas, veio {len(linhas)}')
if erros:
    reprovar(f'{len(erros)} combinações fora do critério; primeira: {erros[0]}')

# 4. marcador
hoje = datetime.date.today().isoformat()
ee.data.setAssetProperties(V2, {'conferido': 'true', 'conferido_em': hoje, 'conferido_por': SCRIPT})
with open(os.path.join(SAIDA, 'agri_v2_conferido.ok'), 'w', encoding='utf-8') as fh:
    fh.write(f'{V2}\nconferido em {datetime.datetime.now().isoformat()} por {SCRIPT} (sha1 {SHA1})\n'
             f'tabela: 03_saidas/agri_04_conferir_v2.csv\n')
log('APROVADO: marcador gravado no asset (conferido=true) e em 03_saidas/agri_v2_conferido.ok')
