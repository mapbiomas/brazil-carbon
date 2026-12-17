"""35: estatísticas para o explorador de biomassa: 4ª Comunicação Nacional (4CN), herbáceas, agricultura e integração.

Uma redução por asset × ano, agrupada por bioma IBGE 2026 × classe Col. 11 × código de fonte, com Σ área (ha) e Σ carbono (t C),
arredondados para inteiro. Formato longo:
  produto, etapa, variante, ano, bioma, classe_c11, grupo, fonte_cod, preenchido, area_ha, carbono_tC
  fonte_cod = código base da fonte (integração: 1–5 mapas florestais por bioma, 10 BAP, 20 Jong recalibrado, 21 Jong original,
              30 uGPP convertido pela fórmula do LAPIG, 40 Embrapa, 90 zero; 0 = sem valor; códigos da primeira integração).
              preenchido = 0 valor da base, 2 herdado do passado (_ft01), 3 do futuro (_ft01), 4 vizinhos da mesma classe (_ft02),
              5 mediana da classe no bioma × ano (opcional no _ft02).
              Na fonte_YYYY (int16): código + 100 × preenchido.
Na tabela do GEE: feature com geometria de ponto fixo (a geometria nula derruba o toAsset) e os grupos em JSON.

Uso:
  py 35_explorador_estatisticas.py --plano                        lista os itens (asset × ano) e o que já está pronto
  py 35_explorador_estatisticas.py --enviar [--produtos integracao_v1,herbaceas_v5,agricultura_v2]
  py 35_explorador_estatisticas.py --enviar-4cn                   4CN: 2 versões × 6 biomas
  py 35_explorador_estatisticas.py --baixar                       junta as tabelas prontas no CSV longo
CSV longo: 03_saidas/35_explorador/estatisticas_longas.csv.
"""
import argparse, csv, json, os, re
import ee

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
OUT = os.path.join(R, '03_saidas', '35_explorador')
LONGO = os.path.join(OUT, 'estatisticas_longas.csv')

M = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
PFA = M + 'public_final_assets/'
INTEG = PFA + 'integrado/'
DEST = PFA + '_trabalho/estatisticas_explorador'
# 4CN: mapa original e mapa retificado
Q4 = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/'
VERS_4CN = {'original': Q4 + 'qcn_brazil_historical_biomass_carbon_v1', 'retificada': Q4 + 'qcn_brazil_historical_biomass_carbon_qcn_rect_v1'}
BANDAS_4CN = ['AGB', 'BGB', 'CDW', 'LITTER', 'TOTAL']    # t C/ha
ANO_CLS_4CN = 2010                                        # classe Col. 11 de 2010, como nas tabelas VALIDACAO/*QCN4Com_2010
SLUG = {'Amazônia': 'amazonia', 'Caatinga': 'caatinga', 'Cerrado': 'cerrado', 'Mata Atlântica': 'mata_atlantica',
        'Pampa': 'pampa', 'Pantanal': 'pantanal'}
ANOS = list(range(2013, 2026))
BIOMAS = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
C_FLOR, C_HERB, C_PAST = [3, 4, 5, 6, 49], [7, 11, 12, 29, 50, 77, 84], [15, 21]
C_AGRI = [9, 20, 35, 39, 40, 41, 46, 47, 48, 62]
C_ZERO = [23, 24, 25, 30, 31, 32, 33, 75]
GRUPO = {**{c: 'floresta' for c in C_FLOR}, **{c: 'herbácea' for c in C_HERB}, **{c: 'pastagem' for c in C_PAST},
         **{c: 'agricultura' for c in C_AGRI}, **{c: 'sem vegetação' for c in C_ZERO}}
# produtos fixos: (id, asset, padrão da banda, classes onde a área conta, código de fonte)
FIXOS = [
    ('herbaceas_v5', 'jong_bage', M + 'HERBACEAS/BRASIL_v5/jong_bage_brasil', 'b{y}', C_HERB, 21),
    ('herbaceas_v5', 'jong_cd', M + 'HERBACEAS/BRASIL_v5/jong_cd_brasil', 'b{y}', C_HERB, 20),
    ('agricultura_v2', '-', PFA + 'entregas/agricultura_brasil_embrapa_v2', 'b{y}', C_AGRI, 40),
]


def existe(a):
    try:
        ee.data.getAsset(a); return True
    except ee.EEException:
        return False


# ------------------------------------------------------------------ itens

BASES_INTEG = {'carbono_agb_integrado_beta_v1_0': 'jong_bage',
               'carbono_agb_integrado_beta_v1_0_alt_jongcd': 'jong_cd'}


def variante_de(stem):
    if stem in BASES_INTEG:
        return BASES_INTEG[stem]
    s = stem.lower()
    return 'jong_bage' if re.search(r'jong_?bage', s) else 'jong_cd' if re.search(r'jong_?cd', s) else None


def integrados():
    """Descobre os integrados pela listagem de integrado/. Etapa pelo sufixo (_ft01 gapfill, _ft02 filtro espacial;
    sem sufixo = base); variante pelo nome-base (BASES_INTEG; senão jongbage/jongcd no nome). Sufixo _ft00 (nome antigo) é ignorado."""
    try:
        lista = ee.data.listAssets({'parent': INTEG.rstrip('/')}).get('assets', [])
    except ee.EEException:
        return []
    out = []
    for a in lista:
        n = a['name'].split('/')[-1]
        if a['type'] != 'IMAGE' or n.endswith(('_kg', '_kg_classe', '_t_int', '_t_classe')):
            continue
        m = re.search(r'_ft(\d\d)$', n)
        if m and m.group(1) == '00':
            continue
        stem = n[:m.start()] if m else n
        var = variante_de(stem)
        if var is None:
            continue
        etapa = f'ft{m.group(1)}' if m else 'base'
        out.append(dict(produto='integracao_v1', etapa=etapa, variante=var, asset=a['name']))
    return out


def itens():
    """Lista de dicts (um por asset × ano) com o que existe hoje."""
    its = []
    for prod, var, asset, pad, classes, cod in FIXOS:
        if existe(asset):
            its += [dict(produto=prod, etapa='-', variante=var, asset=asset, ano=y, banda=pad.format(y=y), fator=1.0,
                         classes=classes, cod=cod, integ=False) for y in ANOS]
    for g in integrados():
        its += [dict(g, ano=y, banda=f'agb_{y}', fator=1.0, classes=None, cod=None, integ=True) for y in ANOS]
    for i in its:
        i['item'] = re.sub(r'[^A-Za-z0-9_]', '_', f"{i['produto']}_{i['etapa']}_{i['variante']}_{i['ano']}").replace('__', '_')
        i['destino'] = f"{DEST}/{i['item']}"
    return its


# ------------------------------------------------------------------ redução

_BIO = None
def bio_img():
    global _BIO
    if _BIO is None:
        fc = ee.FeatureCollection(PFA + 'auxiliares/biomas_ibge_2026')
        im = ee.Image(0)
        for k, n in BIOMAS.items():
            im = im.where(ee.Image(0).paint(fc.filter(ee.Filter.eq('Bioma', n)), 1).eq(1), k)
        _BIO = (im.toInt(), fc.geometry().bounds())
    return _BIO


COL11 = None
def feature(i):
    """ee.Feature com a redução do item (geometria de ponto fixo; grupos em JSON com inteiros)."""
    global COL11
    if COL11 is None:
        COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    bio, regiao = bio_img()
    ano_cls = i['ano']
    classe = COL11.select(f'classification_{ano_cls}')
    img = ee.Image(i['asset'])
    agb = img.select(i['banda']).multiply(i['fator'])
    ha = ee.Image.pixelArea().divide(1e4)
    if i['integ']:
        fonte = img.select(f"fonte_{i['ano']}").unmask(0).toInt()
        area_m = classe.gt(0)
    else:
        fonte = agb.mask().gt(0).multiply(i['cod']).unmask(0).toInt()
        area_m = classe.remap(i['classes'], [1] * len(i['classes']), 0) if i['classes'] else classe.gt(0)
        area_m = area_m.Or(agb.mask().gt(0))
    chave = bio.multiply(1000000).add(classe.unmask(0).multiply(1000)).add(fonte).rename('chave').updateMask(area_m.And(bio.gt(0)))
    tc = agb.unmask(0).multiply(ha).rename('tc')
    r = ee.Image.cat([ha.rename('ha'), tc, chave]).reduceRegion(
        ee.Reducer.sum().repeat(2).group(2, 'chave'), regiao, 30, maxPixels=1e13, tileScale=16)
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {
        'item': i['item'], 'produto': i['produto'], 'etapa': i['etapa'], 'variante': i['variante'], 'ano': i['ano'],
        'asset': i['asset'], 'banda': i['banda'], 'grupos': ee.String.encodeJSON(g)})


def task_de(i):
    return ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([feature(i)]),
                                         description=f"WS_IPAM_CARBONO_estatisticas_{i['item']}", assetId=i['destino'])


def itens_4cn():
    return [dict(item=f'4cn_{v}_{SLUG[b]}', versao=v, bioma=b, k=k, asset=VERS_4CN[v], destino=f'{DEST}/4cn_{v}_{SLUG[b]}')
            for v in VERS_4CN for k, b in BIOMAS.items()]


def feature_4cn(i):
    """Σ área e Σ (banda × área) das 5 bandas, dentro do bioma, por classe Col. 11 de 2010 × tem/não tem valor."""
    global COL11
    if COL11 is None:
        COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
    fc = ee.FeatureCollection(PFA + 'auxiliares/biomas_ibge_2026').filter(ee.Filter.eq('Bioma', i['bioma']))
    no_bioma = ee.Image(0).paint(fc, 1).eq(1)
    classe = COL11.select(f'classification_{ANO_CLS_4CN}').unmask(0)
    img = ee.Image(i['asset']).select(BANDAS_4CN)
    ha = ee.Image.pixelArea().divide(1e4)
    fonte = img.select('AGB').mask().gt(0).multiply(50).unmask(0).toInt()
    chave = ee.Image(i['k']).multiply(1000000).add(classe.multiply(1000)).add(fonte).toInt().rename('chave').updateMask(no_bioma)
    somas = img.unmask(0).multiply(ha)
    r = ee.Image.cat([ha.rename('ha'), somas, chave]).reduceRegion(
        ee.Reducer.sum().repeat(1 + len(BANDAS_4CN)).group(1 + len(BANDAS_4CN), 'chave'), fc.geometry().bounds(),
        30, maxPixels=1e13, tileScale=16)
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {
        'item': i['item'], 'produto': '4cn', 'etapa': f'classe_c11_{ANO_CLS_4CN}', 'variante': i['versao'], 'ano': ANO_CLS_4CN,
        'asset': i['asset'], 'bandas': ee.String.encodeJSON(ee.List(['ha'] + BANDAS_4CN)), 'unidade': 't C/ha',
        'grupos': ee.String.encodeJSON(g)})


# ------------------------------------------------------------------ envio

def enviar(lista):
    """lista de (destino, task): pula a tabela que já existe e a task de mesmo nome ainda aberta."""
    if not existe(DEST):
        ee.data.createAsset({'type': 'FOLDER'}, DEST); print('pasta criada', DEST)
    ativas = {t['description'] for t in ee.data.getTaskList() if t['state'] in ('READY', 'RUNNING')}
    for destino, task in lista:
        nome = task.config['description']
        if existe(destino) or nome in ativas:
            print('já pronta ou aberta', nome); continue
        task.start()
        print('enviada', nome, task.id, flush=True)


def task_4cn(i):
    return ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([feature_4cn(i)]),
                                         description=f"WS_IPAM_CARBONO_estatisticas_{i['item']}", assetId=i['destino'])


# ------------------------------------------------------------------ baixar

def baixar():
    try:
        tabs = [a['name'] for a in ee.data.listAssets({'parent': DEST}).get('assets', [])
                if a['type'] == 'TABLE']
    except ee.EEException:
        tabs = []
    linhas, l4 = [], []
    for t in tabs:
        for f in ee.FeatureCollection(t).getInfo()['features']:
            p = f['properties']
            if p['produto'] == '4cn':
                nomes = json.loads(p['bandas'])
                for gr in json.loads(p['grupos']):
                    k = int(gr['chave']); d = dict(zip(nomes, gr['sum']))
                    b, cl, fo = k // 1000000, (k // 1000) % 1000, k % 1000
                    base = dict(produto='4cn', etapa=p['etapa'], variante=p['variante'], ano=p['ano'], bioma=BIOMAS.get(b, '?'),
                                classe_c11=cl, grupo=GRUPO.get(cl, 'outra'), fonte_cod=fo % 100, preenchido=fo // 100,
                                area_ha=int(d['ha']))
                    linhas.append(dict(base, carbono_tC=int(d['AGB'])))          # principal: AGB
                    l4.append(dict(base, **{f'{bn.lower()}_tC': int(d[bn]) for bn in BANDAS_4CN}, unidade=p.get('unidade', '')))
                continue
            for gr in json.loads(p['grupos']):
                k = int(gr['chave']); ha, tc = gr['sum']
                b, cl, fo = k // 1000000, (k // 1000) % 1000, k % 1000
                if b not in BIOMAS:
                    continue
                linhas.append(dict(produto=p['produto'], etapa=p['etapa'], variante=p['variante'], ano=p['ano'],
                                   bioma=BIOMAS[b], classe_c11=cl, grupo=GRUPO.get(cl, 'outra'), fonte_cod=fo % 100,
                                   preenchido=fo // 100, area_ha=int(ha), carbono_tC=int(tc)))
    os.makedirs(OUT, exist_ok=True)
    tmp = LONGO + '.tmp'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['produto', 'etapa', 'variante', 'ano', 'bioma', 'classe_c11', 'grupo', 'fonte_cod', 'preenchido',
                               'area_ha', 'carbono_tC'])
        w.writeheader(); w.writerows(linhas)
    os.replace(tmp, LONGO)
    if l4:
        p4 = os.path.join(OUT, 'estatisticas_4cn_bandas.csv')
        with open(p4 + '.tmp', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(l4[0])); w.writeheader(); w.writerows(l4)
        os.replace(p4 + '.tmp', p4)
    print('baixadas', len(tabs), 'tabelas;', len(linhas), 'linhas ->', LONGO)
    return len(tabs)


# ------------------------------------------------------------------ main

ap = argparse.ArgumentParser()
for f in ['plano', 'enviar', 'enviar_4cn', 'baixar']:
    ap.add_argument('--' + f.replace('_', '-'), action='store_true')
ap.add_argument('--produtos', default='integracao_v1', help='produtos a enviar, separados por vírgula')
a = ap.parse_args()
ee.Initialize(project='mapbiomas-brazil')

if a.plano:
    its = itens()
    print(f'{len(its)} itens (asset × ano) com o asset de origem já existente:')
    for i in its:
        print(f"  {i['item']:<45} {'pronta' if existe(i['destino']) else 'falta':<8} {i['asset']}")
elif a.enviar:
    enviar([(i['destino'], task_de(i)) for i in itens() if i['produto'] in a.produtos.split(',')])
elif a.enviar_4cn:
    enviar([(i['destino'], task_4cn(i)) for i in itens_4cn()])
elif a.baixar:
    baixar()
else:
    print(__doc__)
