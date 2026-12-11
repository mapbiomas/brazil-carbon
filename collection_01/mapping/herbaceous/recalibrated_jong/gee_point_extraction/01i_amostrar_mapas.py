"""Amostra os mapas PUBLICADOS de herbáceas (e de comparação) nos pontos de campo da página.

Decisão do usuário (08/12/2026): a página mostra o que o mapa realmente diz em cada ponto, com o mesmo
critério para pontos antigos e novos. Os valores antigos do dados.js (gerados por montar_pontos_campo.py,
que aplicava as fórmulas às bandas no ponto, sem máscara) são substituídos.

Mapas (t C/ha) -> convertidos para t MS/ha dividindo por 0,47 (mesmo fator dos mapas):
  v0_0  HERBACEAS/BRASIL_v0_0-mediana_bioma        (carbono_campo, por ano)
  v0_1  HERBACEAS/BRASIL_v1                         (Eliana original, por bioma × ano)
  v0_2  HERBACEAS/BRASIL_v0_2-eliana_recal          (Eliana recalibrada, por bioma × ano)
  lapig public_final_assets/pastagem_lapig_v3/pastagem_c_aereo_lapig_v3   (c_aereo_YYYY)
  bapm  COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1                 (agb_carbon_YYYY)
  v0_3  não há asset identificado -> null
classe: MapBiomas Col. 11 coverage v3 (classification_YYYY), SEM máscara, para mostrar por que o mapa
        não tem valor quando o ponto cai fora das classes de campo.
Ano do mapa: as imagens anuais cobrem a estação out(ano)–abr(ano+1). Medição em out–dez -> ano; jan–set -> ano-1.
Limitado a 2013–2025 (fora disso usa o extremo e marca em obs_mapa).

Uso:  py 01i_amostrar_mapas.py
Entrada: 03_saidas/para_subir/dados_novo.js   Saída: 03_saidas/para_subir/dados_novo.js (reescrito) +
         03_saidas/para_subir/amostra_mapas_832.csv (antigo × novo, para auditoria)
"""
import json, os
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
ARQ = os.path.join(RAIZ, '03_saidas', 'para_subir', 'dados_novo.js')
ee.Initialize(project='mapbiomas-brazil')
B = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
FC = 0.47

t = open(ARQ, encoding='utf-8').read()
cab, corpo = t[:t.index('{')], t[t.index('{'):].rstrip().rstrip(';')
J = json.loads(corpo)
P = pd.DataFrame(J['pontos'], columns=J['campos'])


def pasta(p):
    return ee.ImageCollection([a['name'] for a in ee.data.listAssets({'parent': B + p})['assets']])


V00 = pasta('HERBACEAS/BRASIL_v0_0-mediana_bioma')
V01 = ee.ImageCollection(B + 'HERBACEAS/BRASIL_v1')
V02 = pasta('HERBACEAS/BRASIL_v0_2-eliana_recal')
LAP = ee.Image(B + 'public_final_assets/pastagem_lapig_v3/pastagem_c_aereo_lapig_v3')
BAP = ee.Image(B + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1')
COB = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')


def ano_mapa(r):
    a = int(r.ano) if r.mes and r.mes >= 10 else int(r.ano) - 1
    return min(max(a, 2013), 2025)


P['ano_mapa'] = [ano_mapa(r) for r in P.itertuples()]
P['ano_cob'] = P.ano.clip(1985, 2025).astype(int)
out = {}
for a in sorted(P.ano_mapa.unique()):
    m = lambda c: c.filter(ee.Filter.eq('ano', int(a))).mosaic().select('carbono_campo')
    img = (m(V00).rename('v0_0').addBands(m(V01).rename('v0_1')).addBands(m(V02).rename('v0_2'))
           .addBands(LAP.select('c_aereo_%d' % a).rename('lapig')).addBands(BAP.select('agb_carbon_%d' % a).rename('bapm')))
    Q = P[P.ano_mapa == a]
    for i in range(0, len(Q), 150):
        S = Q.iloc[i:i + 150]
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([r.lon, r.lat]), {'id': r.id}) for r in S.itertuples()])
        for f in img.reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']:
            out.setdefault(f['properties']['id'], {}).update(f['properties'])
    print('ano mapa', a, len(Q), flush=True)
for a in sorted(P.ano_cob.unique()):
    Q = P[P.ano_cob == a]
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([r.lon, r.lat]), {'id': r.id}) for r in Q.itertuples()])
    for f in COB.select('classification_%d' % a).rename('classe').reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']:
        out.setdefault(f['properties']['id'], {})['classe'] = f['properties'].get('first')   # banda única -> 'first'

A = P[['id', 'bioma', 'ano', 'mes', 'ano_mapa', 'v0_0', 'v0_1', 'v0_2', 'v0_3', 'lapig', 'bapm', 'classe']].copy()
for c in ['v0_0', 'v0_1', 'v0_2', 'lapig', 'bapm']:
    novo = [out.get(i, {}).get(c) for i in P.id]
    A[c + '_novo'] = [None if v is None else round(v / FC, 3) for v in novo]
A['classe_novo'] = [out.get(i, {}).get('classe') for i in P.id]
A.to_csv(os.path.join(RAIZ, '03_saidas', 'para_subir', 'amostra_mapas_832.csv'), index=False, encoding='utf-8')

ix = {c: J['campos'].index(c) for c in J['campos']}
for k, p in enumerate(J['pontos']):
    r = A.iloc[k]
    for c in ['v0_0', 'v0_1', 'v0_2', 'lapig', 'bapm']:
        v = r[c + '_novo']
        p[ix[c]] = None if pd.isna(v) else float(v)
    p[ix['v0_3']] = None
    p[ix['classe']] = None if pd.isna(r.classe_novo) else int(r.classe_novo)
J['nota_mapas'] = ('v0_0, v0_1, v0_2, lapig e bapm amostrados nos mapas publicados (t C/ha ÷ 0,47 = t MS/ha), pixel de 30 m; '
                   'mapa da estação out–abr (medição jan–set usa a estação anterior), limitado a 2013–2025; '
                   'vazio = ponto fora da máscara de campo do mapa naquele ano. classe = MapBiomas Col. 11 cobertura v3 no ano da medição.')
open(ARQ, 'w', encoding='utf-8').write(cab + json.dumps(J, ensure_ascii=False, separators=(',', ':')) + ';\n')
for c in ['v0_0', 'v0_1', 'v0_2', 'lapig', 'bapm']:
    print(c, 'com valor:', int(A[c + '_novo'].notna().sum()), 'de', len(A))
