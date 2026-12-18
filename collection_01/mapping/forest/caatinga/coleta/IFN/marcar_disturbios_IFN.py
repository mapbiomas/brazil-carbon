#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
marcar_disturbios_IFN.py
========================
Marca as parcelas IFN que tocam fogo ou desmatamento (MapBiomas) e diz em
que anos cada parcela deixa de valer como amostra. O AGB do IFN e o de 2018 e
se repete em todos os anos (covariaveis do ano).

Regra (v. 2026-11-01, "a partir do primeiro disturbio"): se a parcela sofreu o
primeiro disturbio no ano E, ela sai do treino/test de E em diante (E, E+1, ...).
Depois do fogo ou da supressao a parcela entra em recuperacao, e o que o campo
mediu deixa de descrever o que as covariaveis enxergam. Os anos ANTES de E
continuam valendo. Ex.: evento so em 2022 -> conta em 2016-2021, sai em
2022-2025. Eventos contados a partir de ANO_INICIO_EVENTOS = 2019: o campo de
2018 foi feito em parcelas sem fogo nem desmatamento naquele ano, e um evento
anterior (2016-2018) ja estava no AGB medido. Logo 2016, 2017 e 2018 nunca
excluem parcela; eventos antes de 2019 ficam no JSON so como informacao.
(Regra anterior: janela entre o ano-alvo e 2018 nos dois sentidos; para anos
>= 2018 da o mesmo resultado, muda so 2016/2017 e eventos antes do campo.)

Dois modos (menu):

  1) EXPORTAR (GEE): por bioma, cruza os poligonos das parcelas (com buffer
     BUFFER_M) com uma imagem binaria por ano (fogo_<ano>, desm_<ano>) e
     exporta 1 CSV para o Drive:
        pasta  : {BIOMA}_IFN_disturbios
        arquivo: disturbios_IFN_{BIOMA}.csv
        colunas: fid, fogo_<ano>..., desm_<ano>...   (0/1; 1 = toca)
     reduceRegions + Reducer.max nos POLIGONOS (regra 1: poligono pede
     reduceRegions). A subparcela tem 20 x 50 m, menor que a janela de pixels
     de 30 m: o buffer garante que ela "toque" os pixels vizinhos e que nenhum
     poligono saia sem pixel (valor nulo).

  2) MONTAR (local, sem GEE): le o CSV baixado (coloque em
     coleta/IFN/disturbios/disturbios_IFN_<BIOMA>.csv) e grava
        coleta/IFN/disturbios/disturbios_IFN_<BIOMA>.json
     {
       "bioma": "CAATINGA", "ano_ref": 2018, "buffer_m": 30, "anos_fonte": {...},
       "excluir":      {"2017": [fid, ...], ...},   # uniao fogo + desmatamento
       "excluir_fogo": {...}, "excluir_desm": {...}, # cada causa separada
       "eventos": {"<fid>": {"fogo": [anos], "desm": [anos]}}
     }
     e reconstroi, com todos os biomas ja montados na pasta,
        coleta/IFN/disturbios/excluir_IFN_por_bioma.json
     {"CAATINGA": {"2017": [fid, ...], ...}, "PANTANAL": {...}}
     = parcelas a tirar do treino em cada ano (uniao fogo + desmatamento).
     Grafico: grafico_disturbios_IFN.py.

  3) PUBLICAR (GEE): sobe todos os JSONs por bioma como 1 tabela,
        ASSET_EXCLUIR (.../COLLECTION_00/IFN_DISTURBIOS/excluir_IFN_disturbios_v1)
     1 feicao (sem geometria) por parcela com evento: bioma, fid, excl_<ano>
     (0/1, uniao), fogo_<ano>, desm_<ano>, fogo_anos, desm_anos. Parcela
     ausente = manter. Uso pelas equipes (Code Editor), ano 2024:
        var excl = ee.FeatureCollection(ASSET_EXCLUIR)
            .filter(ee.Filter.eq('bioma', 'CAATINGA'))
            .filter(ee.Filter.eq('excl_2024', 1))
            .aggregate_array('fid');
        var treino = ifn2024.filter(ee.Filter.inList('fid', excl).not());
     Python: o mesmo com ee.Filter.inList('fid', excl).Not().
     excl_<ano> = 1 se a parcela teve algum evento em ANO_INICIO_EVENTOS..ano
     (primeiro disturbio <= ano). fogo_<ano> / desm_<ano>: o mesmo por causa.

Os assets de fogo e desmatamento entram em ASSET_FOGO / ASSET_DESM. Cada um e
uma ee.Image com 1 banda por ano (nome em *_BANDA, com {ano}). Valores que
contam como disturbio: *_VALORES (None = qualquer valor > 0).

Uso:
  python marcar_disturbios_IFN.py                  # menu
  python marcar_disturbios_IFN.py --montar CSV     # modo 2 direto
"""
import argparse
import csv
import json
import os
import unicodedata

_HERE = os.path.dirname(os.path.abspath(__file__))

# ── Config ────────────────────────────────────────────────────────────
ASSET_PARCELAS = 'projects/ee-ipam/assets/IFN/IFN_2026_BR_PLOTS-v13'
FID_PROP = 'fid'
IDIFN_JSON = os.path.join(_HERE, 'idIFN_biomas.json')
# CSVs baixados do Drive e JSONs gerados ficam aqui.
DIR_DIST = os.path.join(_HERE, 'disturbios')
# {BIOMA: {ano: [fid]}} com todos os biomas ja montados (uniao fogo + desm).
ARQ_CONSOLIDADO = 'excluir_IFN_por_bioma.json'
# Asset compartilhado com as outras equipes (modo 3). Id estavel: mudou a
# regra (buffer, janela, fontes)? Suba a versao no nome em vez de sobrescrever.
ASSET_EXCLUIR = ('projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/'
                 'IFN_DISTURBIOS/excluir_IFN_disturbios_v1')

ANO_REF = 2018
ANOS_ALVO = [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
# Primeiro ano em que um evento conta. A parcela sai do ano do 1o evento em diante.
# 2019: o campo de 2018 foi feito em parcelas sem fogo/desmatamento no ano, e o
# que aconteceu antes ja esta no AGB medido (decisao 2026-11-01).
ANO_INICIO_EVENTOS = 2019
REGRA = ('a partir do primeiro disturbio: parcela com evento no ano E sai dos anos '
         f'>= E; eventos contados desde {ANO_INICIO_EVENTOS}')
GEOM_FICTICIA = [0, 0]   # export de tabela exige geometria; sem significado
BUFFER_M = 30          # "tocar" = cruzar o poligono com buffer de 1 pixel
ESCALA = 30

# MapBiomas Fogo col. 5.1: area queimada anual (banda burned_area_<ano>).
ASSET_FOGO = ('projects/mapbiomas-public/assets/brazil/fire/collection5_1/'
              'mapbiomas_fire_collection51_annual_burned_v1')
FOGO_BANDA = 'burned_area_{ano}'
FOGO_VALORES = None    # None = qualquer valor > 0 e queimada

# MapBiomas col. 11, desmatamento x vegetacao secundaria (classification_<ano>):
#   4 = supressao de vegetacao primaria, 6 = supressao de vegetacao secundaria.
ASSET_DESM = ('projects/mapbiomas-public/assets/brazil/lulc/collection11/'
              'mapbiomas_brazil_collection11_deforestation_secondary_vegetation_v5')
DESM_BANDA = 'classification_{ano}'
DESM_VALORES = [4, 6]

FONTES = {
    'fogo': (lambda: ASSET_FOGO, FOGO_BANDA, lambda: FOGO_VALORES),
    'desm': (lambda: ASSET_DESM, DESM_BANDA, lambda: DESM_VALORES),
}


def slug(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (igual ao normalize_bioma do coletor)."""
    nfkd = unicodedata.normalize('NFKD', name)
    return ''.join(c for c in nfkd if not unicodedata.combining(c)).upper().replace(' ', '')


def anos_janela(ano):
    """Anos de disturbio que invalidam a parcela no ano-alvo `ano`: qualquer
    evento de ANO_INICIO_EVENTOS ate `ano` (a parcela sai do 1o evento em diante)."""
    return list(range(ANO_INICIO_EVENTOS, ano + 1))


def anos_necessarios():
    return sorted({y for a in ANOS_ALVO for y in anos_janela(a)})


def escolher_bioma(idmap):
    biomas = list(idmap.keys())
    for i, b in enumerate(biomas):
        print(f'  [{i}] {b} ({len(idmap[b])} parcelas)')
    while True:
        esc = input('escolha o bioma (nome ou index): ').strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas):
            return biomas[int(esc)]
        m = [b for b in biomas if slug(b) == slug(esc)]
        if m:
            return m[0]
        print('  bioma invalido; tente de novo.')


# ── Modo 1: GEE ───────────────────────────────────────────────────────
def imagem_binaria(ee, nome, anos):
    """Imagem com bandas <nome>_<ano> (0/1) so para os anos que o asset tem."""
    get_asset, banda_tpl, get_vals = FONTES[nome]
    asset, valores = get_asset(), get_vals()
    if not asset:
        raise SystemExit(f'[erro] preencha ASSET_{nome.upper()} no topo do script.')
    img = ee.Image(asset)
    disp = set(img.bandNames().getInfo())
    bandas, faltam = [], []
    for y in anos:
        b = banda_tpl.format(ano=y)
        if b not in disp:
            faltam.append(y)
            continue
        src = img.select(b)
        if valores:
            m = src.remap(list(valores), [1] * len(valores), 0)
        else:
            m = src.gt(0)
        bandas.append(m.unmask(0).rename(f'{nome}_{y}').toByte())
    if faltam:
        print(f'  [aviso] {nome}: sem banda para {faltam} -> esses anos ficam fora '
              f'(coluna ausente no CSV; o modo 2 avisa).')
    if not bandas:
        raise SystemExit(f'[erro] {nome}: nenhuma banda encontrada; confira {nome.upper()}_BANDA.')
    return ee.Image.cat(bandas)


def exportar(bioma, fids):
    import ee
    ee.Initialize(project='mapbiomas-brazil')
    anos = anos_necessarios()
    print(f'anos de disturbio necessarios: {anos[0]}..{anos[-1]}')
    stack = imagem_binaria(ee, 'fogo', anos).addBands(imagem_binaria(ee, 'desm', anos))
    bandas = stack.bandNames().getInfo()

    parcelas = (ee.FeatureCollection(ASSET_PARCELAS)
                .filter(ee.Filter.inList(FID_PROP, fids))
                .map(lambda f: ee.Feature(f.geometry().buffer(BUFFER_M),
                                          {FID_PROP: f.get(FID_PROP)})))
    red = stack.reduceRegions(collection=parcelas, reducer=ee.Reducer.max(),
                              scale=ESCALA, tileScale=4)
    # Reducer.max com 1 banda nomeia a saida 'max'; com varias, usa o nome da banda.
    red = red.select([FID_PROP] + bandas, retainGeometry=False)

    bU = slug(bioma)
    nome = f'disturbios_IFN_{bU}'
    ee.batch.Export.table.toDrive(
        collection=red, description=nome, folder=f'{bU}_IFN_disturbios',
        fileNamePrefix=nome, fileFormat='CSV',
        selectors=[FID_PROP] + bandas,
    ).start()
    print(f'task {nome} enviada ({len(fids)} parcelas, {len(bandas)} bandas, '
          f'buffer {BUFFER_M} m). Baixe o CSV e rode o modo 2.')


# ── Modo 2: local ─────────────────────────────────────────────────────
def montar(csv_path, bioma_slug=None):
    with open(csv_path, newline='') as fh:
        linhas = list(csv.DictReader(fh))
    if not linhas:
        raise SystemExit(f'[erro] CSV vazio: {csv_path}')
    cols = linhas[0].keys()
    anos_fonte = {n: sorted(int(c.split('_')[1]) for c in cols if c.startswith(n + '_'))
                  for n in FONTES}

    def flag(v):
        try:
            return float(v) > 0
        except (TypeError, ValueError):
            return False          # nulo = sem pixel = sem evento registrado

    eventos = {}
    for r in linhas:
        fid = str(int(float(r[FID_PROP])))
        ev = {n: [y for y in anos_fonte[n] if flag(r.get(f'{n}_{y}'))] for n in FONTES}
        if ev['fogo'] or ev['desm']:
            eventos[fid] = ev

    # Por ano-alvo: so fogo, so desmatamento e a uniao (o que sai do treino).
    excluir, excl_fogo, excl_desm, sem_dado = {}, {}, {}, {}
    for a in ANOS_ALVO:
        jan = set(anos_janela(a))
        k = str(a)
        sem_dado[k] = {n: sorted(jan - set(anos_fonte[n])) for n in FONTES}
        excl_fogo[k] = sorted(int(f) for f, ev in eventos.items() if jan & set(ev['fogo']))
        excl_desm[k] = sorted(int(f) for f, ev in eventos.items() if jan & set(ev['desm']))
        excluir[k] = sorted(set(excl_fogo[k]) | set(excl_desm[k]))

    bU = bioma_slug or os.path.basename(csv_path).split('disturbios_IFN_')[-1].split('.')[0]
    os.makedirs(DIR_DIST, exist_ok=True)
    out = os.path.join(DIR_DIST, f'disturbios_IFN_{bU}.json')
    with open(out, 'w') as fh:
        json.dump({
            'bioma': bU, 'ano_ref': ANO_REF, 'buffer_m': BUFFER_M,
            'janela': REGRA, 'ano_inicio_eventos': ANO_INICIO_EVENTOS,
            'primeiro_evento': {f: min(y for y in ev['fogo'] + ev['desm']
                                       if y >= ANO_INICIO_EVENTOS)
                                for f, ev in eventos.items()
                                if any(y >= ANO_INICIO_EVENTOS for y in ev['fogo'] + ev['desm'])},
            'anos_fonte': anos_fonte, 'anos_sem_fonte': sem_dado,
            'n_parcelas': len(linhas),
            'excluir': excluir,            # uniao fogo + desmatamento
            'excluir_fogo': excl_fogo,
            'excluir_desm': excl_desm,
            'eventos': eventos,
        }, fh, indent=1)

    tot = len(linhas)
    pct = lambda n: f'{n:>5} {100 * n / tot:>5.1f}%'
    print(f'{tot} parcelas; {len(eventos)} com algum evento.')
    print(f'{"ano":>6} {"fogo":>12} {"desmatamento":>12} {"uniao":>12}  sem fonte na janela')
    for a in ANOS_ALVO:
        k = str(a)
        falta = {n: v for n, v in sem_dado[k].items() if v}
        print(f'{a:>6} {pct(len(excl_fogo[k])):>12} {pct(len(excl_desm[k])):>12} '
              f'{pct(len(excluir[k])):>12}  {falta or ""}')
    print(f'gravado: {out}')
    consolidar()


def consolidar():
    """Junta os JSONs por bioma em {BIOMA: {ano: [fid, ...]}} (uniao fogo +
    desmatamento): parcelas a excluir do conjunto de treino em cada ano.
    Reconstroi a partir dos arquivos no disco (nao faz merge no anterior)."""
    todos = {}
    for nome in sorted(os.listdir(DIR_DIST)):
        if not (nome.startswith('disturbios_IFN_') and nome.endswith('.json')):
            continue
        with open(os.path.join(DIR_DIST, nome)) as fh:
            d = json.load(fh)
        bU = d.get('bioma') or nome[len('disturbios_IFN_'):-len('.json')]
        todos[bU] = d['excluir']
    out = os.path.join(DIR_DIST, ARQ_CONSOLIDADO)
    with open(out, 'w') as fh:
        json.dump(todos, fh, indent=1)
    print(f'consolidado ({", ".join(todos)}): {out}')


# ── Modo 3: publicar asset para as outras equipes ─────────────────────
def publicar(asset_id=ASSET_EXCLUIR):
    """Sobe os JSONs por bioma como 1 tabela no GEE.

    O Export.table.toAsset nao aceita feicao sem geometria: todas recebem o
    ponto ficticio GEOM_FICTICIA (0, 0). A geometria nao tem significado; o
    cruzamento com as amostras e por 'fid' (e 'bioma').

    1 feicao por parcela COM algum evento (as demais nao aparecem = manter):
      bioma, fid, excl_<ano> (0/1, uniao fogo + desmatamento, o que sai do
      treino), fogo_<ano> e desm_<ano> (0/1, cada causa no ano-alvo),
      fogo_anos / desm_anos (texto 'a,b,c': anos dos eventos).
    Propriedades do asset: ano_ref, buffer_m, janela, fontes, biomas.
    """
    import ee
    ee.Initialize(project='mapbiomas-brazil')

    feats, biomas, anos = [], [], set()
    meta = {}
    for nome in sorted(os.listdir(DIR_DIST)):
        if not (nome.startswith('disturbios_IFN_') and nome.endswith('.json')):
            continue
        with open(os.path.join(DIR_DIST, nome)) as fh:
            d = json.load(fh)
        if 'excluir_fogo' not in d:
            print(f'[aviso] {nome} sem excluir_fogo/excluir_desm: refaca o modo 2; pulando.')
            continue
        if d.get('janela') != REGRA:
            print(f'[aviso] {nome} foi montado com a regra antiga ({d.get("janela")!r}): '
                  f'refaca o modo 2 (o CSV do Drive serve, nao precisa reexportar); pulando.')
            continue
        bU = d.get('bioma') or nome[len('disturbios_IFN_'):-len('.json')]
        biomas.append(bU)
        meta = {'ano_ref': d['ano_ref'], 'buffer_m': d['buffer_m'], 'janela': d['janela']}
        sets = {k: {a: set(v) for a, v in d[k].items()}
                for k in ('excluir', 'excluir_fogo', 'excluir_desm')}
        anos |= set(d['excluir'])
        for fid, ev in d['eventos'].items():
            if fid not in d['primeiro_evento']:
                continue          # so eventos antes de ANO_INICIO_EVENTOS: fica em todos os anos
            f = int(fid)
            props = {'bioma': bU, 'fid': f,
                     'ano_1o_evento': d['primeiro_evento'][fid],
                     'fogo_anos': ','.join(map(str, ev['fogo'])),
                     'desm_anos': ','.join(map(str, ev['desm']))}
            for a in d['excluir']:
                props[f'excl_{a}'] = int(f in sets['excluir'][a])
                props[f'fogo_{a}'] = int(f in sets['excluir_fogo'][a])
                props[f'desm_{a}'] = int(f in sets['excluir_desm'][a])
            feats.append(ee.Feature(ee.Geometry.Point(GEOM_FICTICIA), props))
    if not feats:
        raise SystemExit('[erro] nenhum JSON por bioma utilizavel; rode o modo 2 antes.')

    fc = ee.FeatureCollection(feats).set({
        **meta, 'biomas': ','.join(biomas),
        'anos': ','.join(sorted(anos)),
        'fontes': 'MapBiomas Fogo col5.1 annual_burned (>0); MapBiomas col11 '
                  'deforestation_secondary_vegetation v5 (classes 4, 6)',
        'regra': 'parcela listada com excl_<ano>=1 sai do treino/test do ano '
                 '(excl_<ano>=1 a partir de ano_1o_evento); parcela ausente = manter',
        'geometria': 'ponto ficticio (0, 0) em todas as feicoes; juntar por fid',
    })

    pasta = asset_id.rsplit('/', 1)[0]
    try:
        ee.data.createAsset({'type': 'FOLDER'}, pasta)
        print('pasta criada ->', pasta)
    except ee.EEException:
        pass
    try:
        ee.data.getAsset(asset_id)
        existe = True
    except ee.EEException:
        existe = False
    if existe:
        r = input(f'{asset_id} ja existe. Apagar e recriar? [s/N]: ').strip().lower()
        if r != 's':
            print('nada feito. Para manter o antigo, suba a versao em ASSET_EXCLUIR.')
            return
        ee.data.deleteAsset(asset_id)
        print('apagado ->', asset_id)

    ee.batch.Export.table.toAsset(
        collection=fc, description=asset_id.rsplit('/', 1)[-1], assetId=asset_id,
    ).start()
    print(f'task enviada: {len(feats)} parcelas com evento, biomas {biomas} -> {asset_id}')
    print('Depois de pronta: dar leitura as equipes (ACL) neste asset.')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--montar', metavar='CSV', help='modo 2 direto com o CSV baixado')
    ap.add_argument('--bioma', help='slug do bioma no nome do JSON (padrao: tirado do CSV)')
    ap.add_argument('--consolidar', action='store_true',
                    help=f'so refaz {ARQ_CONSOLIDADO} a partir dos JSONs por bioma')
    args = ap.parse_args()
    if args.consolidar:
        return consolidar()
    if args.montar:
        return montar(args.montar, args.bioma)

    modo = input('modo [1 exportar (GEE) / 2 montar JSON do CSV / '
                 '3 publicar asset p/ equipes]: ').strip()
    if modo == '3':
        return publicar()
    with open(IDIFN_JSON) as fh:
        idmap = json.load(fh)
    bioma = escolher_bioma(idmap)
    if modo == '2':
        padrao = os.path.join(DIR_DIST, f'disturbios_IFN_{slug(bioma)}.csv')
        txt = input(f'caminho do CSV (ENTER = {padrao}): ').strip()
        return montar(txt or padrao, slug(bioma))
    exportar(bioma, idmap[bioma])


if __name__ == '__main__':
    main()
