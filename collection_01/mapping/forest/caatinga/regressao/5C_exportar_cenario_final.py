#!/usr/bin/env python
"""5C_exportar_cenario_final.py

Exporta o(s) cenario(s) escolhido(s) do 5B como conjunto FINAL de treino e de
teste, prontos para a regressao na imagem.

Escolha: o _ranking.csv do 5B (test_fixo_ua, RMSE%) e listado com os 5
melhores de cada escopo, ou so as linhas de um filtro (ex.: 'c2_px100 bioma
ate2024 RF'); digite os indices (ENTER = o 1o de cada escopo, ex.:
bioma + macro_21..24 -> um conjunto por macro, como no ifn-macro).

Cada cenario = base (c1..c4 x px30/px100) + escopo + janela + modelo:
  c1/c2 (ate<Y>): treino = is_train True, ano_covar <= Y, escopo (igual ao 5B);
                  1 modelo para todos os anos do mapa
  c3/c4 (por_ano): treino = is_train True dos anos com treino suficiente; o
                  JSON traz 'modelos' = {ano do mapa: {ano_covar do treino,
                  vars, gee}}. c3: anos do mapa do 1o ano com modelo ate
                  ANO_MAPA_FIM (ano sem amostra -> modelo do ultimo ano com
                  amostra); c4: os anos do asset jan (sem modelo -> anterior)
  teste  = is_train False, escopo, TODOS os anos; colunas
           test_fixo = medida >= 2017 com covariaveis do proprio ano (ranking)
           test_ano  = ano_covar == Y (so c1/c2)

Saidas:
  local: regressao/saidas/cenarios_ifn/<BIOMA>/final/
           <tag>_train.csv, <tag>_test.csv, <tag>.json
         tag = <conj>_px<res>_<escopo>_<janela>   (ex.: c2_px100_macro_21_ate2024)
         JSON: variaveis, anos, filtros do 5A, modelo + params do ee.Classifier
               (mc.traduzir_gee), metricas do 5B, n/UAs de treino e teste.
  GEE (opcional, ENTER = sim):
         SAMPLES/ifn_anual/final/<tag>_train e <tag>_test
         Lidos dos assets do coletor (px<res>_<asset>/rois_IFN*, ou
         split/rois_IFN*; c4: ifn_c4/px<res>/rois_IFN<res>_jan*), filtrados
         pelos pares id_amostra x ano_covar do CSV local (mesmos
         filtros do 5A, sem refazer a logica no GEE) e so com metadados +
         alvo + variaveis. Asset ja existente: pulado.

Uso (de dentro de Florestas/regressao/):
  python 5C_exportar_cenario_final.py   # responde as perguntas
"""
from __future__ import annotations

import importlib
import json
import os
import sys

import pandas as pd

import modelos_common as mc

_HERE = os.path.dirname(os.path.abspath(__file__))
_FLORESTAS = os.path.dirname(_HERE)
SAIDA_BASE = os.path.join(_HERE, 'saidas', 'cenarios_ifn')

ALVO = 'agb_Mg_ha'
CAMPO_ANO = 'ano_covar'      # mesmo campo das janelas do 5B
ANO_CORTE = 2017
TOP_POR_ESCOPO = 5
META_GEE = ['id_amostra', 'ua', 'subunid', 'regiao', 'macro', 'is_train',
            'ano_amostra', 'ano_covar', 'escala_m', 'familias_ok',
            'nativo_perc_amostra', 'nativo_perc_covar', 'palsar_ano', 'soc_ano',
            'hls_versao', 'n_sub', 'agb_Mg_ha_sd']
NOME_MC = {'RF': 'RandomForest', 'GTB': 'GradBoost'}
ANO_MAPA_FIM = 2025
# Mesmos parametros fixos e regras do 5B (fonte unica).
_B = importlib.import_module('5B_avaliar_cenarios_ifn')
PARAMS = _B.PARAMS


def perg(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or padrao


def escolher(rk):
    """Lista os TOP de cada escopo (ou as linhas do filtro) e devolve as escolhidas.
    Filtro: palavras separadas por espaco, todas precisam aparecer na linha
    (base escopo janela modelo), ex.: 'c2_px100 bioma ate2024 RF'."""
    filtro = perg('filtro (palavras; ENTER = top de cada escopo)', '').split()
    if filtro:
        txt = (rk['base'] + ' ' + rk['escopo'] + ' ' + rk['janela'] + ' ' + rk['modelo']).str.split()
        tops = rk[txt.apply(lambda ws: all(any(f == w or f in w for w in ws) for f in filtro))]
        tops = tops.reset_index(drop=True)
        if tops.empty:
            sys.exit(f'[erro] nenhuma linha do ranking com {filtro}')
    else:
        tops = rk.groupby('escopo', sort=False).head(TOP_POR_ESCOPO).reset_index(drop=True)
    print(f'\n{"#":>3} {"escopo":10s} {"base":15s} {"janela":13s} {"mod":4s} '
          f'{"R2":>6} {"RMSE%":>7} {"vies":>7} {"n_tr":>6}')
    for i, r in tops.iterrows():
        print(f'{i:>3} {r.escopo:10s} {r.base:15s} {r.janela:13s} {r.modelo:4s} '
              f'{r.R2:>6} {r.RMSE_rel_pct:>7} {r.vies:>7} {r.n_treino:>6}')
    padrao = tops.groupby('escopo', sort=False).head(1).index.tolist()
    txt = perg('\nindices (virgula)', ','.join(map(str, padrao)))
    return tops.loc[[int(i) for i in txt.split(',')]]


def escopo_df(df, escopo):
    return df if escopo == 'bioma' else df[df['macro'] == escopo.replace('macro_', '')]


def recortar(d, anos, por_ano):
    tr = d[d['is_train'] & d[CAMPO_ANO].isin(anos)].copy()
    te = d[~d['is_train']].copy()
    te['test_fixo'] = _B.mask_fixo(te)
    if not por_ano:
        te['test_ano'] = te[CAMPO_ANO] == max(anos)
    return tr, te


def modelos_por_ano(d, cfg, sigla):
    """c3/c4: {ano do mapa: {ano_covar, vars, gee}} com as regras do 5B."""
    treinaveis, fonte = _B.fontes_modelo(d)
    if cfg['conj'] == 'c3':
        anos_mapa = range(min(treinaveis), ANO_MAPA_FIM + 1)
    else:
        anos_mapa = sorted(fonte)
    out = {}
    for y in anos_mapa:
        ant = [t for t in treinaveis if t <= y]
        if not ant:
            continue
        t = ant[-1]
        vs = cfg['vars_por_ano'][str(t)] if cfg.get('vars_por_ano') else cfg['vars']
        out[str(y)] = {'ano_covar': int(t), 'vars': vs,
                       'gee': mc.traduzir_gee(NOME_MC[sigla], PARAMS[sigla], len(vs))}
    return treinaveis, out


# ---------------------------------------------------------------------------
# GEE
# ---------------------------------------------------------------------------
def fonte_gee(bioma_u, res, asset, ee, listar_nomes, base_dir):
    """FC com todos os lotes rois_IFN<res>_<asset>* (coletor ou split)."""
    pastas = ([f'{base_dir.rsplit("/", 1)[0]}/ifn_c4/px{res}'] if asset == 'jan'
              else [f'{base_dir}/px{res}_{asset}', f'{base_dir}/split'])
    for folder in pastas:
        nomes = [n for n in listar_nomes(folder) if n.startswith(f'rois_IFN{res}_{asset}')]
        if nomes:
            print(f'    fonte {asset} px{res}: {folder} ({len(nomes)} lote(s))')
            return ee.FeatureCollection([ee.FeatureCollection(f'{folder}/{n}')
                                         for n in nomes]).flatten()
    sys.exit(f'[erro] nenhum rois_IFN{res}_{asset}* em {pastas}')


def exportar_gee(bioma_u, cfg, tr, te, tag, cfg_anos, por_ano=False):
    sys.path.append(os.path.join(_FLORESTAS, 'coleta'))
    sys.path.append(os.path.join(_FLORESTAS, 'coleta', 'IFN'))
    import ee
    from collect_covars_IFN_anual import criar_pastas, listar_nomes
    from collect_covars_gedi_fromGrade import _bioma_samples_dir

    base_dir = f'{_bioma_samples_dir(bioma_u)}/ifn_anual'
    out_dir = f'{base_dir}/final'
    criar_pastas(out_dir)
    feitos = listar_nomes(out_dir)

    res = cfg['res']
    if cfg['conj'] == 'c4':
        fc = fonte_gee(bioma_u, res, 'jan', ee, listar_nomes, base_dir)
    else:
        full = fonte_gee(bioma_u, res, 'full2017', ee, listar_nomes, base_dir)
        if cfg['conj'] in ('c1', 'c3'):
            pre = fonte_gee(bioma_u, res, 'pre2017', ee, listar_nomes, base_dir)
            fc = pre.filter(ee.Filter.lt('ano_amostra', ANO_CORTE)).merge(
                full.filter(ee.Filter.gte('ano_amostra', ANO_CORTE)))
        else:
            fc = full
    fc = fc.distinct(['id_amostra', 'ano_covar'])
    # chave id_amostra x ano_covar (no c4 a mesma amostra aparece em varios anos)
    fc = fc.map(lambda ft: ft.set('_chave', ee.String(ft.get('id_amostra')).cat('|')
                                  .cat(ee.Number(ft.get(CAMPO_ANO)).format('%d'))))
    props = [c for c in META_GEE if c != 'macro'] + [ALVO] + cfg['vars']

    for lado, df in (('train', tr), ('test', te)):
        nome = f'{tag}_{lado}'
        if nome in feitos:
            print(f'    {nome}: ja existe; pulando.')
            continue
        ids = (df['id_amostra'].astype(str) + '|'
               + df[CAMPO_ANO].astype(int).astype(str)).tolist()
        sub = fc.filter(ee.Filter.inList('_chave', ids)).select(props)
        if lado == 'test':
            ano_y = max(cfg_anos)
            sub = sub.map(lambda ft: ft.set(
                'test_fixo', ee.Number(ft.get('ano_amostra')).gte(ANO_CORTE)
                .And(ee.Number(ft.get('ano_amostra')).eq(ft.get(CAMPO_ANO)))))
            if not por_ano:
                sub = sub.map(lambda ft: ft.set(
                    'test_ano', ee.Number(ft.get(CAMPO_ANO)).eq(ano_y)))
        ee.batch.Export.table.toAsset(
            collection=sub, description=f'{nome}_{bioma_u}'[:100],
            assetId=f'{out_dir}/{nome}').start()
        print(f'    exportando => final/{nome} ({len(ids)} amostras)')


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    in_dir = os.path.join(SAIDA_BASE, bioma_u)
    rk_path = os.path.join(in_dir, 'avaliacao', '_ranking.csv')
    for p in (os.path.join(in_dir, 'manifest.json'), rk_path):
        if not os.path.exists(p):
            sys.exit(f'[erro] falta {p}; rode o 5A e o 5B.')
    with open(os.path.join(in_dir, 'manifest.json'), encoding='utf-8') as fp:
        man = json.load(fp)
    rk = pd.read_csv(rk_path)
    rk['escopo'] = rk['escopo'].astype(str)
    resumo = pd.read_csv(os.path.join(in_dir, 'avaliacao', '_resumo.csv'))

    esc = escolher(rk)
    gee = perg('exportar tambem para asset no GEE? [s/n]', 's').lower() == 's'
    out_dir = os.path.join(in_dir, 'final')
    os.makedirs(out_dir, exist_ok=True)

    cache = {}
    for r in esc.itertuples():
        if r.base not in man['bases']:
            # c*k do 5B = modelo por classe sobre a base c* (nao e base propria);
            # o 5D/5I aplicam 1 modelo so -> fora do 5C
            print(f'\n[pulado] {r.base} {r.escopo} {r.janela} {r.modelo}: cenario por classe (k) '
                  f'nao tem base propria e o mapa (5D/5I) nao aplica modelo por classe. '
                  f'Escolha a linha sem k ({r.base.replace("k_px", "_px")}).')
            continue
        cfg = man['bases'][r.base]
        if r.base not in cache:
            df = pd.read_csv(os.path.join(in_dir, r.base + '.csv'), low_memory=False)
            df['macro'] = df['macro'].fillna('').astype(str).str.replace(r'\.0$', '', regex=True)
            df['is_train'] = df['is_train'].astype(str).str.lower().isin(['true', '1'])
            df[CAMPO_ANO] = pd.to_numeric(df[CAMPO_ANO]).astype(int)
            cache[r.base] = df
        d = escopo_df(cache[r.base], r.escopo)
        por_ano = r.janela == 'por_ano'
        modelos = None
        if por_ano:
            anos, modelos = modelos_por_ano(d, cfg, r.modelo)
        else:
            anos = [int(a) for a in str(r.anos_treino).split(',')]
        tr, te = recortar(d, anos, por_ano)
        tag = f'{cfg["conj"]}_px{cfg["res"]}_{r.escopo}_{r.janela}'
        print(f'\n== {tag} ({r.modelo}) | treino {len(tr)} ({tr["ua"].nunique()} UAs)'
              f' | teste {len(te)} ({int(te["test_fixo"].sum())} fixo)')
        if modelos:
            print('  modelo por ano do mapa: '
                  + ', '.join(f'{y}<-{m["ano_covar"]}' for y, m in modelos.items()))

        tr.to_csv(os.path.join(out_dir, f'{tag}_train.csv'), index=False)
        te.to_csv(os.path.join(out_dir, f'{tag}_test.csv'), index=False)
        met = (resumo[(resumo['base'] == r.base) & (resumo['escopo'] == r.escopo)
                      & (resumo['janela'] == r.janela) & (resumo['modelo'] == r.modelo)]
               .set_index('test')[['n', 'R2', 'RMSE', 'MAE', 'vies', 'RMSE_rel_pct']]
               .to_dict(orient='index'))
        info = {
            'tag': tag, 'bioma': bioma_u, 'base': r.base, 'conj': cfg['conj'],
            'res': cfg['res'], 'escopo': r.escopo, 'janela': r.janela,
            'anos_treino': anos, 'campo_ano': CAMPO_ANO, 'ano_y': max(anos),
            'modelos': modelos,
            'ano_corte_test_fixo': ANO_CORTE,
            'modelo': r.modelo,
            'gee': mc.traduzir_gee(NOME_MC[r.modelo], PARAMS[r.modelo],
                                   len(cfg['vars'])),
            'vars': cfg['vars'], 'n_vars': len(cfg['vars']),
            'filtro_nativo': man['filtro_nativo'], 'alvo': ALVO,
            'n_treino': len(tr), 'ua_treino': int(tr['ua'].nunique()),
            'n_teste': len(te), 'ua_teste': int(te['ua'].nunique()),
            'metricas_5B': met,
        }
        with open(os.path.join(out_dir, f'{tag}.json'), 'w', encoding='utf-8') as fp:
            json.dump(mc.to_native(info), fp, indent=2, ensure_ascii=False)
        print(f'  local: final/{tag}_train.csv, _test.csv, .json')
        if gee:
            exportar_gee(bioma_u, cfg, tr, te, tag, anos, por_ano)

    print(f'\nsalvo em {out_dir}')


if __name__ == '__main__':
    main()
