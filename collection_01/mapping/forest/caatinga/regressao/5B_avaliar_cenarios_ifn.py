#!/usr/bin/env python
"""5B_avaliar_cenarios_ifn.py

Avaliacao SO NAS AMOSTRAS (local, sklearn) dos cenarios do IFN anual, antes de
qualquer mapa. Le as bases do 5A_montar_cenarios_ifn.py e recorta:

  base    : c1 / c2 / c3 / c4  x  px30 / px100   (base_<conj>_px<res>.csv)
  escopo  : bioma inteiro + cada macro-regiao (coluna 'macro'; Caatinga 21-24);
            c3 so no bioma (pouca amostra por ano)
  janela  :
    c1, c2 : ate<Y> = UM modelo com treino ACUMULADO do ano mais antigo ate Y,
             cada amostra com as covariaveis do seu ano (campo ano_covar):
               c1: ate2013, ate2014, ... ate2024 (variaveis comuns desde 2013)
               c2: comeca em 2017 -> ate2017 = amostras < 2017 (AGB e
                   covariaveis de 2017) + 2017; ate2018 = + 2018 ...
    c3, c4 : UM MODELO POR ANO de covariavel (janela 'por_ano'):
               c3: ano<Y> treina so com as amostras medidas em Y e TODAS as
                   variaveis do ano Y (manifest vars_por_ano)
               c4: jan<Y> treina com as amostras da janela de Y (AGB
                   transportado, covariaveis de Y; asset jan do coletor)
             ano com treino < MIN_TREINO: usa o modelo do ultimo ano com
             treino; no c3 as amostras desse ano (treino + test, nao usadas no
             treino) viram VALIDACAO (ex.: 2020 -> modelo 2018)
  modelo  : RF, GTB (parametros fixos, traduziveis para o ee.Classifier)
  estrato : escolhido no menu de bases: base_c2_px30 = 1 modelo com todas as
            amostras (c1-c4 de sempre); base_c1k_px30, base_c3k_px100, ... =
            c1k / c2k / c3k / c4k (le a mesma base do 5A): o mesmo cenario (base, janela, escopo,
            test) com 1 modelo POR GRUPO DE CLASSE (PLANO_cenarios_por_classe.md):
              floresta (MapBiomas 3, 5, 6, 49), savana (4, 7), resto (o resto,
              nativas nao florestais + antropicas; opcao: resto junto com savana)
            Grupo por UA x ano_covar (a classe e a do ano das covariaveis):
              px30 : UA com >= PUREZA_CLASSE das subunidades em floresta ->
                     floresta; em resto -> resto; senao (UA mista) -> savana
              px100: floresta_perc >= 80 -> floresta; arbustiva + antropico
                     >= 80 -> resto; senao -> savana
            Cada amostra (treino e test) usa o modelo do seu grupo; grupo com
            treino < MIN_TREINO_CLASSE ou < MIN_UA_CLASSE UAs usa o modelo
            'todas' do mesmo ano/janela (fonte gravada em fonte_cls).
            Floresta/savana treinam sem mapbiomas_lulc (constante no grupo).
            c1k/c2k: 1 modelo por grupo e por janela ate<Y>; c3k/c4k: por
            grupo e por ano. c3k so bioma, como o c3.

Test (is_train False, mesmo escopo):
  test_medido  : medidas no ano Y com covariaveis de Y (ano_amostra == ano_covar
                 == Y) -> MESMO conjunto nos 4 cenarios; e o que compara ano a
                 ano (_por_ano.csv). c3: ano sem treino -> todas as amostras do ano
  test_ano     : ano_covar == Y (c2/ate2017 e c4 incluem AGB transportado)
  test_fixo    : medidas >= 2017 com covariaveis do proprio ano, TODOS os anos ->
                 ranqueia. c1/c2: modelo da janela; c3/c4 ('por_ano'): cada
                 amostra prevista pelo modelo do seu ano (o mapa por ano)
  test_todos   : todo o test (c4 inclui as copias transportadas)
  *_ua         : so px30: media das subunidades por UA (pred e obs)
  por_ano      : (_detalhes.json) metricas de cada ano de test
Cenario com treino < MIN_TREINO ou test_fixo < MIN_TEST: pulado (log).
test por ano com < MIN_TEST_ANO UAs: nao calculado.

Metricas por classe (todos os cenarios, para comparar c2 x c2k na floresta):
  test_fixo_<grupo>[_ua] no _resumo.csv; classe_grp e fonte_cls no _predicoes.

Saidas: regressao/saidas/cenarios_ifn/<BIOMA>/avaliacao/
  _resumo.csv        1 linha por cenario x conjunto de test (n, R2, RMSE, MAE,
                     vies, RMSE_rel_pct, n_treino, ua_treino, R2_treino)
  _detalhes.json     por cenario: metricas por ano_amostra, por faixa de AGB,
                     por macro (escopo bioma) e params do GEE
  _predicoes.csv.gz  predicoes de test (todas as linhas de test_todos)
  _ranking.csv       cenarios ordenados por RMSE_rel_pct em test_fixo_ua
  _por_ano.csv       test_medido_ua por ano Y: c1/c2 ate<Y>, c3 ano<Y>, c4 jan<Y>
  fig_<escopo>_<modelo>.png  R2 e RMSE% por ano Y: test_medido_ua (em cima) e
                             test_fixo_ua (embaixo; c3/c4 = linha horizontal)

Uso (de dentro de Florestas/regressao/):
  python 5B_avaliar_cenarios_ifn.py     # responde as perguntas
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor

import modelos_common as mc

_HERE = os.path.dirname(os.path.abspath(__file__))
SAIDA_BASE = os.path.join(_HERE, 'saidas', 'cenarios_ifn')

ALVO = 'agb_Mg_ha'
CAMPO_ANO = 'ano_covar'
CONJ_POR_ANO = {'c3', 'c4'}   # 1 modelo por ano de covariavel      # ano das covariaveis (c2: amostra < 2017 -> 2017)
ANO_CORTE = 2017
MIN_TREINO = 30
MIN_TEST = 10
MIN_TEST_ANO = 5     # UAs (2020 tem 7)
SEED = 42

# Parametros fixos (comparam AMOSTRAS, nao modelos). Equivalentes no GEE em
# _detalhes.json (mc.traduzir_gee).
# 2026-11-21: RF passou de max_features 'sqrt' (~11 vars) e max_samples 0.5 para
# 35 vars por divisao e 0.8 (o mesmo do mapa no 5I). Saidas anteriores do
# 5B/5F/5G/5H foram com sqrt/0.5.
PARAMS = {
    'RF': {'n_estimators': 200, 'max_features': 35, 'min_samples_leaf': 5,
           'max_samples': 0.8},
    'GTB': {'n_estimators': 200, 'learning_rate': 0.05, 'subsample': 0.7,
            'max_leaf_nodes': 16},
}
NOME_MC = {'RF': 'RandomForest', 'GTB': 'GradBoost'}
# Teste de max_features (menu escolher_mf, usado tambem pelo 5G/5H): ENTER = o
# valor acima (35) e as pastas de sempre; outro valor (ex.: 80, 90) muda o
# PARAMS['RF'] so na rodada e grava em pastas com sufixo _mf<n> (avaliacao_mf80,
# splits/<base>_RF_mf80, cenario_celula/px30_RF_ambos_u_mf80), sem sobrescrever
# as de 35 nem mudar o que o 5C/5I leem. Bases/grupos/anos com menos vars que
# o pedido usam todas (max_features limitado ao n de vars, como no GEE).
MF_PADRAO = PARAMS['RF']['max_features']

# Cores: conjunto = matiz (c1 azul, c2 laranja, c3 verde, c4 magenta); resolucao = tipo de linha e
# marcador (px30 cheia/circulo, px100 tracejada/quadrado) -> nao so cor.
COR = {'c1': '#2a78d6', 'c2': '#eb6834', 'c3': '#1f9e6e', 'c4': '#b0429a',
       'c1k': '#174a8c', 'c2k': '#a3400f', 'c3k': '#0f5e40', 'c4k': '#6e1f5f'}   # k = mesmo matiz, escuro
ESTILO = {30: ('-', 'o'), 100: ('--', 's')}


# Descricao dos cenarios (menu e log).
CENARIOS = {
    'c1': 'acumulado ate Y desde 2013, variaveis comuns (sem S1/PALSAR)',
    'c2': 'acumulado ate Y desde 2017, < 2017 com covar 2017, pilha completa',
    'c3': '1 modelo por ano, so amostras do ano, todas as vars do ano (bioma)',
    'c4': '1 modelo por ano, janela movel com AGB transportado (asset jan)',
    'c1k': 'c1 com 1 modelo por classe (floresta / savana / resto)',
    'c2k': 'c2 com 1 modelo por classe (floresta / savana / resto)',
    'c3k': 'c3 com 1 modelo por classe e por ano (bioma)',
    'c4k': 'c4 com 1 modelo por classe e por ano',
}

# ---------------------------------------------------------------------------
# Estrato por classe (PLANO_cenarios_por_classe.md)
# ---------------------------------------------------------------------------
CONJ_COM_CLASSE = {'c1', 'c2', 'c3', 'c4'}
CLS_FLORESTA = [3, 5, 6, 49]          # igual ao coletor (collect_covars_IFN_anual)
CLS_SAVANA = [4, 7]
GRUPOS = ['floresta', 'savana', 'resto']
PUREZA_CLASSE = 0.8                   # px30: fracao das subunidades da UA; px100: perc / 100
MIN_TREINO_CLASSE = 30
MIN_UA_CLASSE = 15
VARS_FORA_CLASSE = {'floresta': ['mapbiomas_lulc'], 'savana': ['mapbiomas_lulc'], 'resto': []}
MODELOS = {'RF': 'Random Forest', 'GTB': 'Gradient Tree Boost'}


def perg(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or padrao


def _indices(txt, n):
    """'0,2' | '1-3' | '0, 4-5' -> [0, 2] ... (so numeros)."""
    out = []
    for parte in txt.replace(' ', '').split(','):
        if not parte:
            continue
        if '-' in parte:
            i, f = (int(x) for x in parte.split('-'))
            out.extend(range(i, f + 1))
        else:
            out.append(int(parte))
    ruins = [i for i in out if not 0 <= i < n]
    if ruins:
        raise ValueError(f'indices fora de 0-{n - 1}: {ruins}')
    return list(dict.fromkeys(out))


def escolher(titulo, opcoes):
    """opcoes = {chave: descricao}. Lista numerada; responde com numeros
    (ex.: 0,2 ou 1-3). ENTER = todas. Repete ate a resposta ser valida."""
    chaves = list(opcoes)
    print(f'\n{titulo}:')
    for i, k in enumerate(chaves):
        print(f'  [{i}] {k:16s} {opcoes[k]}')
    while True:
        txt = input('  numeros (ex.: 0,2 ou 1-3; ENTER = todas): ').strip()
        if not txt:
            return chaves
        try:
            return [chaves[i] for i in _indices(txt, len(chaves))]
        except ValueError as e:
            print(f'  [invalido] {e}')


def grupo_classe(df, res, resto_com_savana=False):
    """Serie classe_grp (floresta | savana | resto) por UA x ano_covar.
    Sem coluna de classe na base: tudo 'savana' (avisa)."""
    if res == 30:
        if 'mapbiomas_lulc' not in df:
            print('  [aviso] base sem mapbiomas_lulc: classe_grp = savana')
            return pd.Series('savana', index=df.index)
        lu = pd.to_numeric(df['mapbiomas_lulc'], errors='coerce')
        flo = lu.isin(CLS_FLORESTA).astype(float)
        res_ = (~lu.isin(CLS_FLORESTA + CLS_SAVANA)).astype(float)
        chave = [df['ua'], df[CAMPO_ANO]]
        f_flo = flo.groupby(chave).transform('mean')
        f_res = res_.groupby(chave).transform('mean')
    else:
        cols = ['floresta_perc', 'arbustiva_perc', 'antropico_perc']
        if any(c not in df for c in cols):
            print('  [aviso] base sem *_perc: classe_grp = savana')
            return pd.Series('savana', index=df.index)
        num = {c: pd.to_numeric(df[c], errors='coerce').fillna(0) for c in cols}
        f_flo = num['floresta_perc'] / 100
        f_res = (num['arbustiva_perc'] + num['antropico_perc']) / 100
    g = np.where(f_flo >= PUREZA_CLASSE, 'floresta',
                 np.where(f_res >= PUREZA_CLASSE, 'resto', 'savana'))
    g = pd.Series(g, index=df.index)
    if resto_com_savana:
        g = g.replace('resto', 'savana')
    return g


def vars_do_grupo(vs, g):
    fora = set(VARS_FORA_CLASSE.get(g, []))
    return [v for v in vs if v not in fora]


def prever_ok(mod, X):
    """Prediz so linhas sem NaN/-999; devolve Serie (NaN onde nao deu)."""
    X = X.apply(pd.to_numeric, errors='coerce')
    ok = X.notna().all(axis=1) & (X != -999).all(axis=1)
    out = pd.Series(np.nan, index=X.index)
    if ok.any():
        out[ok] = mod.predict(X[ok].values)
    return out


def modelos_classe(tr, vs, sigla, n_jobs, grupos):
    """{grupo: (modelo, vars, n_treino, n_ua)} para os grupos com treino
    suficiente; os outros ficam fora (usam o modelo 'todas')."""
    out = {}
    for g in grupos:
        trg = tr[tr['classe_grp'] == g]
        if len(trg) < MIN_TREINO_CLASSE or trg['ua'].nunique() < MIN_UA_CLASSE:
            continue
        vg = vars_do_grupo(vs, g)
        out[g] = (make_modelo(sigla, n_jobs).fit(trg[vg].values, trg[ALVO].values),
                  vg, len(trg), int(trg['ua'].nunique()))
    return out


def aplicar_classe(ev, idx, mods, pred_todas, rot_todas):
    """Sobrescreve ev.pred nas linhas idx pelo modelo do grupo; grava fonte_cls."""
    ev.loc[idx, 'pred'] = pred_todas
    ev.loc[idx, 'fonte_cls'] = rot_todas
    for g, (mod, vg, _, _) in mods.items():
        ig = idx & (ev['classe_grp'] == g)
        if ig.any():
            ev.loc[ig, 'pred'] = prever_ok(mod, ev.loc[ig, vg])
            ev.loc[ig, 'fonte_cls'] = g


def blocos_classe(te_fixo, res, grupos):
    out = {}
    for g in grupos:
        out.update(bloco({f'test_fixo_{g}': te_fixo[te_fixo['classe_grp'] == g]},
                         res, MIN_TEST_ANO))
    return out


def resumo_classe(mods):
    return json.dumps({g: {'n': m[2], 'ua': m[3]} for g, m in mods.items()})


class RFCap(RandomForestRegressor):
    """RF com max_features inteiro limitado ao n de vars do fit (o sklearn da erro
    se passar; o GEE ja limita em traduzir_gee)."""

    def fit(self, X, y, sample_weight=None):
        mf = self.max_features
        if isinstance(mf, int) and not isinstance(mf, bool) and mf > X.shape[1]:
            self.max_features = X.shape[1]
        return super().fit(X, y, sample_weight=sample_weight)


def escolher_mf(modelos):
    """Menu do max_features do RF; muda PARAMS['RF'] e devolve o sufixo das pastas."""
    if 'RF' not in modelos:
        return ''
    mf = int(perg('RF max_features (vars sorteadas por divisao; teste ex.: 80 ou 90)', MF_PADRAO))
    PARAMS['RF']['max_features'] = mf
    suf = '' if mf == MF_PADRAO else f'_mf{mf}'
    print(f'  RF {PARAMS["RF"]}' + (f' -> pastas com sufixo {suf}' if suf else ''))
    return suf


def make_modelo(sigla, n_jobs):
    p = PARAMS[sigla]
    if sigla == 'RF':
        return RFCap(random_state=SEED, n_jobs=n_jobs, **p)
    return GradientBoostingRegressor(random_state=SEED, loss='squared_error', **p)


def janelas(anos):
    """Acumulado do mais antigo ate Y: ateY = {anos <= Y}."""
    anos = sorted(anos)
    return [(f'ate{y}', anos[:k + 1]) for k, y in enumerate(anos)]


def met(y, p):
    m = mc.metricas(y, p)
    return {k: m[k] for k in ('n', 'R2', 'RMSE', 'MAE', 'vies', 'RMSE_rel_pct')}


def por_grupo(df, col, n_min=5):
    # c3/c4: linha sem modelo (ano antes do 1o treinavel, vars nodata) -> pred NaN
    df = df[df['pred'].notna()]
    return {str(g): met(d[ALVO], d['pred']) for g, d in df.groupby(col)
            if len(d) >= n_min}


def mask_fixo(te):
    """Medidas >= 2017 com covariaveis do proprio ano (igual nos 4 cenarios)."""
    return (te['ano_amostra'] >= ANO_CORTE) & (te[CAMPO_ANO] == te['ano_amostra'])


def bloco(grupos, res, min_ua=0):
    """{nome: met} + {nome_ua: met} (px30 agregado por UA)."""
    out = {}
    for nome, g in grupos.items():
        g = g[g['pred'].notna()]
        if len(g) < 2 or g['ua'].nunique() < min_ua:
            continue
        out[nome] = met(g[ALVO], g['pred'])
        if nome == 'test_todos':
            continue
        if res == 30:
            ua = g.groupby('ua')[[ALVO, 'pred']].mean()
            out[f'{nome}_ua'] = met(ua[ALVO], ua['pred'])
        else:
            out[f'{nome}_ua'] = out[nome]                 # px100 ja e por UA
    return out


def detalhe(comum, te, te_fixo, escopo, sigla, n_vars):
    return {**comum,
            'por_ano': por_grupo(te[te[CAMPO_ANO] == te['ano_amostra']], 'ano_amostra'),
            'por_ano_covar': por_grupo(te, CAMPO_ANO),
            'por_faixa': mc.metricas_por_faixa(te_fixo[ALVO], te_fixo['pred']),
            'por_macro': por_grupo(te_fixo, 'macro') if escopo == 'bioma' else {},
            'gee': mc.traduzir_gee(NOME_MC[sigla], PARAMS[sigla], n_vars)}


def saida_pred(te, base_nome, escopo, jan_nome, sigla):
    cols = ['id_amostra', 'ua', 'ano_amostra', CAMPO_ANO, 'macro', ALVO, 'pred',
            'ano_modelo', 'classe_grp', 'fonte_cls']
    return te[[c for c in cols if c in te]].assign(
        base=base_nome, escopo=escopo, janela=jan_nome, modelo=sigla)


def avaliar(base_nome, df, vars_, res, escopo, jan_nome, anos_jan, sigla, n_jobs,
            grupos=None):
    """c1/c2: um modelo, treino acumulado ate Y. grupos (c1k/c2k): 1 modelo por
    grupo de classe; grupo sem treino suficiente usa o modelo de todas."""
    ano_y = max(anos_jan)
    tr = df[df['is_train'] & df[CAMPO_ANO].isin(anos_jan)]
    te_all = df[~df['is_train']].copy()
    n_fixo = int(mask_fixo(te_all).sum())
    if len(tr) < MIN_TREINO or n_fixo < MIN_TEST:
        return None, f'treino {len(tr)} / test {n_fixo}'

    mod = make_modelo(sigla, n_jobs)
    mod.fit(tr[vars_].values, tr[ALVO].values)
    te_all['pred'] = mod.predict(te_all[vars_].values)
    r2_tr = mc.metricas(tr[ALVO], mod.predict(tr[vars_].values))['R2']
    mods = {}
    if grupos:
        mods = modelos_classe(tr, vars_, sigla, n_jobs, grupos)
        aplicar_classe(te_all, pd.Series(True, index=te_all.index), mods,
                       te_all['pred'].values, 'todas')
        tr = tr.copy()
        tr['pred'] = mod.predict(tr[vars_].values)
        aplicar_classe(tr, pd.Series(True, index=tr.index), mods, tr['pred'].values, 'todas')
        ok = tr['pred'].notna()
        r2_tr = mc.metricas(tr.loc[ok, ALVO], tr.loc[ok, 'pred'])['R2']

    te_fixo = te_all[mask_fixo(te_all)]
    testes = bloco({'test_fixo': te_fixo, 'test_todos': te_all}, res)
    testes.update(bloco({
        'test_medido': te_all[(te_all['ano_amostra'] == ano_y) & (te_all[CAMPO_ANO] == ano_y)],
        'test_ano': te_all[te_all[CAMPO_ANO] == ano_y]}, res, MIN_TEST_ANO))
    if 'classe_grp' in te_fixo:
        testes.update(blocos_classe(te_fixo, res, GRUPOS))

    comum = {'base': base_nome, 'conj': base_nome.split('_')[1], 'res': res,
             'escopo': escopo, 'janela': jan_nome, 'ano_y': ano_y,
             'anos_treino': ','.join(map(str, anos_jan)),
             'modelo': sigla, 'n_treino': len(tr), 'ua_treino': tr['ua'].nunique(),
             'n_vars': len(vars_), 'R2_treino': r2_tr,
             'estrato': 'classe' if grupos else 'todas',
             'modelos_classe': resumo_classe(mods) if grupos else ''}
    linhas = [{**comum, 'test': k, **v} for k, v in testes.items()]
    det = detalhe(comum, te_all, te_fixo, escopo, sigla, len(vars_))
    if 'classe_grp' in te_fixo:
        det['por_classe'] = por_grupo(te_fixo, 'classe_grp')
    return (linhas, [det], saida_pred(te_all, base_nome, escopo, jan_nome, sigla)), None


def fontes_modelo(d):
    """(anos com treino >= MIN_TREINO, {ano_covar: ano do modelo usado})."""
    n_tr = d[d['is_train']].groupby(CAMPO_ANO).size()
    anos = sorted(d[CAMPO_ANO].unique())
    treinaveis = [a for a in anos if n_tr.get(a, 0) >= MIN_TREINO]
    fonte = {}
    for a in anos:
        ant = [t for t in treinaveis if t <= a]
        if ant:
            fonte[a] = ant[-1]
    return treinaveis, fonte


def avaliar_por_ano(base_nome, d, info, res, escopo, sigla, n_jobs, grupos=None):
    """c3/c4: um modelo por ano de covariavel. Devolve as linhas por ano
    (ano<Y> / jan<Y>) e a linha do sistema ('por_ano'). grupos (c3k/c4k):
    em cada ano, 1 modelo por grupo de classe; grupo sem treino suficiente no
    ano usa o modelo de todas do ano."""
    conj = base_nome.split('_')[1]                 # c3 | c3k | c4 | c4k
    pref = 'ano' if info['conj'] == 'c3' else 'jan'
    vars_ano = info.get('vars_por_ano')
    treinaveis, fonte = fontes_modelo(d)
    if not treinaveis:
        return None, 'nenhum ano com treino suficiente'

    ev = d.copy()
    ev['ano_modelo'] = ev[CAMPO_ANO].map(fonte)
    ev['pred'] = np.nan
    if grupos:
        ev['fonte_cls'] = ''
    modelos, mods_ano = {}, {}
    for t in treinaveis:
        vs = vars_ano[str(t)] if vars_ano else info['vars']
        tr = d[d['is_train'] & (d[CAMPO_ANO] == t)]
        mod = make_modelo(sigla, n_jobs).fit(tr[vs].values, tr[ALVO].values)
        idx = ev['ano_modelo'] == t
        pred_t = prever_ok(mod, ev.loc[idx, vs])
        if grupos:
            mods = modelos_classe(tr, vs, sigla, n_jobs, grupos)
            mods_ano[t] = mods
            aplicar_classe(ev, idx, mods, pred_t.values, 'todas')
            it = idx & ev['is_train'] & (ev[CAMPO_ANO] == t) & ev['pred'].notna()
            r2 = mc.metricas(ev.loc[it, ALVO], ev.loc[it, 'pred'])['R2'] if it.any() else None
        else:
            ev.loc[idx, 'pred'] = pred_t
            r2 = mc.metricas(tr[ALVO], mod.predict(tr[vs].values))['R2']
        modelos[t] = (vs, tr, r2)
    usado = ev['is_train'] & (ev[CAMPO_ANO] == ev['ano_modelo'])
    te = ev[~ev['is_train']]
    te_fixo = te[mask_fixo(te)]
    if te_fixo['pred'].notna().sum() < MIN_TEST:
        return None, f'test_fixo {len(te_fixo)}'

    linhas, dets = [], []
    base_c = {'base': base_nome, 'conj': conj, 'res': res, 'escopo': escopo,
              'modelo': sigla, 'estrato': 'classe' if grupos else 'todas'}
    for a, t in sorted(fonte.items()):
        vs, tr, r2 = modelos[t]
        val = ev[~usado & (ev['ano_amostra'] == a) & (ev[CAMPO_ANO] == a)]
        if t == a:
            val = val[~val['is_train']]       # ano com modelo proprio: so test
        testes = bloco({'test_medido': val,
                        'test_ano': te[te[CAMPO_ANO] == a]}, res, MIN_TEST_ANO)
        if not testes:
            continue
        comum = {**base_c, 'janela': f'{pref}{a}', 'ano_y': a, 'anos_treino': str(t),
                 'n_treino': len(tr), 'ua_treino': tr['ua'].nunique(),
                 'n_vars': len(vs), 'R2_treino': r2,
                 'validacao': 'test' if t == a else f'todas (modelo {t})',
                 'modelos_classe': resumo_classe(mods_ano[t]) if grupos else ''}
        linhas += [{**comum, 'test': k, **v} for k, v in testes.items()]

    tr_all = ev[usado]
    comum = {**base_c, 'janela': 'por_ano', 'ano_y': np.nan,
             'anos_treino': ','.join(map(str, treinaveis)),
             'n_treino': len(tr_all), 'ua_treino': tr_all['ua'].nunique(),
             'n_vars': max(len(m[0]) for m in modelos.values()),
             'R2_treino': None,
             'fonte_modelo': json.dumps({str(k): int(v) for k, v in fonte.items()})}
    testes = bloco({'test_fixo': te_fixo, 'test_todos': te}, res)
    if 'classe_grp' in te_fixo:
        testes.update(blocos_classe(te_fixo, res, GRUPOS))
    linhas += [{**comum, 'test': k, **v} for k, v in testes.items()]
    det = detalhe(comum, te, te_fixo[te_fixo['pred'].notna()], escopo, sigla, comum['n_vars'])
    det['vars_por_modelo'] = {str(t): m[0] for t, m in modelos.items()}
    if 'classe_grp' in te_fixo:
        det['por_classe'] = por_grupo(te_fixo, 'classe_grp')
    if grupos:
        det['modelos_classe'] = {str(t): {g: {'n': m[2], 'ua': m[3], 'vars': m[1]}
                                          for g, m in ms.items()}
                                 for t, ms in mods_ano.items()}
    dets.append(det)
    return (linhas, dets, saida_pred(te, base_nome, escopo, 'por_ano', sigla)), None


def figuras(res_df, out_dir):
    """x = ano Y. Em cima test_medido_ua (mesmo test nos 4 cenarios): c1/c2
    ate<Y>, c3 ano<Y>, c4 jan<Y>. Embaixo test_fixo_ua: c1/c2 por janela,
    c3/c4 (sistema por ano) como linha horizontal."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    for (escopo, modelo), g in res_df.groupby(['escopo', 'modelo']):
        anos = sorted(int(a) for a in g['ano_y'].dropna().unique())
        fig, axs = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True,
                                sharex=True)
        for i, (teste, rot) in enumerate([('test_medido_ua', 'test medido no ano Y'),
                                          ('test_fixo_ua', 'test fixo, ano ≥ 2017')]):
            gt = g[g['test'] == teste]
            for ax, col, tit in [(axs[i, 0], 'R2', 'R²'), (axs[i, 1], 'RMSE_rel_pct', 'RMSE %')]:
                for (conj, res), s in gt.groupby(['conj', 'res']):
                    ls, mk = ESTILO[res]
                    lab = f'{conj} px{res}'
                    cor = COR.get(conj, '#777777')
                    if s['ano_y'].isna().all():          # c3/c4 sistema
                        ax.axhline(s[col].iloc[0], ls=ls, color=cor, lw=2,
                                   label=f'{lab} (por ano)')
                        continue
                    s = s.dropna(subset=['ano_y']).sort_values('ano_y')
                    ax.plot(s['ano_y'], s[col], ls, marker=mk, color=cor,
                            lw=2, ms=7, label=lab)
                ax.set_title(f'{tit} ({rot}, por UA)', fontsize=10, loc='left')
                ax.set_xticks(anos)
                ax.set_xticklabels([str(a) for a in anos], rotation=45, ha='right',
                                   fontsize=8)
                ax.grid(axis='y', color='#dddddd', lw=0.8)
                for sp in ('top', 'right'):
                    ax.spines[sp].set_visible(False)
        for ax in axs[:, 0]:
            ax.legend(frameon=False, fontsize=7)
        fig.suptitle(f'{escopo} · {modelo} · c1/c2 treino acumulado até Y · '
                     f'c3 modelo do ano · c4 janela móvel', fontsize=11, x=0.01, ha='left')
        fig.savefig(os.path.join(out_dir, f'fig_{escopo}_{modelo}.png'), dpi=130)
        plt.close(fig)


CHAVE_RODADA = ['base', 'escopo', 'modelo']


def juntar_anterior(out_dir, res_df, pred_df, dets):
    """Mantem da saida anterior o que nao foi rodado agora. Uma combinacao
    base x escopo x modelo rodada agora substitui a antiga (todas as janelas)."""
    p_res = os.path.join(out_dir, '_resumo.csv')
    if not os.path.exists(p_res):
        return res_df, pred_df, dets
    novas = set(res_df[CHAVE_RODADA].itertuples(index=False, name=None))

    def manter(df):
        k = pd.Series(list(df[CHAVE_RODADA].itertuples(index=False, name=None)), index=df.index)
        return df[~k.isin(novas)]
    old_res = manter(pd.read_csv(p_res, low_memory=False))
    p_pred = os.path.join(out_dir, '_predicoes.csv.gz')
    old_pred = (manter(pd.read_csv(p_pred, low_memory=False))
                if os.path.exists(p_pred) else pred_df.iloc[:0])
    p_det = os.path.join(out_dir, '_detalhes.json')
    old_det = []
    if os.path.exists(p_det):
        with open(p_det, encoding='utf-8') as fp:
            old_det = [d for d in json.load(fp)
                       if tuple(d.get(c) for c in CHAVE_RODADA) not in novas]
    print(f'\n[juntar] mantidas da rodada anterior: {old_res["base"].nunique()} bases, '
          f'{len(old_res)} linhas de resumo, {len(old_pred)} predicoes')
    return (pd.concat([old_res, res_df], ignore_index=True),
            pd.concat([old_pred, pred_df], ignore_index=True), old_det + dets)


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    in_dir = os.path.join(SAIDA_BASE, bioma_u)
    man_path = os.path.join(in_dir, 'manifest.json')
    if not os.path.exists(man_path):
        sys.exit(f'[erro] falta {man_path}; rode o 5A_montar_cenarios_ifn.py')
    with open(man_path, encoding='utf-8') as fp:
        man = json.load(fp)

    # menu: bases do 5A + variantes por classe (c1k/c2k/c3k/c4k) lendo a mesma base
    opcoes = {}   # nome no menu -> (base do 5A, estrato)
    for b in man['bases']:
        conj = man['bases'][b]['conj']
        opcoes[b] = (b, 'todas')
        if conj in CONJ_COM_CLASSE:
            opcoes[b.replace(f'_{conj}_', f'_{conj}k_')] = (b, 'classe')
    ordem = sorted(opcoes, key=lambda k: (man['bases'][opcoes[k][0]]['conj'],
                                          opcoes[k][1] == 'classe',
                                          man['bases'][opcoes[k][0]]['res']))
    escolhidas = escolher('bases (cenario x resolucao; k = 1 modelo por classe)', {
        k: f'{CENARIOS.get(k.split("_")[1], "")} | px{man["bases"][opcoes[k][0]]["res"]}'
           f' | {man["bases"][opcoes[k][0]]["n_vars"]} vars' for k in ordem})
    bases = list(dict.fromkeys(opcoes[k][0] for k in escolhidas))
    macros = sorted({m for b in bases for m in man['bases'][b]['macros']})
    esc_op = {'bioma': 'bioma inteiro'}
    esc_op.update({f'macro_{m}': f'macro-regiao {m} (c3 nao roda por macro)' for m in macros})
    escopos = escolher('escopos', esc_op)
    modelos = escolher('modelos', MODELOS)
    grupos = GRUPOS
    if any(opcoes[k][1] == 'classe' for k in escolhidas):
        print(f'\n  grupos: floresta = MapBiomas {CLS_FLORESTA}, savana = {CLS_SAVANA}, '
              f'resto = o resto; UA pura >= {PUREZA_CLASSE:.0%}, mista -> savana')
        if perg('  resto junto com savana? [s/n]', 'n').lower().startswith('s'):
            grupos = ['floresta', 'savana']
        print(f'  treino minimo por grupo: {MIN_TREINO_CLASSE} amostras e '
              f'{MIN_UA_CLASSE} UAs (abaixo: modelo de todas do ano/janela)')
    suf_mf = escolher_mf(modelos)
    n_jobs = int(perg('\nn_jobs do RF', -1))
    acumular = not perg('juntar com a avaliacao anterior (s) ou apagar e comecar do zero (n)?',
                        's').lower().startswith('n')
    print(f'\n=> bases {bases}\n=> escopos {escopos}\n=> modelos {modelos}'
          f'\n=> grupos por classe {grupos}')

    out_dir = os.path.join(in_dir, 'avaliacao' + suf_mf)
    os.makedirs(out_dir, exist_ok=True)
    linhas, dets, preds = [], [], []
    t0 = time.time()
    for b in bases:
        info = man['bases'][b]
        df = pd.read_csv(os.path.join(in_dir, b + '.csv'), low_memory=False)
        df['macro'] = df['macro'].fillna('').astype(str).str.replace(r'\.0$', '', regex=True)
        df['is_train'] = df['is_train'].astype(str).str.lower().isin(['true', '1'])
        vars_ = info['vars']
        df[CAMPO_ANO] = pd.to_numeric(df[CAMPO_ANO]).astype(int)
        df['classe_grp'] = grupo_classe(df, info['res'], resto_com_savana=len(grupos) == 2)
        cont = (df.groupby(['classe_grp', 'is_train']).size().unstack(fill_value=0)
                .rename(columns={True: 'train', False: 'test'}))
        print(f'\n{b}: amostras por classe_grp\n{cont.to_string()}')
        por_ano = info['conj'] in CONJ_POR_ANO
        variantes = [(opcoes[k][1], k) for k in escolhidas if opcoes[k][0] == b]
        for (estrato, b_nome), escopo in ((v, e) for v in variantes for e in escopos):
            if info['conj'] == 'c3' and escopo != 'bioma':
                continue                          # c3: so bioma
            d = df if escopo == 'bioma' else df[df['macro'] == escopo.replace('macro_', '')]
            anos = sorted(d.loc[d['is_train'], CAMPO_ANO].unique().tolist())
            for jan_nome, anos_jan in ([('por_ano', None)] if por_ano else janelas(anos)):
                for sigla in modelos:
                    gk = grupos if estrato == 'classe' else None
                    if por_ano:
                        r, motivo = avaliar_por_ano(b_nome, d, info, info['res'], escopo,
                                                    sigla, n_jobs, gk)
                    else:
                        r, motivo = avaliar(b_nome, d, vars_, info['res'], escopo, jan_nome,
                                            anos_jan, sigla, n_jobs, gk)
                    tag = f'{b_nome} | {escopo} | {jan_nome} | {sigla}'
                    if r is None:
                        print(f'  [pula] {tag}: {motivo}')
                        continue
                    lin, det, pred = r
                    linhas += lin
                    dets += det
                    preds.append(pred)
                    if gk:
                        fc = pred['fonte_cls'].value_counts().to_dict() if 'fonte_cls' in pred else {}
                        print(f'      fonte do modelo no test: {fc}')
                    for x in lin:
                        if x['test'] == 'test_fixo_ua':
                            print(f'  {tag}: n_tr {x["n_treino"]} | fixo UA: R2 {x["R2"]} '
                                  f'RMSE% {x["RMSE_rel_pct"]} vies {x["vies"]}')
                        elif x['test'] == 'test_medido_ua' and por_ano:
                            print(f'      {x["janela"]} (modelo {x["anos_treino"]}, '
                                  f'n_tr {x["n_treino"]}): medido UA n {x["n"]} '
                                  f'R2 {x["R2"]} RMSE% {x["RMSE_rel_pct"]}')

    if not linhas:
        sys.exit('[erro] nenhum cenario avaliado.')
    res_df = pd.DataFrame(linhas)
    pred_df = pd.concat(preds, ignore_index=True)
    if acumular:
        res_df, pred_df, dets = juntar_anterior(out_dir, res_df, pred_df, dets)
    res_df.to_csv(os.path.join(out_dir, '_resumo.csv'), index=False)
    pred_df.to_csv(os.path.join(out_dir, '_predicoes.csv.gz'), index=False)
    print(f'\nsaida com bases: {sorted(res_df["base"].unique())}')
    with open(os.path.join(out_dir, '_detalhes.json'), 'w', encoding='utf-8') as fp:
        json.dump(mc.to_native(dets), fp, indent=1, ensure_ascii=False)

    rk = (res_df[res_df['test'] == 'test_fixo_ua']
          .sort_values(['escopo', 'RMSE_rel_pct']))
    rk.to_csv(os.path.join(out_dir, '_ranking.csv'), index=False)
    pa = (res_df[(res_df['test'] == 'test_medido_ua') & res_df['ano_y'].notna()]
          .sort_values(['escopo', 'ano_y', 'RMSE_rel_pct']))
    pa.to_csv(os.path.join(out_dir, '_por_ano.csv'), index=False)
    figuras(res_df, out_dir)

    print(f'\n{len(dets)} cenarios em {time.time() - t0:.0f}s -> {out_dir}')
    print('\nmelhores por escopo (test_fixo_ua, RMSE%):')
    for escopo, g in rk.groupby('escopo'):
        for r in g.head(3).itertuples():
            print(f'  {escopo:9s} {r.base:14s} {r.janela:12s} {r.modelo:3s} '
                  f'R2 {r.R2}  RMSE% {r.RMSE_rel_pct}  vies {r.vies}  n_tr {r.n_treino}')
    print('\nmelhor por ano (bioma, test_medido_ua, RMSE%):')
    for ano, g in pa[pa['escopo'] == 'bioma'].groupby('ano_y'):
        r = g.iloc[0]
        print(f'  {int(ano)}: {r.base:14s} {r.janela:9s} {r.modelo:3s} '
              f'n {r.n}  R2 {r.R2}  RMSE% {r.RMSE_rel_pct}')


if __name__ == '__main__':
    main()
