"""Export da primeira versão da integração em três etapas, com a conferência de cada asset salvo.

Para cada variante das herbáceas da Mata Atlântica e do Pampa (herb_ma_pampa = jong_bage | jong_cd):
  base   versão sem filtros (integ_01.montar)            -> integrado/<nome>
  ft01   gapfill temporal lido do asset base salvo       -> integrado/<nome>_ft01
  ft02   filtro espacial lido do asset _ft01 salvo       -> integrado/<nome>_ft02
Antes de exportar ft01 e ft02, o asset de origem é conferido: 26 bandas (agb_2013..2025 float32, fonte_2013..2025
inteiro), nenhum valor negativo, nenhum valor acima de AGB_MAX e cobertura por bioma × grupo (amostra em 30 m).
Se houver erro, a etapa seguinte não é exportada. Cobertura abaixo de COB_MIN só gera aviso, porque é o que os filtros corrigem.

Uso:
  python integ_03_exportar_encadeado.py                                  (só mostra o plano; nomes em NOMES)
  python integ_03_exportar_encadeado.py --exportar base|ft01|ft02 [--nomes variante=nome ...]
  python integ_03_exportar_encadeado.py --conferir <asset>               (só a conferência)
Esperar o export de uma etapa terminar antes de rodar a seguinte.
"""
import os, sys, json, hashlib, argparse, datetime
import ee

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_01_beta_v1_0 as I1
import integ_02_ft01_gapfill as I2

DEST = I1.R + 'public_final_assets/integrado/'
# nomes: a regra atual leva o nome-base
NOMES = {'jong_bage': 'carbono_agb_integrado_beta_v1_0', 'jong_cd': 'carbono_agb_integrado_beta_v1_0_alt_jongcd'}
AGB_MAX = 1000.0        # t C/ha: limite de sanidade
COB_MIN = 0.90          # fração mínima de pixels com valor, por bioma × grupo (com n ≥ 50 na amostra)
ANOS_COB = [2013, 2020, 2025]
PONTOS = 6000           # pontos aleatórios, 1000 por bioma, para a cobertura (lidos em 30 m; ~2 min por ano)
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
NOME_GRUPO = {1: 'floresta', 2: 'herbácea', 3: 'pastagem', 4: 'agricultura', 5: 'zero'}

COL11 = I1.COL11
PROJ = COL11.projection().getInfo()


# ---------------------------------------------------------------- export

def sha1():
    with open(os.path.abspath(__file__), 'rb') as fh:
        return hashlib.sha1(fh.read()).hexdigest()


def props(variante, etapa, origem=None):
    p = {'herb_ma_pampa': variante, 'etapa': etapa, 'unidade': 't C/ha', 'anos': '2013-2025',
         'data': datetime.date.today().isoformat(), 'sha1_integ_03': sha1(),
         'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_03_exportar_encadeado.py',  # origem gravada nas propriedades dos mapas já exportados
         'regra': 'ATBD_INTEGRACAO.md seção 3; alternativa herb_ma_pampa na seção 5',
         'herb_fonte': getattr(I1, 'HERB_FONTE', ''),
         'entradas': json.dumps({n: p for n, p in I1.entradas()}, ensure_ascii=False)}
    if origem:
        p['origem'] = origem
    return p


def imagem(variante, etapa, base_asset=None):
    if etapa == 'base':
        img = I1.montar(False, variante)
    elif etapa == 'ft01':
        img = I2.preencher(ee.Image(base_asset))
    else:                                    # ft02: filtro espacial sobre o _ft01 salvo
        import integ_08_ft02_espacial as I8
        img = I8.preencher(ee.Image(base_asset))
    agb = img.select('agb_.*').toFloat()
    fon = img.select('fonte_.*').toInt16()
    return ee.Image.cat(agb, fon).set(props(variante, etapa, base_asset))


def enviar(img, nome):
    piramide = {'.default': 'mean'}
    piramide.update({f'fonte_{y}': 'mode' for y in I1.ANOS})
    task = ee.batch.Export.image.toAsset(
        image=img, description=f'WS_IPAM_CARBONO_{nome}', assetId=DEST + nome, region=COL11.geometry(),
        crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13, pyramidingPolicy=piramide)
    task.start()
    return task.id


def existe(a):
    try:
        ee.data.getAsset(a)
        return True
    except ee.EEException:
        return False


# ---------------------------------------------------------------- conferência

def pontos_amostra():
    """PONTOS pontos sorteados no Brasil, com o bioma decidido aqui pelos polígonos simplificados (0,04°) de
    figuras/_dados/brasil_vetores.json. Pintar o limite detalhado do IBGE em cada ponto estoura o tempo do EE;
    para uma amostra de cobertura, o erro na borda é desprezível."""
    import random
    import numpy as np
    from matplotlib.path import Path
    v = json.load(open(os.path.join(AQUI, '..', 'figuras', '_dados', 'brasil_vetores.json'), encoding='utf-8'))

    def aneis(geom):
        t = geom['type']
        if t == 'Polygon':
            return [geom['coordinates'][0]]
        if t == 'MultiPolygon':
            return [p[0] for p in geom['coordinates']]
        if t == 'GeometryCollection':
            return [a for g in geom['geometries'] for a in aneis(g)]
        return []
    rnd = random.Random(7)
    xy = np.array([[rnd.uniform(-74, -34.7), rnd.uniform(-33.8, 5.3)] for _ in range(300000)])
    cod = np.zeros(len(xy), int)
    for f in v['biomas']['features']:
        i = BIOMAS.index(f['properties']['NM_BIOMA']) + 1
        for anel in aneis(f['geometry']):
            cod[(cod == 0) & Path(anel).contains_points(xy)] = i
    cota = PONTOS // len(BIOMAS)            # mesma quantidade em cada bioma (o Pampa não fica com 9 pontos)
    sel = np.concatenate([np.where(cod == i)[0][:cota] for i in range(1, len(BIOMAS) + 1)])
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(xy[k, 0]), float(xy[k, 1])]), {'b': int(cod[k])})
                                 for k in sel])


def conferir(asset):
    """Devolve (ok, erros, relatorio). `asset` é o id do asset salvo; aceita ee.Image para teste."""
    img = ee.Image(asset)
    erros, rel = [], {}
    info = img.getInfo() if isinstance(asset, str) else {
        'bands': [{'id': b, 'data_type': {'precision': 'float' if b.startswith('agb') else 'int'}}
                  for b in img.bandNames().getInfo()], 'properties': {'herb_ma_pampa': img.get('herb_ma_pampa').getInfo()}}
    bandas = {b['id']: b['data_type'] for b in info['bands']}
    esp_agb = [f'agb_{y}' for y in I1.ANOS]
    esp_fon = [f'fonte_{y}' for y in I1.ANOS]
    if sorted(bandas) != sorted(esp_agb + esp_fon):
        erros.append(f'bandas: {sorted(bandas)}')
    for b in esp_agb:
        t = bandas.get(b, {})
        if t.get('precision') != 'float':
            erros.append(f'{b} não é float32: {t}')
    for b in esp_fon:
        if bandas.get(b, {}).get('precision') != 'int':
            erros.append(f'{b} não é inteiro')
    rel['propriedade herb_ma_pampa'] = info.get('properties', {}).get('herb_ma_pampa')

    # mínimo e máximo de cada ano (pirâmide grosseira: pega valores extremos e negativos)
    mm = img.select(esp_agb).reduceRegion(ee.Reducer.minMax(), COL11.geometry(), 2000, maxPixels=1e10,
                                          bestEffort=True).getInfo()
    rel['minmax'] = mm
    for y in I1.ANOS:
        lo, hi = mm.get(f'agb_{y}_min'), mm.get(f'agb_{y}_max')
        if lo is not None and lo < 0:
            erros.append(f'agb_{y} negativo: {lo}')
        if hi is not None and hi > AGB_MAX:
            erros.append(f'agb_{y} acima do limite: {hi:.0f} > {AGB_MAX:.0f}')

    # cobertura em 30 m por amostra: pixels de cada bioma × grupo com valor
    pts = pontos_amostra()
    tabela = []
    for y in ANOS_COB:
        pilha = ee.Image.cat(I2.grupo(y).rename('g'), img.select(f'agb_{y}').mask().gt(0).unmask(0).rename('tem'))
        amostra = pilha.sampleRegions(pts, scale=30, projection=PROJ['crs']) \
            .filter(ee.Filter.gt('g', 0)) \
            .map(lambda f: f.set('bg', ee.Number(f.get('b')).multiply(10).add(f.get('g'))))
        d = amostra.reduceColumns(ee.Reducer.mean().combine(ee.Reducer.count(), '', True).group(1, 'bg'),
                                  ['tem', 'bg']).getInfo()
        for grp in d.get('groups', []):
            bg, f, n = int(grp['bg']), grp['mean'], grp['count']
            nome, g = BIOMAS[bg // 10 - 1], bg % 10
            tabela.append((y, nome, NOME_GRUPO.get(g, g), n, f))
            if n >= 50 and f < COB_MIN:
                erros.append(f'cobertura {nome} {NOME_GRUPO.get(g, g)} {y}: {f:.1%} (n={n})')
    rel['cobertura'] = sorted(tabela)
    return not erros, erros, rel


def imprimir_conferencia(asset, ok, erros, rel):
    print(f'\n== conferência de {asset}: {"PASSOU" if ok else "FALHOU"}')
    print('herb_ma_pampa =', rel.get('propriedade herb_ma_pampa'))
    for y, nome, g, n, f in rel.get('cobertura', []):
        print(f'  {y} {nome:15s} {g:12s} n={n:6d} com valor {f:6.1%}')
    for e in erros:
        print('  ERRO:', e)


# ---------------------------------------------------------------- etapas

ETAPAS = {'base': ('', None), 'ft01': ('_ft01', ''), 'ft02': ('_ft02', '_ft01')}   # sufixo de saída, sufixo da origem


def exportar(variante, nome, etapa):
    """Confere o asset de origem (se houver) e exporta uma etapa. Não sobrescreve asset existente."""
    suf, suf_origem = ETAPAS[etapa]
    item = nome + suf
    if existe(DEST + item):
        print('já existe', DEST + item)
        return
    origem = None
    if suf_origem is not None:
        origem = DEST + nome + suf_origem
        ok, erros, rel = conferir(origem)
        imprimir_conferencia(origem, ok, erros, rel)
        if [e for e in erros if not e.startswith('cobertura')]:
            print('NÃO EXPORTADO:', item)
            return
    print('ENVIADO', item, enviar(imagem(variante, etapa, origem), item))


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nomes', nargs='+', default=[], help='variante=nome, ex.: jong_bage=carbono_agb_integrado_...')
    ap.add_argument('--exportar', choices=list(ETAPAS))
    ap.add_argument('--conferir')
    a = ap.parse_args()
    if a.conferir:
        ok, erros, rel = conferir(a.conferir)
        imprimir_conferencia(a.conferir, ok, erros, rel)
        sys.exit(0 if ok else 1)
    nomes = dict(n.split('=', 1) for n in a.nomes) if a.nomes else dict(NOMES)
    for v in nomes:
        assert v in I1.HERB_MA_PAMPA, v
    falta = [n for n, p in I1.entradas() if not (p and existe(p))]
    print('plano:', {v: [DEST + n + s for s, _ in ETAPAS.values()] for v, n in nomes.items()})
    print('entradas que faltam:', falta or 'nenhuma')
    if not a.exportar:
        return
    if falta:
        sys.exit('ENTRADAS FALTANDO: nada foi exportado.')
    if not existe(DEST.rstrip('/')):
        sys.exit(f'PASTA {DEST} NÃO EXISTE.')
    for v, n in nomes.items():
        exportar(v, n, a.exportar)


if __name__ == '__main__':
    principal()
