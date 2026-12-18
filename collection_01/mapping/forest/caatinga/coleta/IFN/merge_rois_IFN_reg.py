#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
@author: geodatin

merge_rois_IFN_reg.py
=====================
Agrupa as amostras IFN por PARCELA (covar_IFN_<fid>, 5 pontos cada) em ROIs por
REGIAO do bioma, marcando cada ponto com 'is_train' pelo split espacial das
grades. Copia de merge_rois_from_Grade_Basin_to_bacias.py adaptada ao IFN.

Os pontos IFN NAO tem o id da grade nas propriedades. Por isso o lado
(train/test) e decidido por GEOMETRIA, por regiao inteira (nao grade a grade):
  - FC das grades TRAIN da regiao -> filterBounds nos pontos -> is_train = True
  - FC das grades TEST  da regiao -> filterBounds nos pontos -> is_train = False
  - merge dos dois -> 1 FeatureCollection por regiao.

Caminhos (por bioma):
  .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/covar_gedi_IFN/covar_IFN_<fid>      (entrada)
  .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/covar_gedi_IFN_merged               (opcional)
  .../COLLECTION_00/{BIOMA}_FOREST/SAMPLES/rois_regions/ifn_florest/rois_regiao_IFN_<id> (saida)

Entradas (em Florestas/dados/grids/):
  - grids_by_biome.json        : {grids_by_biome: {bioma: [indice]}}
  - dict_regions_<bioma>.json  : {id_regiao: [indices de grade]} (make_dictGrade_bacias.py)
  - grids_split_<bioma>.json   : {test:[...], train:[...]} (split_grids_train_test.py)

Regras:
  - Grade de fronteira presente em 2+ regioes do dict: os pontos entram em cada
    regiao (mesmo comportamento do merge GEDI).
  - Ponto exatamente na divisa entre grade train e grade test: fica so no train
    (o lado test exclui pontos que caem nas grades train da regiao).
  - Grades de borda do bioma (fora do grids_split_<bioma>.json porque o
    centroids_by_biome.csv as pos em outro bioma) herdam train/test do split
    do bioma vizinho (ex.: Pantanal usa Cerrado/Amazonia nessas grades).
  - Pontos fora das grades do split nao entram em nenhuma regiao.
  - Prop 'regiao_merge' = id da regiao ('regiao' ja vem da coleta IFN).
  - Filtro --min-floresta (padrao 100): so pontos com pct_floresta >= valor.
    Aplicado na etapa por regiao; o asset consolidado guarda todas as parcelas
    e todas as props (pct_antropico/pct_floresta/pct_vegherbarb inclusive).
  - Pasta de saida --pasta-saida (padrao ifn_florest). Resgate das parcelas
    nao florestais (pct_floresta < 100): rodar com --min-floresta 0 e
    --pasta-saida ifn_todas, sem tocar no ifn_florest usado pelo 2A/4D/4F.
  - Props gravadas em cada ponto: 'classe_parcela' ('floresta' = 100,
    'mista' = 0-100, 'nao_floresta' = 0, pelo pct_floresta de 2018) e
    'resgatada' (1 se pct_floresta < 100, isto e, fora do ifn_florest antigo).

Uso:
  Interativo: `python merge_rois_IFN_reg.py` sem argumentos pergunta bioma,
  modo (consolidar / merge por regiao), fonte, regioes, pct_floresta minimo e
  contagem via input(). Ou passe os argumentos direto:
  1. (opcional, recomendado) consolidar as parcelas num asset unico:
       python merge_rois_IFN_reg.py --bioma Caatinga --consolidar
     espere a task terminar, depois:
  2. python merge_rois_IFN_reg.py --bioma Caatinga --usar-merged
     (sem --usar-merged le as covar_IFN_* direto, mais lento)
  Resgate (todas as parcelas, pasta separada):
     a) coletar as parcelas apagadas (pct_floresta < 100):
        collect_covars_IFN_fromParcelas.py modo 1 -> [f] faltantes
        (mesma hls_versao das salvas);
     b) consolidar num asset NOVO (o antigo nao tem as resgatadas):
        python merge_rois_IFN_reg.py --bioma Caatinga --consolidar \
            --merged-nome covar_gedi_IFN_merged_v2
     c) python merge_rois_IFN_reg.py --bioma Caatinga --usar-merged \
            --merged-nome covar_gedi_IFN_merged_v2 --min-floresta 0 \
            --pasta-saida ifn_todas --juntar-com ifn_florest --regioes 7411  # teste
        depois sem --regioes. O _v2 so tem as recoletadas; as 100% floresta
        vem da regiao pronta em ifn_florest (--juntar-com).

Saida extra: dados/grids/samples_IFN_por_regiao_<bioma>[_<pasta>].csv
  (id_regiao, n_train, n_test, n_total, n_fid, n_fid_resgatada); o sufixo
  _<pasta> so aparece quando a pasta nao e ifn_florest.

Retomavel: regiao com asset de saida ja materializado nao e reexportada.
"""

import argparse
import csv
import json
import os
import re
import sys
import unicodedata

import ee

_HERE = os.path.dirname(os.path.abspath(__file__))
_DADOS = os.path.join(os.path.dirname(os.path.dirname(_HERE)), 'dados', 'grids')  # Florestas/dados/grids

projAccount = 'mapbiomas-brazil'

try:
    ee.Initialize(project=projAccount)
    print('The Earth Engine package initialized successfully!')
except ee.EEException:
    print('The Earth Engine package failed to initialize!')
    raise


GRID_ASSET = 'projects/nexgenmap/SAD_MapBiomas/DL/SHP_grades_BR_35pathces_AllBrV3'
GRID_ID = 'indice'
PARCELA_PREFIX = 'covar_IFN_'        # nomes gerados por collect_covars_IFN_fromParcelas.py
REGION_PREFIX = 'rois_regiao_IFN_'   # 1 asset por regiao
OUT_SUBFOLDER = 'ifn_florest'        # dentro de rois_regions/


# ---------------------------------------------------------------------------
# Nomes / caminhos
# ---------------------------------------------------------------------------
def normalize_bioma(name):
    """'Mata Atlantica' -> 'MATAATLANTICA' (maiusculo, sem acento, sem espaco)."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().replace(' ', '')


def slug_file(name):
    """Slug p/ nome de arquivo (casa com grids_split_<slug>): sem acento, espaco->_."""
    nfkd = unicodedata.normalize('NFKD', name)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return '_'.join(sem_acento.split())


def slug_id(s):
    """Slug seguro p/ id de regiao em nome de asset."""
    return re.sub(r'[^A-Za-z0-9]+', '_', str(s)).strip('_')


def _bioma_samples_dir(name_bioma):
    biomaU = normalize_bioma(name_bioma)
    return (f"projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
            f"{biomaU}_FOREST/SAMPLES")


def covar_ifn_input(name_bioma):
    return _bioma_samples_dir(name_bioma) + '/covar_gedi_IFN'


MERGED_NOME = 'covar_gedi_IFN_merged'


def covar_ifn_merged(name_bioma, nome=MERGED_NOME):
    # Fora da pasta covar_gedi_IFN para nao casar com o prefixo covar_IFN_.
    return _bioma_samples_dir(name_bioma) + '/' + nome


def rois_ifn_out(name_bioma, subpasta=OUT_SUBFOLDER):
    return _bioma_samples_dir(name_bioma) + '/rois_regions/' + subpasta


def marcar_classe_parcela(ft):
    """'classe_parcela' e 'resgatada' pelo pct_floresta (2018) da parcela."""
    pct = ee.Number(ft.get('pct_floresta'))
    classe = ee.Algorithms.If(pct.gte(100), 'floresta',
                              ee.Algorithms.If(pct.lte(0), 'nao_floresta', 'mista'))
    return ft.set('classe_parcela', classe, 'resgatada', pct.lt(100).toInt())


# ---------------------------------------------------------------------------
# Listagem de assets (tolerante a versao da API)
# ---------------------------------------------------------------------------
def _list_assets(folder, token=None):
    params = {'pageToken': token} if token else {}
    try:
        return ee.data.listAssets({'parent': folder, **params})
    except TypeError:
        return ee.data.listAssets(folder, params)


def listar_parcelas(folder):
    """Ids completos das FCs covar_IFN_<fid> existentes em `folder` (paginado)."""
    ids = []
    token = None
    while True:
        try:
            resp = _list_assets(folder, token)
        except ee.EEException as e:
            sys.exit(f"[erro] nao listou {folder}: {e}")
        for a in resp.get('assets', []):
            nome = a['name'].split('/')[-1]
            if nome.startswith(PARCELA_PREFIX):
                ids.append(a.get('id') or a['name'].replace('projects/earthengine-legacy/assets/', ''))
        token = resp.get('nextPageToken')
        if not token:
            break
    return ids


def asset_existe(asset_id):
    """True so se o asset ja existe DE FATO (materializado) na saida."""
    try:
        ee.data.getAsset(asset_id)
        return True
    except ee.EEException:
        return False


def garantir_pasta(asset_id):
    """Cria FOLDER se nao existir (idempotente)."""
    try:
        ee.data.createAsset({'type': 'FOLDER'}, asset_id)
    except ee.EEException:
        pass  # ja existe


# ---------------------------------------------------------------------------
# Pontos IFN do bioma
# ---------------------------------------------------------------------------
def pontos_por_parcela(in_folder):
    """Flatten de todas as covar_IFN_* da pasta do bioma."""
    parcelas = listar_parcelas(in_folder)
    print(f"parcelas com asset em covar_gedi_IFN: {len(parcelas)}")
    if not parcelas:
        sys.exit("[erro] nenhuma parcela encontrada; nada a mesclar.")
    return ee.FeatureCollection([ee.FeatureCollection(p) for p in parcelas]).flatten()


def consolidar(bioma, nome=MERGED_NOME):
    """Exporta 1 asset unico com todos os pontos IFN do bioma e sai."""
    target = covar_ifn_merged(bioma, nome)
    if asset_existe(target):
        sys.exit(f"[info] {target} ja existe; rode com --usar-merged "
                 f"ou consolide com outro --merged-nome (ex.: {MERGED_NOME}_v2).")
    pontos = pontos_por_parcela(covar_ifn_input(bioma))
    name_exp = nome + '_' + normalize_bioma(bioma)
    ee.batch.Export.table.toAsset(
        collection=pontos,
        description=name_exp,
        assetId=target,
    ).start()
    print(f"task {name_exp} -> {target}")
    print("espere terminar e rode de novo com --usar-merged.")


# ---------------------------------------------------------------------------
# Regiao: train/test por geometria + export + contagem
# ---------------------------------------------------------------------------
def completar_split_borda(grades_bioma, sl, train_set, test_set):
    """Completa train_set/test_set (in-place) com as grades de borda do bioma.

    O centroids_by_biome.csv poe cada grade de borda so no primeiro bioma, entao
    o grids_split_<bioma>.json nao traz essas grades. Aqui elas herdam o lado
    (train/test) do split do bioma vizinho, o mesmo usado pelo GEDI.
    """
    faltam = {int(g) for g in grades_bioma} - train_set - test_set
    if not faltam:
        return
    print(f"  {len(faltam)} grades do bioma fora do split proprio; "
          f"buscando nos splits dos outros biomas")
    for nome in sorted(os.listdir(_DADOS)):
        if (not nome.startswith('grids_split_') or not nome.endswith('.json')
                or nome == f'grids_split_{sl}.json'):
            continue
        with open(os.path.join(_DADOS, nome), encoding='utf-8') as fp:
            outro = json.load(fp)
        tr = faltam & {int(i) for i in outro.get('train', [])}
        te = faltam & {int(i) for i in outro.get('test', [])}
        if tr or te:
            print(f"    {nome}: {len(tr)} train / {len(te)} test")
        train_set |= tr
        test_set |= te
        faltam -= tr | te
    if faltam:
        print(f"  [aviso] {len(faltam)} grades sem split em nenhum bioma: {sorted(faltam)}")


def montar_regiao(pontos, grid, regiao, gr_train, gr_test):
    """FC da regiao com 'is_train' (True/False) e 'regiao_merge'."""
    fc_train = grid.filter(ee.Filter.inList(GRID_ID, gr_train))
    fc_test = grid.filter(ee.Filter.inList(GRID_ID, gr_test))

    ifn_train = (pontos.filterBounds(fc_train)
                 .map(lambda ft: ft.set('is_train', True)))

    ifn_test = pontos.filterBounds(fc_test)
    if gr_train:
        # Ponto na divisa train/test fica so no train.
        ifn_test = ifn_test.filter(ee.Filter.bounds(fc_train.geometry()).Not())
    ifn_test = ifn_test.map(lambda ft: ft.set('is_train', False))

    fc_reg = ifn_train.merge(ifn_test).map(lambda ft: ft.set('regiao_merge', regiao))
    return fc_reg, ifn_train, ifn_test


def contar(fc_reg):
    """Pontos train/test, fid distintos e fid resgatados (pct_floresta < 100).
    is_train pelo histograma (o tipo gravado no asset pode variar)."""
    hist = ee.Dictionary(fc_reg.aggregate_histogram('is_train'))
    return ee.Dictionary({
        'tr': hist.get('true', 0),
        'te': hist.get('false', 0),
        'fid': fc_reg.aggregate_count_distinct('fid'),
        'res': fc_reg.filter(ee.Filter.eq('resgatada', 1))
                     .aggregate_count_distinct('fid'),
    })


def escolher_bioma(gj, cli_bioma):
    """Bioma via --bioma/env; senao menu numerado (nome ou index)."""
    biomas = list(gj['grids_by_biome'].keys())

    alvo = cli_bioma or os.environ.get('BIOMA')
    if alvo:
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(alvo)]
        assert match, f"bioma {alvo!r} nao esta em grids_by_biome.json ({biomas})"
        return match[0]

    print("Biomas disponiveis:")
    for i, b in enumerate(biomas):
        print(f"  [{i}] {b}  ({len(gj['grids_by_biome'][b])} grades)")
    while True:
        esc = input("escolha o bioma (nome ou index): ").strip()
        if esc.isdigit() and 0 <= int(esc) < len(biomas):
            return biomas[int(esc)]
        match = [b for b in biomas if normalize_bioma(b) == normalize_bioma(esc)]
        if match:
            return match[0]
        print("  bioma invalido; tente de novo.")


def _perguntar_sim(msg, padrao=True):
    """Pergunta s/n; enter = padrao."""
    while True:
        esc = input(msg).strip().lower()
        if not esc:
            return padrao
        if esc in ('s', 'sim', 'y'):
            return True
        if esc in ('n', 'nao', 'não'):
            return False
        print("  responda s ou n.")


def _perguntar_num(msg, padrao):
    """Pergunta um numero; enter = padrao."""
    while True:
        esc = input(msg).strip().replace(',', '.')
        if not esc:
            return padrao
        try:
            return float(esc)
        except ValueError:
            print("  valor invalido; digite um numero.")


# ============================================================================
# MAIN
# ============================================================================
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bioma', default=None, help='bioma alvo (padrao: env BIOMA ou prompt)')
    ap.add_argument('--consolidar', action='store_true',
                    help='so exporta o asset unico covar_gedi_IFN_merged e sai')
    ap.add_argument('--usar-merged', action='store_true',
                    help='le os pontos de covar_gedi_IFN_merged (rode --consolidar antes)')
    ap.add_argument('--min-floresta', type=float, default=100,
                    help='so pontos com pct_floresta >= valor (padrao: 100; 0 desliga). '
                         'Aplicado na etapa por regiao; o --consolidar exporta tudo.')
    ap.add_argument('--merged-nome', default=MERGED_NOME,
                    help=f'nome do asset consolidado em SAMPLES/ (padrao: {MERGED_NOME}; '
                         'depois de coletar parcelas novas use outro, ex. _v2)')
    ap.add_argument('--pasta-saida', default=OUT_SUBFOLDER,
                    help=f'subpasta de rois_regions/ (padrao: {OUT_SUBFOLDER}; '
                         'resgate das nao florestais: ifn_todas)')
    ap.add_argument('--juntar-com', default=None,
                    help='subpasta de rois_regions/ cuja regiao pronta entra junto '
                         '(ex.: ifn_florest); fid repetido fica so a versao dela')
    ap.add_argument('--sem-contagem', action='store_true',
                    help='nao faz a contagem (getInfo) por regiao; so exporta')
    ap.add_argument('--regioes', default=None,
                    help='ids de regiao separados por virgula (padrao: todas). '
                         'Use para testar 1 regiao antes de soltar o bioma.')
    args = ap.parse_args()
    # Sem argumentos na linha de comando -> parametros via input().
    interativo = len(sys.argv) == 1

    with open(os.path.join(_DADOS, 'grids_by_biome.json'), encoding='utf-8') as fp:
        gj = json.load(fp)
    bioma = escolher_bioma(gj, args.bioma)
    sl = slug_file(bioma)
    print(f"bioma selecionado: {bioma}  ({normalize_bioma(bioma)})")

    if interativo:
        print("Modos:")
        print("  [1] consolidar  (exporta covar_gedi_IFN_merged e sai)")
        print("  [2] merge por regiao  (exporta rois_regions/ifn_florest)")
        while True:
            esc = input("escolha o modo (padrao 2): ").strip() or '2'
            if esc in ('1', '2'):
                break
            print("  modo invalido; digite 1 ou 2.")
        args.consolidar = esc == '1'
        args.merged_nome = input(
            f"nome do asset consolidado (ENTER = {MERGED_NOME}): ").strip() or MERGED_NOME

    if args.consolidar:
        consolidar(bioma, args.merged_nome)
        return

    dict_path = os.path.join(_DADOS, f'dict_regions_{sl}.json')
    split_path = os.path.join(_DADOS, f'grids_split_{sl}.json')
    if not os.path.exists(dict_path):
        sys.exit(f"[erro] falta {dict_path}. Rode make_dictGrade_bacias.py "
                 f"para o bioma {bioma} primeiro.")
    if not os.path.exists(split_path):
        sys.exit(f"[erro] falta {split_path}. Rode split_grids_train_test.py "
                 f"para o bioma {bioma} primeiro.")

    with open(dict_path, encoding='utf-8') as fp:
        dict_regions = json.load(fp)
    with open(split_path, encoding='utf-8') as fp:
        split = json.load(fp)
    train_set = {int(i) for i in split.get('train', [])}
    test_set = {int(i) for i in split.get('test', [])}
    completar_split_borda(gj['grids_by_biome'][bioma], sl, train_set, test_set)
    print(f"regioes: {len(dict_regions)} | train grids: {len(train_set)} | "
          f"test grids: {len(test_set)}")

    if interativo:
        args.usar_merged = _perguntar_sim(
            f"ler do asset consolidado {args.merged_nome}? [S/n]: ", True)
        print(f"ids de regiao disponiveis: {', '.join(map(str, dict_regions))}")
        args.regioes = input("regioes separadas por virgula (enter = todas): ").strip() or None
        args.min_floresta = _perguntar_num(
            "pct_floresta minimo (enter = 100; 0 desliga): ", 100)
        padrao_pasta = OUT_SUBFOLDER if args.min_floresta >= 100 else 'ifn_todas'
        args.pasta_saida = input(
            f"subpasta de saida em rois_regions/ (enter = {padrao_pasta}): "
        ).strip() or padrao_pasta
        padrao_junt = OUT_SUBFOLDER if args.pasta_saida != OUT_SUBFOLDER else '-'
        resp = input(f"juntar com a regiao pronta de qual subpasta "
                     f"(ENTER = {padrao_junt}; '-' = nenhuma): ").strip() or padrao_junt
        args.juntar_com = None if resp == '-' else resp
        args.sem_contagem = not _perguntar_sim(
            "contar amostras e gravar CSV? [S/n]: ", True)

    if args.regioes:
        alvo = {r.strip() for r in args.regioes.split(',') if r.strip()}
        faltam = alvo - {str(k) for k in dict_regions}
        if faltam:
            print(f"  [aviso] regioes fora do dict, ignoradas: {sorted(faltam)}")
        dict_regions = {k: v for k, v in dict_regions.items() if str(k) in alvo}
        if not dict_regions:
            sys.exit("[erro] nenhuma regiao valida no recorte.")
        print(f"recorte de regioes: {list(dict_regions)}")

    # Pontos IFN do bioma.
    if args.usar_merged:
        merged = covar_ifn_merged(bioma, args.merged_nome)
        if not asset_existe(merged):
            sys.exit(f"[erro] {merged} nao existe; rode --consolidar e espere a task.")
        pontos = ee.FeatureCollection(merged)
        print(f"pontos IFN de: {merged}")
    else:
        pontos = pontos_por_parcela(covar_ifn_input(bioma))

    # ifn_florest e a entrada do 2A/4D/4F e do Modo 2 (reamostra por ano):
    # nao misturar parcelas nao florestais nele sem querer.
    if args.pasta_saida == OUT_SUBFOLDER and args.min_floresta < 100:
        print(f"[aviso] pct_floresta minimo {args.min_floresta} gravando em "
              f"{OUT_SUBFOLDER}/ (pasta das parcelas so-floresta).")
        if not _perguntar_sim("continuar mesmo assim? [s/N]: ", False):
            sys.exit("cancelado; use --pasta-saida ifn_todas.")

    # So parcelas com cobertura florestal >= min_floresta (pct 0-100 da coleta IFN).
    if args.min_floresta > 0:
        pontos = pontos.filter(ee.Filter.gte('pct_floresta', args.min_floresta))
        print(f"filtro: pct_floresta >= {args.min_floresta}")
    pontos = pontos.map(marcar_classe_parcela)

    grid = ee.FeatureCollection(GRID_ASSET)

    # Garante a arvore de saida.
    out_folder = rois_ifn_out(bioma, args.pasta_saida)
    print(f"saida: {out_folder}")
    garantir_pasta(_bioma_samples_dir(bioma) + '/rois_regions')
    garantir_pasta(out_folder)

    linhas = []
    for cc, (regiao, grades) in enumerate(dict_regions.items()):
        grades = [int(g) for g in grades]
        gr_train = [g for g in grades if g in train_set]
        gr_test = [g for g in grades if g in test_set]
        print(f"# {cc + 1} regiao {regiao}: {len(grades)} grades "
              f"({len(gr_train)} train / {len(gr_test)} test)")

        name_exp = f'{REGION_PREFIX}{slug_id(regiao)}'
        target = out_folder + '/' + name_exp

        if asset_existe(target):
            n_tr = n_te = n_fid = n_res = -1
            if not args.sem_contagem:
                try:
                    info = contar(ee.FeatureCollection(target)).getInfo()
                    n_tr, n_te = int(info['tr']), int(info['te'])
                    n_fid, n_res = int(info['fid']), int(info['res'])
                except ee.EEException:
                    pass
            print(f"    ja salvo (train {n_tr} / test {n_te} | fid {n_fid}, "
                  f"resgatadas {n_res}); pulando export.")
            linhas.append([regiao, n_tr, n_te, max(n_tr, 0) + max(n_te, 0), n_fid, n_res])
            continue

        if not gr_train and not gr_test:
            print("    sem grades do split; pulando.")
            linhas.append([regiao, 0, 0, 0, 0, 0])
            continue

        fc_reg, _, _ = montar_regiao(pontos, grid, regiao, gr_train, gr_test)

        # Junta com a regiao ja pronta em --juntar-com (ex.: ifn_florest, as
        # parcelas 100% floresta cujas covar_IFN_<fid> foram apagadas). fid que
        # ja esta la nao entra de novo (fica a versao antiga, com o mesmo split).
        if args.juntar_com:
            antigo_id = rois_ifn_out(bioma, args.juntar_com) + '/' + name_exp
            if asset_existe(antigo_id):
                antigo = ee.FeatureCollection(antigo_id).map(marcar_classe_parcela)
                fids_antigos = antigo.aggregate_array('fid').distinct()
                novos = fc_reg.filter(ee.Filter.inList('fid', fids_antigos).Not())
                fc_reg = antigo.merge(novos)
                print(f"    + {args.juntar_com}/{name_exp}")
            else:
                print(f"    [aviso] {args.juntar_com}/{name_exp} nao existe; so os pontos novos.")

        n_tr = n_te = n_fid = n_res = -1
        if not args.sem_contagem:
            try:
                info = contar(fc_reg).getInfo()
                n_tr, n_te = int(info['tr']), int(info['te'])
                n_fid, n_res = int(info['fid']), int(info['res'])
            except ee.EEException as e:
                print(f"    [aviso] nao contou regiao {regiao}: {e}")
            if n_tr == 0 and n_te == 0:
                print("    sem amostras IFN; pulando export.")
                linhas.append([regiao, 0, 0, 0, 0, 0])
                continue

        try:
            ee.batch.Export.table.toAsset(
                collection=fc_reg,
                description=name_exp,
                assetId=target,
            ).start()
            print(f"    train {n_tr} / test {n_te} | fid {n_fid}, resgatadas {n_res}"
                  f" -> {args.pasta_saida}/{name_exp}")
        except ee.EEException as e:
            print(f"    [aviso] {name_exp} nao submetida ({e}); seguindo.")
        linhas.append([regiao, n_tr, n_te, max(n_tr, 0) + max(n_te, 0), n_fid, n_res])

    if not args.sem_contagem:
        sufixo = '' if args.pasta_saida == OUT_SUBFOLDER else f'_{args.pasta_saida}'
        csv_path = os.path.join(_DADOS, f'samples_IFN_por_regiao_{sl}{sufixo}.csv')
        with open(csv_path, 'w', newline='', encoding='utf-8') as fp:
            w = csv.writer(fp)
            w.writerow(['id_regiao', 'n_train', 'n_test', 'n_total',
                        'n_fid', 'n_fid_resgatada'])
            w.writerows(linhas)
        print(f"CSV salvo: {csv_path}")
        print(f"total geral (train+test): {sum(l[3] for l in linhas)}")


if __name__ == "__main__":
    main()
