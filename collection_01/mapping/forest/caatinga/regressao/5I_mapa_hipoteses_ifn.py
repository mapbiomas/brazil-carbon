#!/usr/bin/env python
"""5I_mapa_hipoteses_ifn.py

Mapas de AGB do IFN anual em duas hipoteses de treino, px30 (parcela) e/ou
px100 (cruz de malta), a partir do cenario do BIOMA exportado pelo 5C
(final/<conj>_px<res>_bioma_<janela>.json + assets _train/_test).

  H1  um modelo do bioma: treino = amostras de todas as macros; aplicado em
      todas as bacias.
  H2  modelo proprio (treino = so a macro), exportado SO nas macros escolhidas
      no menu (ENTER = as que superam o bioma no 5H; px30 hoje: 22). Aplicado
      so nas bacias da propria macro (bacia -> macro pela maior area,
      dict_macro_<bioma>.json). A juncao macro + 21 + 22 (MACROS_REFORCO) foi
      testada no 5H (px30_RF_ambos_u) e nao superou o bioma: saiu do mapa.

Mapa final (1 mapa por ano): H1 nas macros fora da lista da H2 + H2 nas macros
da lista. Toda imagem leva a prop 'mapa_final' (1 = entra no mapa final); o
filtro e o mosaico por ano sao impressos no fim. H1 tambem e exportado nas
macros da H2 (mapa_final = 0), para comparacao.

"Supera" (por resolucao) vem do 5H treino 'ambos'
(cenario_celula/px<res>_<modelo>_ambos/_preds_reps.csv.gz): em cada repeticao,
RMSE nas UAs de test da macro (todos os anos juntos) com o modelo da macro
(<cen>@m) x o do bioma (<cen>); supera = o da macro ganha em > 50 % das
repeticoes. Sem 5H daquela resolucao: plano digitado (ENTER = cada macro com o
seu modelo). O plano usado vai para final/plano_h2_px<res>.json.

Modelo (menu): RF ou GTB com os PARAMS do 5B (ENTER = RF, o dos testes 5G/5H),
independente do modelo gravado no JSON do 5C (RF: 35 vars por divisao, bag 0.8;
GEE_AJUSTE muda parametros so no mapa, hoje vazio).
Macro da amostra: os assets do 5C nao tem a prop 'macro'; o filtro de treino
da H2 usa a prop 'regiao' (bacia) -> macro pelo dict_macro.
Treino (menu): so is_train (o _train do 5C) ou todas as amostras (_train +
_test do 5C, test com ano_covar <= ano do treino). Padrao: so is_train; as
amostras _test ficam reservadas para validar o mapa depois.
So cenarios de 1 modelo (c1/c2); c3/c4 (modelo por ano) ficam fora.

Serie 2013-2025, por resolucao, com 2 cenarios do bioma:
  ano < 2017 : c1 (amostras desde 2013 com as covariaveis comuns, sem S1/PALSAR;
               final/c1_px<res>_bioma_<janela>.json)
  ano >= 2017: c2 (final/c2_px<res>_bioma_<janela>.json)
Cada cenario e 1 modelo (treino com as amostras ate ano_y) aplicado na pilha de
cada ano, com ou sem amostra naquele ano. 2025 usa LULC/mascara de 2024 e
PALSAR/SOC mais proximos (props lulc_ano, palsar_ano). Plano da H2 por cenario:
c1 x c1@m e c2 x c2@m do 5H.
Cache: final/_cache_5I_<bioma>.json guarda as fontes por ano e a checagem das
vars por cenario x ano (consultadas 1x; apague o arquivo para refazer).
Pilha, mascara nativa, S1 so do ano do mapa (sem preencher, como nas parcelas), int32 (Mg/ha x 100), retomada: iguais ao
5D (funcoes importadas dele).

Saida: uma ImageCollection por resolucao (criada se nao existe):
       SAMPLES/AGB_ifn_px30   e   SAMPLES/AGB_ifn_px100
  nome : h1_px<res>_<modelo>_<ano>_<bacia|macro_XX>   (prop tag/conj = cenario do ano)
         h2_px<res>_<modelo>_<ano>_<bacia|macro_XX>
  props: hipotese, macro, macros_treino, supera_bioma, vit_macro_pct (5H),
         RMSE_5H_med/p10/p90 (modelo usado, nas UAs da macro), mapa_final, treino_amostras,
         n_treino, + as do 5D (tag, res, year, vars, params, palsar_ano, ...)
Lote: por [b]acia (padrao, as 49 regioes) ou por [m]acro.
Resolucao de SAIDA (menu, por resolucao do modelo; ENTER = a do modelo):
  30  -> sem reprojetar: covariaveis e predicao no pixel de 30 m da MapBiomas;
  100 -> reprojeta: covariaveis agregadas para 100 m (media; moda nas
         categoricas) e predicao em 100 m.
  Saida diferente da do modelo ganha '_o<res>' no nome e na colecao
  (h1_px100_RF_o30_<ano>_<bacia> em SAMPLES/AGB_ifn_px100_o30).
Selecao de vars (5K): escolhendo os JSONs <tag>_top<N>.json, o modelo usa so as
N vars (mesmas amostras no GEE, so menos inputProperties) e o nome dos mapas e
dos modelos ganha '_v<N>' (h1_px100_RF_v80_<ano>_<bacia>), sem misturar com os
mapas de todas as vars.

Fluxo de export (px100 dava 'out of memory', Error code 8, apos 5 tentativas):
  1. modelos salvos em asset (padrao): cada classificador (cenario x bioma|macro x
     treino x params) vai 1x para SAMPLES/ifn_anual/modelos_5I/<nome> via
     Export.classifier.toAsset; o mapa usa ee.Classifier.load. Sem isso cada
     worker de cada tile retreina o RF (200 arvores) junto com a pilha.
     Modelo ainda nao pronto: o script espera a task 'mod_...' terminar
     (padrao; poucos minutos) e segue exportando na mesma rodada; respondendo
     'n', os mapas dele ficam para a proxima (o resto e retomado).
  2. shardSize do export menor no px100 (padrao 64; px30 256): o tile de 100 m
     puxa a pilha de 30 m inteira (~11x mais pixels) para o reduceResolution.
  3. mascara nativa aplicada ANTES do classify (nao avalia o RF fora dela) e
     pilha construida no retangulo da unidade (clip na geometria so no fim).
  4. pilha MINIMA (pilha_minima.py, como o regressao_MA.js, que exporta sem
     estourar): so as familias que as vars do modelo usam, select dos indices
     ANTES do reduce no HLS/Landsat, S1 sem ee.Algorithms.If. O D5.pilha
     (buildStack completo + select) nao e mais usado aqui.
  5. export na grade da MapBiomas (crs + crsTransform, 30 m ou atScale(100)),
     regiao = poligono da bacia (lote b).
  6. saida 100 com modelo px100: opcao de usar a pilha gravada do 5J
     (SAMPLES/ifn_anual/pilha_px100; padrao agora [c]alculada minima).

Uso (de dentro de Florestas/regressao/):
  python 5I_mapa_hipoteses_ifn.py       # responde as perguntas
"""
from __future__ import annotations

import glob
import hashlib
import importlib
import json
import os
import sys

import numpy as np
import pandas as pd

D5 = importlib.import_module('5D_mapa_cenario_final')   # faz ee.Initialize
ee = D5.ee
import modelos_common as mc  # noqa: E402
J = importlib.import_module('5J_pilha_px100_ifn')       # pilha px100 gravada (grupos)
import pilha_minima as PM  # noqa: E402                  # pilha so com as vars do modelo
_B = importlib.import_module('5B_avaliar_cenarios_ifn')  # PARAMS fixos (os mesmos do 5G/5H)
NOME_MC = {'RF': 'RandomForest', 'GTB': 'GradBoost'}
# Ajustes so no mapa, por cima dos PARAMS do 5B (os testes 5B/5G/5H usaram sqrt -> 11 vars e
# max_samples 0.5 -> bagFraction 0.5). Gravado na prop 'params' de cada imagem.
GEE_AJUSTE = {}   # vazio: o 5B ja tem 35 vars / 0.8 (era {'RF': {'bagFraction': 0.8, 'variablesPerSplit': 35}})

SAIDA_BASE = D5.SAIDA_BASE
ALVO = D5.ALVO
ESCALA = D5.ESCALA
MACROS_REFORCO = ['21', '22']
IC_NOME = 'AGB_ifn_px{res}'      # SAMPLES/<IC_NOME>: 1 colecao por resolucao
DIR_MODELOS = 'ifn_anual/modelos_5I'   # SAMPLES/<...>: classificadores salvos
SHARD_PADRAO = {30: 256, 100: 64}       # shardSize do export (px100 estourava memoria)
VIT_MIN = 50.0          # % de repeticoes em que o modelo da macro ganha do bioma
# Mascara nativa SEMPRE aplicada no mapa (so classifica pixel nativo), mesmo
# quando o JSON do 5C traz filtro_nativo 0 (c2): limiar = max(JSON, minimo).
# 30 m: % nativo do pixel e 0 ou 100 (100 = pixel nativo); 100 m: % nativo
# no pixel de 100 m. Minimo perguntado no menu (ENTER = este).
LIMIAR_NATIVO_MIN = {30: 100.0, 100: 80.0}
# Anos do mapa: cada cenario e 1 modelo (treino com as amostras ate ano_y)
# aplicado na pilha de cada ano, com ou sem amostra naquele ano. 2025: LULC/
# mascara nativa de 2024 (ano_lulc), PALSAR/SOC do ano mais proximo
# (fontes_por_ano), S1 so do ano (S1_VIZINHOS vazio).
ANOS_PADRAO = '2013-2025'
RES_PADRAO = 100          # cenarios do menu (ENTER): c1 + c2 do px100 (cruz de malta)
HIPS_PADRAO = 'h1'        # hipoteses do menu (ENTER)
# S1 so do ano do mapa, como nas parcelas (treino sem preenchimento). Pixel
# sem cena S1 no ano fica sem mapa. Era D5.s1_vizinhos(ano) (anos vizinhos + 2021).
S1_VIZINHOS = ()
ANO_CORTE = 2017
CONJ_ANTES, CONJ_DEPOIS = 'c1', 'c2'       # ano < ANO_CORTE -> c1; senao c2
perg = D5.perg


# ---------------------------------------------------------------------------
# Plano da H2
# ---------------------------------------------------------------------------
def rmse(d):
    return float(np.sqrt(np.mean((d['pred'] - d['obs']) ** 2)))


def plano_do_5h(in_dir, res, sigla, cen, macros):
    """{macro: dict} a partir do _preds_reps do 5H 'ambos'; None se nao ha."""
    # rodada com juncao (_u) primeiro: e a mais recente e tem o mesmo <c> x <c>@m
    cands = [os.path.join(in_dir, 'cenario_celula', f'px{res}_{sigla}_ambos{suf}', '_preds_reps.csv.gz')
             for suf in ('_u', '')]
    path = next((c for c in cands if os.path.exists(c)), cands[-1])
    if not os.path.exists(path):
        return None, ' / '.join(cands)
    p = pd.read_csv(path)
    p['macro'] = p['macro'].astype(str).str.replace(r'\.0$', '', regex=True)
    p = p[p['cen'].isin([cen, f'{cen}@m'])]
    if p.empty:
        return None, f'{path} (sem {cen} / {cen}@m)'
    rm = (p.groupby(['macro', 'rep', 'cen']).apply(rmse, include_groups=False)
          .unstack('cen'))
    out = {}
    for m in macros:
        if m not in rm.index.get_level_values(0):
            out[m] = {'supera': False, 'vit_macro_pct': None, 'motivo': 'sem 5H'}
            continue
        r = rm.loc[m].dropna()
        vit = float((r[f'{cen}@m'] < r[cen]).mean() * 100)
        out[m] = {'supera': vit > VIT_MIN, 'vit_macro_pct': round(vit, 1),
                  'RMSE_macro_med': round(float(r[f'{cen}@m'].median()), 3),
                  'RMSE_bioma_med': round(float(r[cen].median()), 3),
                  'RMSE_5H': {k: [round(float(r[c].quantile(q)), 3) for q in (.1, .5, .9)]
                              for k, c in (('macro', f'{cen}@m'), ('bioma', cen))},
                  'reps': int(len(r)), 'motivo': '5H ambos'}
    return out, path


def plano_digitado(macros):
    txt = perg('  macros que SUPERAM o bioma (lista, ex.: 22,23; "-" = nenhuma)',
               ','.join(macros))
    sup = set() if txt.strip() == '-' else {t.strip() for t in txt.split(',') if t.strip()}
    return {m: {'supera': m in sup, 'vit_macro_pct': None, 'motivo': 'digitado'} for m in macros}


def montar_plano(sup, macros):
    """H2: macro -> macros de treino."""
    plano = {}
    for m in macros:
        plano[m] = {**sup[m], 'macros_treino': [m]}   # juncao (MACROS_REFORCO) fora: 5H _u
    return plano


# ---------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------
def variantes(vals):
    """Valores possiveis de uma prop no asset (str, int, float)."""
    out = []
    for m in vals:
        out += [str(m), f'{m}.0']
        if str(m).isdigit():
            out += [int(m), float(m)]
    return out


def amostras(info, bioma_u, todas):
    base = f'{D5._bioma_samples_dir(bioma_u)}/ifn_anual/final/{info["tag"]}'
    fc = ee.FeatureCollection(f'{base}_train')
    if todas:
        te = (ee.FeatureCollection(f'{base}_test')
              .filter(ee.Filter.lte('ano_covar', int(info['ano_y']))))
        fc = fc.merge(te)
    return fc


def classificador(info, fc, macros_tr, reg_macro):
    """macros_tr None = bioma; senao filtra o treino pelas bacias dessas macros."""
    g = info['gee']
    args = {k: v for k, v in g['args'].items() if v is not None}
    fn = {'smileRandomForest': ee.Classifier.smileRandomForest,
          'smileGradientTreeBoost': ee.Classifier.smileGradientTreeBoost}[g['tipo']]
    if macros_tr is None:
        tr = fc
    else:
        regs = [r for r, m in reg_macro.items() if m in macros_tr]
        tr = fc.filter(ee.Filter.inList('regiao', variantes(regs)))
    clf = fn(**args).setOutputMode('REGRESSION').train(
        features=tr, classProperty=ALVO, inputProperties=info['vars'])
    return clf, args, tr.size()


def nome_modelo(info, mtr, args, todas):
    """Nome do asset do classificador; o hash dos args troca o nome se os PARAMS mudarem."""
    alvo = 'bioma' if mtr is None else 'm' + '_'.join(mtr)
    h = hashlib.md5(json.dumps(args, sort_keys=True).encode()).hexdigest()[:6]
    suf = info.get('sufixo_mapa', '')      # _v80: JSON do 5K (top N vars)
    return f'mod_{info["tag"]}{suf}_{info["modelo"]}_{alvo}_{"a" if todas else "t"}_{h}'


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def escolher_jsons(fin):
    js = [j for j in sorted(glob.glob(os.path.join(fin, '*_bioma_*.json')))]
    ok = []
    for j in js:
        with open(j, encoding='utf-8') as fp:
            info = json.load(fp)
        if info.get('modelos'):
            print(f'  [pulado] {os.path.basename(j)}: modelo por ano (c3/c4) fora do 5I')
            continue
        ok.append((j, info))
    if not ok:
        sys.exit(f'[erro] nenhum JSON *_bioma_* de c1/c2 em {fin}; rode o 5C com escopo bioma.')
    for i, (j, _) in enumerate(ok):
        print(f'  [{i}] {os.path.basename(j)[:-5]}')
    # padrao: c1 + c2 do px100 (cruz de malta), sem os _top<N> do 5K
    pad = ','.join(str(i) for i, (j, inf) in enumerate(ok)
                   if inf.get('res') == RES_PADRAO and '_top' not in os.path.basename(j)) or 'todos'
    txt = perg(f'cenarios do bioma (indices; por resolucao 1 {CONJ_ANTES} e 1 {CONJ_DEPOIS})', pad)
    if txt != 'todos':
        ok = [ok[int(i)] for i in txt.split(',')]
    infos = [i for _, i in ok if i['conj'] in (CONJ_ANTES, CONJ_DEPOIS)]
    vistos = {}
    for i in infos:
        k = (i['res'], i['conj'])
        if k in vistos:
            sys.exit(f'[erro] 2 cenarios {i["conj"]} px{i["res"]} ({vistos[k]}, {i["tag"]}); escolha 1 por indice.')
        vistos[k] = i['tag']
    return infos


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    in_dir = os.path.join(SAIDA_BASE, bioma_u)
    fin = os.path.join(in_dir, 'final')
    infos = escolher_jsons(fin)

    hips = [h.strip().lower() for h in perg('hipoteses (h1,h2)', HIPS_PADRAO).split(',')]
    sigla = perg('modelo [RF/GTB] (PARAMS do 5B)', 'RF').upper()
    if sigla not in NOME_MC:
        sys.exit(f'[erro] modelo {sigla}')
    for info in infos:
        if info['modelo'] != sigla:
            print(f'  {info["tag"]}: JSON do 5C com {info["modelo"]} -> usando {sigla}')
        info['modelo'] = sigla
        info['gee'] = mc.traduzir_gee(NOME_MC[sigla], _B.PARAMS[sigla], len(info['vars']))
        info['gee']['args'].update(GEE_AJUSTE.get(sigla, {}))
        print(f'  {info["tag"]}: {sigla} {info["gee"]["args"]}')
    todas = perg('treino: [t] so is_train (test reservado p/ validar o mapa) / '
                 '[a] todas as amostras (train + test do 5C)', 't').lower().startswith('a')

    cfg_reg = D5.cfg_regioes(bioma_u)
    if not cfg_reg or cfg_reg.get('whole_biome'):
        sys.exit('[erro] bioma sem regioes (asset/prop) em REGIONS.')
    path_dm = os.path.join(D5._DADOS, f'dict_macro_{bioma_u.lower()}.json')
    with open(path_dm, encoding='utf-8') as fp:
        reg_macro = {r: str(v['macro']) for r, v in json.load(fp)['regioes'].items()}
    macros = sorted(set(reg_macro.values()))

    # planos por cenario (resolucao)
    planos = {}
    macros_h2 = []
    for info in infos:
        if 'h2' not in hips:
            break
        print(f'\n== plano H2: {info["tag"]}')
        sup, src = plano_do_5h(in_dir, info['res'], info['modelo'], info['conj'], macros)
        if sup is None:
            print(f'  [aviso] sem 5H ambos: {src}')
            sup = plano_digitado(macros)
        plano = montar_plano(sup, macros)
        for m, v in plano.items():
            print(f'  macro {m}: {"supera" if v["supera"] else "nao supera"} o bioma'
                  f' (macro ganha {v["vit_macro_pct"]} % das reps; {v["motivo"]})'
                  f' -> H2 {"no mapa final" if v["supera"] else "nao recomendada"}')
        planos[info['tag']] = plano
        macros_h2 += [m for m, v in plano.items() if v['supera']]
        with open(os.path.join(fin, f'plano_h2_{info["conj"]}_px{info["res"]}.json'), 'w', encoding='utf-8') as fp:
            json.dump({'tag': info['tag'], 'criterio': f'{info["conj"]}@m vence {info["conj"]} em > {VIT_MIN} % das reps (5H ambos)',
                       'fonte': src, 'plano': plano}, fp, indent=1)

    if 'h2' in hips:
        dflt = ','.join(sorted(set(macros_h2))) or '-'
        txt = perg('\nH2: macros com modelo proprio no mapa final (lista; "-" = nenhuma)', dflt)
        macros_h2 = [] if txt.strip() == '-' else sorted({t.strip() for t in txt.split(',') if t.strip()})
        fora = [m for m in macros_h2 if m not in macros]
        if fora:
            sys.exit(f'[erro] macros desconhecidas: {fora} (validas: {macros})')
        print(f'  H2 exportada so nas macros {macros_h2 or "nenhuma"}; mapa final = H1 nas demais.')
    anos = D5.ler_anos(perg('anos do mapa (lista ou faixa)', ANOS_PADRAO))
    lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
    lulc_bandas = set(lulc.bandNames().getInfo())
    sem = [a for a in anos if f'classification_{a}' not in lulc_bandas]
    if sem:
        print(f'[aviso] anos sem LULC: {sem} -> LULC/mascara do ano mais proximo')
    proj30 = lulc.select(0).projection()
    regs_bioma = sorted(reg_macro)
    # cache local: fontes por ano e vars ok por cenario x ano (consulta 1x so)
    path_cache = os.path.join(fin, f'_cache_5I_{bioma_u.lower()}.json')
    try:
        with open(path_cache, encoding='utf-8') as fp:
            cache = json.load(fp)
    except (OSError, ValueError):
        cache = {}
    fontes = {int(a): v for a, v in cache.get('fontes', {}).items()}
    novos = [a for a in anos if a not in fontes]
    if novos:
        print(f'verificando fontes dos anos {novos} (1x; cache em {os.path.basename(path_cache)}) ...')
        fontes.update(D5.fontes_por_ano(D5.geom_bacias(cfg_reg, regs_bioma).bounds(1), novos))
        cache['fontes'] = {str(a): v for a, v in fontes.items()}
        with open(path_cache, 'w', encoding='utf-8') as fp:
            json.dump(cache, fp, indent=1, default=str)
    D5.imprimir_fontes({a: fontes[a] for a in anos})
    checados = cache.setdefault('vars_ok', {})      # 'tag|ano' -> [] ou lista de vars que faltam

    exportar = perg('exportar os mapas? [s/n]', 's').lower() == 's'
    salvar_mod = perg('classificador: [s]alvo em asset (treina 1x; recomendado) / [d]ireto no export',
                      's').lower().startswith('s')
    dir_mod = f'{D5._bioma_samples_dir(bioma_u)}/{DIR_MODELOS}'
    mod_prontos, mod_rodando = set(), set()
    if salvar_mod:
        if exportar:
            try:
                ee.data.createAsset({'type': 'FOLDER'}, dir_mod)
                print('pasta criada ->', dir_mod)
            except ee.EEException:
                pass
        mod_prontos = set(D5.listar_nomes(dir_mod))
        mod_rodando = set(D5.tasks_ativas(['mod_']))
        print(f'modelos em {dir_mod}: {len(mod_prontos)} prontos, {len(mod_rodando)} rodando')
    esperar_mod = salvar_mod and exportar and perg(
        'esperar o modelo salvo ficar pronto e exportar os mapas na mesma rodada? [s/n]',
        's').lower().startswith('s')
    ics = {}                     # rotulo (px100, px100_o30, ...) -> colecao usada

    por_res = {}
    for info in infos:
        por_res.setdefault(info['res'], {})[info['conj']] = info
    for res, cens_res in sorted(por_res.items()):
        falta = [cj for cj, cond in ((CONJ_ANTES, any(a < ANO_CORTE for a in anos)),
                                     (CONJ_DEPOIS, any(a >= ANO_CORTE for a in anos)))
                 if cond and cj not in cens_res]
        if falta:
            print(f'\n[aviso] px{res}: sem cenario {falta} (rode o 5C com escopo bioma); esses anos ficam fora.')
        sufs = {i.get('sufixo_mapa', '') for i in cens_res.values()}
        if len(sufs) > 1:
            sys.exit(f'[erro] px{res}: c1 e c2 com selecoes de vars diferentes {sufs}; '
                     'escolha os 2 JSONs da mesma selecao (todas ou _top<N>).')
        res_saida = int(perg(f'\npx{res}: resolucao de saida [30] sem reprojetar (pixel 30 m) / '
                             '[100] reprojetar (agrega para 100 m)', str(res)))
        if res_saida not in (30, 100):
            sys.exit(f'[erro] resolucao de saida {res_saida} (use 30 ou 100)')
        lim_min = float(perg(f'px{res}: % nativo minimo da mascara na saida {res_saida} m '
                             '(sempre aplicada; vale o maior entre este e o do JSON)',
                             str(LIMIAR_NATIVO_MIN[res_saida])))
        if lim_min <= 0:
            sys.exit('[erro] limiar da mascara nativa precisa ser > 0 (0 = sem mascara).')
        suf_o = '' if res_saida == res else f'_o{res_saida}'
        pref = f'px{res}_{sigla}' + sufs.pop() + suf_o   # _v80 = top 80 vars (5K); _o30 = saida 30 m
        rot = f'px{res}{suf_o}'
        ic = f'{D5._bioma_samples_dir(bioma_u)}/{IC_NOME.format(res=res)}{suf_o}'
        ics[rot] = ic
        print(f'{rot} -> {ic}')
        if exportar:
            D5.criar_ic(ic)
        feitos = set(D5.listar_nomes(ic))
        lote = perg(f'px{res}: lote por [b]acia / por [m]acro', 'b').lower()
        shard = int(perg(f'px{res}: shardSize do export (menor = menos memoria por tile)',
                         str(SHARD_PADRAO.get(res_saida, 256))))
        grade = PM.grade_export(proj30, res_saida)
        j_existentes = set()
        usar_j = False
        if res == 100 and res_saida == 100:
            j_existentes = set(D5.listar_nomes(J.ic_pilha(bioma_u)))
            if j_existentes:
                usar_j = perg(f'px100: pilha [c]alculada minima / [g]ravada pelo 5J '
                              f'({len(j_existentes)} assets)', 'c').lower().startswith('g')
        for info in cens_res.values():
            print(f'  {info["tag"]}: pilha minima {len(info["vars"])} vars | {PM.resumo(info["vars"])}')
        ativas = set(D5.tasks_ativas([f'{h}_{pref}' for h in hips]))
        pular = feitos | ativas                     # asset ja existe ou task na fila

        def unidades_de(m):
            regs_m = [r for r in regs_bioma if reg_macro[r] == m]
            return ([(f'macro_{m}', regs_m)] if lote == 'm' else [(r, [r]) for r in regs_m])

        def macros_da(h):
            return macros_h2 if h == 'h2' else macros

        def nomes_do_ano(ano):
            return [f'{h}_{pref}_{ano}_{un}' for h in hips for m in macros_da(h) for un, _ in unidades_de(m)]

        # por cenario: amostras e modelos (cache por conjunto de macros de treino)
        fcs, clfs = {}, {}

        def clf_de(info, mtr):
            """(clf, args, n_treino); clf None = modelo salvo ainda nao pronto."""
            k = (info['tag'], None if mtr is None else tuple(mtr))
            if info['tag'] not in fcs:
                fcs[info['tag']] = amostras(info, bioma_u, todas)
            if k not in clfs:
                clf, args, n_tr = classificador(info, fcs[info['tag']], mtr, reg_macro)
                if salvar_mod and exportar:
                    nome = nome_modelo(info, mtr, args, todas)
                    clf = D5.modelo_salvo(clf, nome, f'{dir_mod}/{nome}',
                                          mod_prontos, mod_rodando, esperar_mod)
                clfs[k] = (clf, args, n_tr)
            return clfs[k]

        # checagem das vars (getInfo interativo): quadrado de 10 km no centro da 1a bacia.
        # A bacia inteira estoura 'User memory limit exceeded' no getInfo.
        aoi_teste = (D5.geom_bacias(cfg_reg, regs_bioma[:1]).centroid(100)
                     .buffer(5000).bounds(100))
        for ano in anos:
            info = cens_res.get(CONJ_ANTES if ano < ANO_CORTE else CONJ_DEPOIS)
            if info is None:
                continue
            tag = info['tag']
            nomes_ano = nomes_do_ano(ano)
            if nomes_ano and all(n in pular for n in nomes_ano):
                print(f'  {ano} ({tag}): {len(nomes_ano)} assets ja existem / rodando; ano pulado.')
                continue
            c = fontes[ano]
            obj = D5.PilhaMapa(bioma_u.capitalize(), ano, list(D5.FAMILIAS_TEMPO),
                               palsar_ano=c['palsar_ano'], soc_ano=c['soc_ano'])
            chave = f'{tag}|{ano}'
            if chave in checados:
                faltam, erro = checados[chave], None
            else:
                faltam, erro = D5.checar_ano(obj, aoi_teste, info['vars'])
                if not erro:                       # so grava resposta valida
                    checados[chave] = faltam
                    with open(path_cache, 'w', encoding='utf-8') as fp:
                        json.dump(cache, fp, indent=1, default=str)
            if erro or faltam:
                print(f'  {ano} ({tag}): pulado ({erro or f"faltam {len(faltam)} vars: {faltam[:5]}"})')
                continue
            print(f'  {ano}: {tag} ({len(info["vars"])} vars)')
            fn = info['filtro_nativo']
            lim_json = float(fn.get(str(res_saida), fn[str(info['res'])]))
            limiar = max(lim_json, lim_min)
            if lim_json < lim_min:
                print(f'    mascara nativa: JSON {tag} traz {lim_json:g} -> usando {limiar:g}')
            # sempre: tambem na pilha do 5J (gravada com o limiar do JSON, 0 no c2)
            msk = PM.mascara(obj, ano, limiar, res_saida, proj30)
            for hip in hips:
                for m in macros_da(hip):
                    unidades = [(un, rr) for un, rr in unidades_de(m)
                                if f'{hip}_{pref}_{ano}_{un}' not in pular]
                    if not unidades:
                        print(f'  {hip}_{pref}_{ano} macro {m}: ja existe / rodando; pulando.')
                        continue
                    if hip == 'h1':
                        mtr, extra = None, {'macros_treino': 'bioma',
                                            'mapa_final': int(m not in macros_h2)}
                    else:
                        v = planos[tag][m]
                        mtr = v['macros_treino']
                        extra = {'macros_treino': '+'.join(mtr), 'supera_bioma': int(v['supera']),
                                 'mapa_final': 1}
                        if v.get('vit_macro_pct') is not None:
                            extra['vit_macro_pct'] = v['vit_macro_pct']
                            q = v['RMSE_5H']['macro']      # RMSE do 5H do modelo da macro (<c>@m)
                            extra.update({'RMSE_5H_p10': q[0], 'RMSE_5H_med': q[1], 'RMSE_5H_p90': q[2],
                                          'RMSE_5H_ref': 'macro'})
                    clf, args, n_tr = clf_de(info, mtr)
                    if clf is None:
                        print(f'  {hip}_{pref}_{ano} macro {m}: aguardando modelo salvo; pulando.')
                        continue
                    props = {
                        'hipotese': hip.upper(), 'tag': tag, 'conj': info['conj'],
                        'res': info['res'], 'janela': info['janela'], 'macro': m,
                        'anos_treino': ','.join(map(str, info['anos_treino'])),
                        'treino_amostras': 'train+test' if todas else 'train',
                        'n_treino': n_tr, 'lulc_ano': obj.lulc_ano,
                        'modelo': info['modelo'], 'year': ano, 'n_vars': len(info['vars']),
                        'vars': ','.join(info['vars']), 'params': json.dumps(args),
                        'palsar_ano': c['palsar_ano'], 'soc_ano': c['soc_ano'],
                        's1_preench_anos': '',      # S1 so do ano do mapa (como nas parcelas)
                        'filtro_nativo': limiar, 'filtro_nativo_json': lim_json,
                        'res_saida': res_saida,
                        'pilha': '5J' if usar_j else 'minima',
                        'escala': ESCALA, 'unidade': f'Mg/ha x {ESCALA} (int32)',
                        'system:time_start': ee.Date.fromYMD(ano, 1, 1).millis(), **extra}
                    for un, rr in unidades:
                        nome = f'{hip}_{pref}_{ano}_{un}'
                        geom = D5.geom_bacias(cfg_reg, rr)
                        if usar_j:
                            falta_j = J.faltando(bioma_u, ano, rr, info['vars'], j_existentes)
                            if falta_j:
                                print(f'  {nome}: faltam {len(falta_j)} assets do 5J '
                                      f'({", ".join(falta_j[:3])}...); pulando.')
                                continue
                            # pilha do 5J ja agregada e mascarada (nativa)
                            st = J.pilha_gravada(bioma_u, ano, info['vars']).updateMask(msk)
                        else:
                            # pilha minima no retangulo (clip poligonal so no fim) e mascara
                            # antes do classify; 30 m sem reprojetar ou agregada para 100 m
                            st = (PM.pilha(obj, geom.bounds(1), info['vars'], res_saida, proj30,
                                           S1_VIZINHOS)
                                  .updateMask(msk))
                        img = (st.classify(clf, 'AGB')
                               .multiply(ESCALA).round().toInt32()
                               .clip(geom)
                               .set(props).set('regiao', un))
                        if not exportar:
                            print(f'  {nome}: pronto (sem exportar)')
                            continue
                        task = ee.batch.Export.image.toAsset(
                            image=img, description=nome[:100], assetId=f'{ic}/{nome}',
                            region=geom if lote == 'b' else geom.bounds(1),
                            maxPixels=1e13, pyramidingPolicy={'.default': 'mean'},
                            shardSize=shard, **grade)     # grade MapBiomas (crs + crsTransform)
                        try:
                            task.start()
                            pular.add(nome)
                            print(f'  {nome}: -> exportando')
                        except ee.EEException as e:
                            print(f'  {nome}: [aviso] nao submetido ({e})')

    if exportar:
        print('\nMapa final (GEE, por resolucao):')
        for ic in ics.values():
            print(f"  ee.ImageCollection('{ic}').filter(ee.Filter.eq('mapa_final', 1))"
                  f".filter(ee.Filter.eq('year', <ano>)).mosaic()")


if __name__ == '__main__':
    main()
