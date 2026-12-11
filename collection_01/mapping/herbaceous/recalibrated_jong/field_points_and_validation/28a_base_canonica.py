"""[09/12/2026] Base CANÔNICA de pontos (v4). Única fonte para calibração e validação; as outras sessões leem daqui.

Regras aprovadas pelo usuário (09/12/2026; R4 = 30 % e R6 = úmido nas classes 7/11 pela recomendação, "pode pôr para exportar"):
  Exclusões duras: avaliada inválida, carga de combustível (CAFE), coordenada de sede/estação, tratamento com adubo/corte,
                   ressalvas do 12a (ex-buffel, valor de regressão/derivado, acúmulo), sem ano/mês/valor, antes de 1985.
  Espectro: HLS mês exato (ano >= 2013) > Landsat-Roy mês exato > Landsat-Roy ±1 mês (R2, R3).
  Pixel: janela 3×3 Col. 11 com >= 8/9 em classes aceitas:
    R1 11, 12, 50 (+ 7, 77, 29, que estão na máscara do mapa; R8 = 29)
    R4 4 se dossel Meta ≥2 m < 30 %
    R5 15 no Pantanal; fora dele só se a fonte descreve campo
    R7 3 só na Mata Atlântica, se dossel < 30 % e a fonte descreve campo
    R9 21 se a fonte descreve campo e dossel < 30 %; 33 se a fonte descreve campo ou campo úmido
  R6 Estrato úmido: maioria da janela em 7/11, ou classe 33 com fonte úmida. No mapa: pixels 7/11 recebem o coeficiente úmido.
PENDENTE para a próxima versão (NÃO corrigido para manter o v4 exportado reproduzível):
  o regex CAMPO inclui 'várzea', e por isso CAA_AMORIM2022_VARZEA (município de Várzea-PB, pastagem em pousio, classe 15)
  entrou como "fonte descreve campo" (2 unidades na Caatinga; nível 1,37 t MS/ha igual com ou sem). Corrigir tirando
  'várzea|varzea' do CAMPO (os campos úmidos já entram pelo UMI). Estrato úmido: 44/50 unidades vêm do LBA_LC07 (várzea do PA),
  mas o coeficiente vale para todo pixel 7/11 do Brasil -> rever na integração ou na v5.
Saídas: 01_dados/restrito/28_base_canonica_pontos.csv (os 832, com motivo e entra),
        01_dados/restrito/28_base_canonica_unidades.csv (unidades pixel-mês usadas)
"""
import os, re, json, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')

t = open(os.path.join(S, 'para_subir', 'dados_novo.js'), encoding='utf-8').read()
o, _ = json.JSONDecoder().raw_decode(t[t.find('{'):])
P = pd.DataFrame(o['pontos'], columns=o['campos'])
for c in ['ano', 'mes', 'bio', 'lat', 'lon']: P[c] = pd.to_numeric(P[c], errors='coerce')
av = pd.read_csv(os.path.join(DR, 'avaliacao.csv'))[['id', 'aval']]; P = P.merge(av, on='id', how='left')
txt = (P.metodo.fillna('') + ' ' + P.obs.fillna('') + ' ' + P.sitio.fillna('')).str.lower()
PQ = ['CAA_ALVES2013_SOBRAL', 'CAA_PEREIRAFILHO2007_SOBRAL', 'CHIARI_2014_TOMBADOR', 'PAN_CRISPIM2017_COT107_VAZANTE',
      'PAN_CRISPIM2021_CT114_NHUMIRIM', 'PAN_SANTOS2002_BP27_NHUMIRIM']
FORA12A = ['PAMPA_FEDRIGO2013_LIVRAMENTO', 'R2C_PINHEIROJR2017_CAMPOMAIOR', 'MA_PRONER2020_AGUADOCE', 'LBA_LC19_HUETE2014']
CAMPO = re.compile(r'campo|open savanna|savana aberta|parque|graminosa|pastagem nativa|estepe|rupestre|lavrado|várzea|varzea', re.I)
NAO = re.compile(r'caatinga arb|cerrado ralo|cerrado s\.?s|cerrado sensu|arbustivo-arb|arbórea|floresta', re.I)
UMI = re.compile(r'úmid|umid|alag|inund|várzea|varzea|hidróf|hidrof|turfo|brejo|banhado|floodplain|macróf|vereda', re.I)
fis = (P.fisionomia.fillna('') + ' | ' + P.sitio.fillna('')).astype(str)
P['fonte_campo'] = fis.str.contains(CAMPO) & ~fis.str.contains(NAO)
P['fonte_umido'] = fis.str.contains(UMI) | P.fonte.str.startswith(('MA_SOUSA_TESE', 'LBA_LC07'))

motivo = pd.Series('', index=P.index)
def marca(m, txt_):
    global motivo
    motivo = motivo.where((motivo != '') | ~m, txt_)
marca(P.aval.eq('invalido'), 'inválida na planilha')
marca(P.fonte.str.contains('CAFE_CAMPOS', na=False), 'carga de combustível (CAFE)')
marca(P.fonte.isin(PQ) | txt.str.contains('coordenada aproximada do parque'), 'coordenada de sede/estação')
# filtro de tratamento por texto só vale para a base antiga; os candidatos já passaram pela triagem do 12a (ex.: Taim e Livramento)
FONTES_12A = set(pd.read_csv(os.path.join(S, 'unidades_cand.csv')).fonte)
marca(txt.str.contains('adub|fertiliz|roçad|ceifa|nitrog') & ~P.fonte.isin(FONTES_12A), 'tratamento com adubo/corte')
marca(P.fonte.isin(FORA12A) | ((P.fonte == 'CAA_SILVA2024_SANTATERESINHA') & txt.str.contains(r'\br2\b|\br17\b|buffel')), 'ressalva da fonte')
marca(P.ano.isna() | P.mes.isna() | ~(P.bio > 0), 'sem ano/mês/valor')
marca(P.ano < 1985, 'antes de 1985')
P['sitio_id'] = P.sitio_id.astype(str)
P['chave'] = P.sitio_id + '|' + P.ano.astype('Int64').astype(str) + '|' + P.mes.astype('Int64').astype(str)

# ---- espectro por unidade (sítio × ano × mês)
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
VARS = m.VARS
def ext(src):
    a = pd.read_csv(os.path.join(DR, f'extracao_idx_{src}_599.csv'))           # por ponto (uid = id)
    a = a.merge(P[['id', 'chave']], left_on='uid', right_on='id', how='inner')
    b = pd.read_csv(os.path.join(DR, f'extracao_idx_{src}_cand.csv'))          # por unidade candidata
    b['chave'] = b.sitio_id + '|' + b.ano.astype(str) + '|' + b.mes.astype(str)
    x = pd.concat([a, b], ignore_index=True)
    x = x[(x.n_cenas >= 1) & x.bio_eliana.notna()]
    return x.groupby('chave').agg({**{v: 'mean' for v in VARS}, 'n_cenas': 'max', 'janela': 'min'})
XH, XL = ext('hls'), ext('landsat')
Pu = P[motivo == ''].copy()
U = (Pu.groupby('chave').agg(sitio_id=('sitio_id', 'first'), bioma=('bioma', 'first'), fonte=('fonte', 'first'),
                             ano=('ano', 'first'), mes=('mes', 'first'), lat=('lat', 'median'), lon=('lon', 'median'),
                             y=('bio', lambda v: float(np.log(np.median(v) * 1000))), n=('bio', 'size'),
                             fonte_campo=('fonte_campo', 'max'), fonte_umido=('fonte_umido', 'max'),
                             fis=('fisionomia', 'first')).reset_index())
rows = []
for r in U.itertuples():
    q, s = None, None
    if r.ano >= 2013 and r.chave in XH.index and XH.loc[r.chave, 'janela'] == 0: q, s = XH.loc[r.chave], 'HLS'
    elif r.chave in XL.index and XL.loc[r.chave, 'janela'] == 0: q, s = XL.loc[r.chave], 'Landsat-Roy'
    elif r.chave in XL.index: q, s = XL.loc[r.chave], 'Landsat-Roy ±1 mês'
    d = r._asdict(); d.pop('Index', None); d['sensor'] = s
    if q is not None: d.update({v: q[v] for v in VARS})
    rows.append(d)
U = pd.DataFrame(rows)
U['uid'] = ['K%03d' % i for i in range(len(U))]

# ---- janela 3x3 Col. 11 (GEE, todas as unidades, cache)
cache = os.path.join(DR, '28_classes_3x3.csv')
if os.path.exists(cache):
    K = pd.read_csv(cache)
else:
    import ee
    ee.Initialize(project='mapbiomas-brazil')
    COB = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    lin = []
    U['ano_cob'] = U.ano.clip(1985, 2024).astype(int)
    for a, Q in U.groupby('ano_cob'):
        img = COB.select('classification_%d' % a).rename('c')
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(45).bounds(), {'chave': r.chave}) for r in Q.itertuples()])
        for f in img.reduceRegions(fc, ee.Reducer.frequencyHistogram().unweighted(), 30).getInfo()['features']:
            h = f['properties'].get('histogram') or {}
            dd = {'chave': f['properties']['chave']}; dd.update({'n_c%s' % k: int(v) for k, v in h.items()}); lin.append(dd)
    K = pd.DataFrame(lin).fillna(0); nc = [c for c in K.columns if c.startswith('n_c')]
    K[nc] = K[nc].astype(int); K['n_tot'] = K[nc].sum(axis=1); K.to_csv(cache, index=False)
U = U.merge(K, on='chave', how='left')
n = lambda c: U[c].fillna(0) if c in U else 0

# ---- dossel Meta
Dz = pd.read_csv(os.path.join(S, '19_dossel_pontos_grupos.csv'))
from scipy.spatial import cKDTree
dist, ix = cKDTree(np.c_[Dz.lat, Dz.lon]).query(np.c_[U.lat, U.lon])
U['dossel2'] = np.where(dist < 0.003, Dz.meta_ge2.values[ix], np.nan)
aberto = U.dossel2 < 0.30

# ---- pureza com as classes aceitas por unidade
ac = n('n_c11') + n('n_c12') + n('n_c50') + n('n_c7') + n('n_c77') + n('n_c29')
ac = ac + np.where(aberto, n('n_c4'), 0)
ac = ac + np.where((U.bioma == 'Pantanal') | U.fonte_campo, n('n_c15'), 0)
ac = ac + np.where((U.bioma == 'Mata Atlântica') & aberto & U.fonte_campo, n('n_c3'), 0)
ac = ac + np.where(U.fonte_campo & aberto, n('n_c21'), 0)
ac = ac + np.where(U.fonte_campo | U.fonte_umido, n('n_c33'), 0)
U['pureza_v4'] = ac / U.n_tot
U['umido'] = ((n('n_c7') + n('n_c11')) >= U.n_tot / 2) | ((n('n_c33') > 0) & U.fonte_umido)
U['estrato'] = np.where(U.umido, 'Úmido', U.bioma)
U['motivo'] = np.select([U.sensor.isna(), U.pureza_v4.isna() | (U.pureza_v4 < 8 / 9 - 1e-9)], ['sem imagem limpa (nem ±1 mês)', 'pixel misturado / classe não aceita'], '')
U['entra'] = U.motivo == ''

# grupos 150 km sobre as unidades que entram
from scipy.cluster.hierarchy import linkage, fcluster
E = U[U.entra].copy()
sit = E.groupby('sitio_id')[['lat', 'lon']].median(); la, lo = np.radians(sit.lat.values), np.radians(sit.lon.values); dd = []
for i in range(len(sit)):
    for j in range(i + 1, len(sit)):
        a = np.sin((la[j] - la[i]) / 2) ** 2 + np.cos(la[i]) * np.cos(la[j]) * np.sin((lo[j] - lo[i]) / 2) ** 2
        dd.append(2 * 6371 * np.arcsin(np.sqrt(a)))
U['g150'] = U.sitio_id.map(pd.Series(fcluster(linkage(np.array(dd), 'single'), 150, 'distance'), index=sit.index))
U.to_csv(os.path.join(DR, '28_base_canonica_unidades.csv'), index=False, encoding='utf-8-sig')

P['motivo'] = motivo
P['motivo'] = P.motivo.where(P.motivo != '', P.chave.map(U.set_index('chave').motivo))
P['entra'] = P.motivo == ''
P['estrato'] = P.chave.map(U.set_index('chave').estrato)
P[['id', 'bioma', 'sitio_id', 'fonte', 'ano', 'mes', 'lat', 'lon', 'bio', 'classe', 'fonte_campo', 'fonte_umido', 'motivo', 'entra', 'estrato']].to_csv(
    os.path.join(DR, '28_base_canonica_pontos.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250)
print('pontos que entram:', int(P.entra.sum()), 'de', len(P))
print(P.groupby('motivo', dropna=False).size().to_string())
E = U[U.entra]
print('unidades:', len(E), 'grupos:', E.g150.nunique())
print(E.groupby('estrato').agg(unid=('y', 'size'), grupos=('g150', 'nunique'), sensor_LS1=('sensor', lambda s: (s == 'Landsat-Roy ±1 mês').sum()),
                               mediana_t=('y', lambda v: round(float(np.exp(np.median(v)) / 1000), 2))).to_string())
