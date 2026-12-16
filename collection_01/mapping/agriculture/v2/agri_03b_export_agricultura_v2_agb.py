"""Agricultura v2: carbono só na biomassa acima do solo (AGB), t C/ha, 2013–2025 (10/12/2026).

Valores por classe da Coleção 11 (classification_YYYY):
- Temporárias 39, 40, 41, 62: 4,7 (IPCC 2019 Tab. 5.9; o próprio capítulo diz que é só AGB).
- Perenes 35, 46, 47, 48: 23,85 (média do Lmean AGB 23,7 e 24,0 das Tab. 5.1/5.3 do IPCC 2019, sem o R:S).
- Cana 20: Cveg Hernandes et al. 2026 × 0,676 (parte aérea com fator C 0,47), por município, constante no tempo.
Fator biomassa → carbono uniforme 0,47 em toda a agricultura, inclusive no Pampa (definido pela equipe em 10/12/2026).
- Silvicultura 9: Cveg Batista et al. 2025 (planilha municipal de silvicultura da Embrapa) × fração AGB do município. Interpolada
  entre 2013 e 2022; 2023–2025 = 2022.
- Municípios sem valor: média da UF, ou nacional (agri_03a). Pixels fora de qualquer polígono municipal
  (borda/costa): média nacional da tabela.
Tabela: 03_saidas/agricultura_v2_municipios.csv (gerada pelo agri_03a).
Saída: entregas/agricultura_brasil_embrapa_v2, bandas b2013..b2025 float32, mesma grade da v1. A v1 fica intacta.
Uso: python agri_03b...py teste   -> só amostra (sem export) | python agri_03b...py exportar
"""
import ee, os, hashlib, sys
import pandas as pd

MODO = sys.argv[1] if len(sys.argv) > 1 else 'teste'
ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.abspath(__file__)
SHA1 = hashlib.sha1(open(AQUI, 'rb').read()).hexdigest()
SCRIPT = 'mapbiomas-carbono/collection_00/02_codigo/' + os.path.basename(AQUI)
TAB = os.path.join(os.path.dirname(AQUI), '..', '03_saidas', 'agricultura_v2_municipios.csv')

C11 = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v1'
MUN = 'projects/ee-ipam/assets/IBGE/IBGE_BR_Municipios_2025'
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas'
V1 = PASTA + '/agricultura_brasil_embrapa_v1'
DST = PASTA + '/agricultura_brasil_embrapa_v2'
TASK = 'WS_IPAM_CARBONO_agricultura_brasil_embrapa_v2'
ANOS = list(range(2013, 2026))
TEMP, PERE, CANA, SILV = [39, 40, 41, 62], [35, 46, 47, 48], [20], [9]
V_TEMP, V_PERE = 4.7, 23.85


def existe(a):
    try:
        ee.data.getAsset(a)
        return True
    except ee.EEException:
        return False


# ---- tabela municipal -> imagens por pintura dos polígonos
t = pd.read_csv(TAB, dtype={'cd_mun': str})
TAB_SHA1 = hashlib.sha1(open(TAB, 'rb').read()).hexdigest()
d = ee.Dictionary({r.cd_mun: [round(r.cana, 4), round(r.silv2013, 4), round(r.silv2022, 4)] for r in t.itertuples()})
nac = [round(t.cana.mean(), 4), round(t.silv2013.mean(), 4), round(t.silv2022.mean(), 4)]
fc = ee.FeatureCollection(MUN).filter(ee.Filter.inList('CD_MUN', d.keys()))


def props(f):
    v = ee.List(d.get(f.get('CD_MUN')))
    return f.set({'cana': v.get(0), 'silv13': v.get(1), 'silv22': v.get(2)})


fc = fc.map(props)
cana = ee.Image().float().paint(fc, 'cana').unmask(nac[0])
s13 = ee.Image().float().paint(fc, 'silv13').unmask(nac[1])
s22 = ee.Image().float().paint(fc, 'silv22').unmask(nac[2])

c11 = ee.Image(C11)
bandas = []
for y in ANOS:
    c = c11.select(f'classification_{y}')
    silv = s13.add(s22.subtract(s13).multiply(min(y - 2013, 9) / 9))
    b = (ee.Image(0).float()
         .where(c.remap(TEMP, [1] * 4, 0).eq(1), V_TEMP)
         .where(c.remap(PERE, [1] * 4, 0).eq(1), V_PERE)
         .where(c.eq(20), cana)
         .where(c.eq(9), silv))
    agri = c.remap(TEMP + PERE + CANA + SILV, [1] * 10, 0).eq(1)
    bandas.append(b.updateMask(agri).rename(f'b{y}'))
img = ee.Image.cat(bandas).toFloat().set({
    'origem': 'C11 + Embrapa (Hernandes 2026; Batista 2025) + IPCC 2019 Cap. 5',
    'reservatorio': 'AGB (biomassa acima do solo)', 'unidade': 't C/ha',
    'classes': '9,20,35,39,40,41,46,47,48,62', 'temporarias': V_TEMP, 'perenes': V_PERE,
    'cana_fator_agb': 0.6761, 'fator_c': 0.47, 'silv_interp': '2013->2022 linear; 2023-2025 = 2022',
    'fallback': 'media UF; media nacional', 'tabela_sha1': TAB_SHA1,
    'script': SCRIPT, 'sha1': SHA1, 'data': '2026-12-10', 'versao_anterior': V1})

if MODO == 'teste':
    regs = {'Ribeirão Preto SP': [-47.9, -21.2], 'Telêmaco Borba PR': [-50.6, -24.3], 'Sorriso MT': [-55.7, -12.5]}
    for nome, xy in regs.items():
        r = ee.Geometry.Point(xy).buffer(4000)
        h = img.select(['b2013', 'b2018', 'b2022', 'b2025']).reduceRegion(
            ee.Reducer.frequencyHistogram(), r, 30).getInfo()
        hv = ee.Image(V1).select(['b2013', 'b2022']).reduceRegion(ee.Reducer.frequencyHistogram(), r, 30).getInfo()
        print(nome)
        for k, v in h.items():
            print('  v2', k, {round(float(a), 2): int(n) for a, n in (v or {}).items()})
        for k, v in hv.items():
            print('  v1', k, {round(float(a), 2): int(n) for a, n in (v or {}).items()})
    sys.exit(0)

assert MODO == 'exportar'
if existe(DST):
    sys.exit(f'PARADO: destino já existe: {DST}')
g = ee.data.getAsset(V1)['bands'][0]['grid']
tr = g['affineTransform']
crs = g['crsCode']
ct = [tr['scaleX'], tr.get('shearX', 0), tr['translateX'], tr.get('shearY', 0), tr['scaleY'], tr['translateY']]
w, h = g['dimensions']['width'], g['dimensions']['height']
x0, y0 = tr['translateX'], tr['translateY']
x1, y1 = x0 + w * tr['scaleX'], y0 + h * tr['scaleY']
regiao = ee.Geometry.Rectangle([x0, y1, x1, y0], crs, False)
task = ee.batch.Export.image.toAsset(
    image=img, description=TASK, assetId=DST, region=regiao, crs=crs, crsTransform=ct,
    maxPixels=1e13, pyramidingPolicy={'.default': 'mean'})
task.start()
print('sha1', SHA1, 'tabela', TAB_SHA1)
print('task', task.id, task.status()['state'])
