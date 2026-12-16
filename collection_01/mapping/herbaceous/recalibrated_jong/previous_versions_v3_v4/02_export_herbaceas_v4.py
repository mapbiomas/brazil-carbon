"""02 v4: export nacional por carta 1:250.000 das herbáceas v4, via mbsa (MapBiomas Super Accounts).

Base de calibração: canônica v4 (02_codigo/28a_base_canonica.py, regras R1–R9 de 09/12/2026); coeficientes em
03_saidas/28_coeficientes_v4.csv (28b), por ESTRATO = bioma IBGE 2026 ou 'Úmido' (pixels 7/11 do ano), Duan por estrato.
Testes exportados (uma task por carta, 26 bandas, HLS lido uma vez -> coleção dois_testes):
  eq3b_bYYYY   exp(a_estrato + b_estrato * ln E0_mês) * Duan, média anual dos meses
  ndvi_bYYYY   exp(a_estrato + b * NDVI_mês) * Duan, média anual dos meses
Mediana (N0 x Duan por estrato): 1 imagem nacional direta (--teste mediana), sem satélite.
Jong (Bagé): não muda; usar BRASIL_v3/eliana_original_brasil.
Nada é zerado aqui (zerar classe é papel da integração). Máscara: união 2013-2025 de 7/11/12/29/50/77/84.
Saída float32 em t C/ha (C = 0,47 * MS). Destino: .../HERBACEAS/BRASIL_v4. Tasks: WS_IPAM_herbaceas_v4_*. Log: 03_saidas/28_export_log.csv.

Uso:
  py 02_export_herbaceas_v4.py --checar --carta SF-23-V-A
  py 02_export_herbaceas_v4.py --enviar --carta SF-23-V-A
  py 02_export_herbaceas_v4.py --agendar                 (todas as cartas; no fim dispara os 2 mosaicos nacionais)
  py 02_export_herbaceas_v4.py --teste mediana           (imagem nacional da mediana)
  py 02_export_herbaceas_v4.py --status
"""
import argparse, csv, datetime as dt, os, sys, time
import ee
import numpy as np
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(D, '..', '..'))
S = os.path.join(RAIZ, '03_saidas')
LOG = os.path.join(S, '28_export_log.csv')
CAMPOS = ['carta', 'teste', 'task_id', 'estado', 'tentativa', 'asset', 'enviado_em', 'atualizado_em', 'erro',
          'iniciado_em', 'duracao_s']
ALERTAS = os.path.join(S, '28_alertas_lentas.csv')
TESTES = ['eq_3b', 'ndvi_bioma']  # o Jong (Bagé) não muda: usa o do v3
BASE_COEF = 'v4 canônica'
PASTA = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v4'
ANOS = list(range(2013, 2026))
CLASSES = [7, 11, 12, 29, 50, 77, 84]  # máscara frouxa (lista final 08/12/2026): 7 savana alagada, 77 = antiga 13, 84 marisma; 29 zerada na integração; 4, 15, 32 fora
FC = 0.47
ESCALA = 100  # uint16 = t C/ha * 100
FINAIS = {'SUCCEEDED', 'FAILED', 'CANCELLED', 'CANCELED', 'DUPLICATA_EXCLUIDA'}
MAX_TENT = 3

ap = argparse.ArgumentParser()
ap.add_argument('--teste', choices=TESTES + ['todos', 'dois_testes', 'mediana'], default='dois_testes')
ap.add_argument('--carta')
ap.add_argument('--checar', action='store_true')
ap.add_argument('--enviar', action='store_true')
ap.add_argument('--max', type=int, default=10 ** 6)
ap.add_argument('--agendar', action='store_true')
ap.add_argument('--status', action='store_true')
ap.add_argument('--nacional', action='store_true', help='depois das cartas: 1 imagem multibanda nacional por teste (mosaic da coleção)')
ap.add_argument('--excluir', default='', help='cartas separadas por vírgula a não enviar agora')
ap.add_argument('--folga',type=int, default=20, help='vagas da fila mbsa deixadas livres')
ap.add_argument('--intervalo', type=int, default=600, help='segundos entre voltas do --agendar')
ap.add_argument('--lenta-fator', type=float, default=4.0,
                help='task RUNNING há mais que fator x mediana das concluídas = lenta (provável problema de máquina no Earth Engine)')
ap.add_argument('--lenta-piso', type=int, default=45, help='minutos mínimos de RUNNING antes de chamar de lenta')
ap.add_argument('--lenta-ref', type=int, default=25, help='minutos de referência enquanto houver < 20 concluídas com duração')
ap.add_argument('--sem-redundancia', action='store_true', help='só alerta; não dispara cópia _rm das lentas')
ap.add_argument('--manter-lentas', action='store_true',
                help='não cancelar a perdedora nem excluir duplicata (padrão: quando uma versão exporta, cancela a outra; '
                     'se as duas exportarem, exclui o asset da que terminou depois)')
a = ap.parse_args()

ee.Initialize(project='mapbiomas-brazil')

# ------------------------------------------------------------------ entradas
COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
PROJ = COL11.select(0).projection()
CRS_T = PROJ.getInfo()['transform']
CARTAS = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas')
BIOMAS = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
NOMES_BIOMA = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']

CO = pd.read_csv(os.path.join(S, '28_coeficientes_v4.csv'), encoding='utf-8')
CO = CO[CO.base == BASE_COEF]


def coefs(degrau, col_b):
    """{estrato: (a + ln Duan do estrato, b)}; estratos = 6 biomas, 'Úmido' e '(global)' (fora dos biomas)."""
    t = CO[CO.degrau == degrau].set_index('bioma')
    g = t.loc['(global)'] if '(global)' in t.index else None
    def par(r):
        return float(r.intercepto) + np.log(float(r.duan)), (float(r[col_b]) if col_b else 0.0)
    out = {b: par(t.loc[b]) for b in NOMES_BIOMA + ['Úmido'] if b in t.index}
    out['(global)'] = par(g) if g is not None else (float(np.mean([v[0] for v in out.values()])), 0.0)
    return out


C3B = coefs('3b bioma: a+β·E0 (pp)', 'b_lnE0')
CNDVI = coefs('4 ndvi+bioma', 'b_ndvi')
CN0 = coefs('N0', None)
CLASSES_UMIDO = [7, 11]  # R6: pixels de savana alagada / campo alagado recebem o coeficiente do estrato úmido

NOMES = ['blue', 'red', 'nir', 'swir1', 'swir2']
SLOPES = ee.Image.constant([0.8474, 0.9047, 0.8462, 0.8937, 0.9071]).rename(NOMES)  # Roy 2016 (mesmas do 01h)
ITCPS = ee.Image.constant([0.0003, 0.0061, 0.0412, 0.0254, 0.0172]).rename(NOMES)


def cena(bandas):
    def f(img):
        img = img.updateMask(img.select('Fmask').bitwiseAnd(0b1111).eq(0))
        r = img.select(bandas, NOMES).toFloat().subtract(ITCPS).divide(SLOPES)
        bio = r.expression('exp(5.8195 + 26.1616 * red + 21.6240 * swir1 - 48.9521 * swir2)',
                           {k: r.select(k) for k in ['red', 'swir1', 'swir2']}).rename('bio')
        ndvi = r.normalizedDifference(['nir', 'red']).rename('ndvi')
        return bio.addBands(ndvi).toFloat().copyProperties(img, ['system:time_start'])
    return f


def imagem_bioma(geom, tabela, idx, ano=None):
    img = ee.Image.constant(tabela['(global)'][idx])  # fora dos biomas: coeficiente global
    for b, v in tabela.items():
        if b in ('(global)', 'Úmido'):
            continue
        img = img.where(ee.Image(0).paint(BIOMAS.filter(ee.Filter.eq('Bioma', b)).filterBounds(geom), 1).eq(1), v[idx])
    if ano is not None and 'Úmido' in tabela:  # estrato úmido pela classe do próprio ano
        um = COL11.select(f'classification_{ano}').remap(CLASSES_UMIDO, [1] * len(CLASSES_UMIDO), 0)
        img = img.where(um.eq(1), tabela['Úmido'][idx])
    return img.toFloat()


def mascara_frouxa():
    ims = [COL11.select(f'classification_{y}').remap(CLASSES, [1] * len(CLASSES), 0).rename('m').toByte() for y in ANOS]
    return ee.ImageCollection(ims).max().selfMask()


def anual_dois(geom):
    """3b e NDVI+estrato numa imagem só (26 bandas), composto mensal do HLS calculado uma vez.
    Coeficientes por estrato (bioma IBGE 2026; pixels 7/11 do ano = estrato úmido), Duan do estrato já embutido no intercepto."""
    f = lambda i: (ee.ImageCollection(i).filterBounds(geom).filterDate('2013-01-01', '2026-01-01')
                   .filter(ee.Filter.lt('CLOUD_COVERAGE', 40)))
    col = (f('NASA/HLS/HLSL30/v002').map(cena(['B2', 'B4', 'B5', 'B6', 'B7']))
           .merge(f('NASA/HLS/HLSS30/v002').map(cena(['B2', 'B4', 'B8A', 'B11', 'B12']))))
    vazio = ee.Image.constant([0, 0]).rename(['bio', 'ndvi']).toFloat().updateMask(0)
    bandas = {'eq3b': [], 'ndvi': []}
    for y in ANOS:
        A3, B3 = imagem_bioma(geom, C3B, 0, y), imagem_bioma(geom, C3B, 1, y)
        AN, BN = imagem_bioma(geom, CNDVI, 0, y), imagem_bioma(geom, CNDVI, 1, y)
        meses = []
        for mm in range(1, 13):
            ini = ee.Date.fromYMD(y, mm, 1)
            m = col.filterDate(ini, ini.advance(1, 'month')).merge(ee.ImageCollection([vazio])).mean()
            meses.append(ee.Image.cat([A3.add(B3.multiply(m.select('bio').log())).exp(),
                                       AN.add(BN.multiply(m.select('ndvi'))).exp()]).rename(['eq3b', 'ndvi']).toFloat())
        tc = ee.ImageCollection(meses).mean().divide(1000).multiply(FC).toFloat()
        for k in bandas:
            bandas[k].append(tc.select(k).rename(f'{k}_b{y}'))
    return ee.Image.cat(bandas['eq3b'] + bandas['ndvi']).updateMask(mascara_frouxa()).clip(geom)


def mediana_nacional():
    """N0: mediana do estrato × Duan, constante por estrato e ano (pixels 7/11 do ano = úmido). Sem satélite."""
    geom = BIOMAS.geometry()
    bandas = []
    for y in ANOS:
        A = imagem_bioma(geom, CN0, 0, y)
        bandas.append(A.exp().divide(1000).multiply(FC).toFloat().updateMask(mascara_frouxa()).rename(f'b{y}'))
    return ee.Image.cat(bandas)


def geom_carta(carta):
    return CARTAS.filter(ee.Filter.eq('grid_name', carta)).geometry()


def asset_de(teste, carta):
    return f'{PASTA}/{teste}/{teste}_{carta.replace("-", "_")}'


def cria_pastas():
    for p, t in [(PASTA, 'FOLDER')] + [(f'{PASTA}/{x}', 'IMAGE_COLLECTION') for x in TESTES + ['dois_testes']]:
        try:
            ee.data.getAsset(p)
        except ee.EEException:
            ee.data.createAsset({'type': t}, p)
            print('criado', t, p)


def existe(asset):
    try:
        ee.data.getAsset(asset); return True
    except ee.EEException:
        return False


def task_de(teste, carta, suf=''):
    g = geom_carta(carta)
    img = anual_dois(g).set({'carta': carta, 'teste': teste, 'versao': 'v4', 'unidade': 't C/ha',
                              'fator_C': FC, 'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF}',
                              'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11', 'criado': dt.date.today().isoformat()})
    return ee.batch.Export.image.toAsset(
        image=img, description=f'WS_IPAM_herbaceas_v4_{teste}_{carta.replace("-", "_")}{suf}', assetId=asset_de(teste, carta) + suf,
        region=g.bounds(), crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
        pyramidingPolicy={'.default': 'mean'})


# ------------------------------------------------------------------ log
def le_log():
    if not os.path.exists(LOG):
        return pd.DataFrame(columns=CAMPOS)
    L = pd.read_csv(LOG, dtype=str, encoding='utf-8').fillna('')
    for c in CAMPOS:
        if c not in L.columns:
            L[c] = ''
    return L


def grava_log(L):
    L[CAMPOS].to_csv(LOG + '.tmp', index=False, encoding='utf-8', quoting=csv.QUOTE_MINIMAL)
    os.replace(LOG + '.tmp', LOG)


def agora():
    return dt.datetime.now().isoformat(timespec='seconds')


def atualiza(sa, L):
    for i, r in L.iterrows():
        if r.task_id and r.estado not in FINAIS:
            try:
                st = sa.task(r.task_id).status()
                L.at[i, 'estado'] = st.get('state', r.estado)
                L.at[i, 'erro'] = str(st.get('errorMessage') or '')[:300]
                L.at[i, 'atualizado_em'] = agora()
                if st.get('startedAt'):
                    L.at[i, 'iniciado_em'] = st['startedAt']
                if st.get('startedAt') and st.get('finishedAt'):
                    L.at[i, 'duracao_s'] = str(int((utc(st['finishedAt']) - utc(st['startedAt'])).total_seconds()))
            except Exception as e:
                print('status falhou', r.task_id, e)
    return L


def utc(s):
    return pd.Timestamp(s).tz_convert('UTC') if pd.Timestamp(s).tzinfo else pd.Timestamp(s).tz_localize('UTC')


def limite_lenta(L):
    """minutos a partir dos quais uma task RUNNING é considerada lenta."""
    d = pd.to_numeric(L.loc[L.estado == 'SUCCEEDED', 'duracao_s'], errors='coerce').dropna() / 60
    ref = float(d.median()) if len(d) >= 20 else float(a.lenta_ref)
    return max(a.lenta_piso, a.lenta_fator * ref), ref, len(d)


def alerta(linha):
    novo = not os.path.exists(ALERTAS)
    with open(ALERTAS, 'a', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        if novo:
            w.writerow(['quando', 'evento', 'teste', 'carta', 'task_id', 'minutos_running', 'limite_min', 'ref_min', 'detalhe'])
        w.writerow(linha)
    print('ALERTA', ' | '.join(map(str, linha)), flush=True)


def trata_lentas(sa, L):
    """Tasks RUNNING muito além do normal (provável problema de máquina no Earth Engine, não carta pesada):
    alerta + cópia redundante pelo mbsa (sufixo _rm, mesma coleção; duplicata é idêntica, mosaic não muda).
    Quando uma versão exporta: cancela as outras abertas da mesma carta; se mais de uma exportou,
    exclui o asset das que terminaram depois (fica só a primeira). --manter-lentas desliga isso."""
    lim, ref, n = limite_lenta(L)
    agora_utc = pd.Timestamp.now(tz='UTC')
    for (t, c), g in L.groupby(['teste', 'carta']):
        oks = g[g.estado == 'SUCCEEDED']
        if len(oks):
            if a.manter_lentas:
                continue
            for i, r in g[~g.estado.isin(FINAIS | {'CANCEL_REQUESTED'}) & (g.task_id != '')].iterrows():
                try:
                    sa.task(r.task_id).cancel(); L.at[i, 'estado'] = 'CANCEL_REQUESTED'; L.at[i, 'atualizado_em'] = agora()
                    alerta([agora(), 'cancelada (outra versão exportou)', t, c, r.task_id, '', round(lim), round(ref), r.asset])
                except Exception as e:
                    print('cancel falhou', r.task_id, e)
            # duas versões exportadas: mantém a primeira que terminou, exclui as demais (assets diferentes)
            fica = oks.assign(_f=oks.atualizado_em).sort_values('_f').iloc[0]
            for i, r in oks.iterrows():
                if i == fica.name or r.asset == fica.asset:
                    continue
                try:
                    if existe(r.asset):
                        ee.data.deleteAsset(r.asset)
                    L.at[i, 'estado'] = 'DUPLICATA_EXCLUIDA'; L.at[i, 'atualizado_em'] = agora()
                    alerta([agora(), 'duplicata excluída', t, c, r.task_id, '', round(lim), round(ref), f'{r.asset} (fica {fica.asset})'])
                except Exception as e:
                    print('exclusão falhou', r.asset, e)
            continue
        if (g.tentativa == 'rm').any():
            continue  # já tem cópia redundante
        for i, r in g[(g.estado == 'RUNNING') & (g.iniciado_em != '')].iterrows():
            minutos = (agora_utc - utc(r.iniciado_em)).total_seconds() / 60
            if minutos < lim:
                continue
            if a.sem_redundancia:
                alerta([agora(), 'lenta (só alerta)', t, c, r.task_id, round(minutos), round(lim), round(ref), ''])
                continue
            aid = asset_de(t, c) + '_rm'
            if existe(aid):
                L.loc[len(L)] = dict(carta=c, teste=t, task_id='', estado='SUCCEEDED', tentativa='rm', asset=aid, enviado_em='',
                                     atualizado_em=agora(), erro='cópia _rm já existia', iniciado_em='', duracao_s='')
                continue
            try:
                h = sa.submit(task_de(t, c, '_rm'))
                tid = h.id if hasattr(h, 'id') else str(h)
                L.loc[len(L)] = dict(carta=c, teste=t, task_id=tid, estado='QUEUED', tentativa='rm', asset=aid,
                                     enviado_em=agora(), atualizado_em=agora(), erro=f'redundante: original {r.task_id} lenta',
                                     iniciado_em='', duracao_s='')
                alerta([agora(), 'lenta -> cópia _rm no mbsa', t, c, r.task_id, round(minutos), round(lim), round(ref), tid])
            except Exception as e:
                alerta([agora(), 'lenta; falhou enviar cópia', t, c, r.task_id, round(minutos), round(lim), round(ref), str(e)[:200]])
            break
    return L


def pendentes(L, cartas, testes):
    """(teste, carta) ainda sem sucesso e sem task em andamento, dentro do limite de tentativas."""
    feitos = {}
    for _, r in L.iterrows():
        feitos.setdefault((r.teste, r.carta), []).append(r)
    out = []
    for t in testes:
        for c in cartas:
            hist = feitos.get((t, c), [])
            if any(h.estado == 'SUCCEEDED' for h in hist):
                continue
            if any(h.estado not in FINAIS for h in hist):
                continue  # em andamento
            if len(hist) >= MAX_TENT:
                continue
            out.append((t, c, len(hist) + 1))
    return out


def envia(sa, L, lista, n):
    enviados = 0
    for t, c, tent in lista:
        if enviados >= n:
            break
        aid = asset_de(t, c)
        if existe(aid):
            L.loc[len(L)] = dict(carta=c, teste=t, task_id='', estado='SUCCEEDED', tentativa=str(tent), asset=aid,
                                 enviado_em='', atualizado_em=agora(), erro='asset já existia')
            continue
        try:
            h = sa.submit(task_de(t, c))
            L.loc[len(L)] = dict(carta=c, teste=t, task_id=h.id if hasattr(h, 'id') else str(h), estado='QUEUED',
                                 tentativa=str(tent), asset=aid, enviado_em=agora(), atualizado_em=agora(), erro='')
            enviados += 1
            print('enviada', t, c, 'tentativa', tent, flush=True)
        except Exception as e:
            print('ERRO ao enviar', t, c, type(e).__name__, e, flush=True)
            if 'permiss' in str(e).lower() or 'Nenhuma conta' in str(e):
                grava_log(L); sys.exit('destino sem permissão de escrita para o pool')
        if enviados % 20 == 0:
            grava_log(L)
    grava_log(L)
    return enviados


def resumo(L):
    if len(L) == 0:
        print('log vazio'); return
    ordem = {'SUCCEEDED': 0, 'RUNNING': 1, 'QUEUED': 2}
    ult = L.assign(_o=L.estado.map(ordem).fillna(3)).sort_values('_o').groupby(['teste', 'carta']).head(1)
    print(ult.groupby(['teste', 'estado']).size().unstack(fill_value=0).to_string())
    n_rm = int((L.tentativa == 'rm').sum())
    if n_rm:
        print(f'cópias _rm (redundância de lentas): {n_rm} | alertas em {os.path.basename(ALERTAS)}', flush=True)


# ------------------------------------------------------------------ main
testes = TESTES if a.teste == 'todos' else [a.teste]
cartas = [a.carta] if a.carta else [l.strip() for l in open(os.path.join(S, '20_cartas_lista.txt'), encoding='utf-8') if l.strip()]
cartas = [c for c in cartas if c not in set(filter(None, a.excluir.split(',')))]

if a.checar:
    c = cartas[0]
    g = geom_carta(c)
    pt = g.centroid(1)
    for t in testes:
        img = anual_dois(g)
        sel = [b for b in img.bandNames().getInfo() if b.endswith('b2020')]
        print(t, len(img.bandNames().getInfo()), 'bandas', {b: img.bandTypes().getInfo()[b]['precision'] for b in sel})
        st = img.select(sel).reduceRegion(ee.Reducer.percentile([5, 50, 95]), g, 300, bestEffort=True, tileScale=4).getInfo()
        print('  ', {k: round(v, 2) for k, v in st.items() if v is not None})
    sys.exit(0)

if a.teste == 'mediana':
    import mbsa
    sa = mbsa.Client(); cria_pastas()
    aid = f'{PASTA}/mediana_brasil'
    if existe(aid):
        sys.exit('já existe ' + aid)
    img = mediana_nacional().set({'teste': 'mediana', 'versao': 'v4', 'unidade': 't C/ha', 'fator_C': FC,
                                  'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF} | N0 x Duan por estrato',
                                  'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11'})
    task = ee.batch.Export.image.toAsset(image=img, description='WS_IPAM_herbaceas_v4_mediana_brasil', assetId=aid,
                                         region=BIOMAS.geometry().bounds(), crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
                                         pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
    h = sa.submit(task); print('enviada mediana ->', aid, h.id, flush=True)
    sys.exit(0)

if a.nacional:
    import mbsa
    sa = mbsa.Client()
    regiao = BIOMAS.geometry().bounds()
    # coleção dois_testes (26 bandas) -> 2 imagens nacionais separadas (uma por teste, bandas bYYYY)
    PREF = {'eq_3b': 'eq3b', 'ndvi_bioma': 'ndvi'}
    for t in TESTES:
        if True:
            col = ee.ImageCollection(f'{PASTA}/dois_testes')
            col = col.map(lambda i, p=PREF[t]: i.select([f'{p}_b{y}' for y in ANOS], [f'b{y}' for y in ANOS]))
        else:
            col = ee.ImageCollection(f'{PASTA}/{t}')
        n = col.size().getInfo()
        aid = f'{PASTA}/{t}_brasil'
        if existe(aid):
            print('já existe', aid); continue
        img = col.mosaic().toFloat().set({'teste': t, 'versao': 'v4', 'unidade': 't C/ha', 'fator_C': FC,
                                          'n_cartas': n, 'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF}',
                                          'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, CLASSES)) + ' Col11'})
        task = ee.batch.Export.image.toAsset(image=img, description=f'WS_IPAM_herbaceas_v4_{t}_brasil', assetId=aid,
                                             region=regiao, crs='EPSG:4326', crsTransform=CRS_T, maxPixels=1e13,
                                             pyramidingPolicy={f'b{y}': 'mean' for y in ANOS})
        h = sa.submit(task)
        print('enviada nacional', t, n, 'cartas ->', aid, h.id, flush=True)
    sys.exit(0)

if a.status and not (a.enviar or a.agendar):
    import mbsa
    sa = mbsa.Client(); L = atualiza(sa, le_log()); grava_log(L); resumo(L); sys.exit(0)

if a.enviar or a.agendar:
    import mbsa
    sa = mbsa.Client()
    cria_pastas()
    L = le_log()
    while True:
        L = atualiza(sa, L); L = trata_lentas(sa, L); grava_log(L)
        lim = sa.limits()
        vagas = int(lim['policy']['maxQueued']) - int(lim.get('open', 0)) - a.folga
        lista = pendentes(L, cartas, testes)
        n = max(0, min(vagas, a.max))
        print(agora(), '| abertas', lim.get('open'), '| vagas', vagas, '| pendentes', len(lista), '| envio agora', min(n, len(lista)), flush=True)
        if lista and n:
            envia(sa, L, lista, n)
        resumo(L)
        if not a.agendar:
            break
        # carta pronta = qualquer linha (original ou cópia _rm) SUCCEEDED; originais lentas ainda abertas não seguram o fim
        ok = L[L.estado == 'SUCCEEDED'].groupby(['teste', 'carta']).size() if len(L) else pd.Series(dtype=int)
        sem_ok = L[~L.set_index(['teste', 'carta']).index.isin(ok.index)] if len(L) else L
        em_and = (~sem_ok.estado.isin(FINAIS)).sum() if len(sem_ok) else 0
        if not pendentes(L, cartas, testes) and em_and == 0:
            print('fim: nada pendente nem em andamento', flush=True)
            falhas = sem_ok.groupby(['teste', 'carta']).tail(1) if len(sem_ok) else sem_ok
            if len(falhas) == 0 and not a.carta and not a.excluir:
                import subprocess
                subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--nacional', '--teste', a.teste])
            else:
                print('mosaico nacional NÃO disparado: falhas', len(falhas), '| cartas excluídas:', a.excluir, flush=True)
            break
        time.sleep(a.intervalo)
