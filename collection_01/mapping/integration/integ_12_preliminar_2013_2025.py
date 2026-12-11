"""Números e mapas PRELIMINARES de 2013 e 2025 da integração v1 (pedido do usuário 11/12 ~06h50, via orquestradora).

PRELIMINAR: sem filtros _ft01/_ft02, montado em memória com os NACIONAIS v5 das herbáceas
(jong_cd_brasil; Bagé = jong_bage_ma_pampa), agricultura v2. Não espera os assets das bases que estão exportando.
Duas versões: principal (Bagé em MA/Pampa) e alt_jongcd (Jong CD também em MA/Pampa).

Redução igual à do explorador (35_explorador_estatisticas.py): bioma IBGE 2026 × classe Col. 11 × fonte, Σ ha e Σ t C.
  --previa    getInfo a 1 km (prévia, escala grossa) + miniaturas getThumbURL (2013, 2025, 2025−2013)
  --exportar  4 tabelas a 30 m (Export.table.toAsset; mbsa, prioridade 98; conta se a mbsa recusar)
  --baixar    junta as tabelas de 30 m prontas e refaz o resumo
Saída: integracao_v1/figuras/preliminar_2013_2025/
"""
import argparse, csv, datetime as dt, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import ee

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_01_beta_v1_0 as I1

I1.AGRI = I1.AGRI_V2
I1.HERB_CD = (I1.PASTA_V5 + 'jong_cd_brasil', 'b{y}')
I1.HERB_BAGE = (I1.PASTA_V5 + 'jong_bage_ma_pampa', 'b{y}')

OUT = os.path.join(AQUI, '..', 'figuras', 'preliminar_2013_2025')
PFA = I1.R + 'public_final_assets/'
DEST = PFA + '_trabalho/preliminar_2013_2025'
LOTE = 'WS_IPAM_CARBONO_preliminar_2013_2025'
LOG = os.path.join(OUT, 'export_log.csv')
ANOS = [2013, 2025]
VERS_TODAS = {'principal': 'jong_bage', 'alt_jongcd': 'jong_cd'}
VERS = {'principal': 'jong_bage'}   # alt_jongcd cancelada pelo usuário (11/12 ~11h35); fica para depois
MARCA = 'preliminar: sem filtros _ft01/_ft02, montado com os nacionais v5'
BIOMAS = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
GRUPO = {**{c: 'floresta' for c in I1.C_FLOR}, **{c: 'herbácea' for c in I1.C_HERB}, **{c: 'pastagem/mosaico' for c in I1.C_PAST},
         **{c: 'agricultura' for c in I1.C_AGRI}, **{c: 'sem vegetação' for c in I1.C_ZERO}}
FONTES = {0: 'sem valor', 1: 'GT Amazônia', 2: 'GT Cerrado', 3: 'GT Caatinga', 4: 'GT Mata Atlântica', 5: 'GT Pampa',
          10: 'BAP', 20: 'Jong (CD)', 21: 'Jong (Bagé)', 30: 'LAPIG uGPP', 40: 'Embrapa', 90: 'zero'}
PAL_CORES = ['D9D9D4', 'FFF5B8', 'F3DF7E', 'D6D27A', 'B2C47F', '98B98D', '7FA99B', '5F9590',
             '40807F', '2C6A70', '2C5A63', '2F444A', '3B332E']          # paleta oficial (cinza = 0)
PAL_LIM = [0, 0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]
PAL_DIF = ['8c510a', 'bf812d', 'dfc27d', 'f6e8c3', 'f2f2f2', 'c7eae5', '80cdc1', '35978f', '01665e']   # zero neutro
DIF_MAX = 10   # t C/ha


def agora():
    return dt.datetime.now().isoformat(timespec='seconds')


# Limites do usuário (decisão 11/12 ~07h10): projects/ee-ipam/assets/ORIGINAIS/IBGE/
IBGE = 'projects/ee-ipam/assets/ORIGINAIS/IBGE/'
BIO_ASSET, UF_ASSET, MUN_ASSET = IBGE + 'limite_biomas_IBGE_2026', IBGE + 'limite_ufs_IBGE_2025', IBGE + 'limite_municipios_IBGE_2025'
FC = ee.FeatureCollection(BIO_ASSET)
REG = FC.geometry().bounds()
BIO = ee.Image(0)
for k, n in BIOMAS.items():
    BIO = BIO.where(ee.Image(0).paint(FC.filter(ee.Filter.eq('Bioma', n)), 1).eq(1), k)
BIO = BIO.toLong()
UF_FC = ee.FeatureCollection(UF_ASSET)
SIGLA = dict(zip(map(int, UF_FC.aggregate_array('CD_UF').getInfo()), UF_FC.aggregate_array('SIGLA_UF').getInfo()))
UF = UF_FC.map(lambda f: f.set('cd', ee.Number.parse(f.get('CD_UF')))) \
    .reduceToImage(['cd'], ee.Reducer.first()).unmask(0).toLong()
MUN = ee.FeatureCollection(MUN_ASSET).map(lambda f: f.set('cd', ee.Number.parse(f.get('CD_MUN')))) \
    .reduceToImage(['cd'], ee.Reducer.first()).unmask(0).toLong()


def camada(var, y):
    return I1.montar_ano(y, False, VERS[var])


# BAP: o mesmo limite da integração (auxiliares/bap_pantanal_planalto, FEATURE_ID 3 = Pantanal + Planalto)
BAP_ASSET = PFA + 'auxiliares/bap_pantanal_planalto'
BAP = ee.Image(0).paint(ee.FeatureCollection(BAP_ASSET).filter(ee.Filter.eq('FEATURE_ID', 3)), 1).eq(1).toLong()
# Só a BAP como território especial nesta rodada (decisão do usuário); Matopiba, AMACRO, Amazônia Legal e Lei da MA depois.

E8, E6, E5, E4 = 100000000, 1000000, 100000, 10000


def reducao(var, y, escala):
    """Chave composta (int64, < 2^53) = município·10⁸ + UF·10⁶ + bioma·10⁵ + BAP·10⁴ + classe·10² + fonte."""
    agb, fon = camada(var, y)
    classe = I1.COL11.select(f'classification_{y}')
    ha = ee.Image.pixelArea().divide(1e4)
    chave = MUN.multiply(E8).add(UF.multiply(E6)).add(BIO.multiply(E5)).add(BAP.multiply(E4)) \
        .add(classe.unmask(0).toLong().multiply(100)).add(fon.unmask(0).toLong()) \
        .rename('chave').updateMask(classe.gt(0).And(BIO.gt(0)))
    tc = agb.unmask(0).multiply(ha).rename('tc')
    r = ee.Image.cat([ha.rename('ha'), tc, chave]).reduceRegion(
        ee.Reducer.sum().repeat(2).group(2, 'chave'), REG, escala, maxPixels=1e13, tileScale=16)
    return ee.List(r.get('groups'))


def tabela(var, y, escala):
    """Uma feature por grupo, com cada recorte numa coluna (municipio, uf_cod, bioma_cod, bap, classe_c11, fonte_cod)."""
    def f(d):
        d = ee.Dictionary(d); s = ee.List(d.get('sum')); k = ee.Number(d.get('chave')).toInt64()
        return ee.Feature(ee.Geometry.Point([-52, -15]), {
            'versao': var, 'ano': y, 'escala_m': escala, 'chave': k,
            'municipio': k.divide(E8).floor().toInt(), 'uf_cod': k.divide(E6).floor().mod(100).toInt(),
            'bioma_cod': k.divide(E5).floor().mod(10).toInt(), 'bap': k.divide(E4).floor().mod(10).toInt(),
            'classe_c11': k.divide(100).floor().mod(100).toInt(), 'fonte_cod': k.mod(100).toInt(),
            'area_ha': ee.Number(s.get(0)).round().toInt64(), 'carbono_tC': ee.Number(s.get(1)).round().toInt64()})
    return ee.FeatureCollection(reducao(var, y, escala).map(f))


def linha_de(p):
    k = int(p['chave'])
    mun, uf, b, bap, cl, fo = k // E8, (k // E6) % 100, (k // E5) % 10, (k // E4) % 10, (k // 100) % 100, k % 100
    return dict(versao=p['versao'], ano=int(p['ano']), escala_m=int(p['escala_m']), bioma=BIOMAS.get(b, '?'),
                uf=SIGLA.get(uf, 'fora' if uf == 0 else str(uf)), municipio=mun, bap='dentro' if bap else 'fora',
                classe_c11=cl, grupo=GRUPO.get(cl, 'outra'),
                fonte_cod=fo, fonte=FONTES.get(fo, str(fo)), area_ha=int(p['area_ha']), carbono_tC=int(p['carbono_tC']))


def gravar_csv(linhas, arq):
    with open(arq, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(linhas[0]))
        w.writeheader(); w.writerows(linhas)


# ------------------------------------------------------------------ resumo

def resumo(arq_csv, titulo, arq_md):
    import pandas as pd
    T = pd.read_csv(arq_csv)
    esc = int(T.escala_m.iloc[0])
    m = [f'# {titulo}', '', f'**{MARCA.capitalize()}.** Escala da redução: {esc} m'
         + (' (prévia, escala grossa: área e totais aproximados).' if esc > 30 else ' (nativa).'),
         f'Gerado em {agora()} por `integracao_v1/codigo/integ_12_preliminar_2013_2025.py`.', '',
         'Versões: **principal** = Jong (Bagé) na Mata Atlântica e no Pampa; **alt_jongcd** = Jong (CD) também lá.', '']

    def tab(df, linhas_idx, nome):
        p = df.pivot_table(index=linhas_idx, columns=['versao', 'ano'], values='carbono_tC', aggfunc='sum', fill_value=0) / 1e9
        a = df.pivot_table(index=linhas_idx, columns=['versao', 'ano'], values='area_ha', aggfunc='sum', fill_value=0)
        cols = [(v, y) for v in VERS for y in ANOS if (v, y) in p.columns]
        cab = ' | '.join(f'{v} {y} Gt C | t C/ha' for v, y in cols)
        s = [f'### {nome}', '', f'| {" | ".join(linhas_idx)} | {cab} |', '|' + '---|' * (len(linhas_idx) + 2 * len(cols))]
        for idx, row in p.iterrows():
            idx = idx if isinstance(idx, tuple) else (idx,)
            cel = []
            for c in cols:
                ar = a.loc[idx if len(idx) > 1 else idx[0], c]
                cel += [f'{row[c]:.3f}'.replace('.', ','), f'{row[c] * 1e9 / ar:.2f}'.replace('.', ',') if ar else '–']
            s.append('| ' + ' | '.join(map(str, idx)) + ' | ' + ' | '.join(cel) + ' |')
        tot = p[cols].sum(); ar = a[cols].sum()
        s.append('| **Brasil**' + ' |' * (len(linhas_idx) - 1) + ' | ' +
                 ' | '.join(f'**{tot[c]:.3f}** | {tot[c] * 1e9 / ar[c]:.2f}'.replace('.', ',') for c in cols) + ' |')
        return s + ['']

    m += tab(T, ['bioma'], 'Carbono acima do solo por bioma (Gt C = bilhões de t C; média em t C/ha sobre toda a área mapeada; valores cheios em t C no CSV)')
    m += tab(T, ['bioma', 'grupo'], 'Por bioma × grupo de classe')
    m += tab(T, ['fonte'], 'Por fonte (sem valor = área de classe com dado ausente)')
    m += tab(T, ['uf'], 'Por UF (limite IBGE 2025)')
    m += tab(T, ['bap'], 'Bacia do Alto Paraguai (dentro × fora)')
    m += ['Os cortes UF × grupo × fonte e bioma × UF estão completos em `numeros_30m.csv` '
          '(uma linha por versão × ano × bioma × UF × classe Col. 11 × fonte).', '']
    sv = T[T.fonte_cod == 0].groupby(['versao', 'ano']).area_ha.sum() / 1e6
    m += ['Área sem valor (Mha): ' + '; '.join(f'{v} {y}: {x:.2f}' for (v, y), x in sv.items()), '']
    figs = sorted(f for f in os.listdir(OUT) if f.endswith('.png'))
    if figs:
        m += ['## Mapas (miniaturas GEE, paleta oficial; diferença em paleta divergente, ±%d t C/ha, zero neutro)' % DIF_MAX, '']
        m += [f'![{f}]({f})' for f in figs]
    open(arq_md, 'w', encoding='utf-8').write('\n'.join(m) + '\n')


# ------------------------------------------------------------------ mapas

def mapas():
    linha = ee.Image().byte().paint(FC, 1, 1).visualize(palette=['333333'])
    fundo = ee.Image().byte().paint(FC, 1).visualize(palette=['ffffff'])

    def classe(x):
        c = ee.Image(0).where(x.gt(0), 1)
        for k, lim in enumerate(PAL_LIM[1:], start=1):
            c = c.where(x.gt(lim), k + 1)
        return c.updateMask(x.mask())

    def baixa(vis, arq):
        for dim in (1600, 1000):
            try:
                urllib.request.urlretrieve(vis.getThumbURL({'region': REG, 'dimensions': dim, 'format': 'png'}),
                                           os.path.join(OUT, arq))
                return f'{arq} ({dim} px)'
            except Exception as e:   # noqa: BLE001
                err = e
        return f'{arq} FALHOU: {err}'

    tarefas = []
    for var in VERS:
        a13, _ = camada(var, 2013)
        a25, _ = camada(var, 2025)
        for y, a in ((2013, a13), (2025, a25)):
            tarefas.append((fundo.blend(classe(a).visualize(min=0, max=12, palette=PAL_CORES)).blend(linha),
                            f'mapa_{var}_{y}.png'))
        dif = a25.unmask(0).subtract(a13.unmask(0)).updateMask(a13.mask().Or(a25.mask()))
        tarefas.append((fundo.blend(dif.visualize(min=-DIF_MAX, max=DIF_MAX, palette=PAL_DIF)).blend(linha),
                        f'mapa_{var}_dif_2025_2013.png'))
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(lambda t: baixa(*t), tarefas):
            print(agora(), 'mapa', r, flush=True)


# ------------------------------------------------------------------ 30 m (único caminho dos números: decisão do usuário ~07h)

def exportar():
    """Cancela as tabelas antigas sem UF (só as deste log, prefixo WS_IPAM_CARBONO_prelim_) e envia as novas com UF."""
    import mbsa
    from mbsa.errors import NotFound
    sa = mbsa.Client()
    antigas = list(csv.DictReader(open(LOG, encoding='utf-8'))) if os.path.exists(LOG) else []
    for l in antigas:
        if l['item'].startswith('prelim_nac_') and not l['item'].startswith('prelim_nac_mun_') and l['via'] == 'mbsa':
            st = sa.task(l['task_id']).status()['state']
            if st not in ('SUCCEEDED', 'FAILED', 'CANCELLED'):
                sa.task(l['task_id']).cancel()
                print(agora(), 'cancelada (sem UF):', l['item'], l['task_id'], st, flush=True)
    try:
        lote = sa.get_batch(name=LOTE)
    except NotFound:
        lote = sa.batch(LOTE, tags=['ipam', 'carbono', 'preliminar_2013_2025'])
    log = []
    for var in VERS:
        for y in ANOS:
            nome = f'prelim_nac_mun_{var}_{y}'
            fc = tabela(var, y, 30).map(lambda f: f.set('marca', MARCA, 'uf_fonte', UF_ASSET, 'bap_fonte', BAP_ASSET + ' (FEATURE_ID 3)', 'bioma_fonte', BIO_ASSET, 'mun_fonte', MUN_ASSET))
            task = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_CARBONO_{nome}',
                                                 assetId=f'{DEST}/{nome}')
            try:
                h = sa.submit(task, batch=lote, priority=98); tid, via = h.id, 'mbsa'
            except Exception as e:   # noqa: BLE001
                print(agora(), 'mbsa recusou', nome, e, '→ conta', flush=True)
                task.start(); tid, via = task.id, 'conta'
            log.append(dict(item=nome, task_id=tid, via=via, lote=lote.id if via == 'mbsa' else '', asset=f'{DEST}/{nome}',
                            enviado_em=agora()))
            print(agora(), 'ENVIADA', nome, tid, via, flush=True)
    gravar_csv(antigas + log, LOG)


def baixar():
    linhas, falta = [], []
    for var in VERS:
        for y in ANOS:
            a = f'{DEST}/prelim_nac_mun_{var}_{y}'
            try:
                ee.data.getAsset(a)
            except ee.EEException:
                falta.append(a); continue
            # dezenas de milhares de linhas: getInfo para em 5000; baixa como CSV
            url = ee.FeatureCollection(a).getDownloadURL('csv', ['versao', 'ano', 'escala_m', 'chave', 'area_ha', 'carbono_tC'])
            with urllib.request.urlopen(url) as r:
                linhas += [linha_de(p) for p in csv.DictReader(r.read().decode('utf-8').splitlines())]
    if falta:
        print('ainda faltam:', falta); return False
    arq = os.path.join(OUT, 'numeros_30m.csv')
    gravar_csv(linhas, arq)
    resumo(arq, 'Integração v1: números de 2013 e 2025 a 30 m', os.path.join(OUT, 'RESUMO_30m.md'))
    print('pronto:', arq); return True


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--mapas', action='store_true')
    ap.add_argument('--exportar', action='store_true')
    ap.add_argument('--baixar', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.exportar:
        exportar()
    if a.mapas:
        mapas()
    if a.baixar:
        baixar()
