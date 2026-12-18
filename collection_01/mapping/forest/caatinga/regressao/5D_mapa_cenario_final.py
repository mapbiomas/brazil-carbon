#!/usr/bin/env python
"""5D_mapa_cenario_final.py

Mapa de AGB com o(s) cenario(s) final(is) do IFN anual, lidos dos JSONs do
5C_exportar_cenario_final.py (saidas/cenarios_ifn/<BIOMA>/final/<tag>.json).

Por cenario (tag = <conj>_px<res>_<escopo>_<janela>):
  treino : asset SAMPLES/ifn_anual/final/<tag>_train (exportado pelo 5C),
           alvo agb_Mg_ha, inputProperties = vars do JSON
  modelo : JSON['gee'] -> ee.Classifier.smileRandomForest / smileGradientTreeBoost
           (REGRESSION). c1/c2: treinado 1x e aplicado a cada ano. c3/c4
           (janela por_ano): JSON['modelos'][ano] -> 1 modelo por ano do mapa,
           treinado com o _train filtrado por ano_covar e as vars daquele ano
           (ano sem amostra: modelo do ultimo ano com amostra; cache por ano)
  pilha  : CollectCovarsIFNAnual do ano do mapa (mesma pilha da coleta, HLS v2,
           historico LULC ate o ano, solo, Landsat SMA, HLS seca); PALSAR e SOC do
           ano ou o mais proximo (fontes_por_ano); Sentinel-1 a partir de 2022
           preenchido pelos anos vizinhos e por 2021 (bacia sem cena quebrava o
           export, como no 4F)
  px30   : predicao no pixel de 30 m da grade MapBiomas
  px100  : covariaveis agregadas para 100 m (reduceResolution: media; moda nas
           categoricas), como a media do quadrado de 100 m das amostras;
           floresta/savana/arbustiva/antropico_perc incluidos
  mascara: vegetacao nativa do ano com o MESMO limiar do 5A (JSON filtro_nativo):
           px30 pixel nativo; px100 % nativo no pixel de 100 m >= limiar
  area   : escopo 'bioma' -> todas as bacias; 'macro_XX' -> bacias da macro
           (dict_macro_<bioma>.json)
Ano sem alguma var do modelo na pilha (ex.: S1 antes de 2015): ano pulado.
Ano sem LULC no MapBiomas (ex.: 2025): LULC/mascara do ano mais proximo.
Anos padrao: 2017-2024 (c1/c2); c3/c4: os anos de JSON['modelos'].

Saida: ImageCollection SAMPLES/ifn_anual/mapas_agb
  nome  : <tag>_<ano>            (lote escopo: 1 imagem por escopo x ano)
          <tag>_<ano>_<bacia>    (lote bacia)
  banda : 'AGB' int32 = Mg/ha x 100 arredondado (17023 = 170,23 Mg/ha)
  props : tag, conj, res, escopo, janela, anos_treino, modelo, year, regiao,
          n_treino, n_vars, vars, params, palsar_ano, soc_ano, s1_preench_anos,
          filtro_nativo, escala, R2/RMSE/RMSE_pct/vies do test_fixo_ua (5B)
Lote padrao: px100 -> escopo inteiro; px30 -> por bacia (pesado demais inteiro).
Retomada: pula nome que ja existe na colecao ou com task ativa.

Fluxo de export (px100 dava 'out of memory', Error code 8; igual ao 5I):
  1. modelos salvos em asset (padrao): cada classificador (cenario x ano_covar
     x params) vai 1x para SAMPLES/ifn_anual/modelos_5D/<nome> via
     Export.classifier.toAsset; o mapa usa ee.Classifier.load (sem retreinar o
     RF em cada worker). Modelo nao pronto: o script espera a task
     'mod5D_...' terminar (padrao; poucos minutos) e segue exportando os mapas
     na mesma rodada; respondendo 'n', os mapas dele ficam para a proxima.
  2. shardSize do export menor no px100 (padrao 64; px30 256).
  3. mascara nativa ANTES do classify e pilha no retangulo da unidade (clip na
     geometria so no fim).

Uso (de dentro de Florestas/regressao/):
  python 5D_mapa_cenario_final.py       # responde as perguntas
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_FLORESTAS = os.path.dirname(_HERE)
sys.path.append(os.path.join(_FLORESTAS, 'coleta'))
sys.path.append(os.path.join(_FLORESTAS, 'coleta', 'IFN'))

import ee  # noqa: E402

# Importacao dispara ee.Initialize(project='mapbiomas-brazil').
from collect_covars_IFN_anual import (  # noqa: E402
    CLS_NATIVO, FAMILIAS_TEMPO, CollectCovarsIFNAnual, ano_lulc, cfg_regioes,
    fontes_por_ano, imprimir_fontes, listar_nomes,
)
from collect_covars_gedi_fromGrade import ClassCollectGEDICovars, _bioma_samples_dir  # noqa: E402

SAIDA_BASE = os.path.join(_HERE, 'saidas', 'cenarios_ifn')
_DADOS = os.path.join(_FLORESTAS, 'dados', 'grids')
ALVO = 'agb_Mg_ha'
ESCALA = 100
ANOS_PADRAO = '2017-2024'
CATEGORICAS = ['geomorph_class', 'fitofisionomia', 'mapbiomas_lulc']
DIR_MODELOS = 'ifn_anual/modelos_5D'   # SAMPLES/<...>: classificadores salvos
PRIORIDADE_MODELO = 9000   # 0-9999 (padrao 100): o modelo fura a fila dos mapas
SHARD_PADRAO = {30: 256, 100: 64}       # shardSize do export (px100 estourava memoria)
ATIVAS = {'PENDING', 'RUNNING', 'READY', 'CANCELLING'}
DIR_CRED = os.path.expanduser('~/.config/earthengine')
PROJETO = 'mapbiomas-brazil'

# Sentinel-1 no mapa (igual ao 4F): fim do S1B em dez/2021 -> bacia sem cena.
S1_ANO_COMPLETO = 2021
S1_ANOS_VALIDOS = range(2017, 2026)


def s1_vizinhos(ano):
    if ano <= S1_ANO_COMPLETO:
        return []
    viz = [a for a in (ano - 1, ano + 1) if a in S1_ANOS_VALIDOS]
    return [a for a in dict.fromkeys(viz + [S1_ANO_COMPLETO]) if a != ano]


class PilhaMapa(CollectCovarsIFNAnual):
    """Pilha da coleta com o S1 preenchido pelos anos vizinhos (so no mapa)."""

    def buildSentinel1(self, aoi):
        s1 = super().buildSentinel1(aoi)
        anos = s1_vizinhos(self.year)
        if not anos:
            return s1
        fill = self._no_ano(anos[-1], super().buildSentinel1, aoi)
        for a in reversed(anos[:-1]):
            img = self._no_ano(a, super().buildSentinel1, aoi)
            fill = _preencher(img, fill)
        return _preencher(s1, fill)


def _preencher(img, fill):
    """img.unmask(fill), tolerando img ou fill sem bandas (bacia/ano sem cena S1)."""
    vazio_img = img.bandNames().size().eq(0)
    vazio_fill = fill.bandNames().size().eq(0)
    return ee.Image(ee.Algorithms.If(
        vazio_img, fill,
        ee.Algorithms.If(vazio_fill, img, img.unmask(fill))))


# ---------------------------------------------------------------------------
# Utilitarios
# ---------------------------------------------------------------------------
def perg(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or padrao


def ler_anos(txt):
    anos = []
    for parte in txt.split(','):
        parte = parte.strip()
        if '-' in parte:
            i, f = (int(x) for x in parte.split('-'))
            anos.extend(range(i, f + 1))
        elif parte:
            anos.append(int(parte))
    return sorted(set(anos))


def iniciar_conta(conta):
    """Reinicializa com as credenciais salvas de outra conta (como no 4F)."""
    from google.oauth2.credentials import Credentials
    path = os.path.join(DIR_CRED, conta, 'credentials')
    if not os.path.exists(path):
        sys.exit(f'[erro] sem credenciais da conta {conta}: {path}')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    cred = Credentials(None, refresh_token=d['refresh_token'],
                       client_id=d['client_id'], client_secret=d['client_secret'],
                       token_uri='https://oauth2.googleapis.com/token',
                       scopes=ee.oauth.SCOPES)
    ee.Initialize(credentials=cred, project=PROJETO)
    print(f'GEE: conta {conta} | project {PROJETO}')


def tasks_ativas(prefixos):
    out = set()
    try:
        for op in ee.data.listOperations():
            meta = op.get('metadata', {})
            nome = meta.get('description') or ''
            if meta.get('state') in ATIVAS and any(nome.startswith(p) for p in prefixos):
                out.add(nome)
    except ee.EEException as e:
        print(f'  [aviso] nao listou as tasks ({e})')
    return out


def criar_ic(path):
    try:
        ee.data.createAsset({'type': 'IMAGE_COLLECTION'}, path)
        print('colecao criada ->', path)
    except ee.EEException:
        pass


# ---------------------------------------------------------------------------
# Bacias do escopo
# ---------------------------------------------------------------------------
def bacias_do_escopo(bioma_u, escopo, cfg_reg):
    path = os.path.join(_DADOS, f'dict_macro_{bioma_u.lower()}.json')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fp:
            regs = json.load(fp)['regioes']
        if escopo == 'bioma':
            return sorted(regs)
        m = escopo.replace('macro_', '')
        return sorted(r for r, v in regs.items() if str(v['macro']) == m)
    if escopo != 'bioma':
        sys.exit(f'[erro] escopo {escopo} sem {path}')
    return sorted(map(str, ee.FeatureCollection(cfg_reg['asset'])
                      .aggregate_array(cfg_reg['prop']).distinct().getInfo()))


def geom_bacias(cfg_reg, regs):
    prop = cfg_reg['prop']
    vals = [int(r) if str(r).isdigit() else r for r in regs] + [str(r) for r in regs]
    return (ee.FeatureCollection(cfg_reg['asset'])
            .filter(ee.Filter.inList(prop, vals)).geometry())


# ---------------------------------------------------------------------------
# Modelo e pilha
# ---------------------------------------------------------------------------
def classificador(info, bioma_u, m=None):
    """m = JSON['modelos'][ano] (c3/c4) -> treino do ano_covar com as vars dele."""
    g = (m or info)['gee']
    vars_ = (m or info)['vars']
    args = {k: v for k, v in g['args'].items() if v is not None}
    fn = {'smileRandomForest': ee.Classifier.smileRandomForest,
          'smileGradientTreeBoost': ee.Classifier.smileGradientTreeBoost}[g['tipo']]
    treino = ee.FeatureCollection(
        f'{_bioma_samples_dir(bioma_u)}/ifn_anual/final/{info["tag"]}_train')
    if m:
        treino = treino.filter(ee.Filter.eq('ano_covar', m['ano_covar']))
    clf = fn(**args).setOutputMode('REGRESSION').train(
        features=treino, classProperty=ALVO, inputProperties=vars_)
    return clf, args, vars_


def nome_modelo(info, m, args):
    """Nome do asset do classificador; o hash dos args troca o nome se os PARAMS mudarem."""
    h = hashlib.md5(json.dumps(args, sort_keys=True).encode()).hexdigest()[:6]
    alvo = f'ac{m["ano_covar"]}' if m else 'todos'
    return f'mod5D_{info["tag"]}{info.get("sufixo_mapa", "")}_{info["modelo"]}_{alvo}_{h}'


def _estado_task(desc):
    """Estado da task mais recente com essa descricao (None se nao achou)."""
    try:
        for op in ee.data.listOperations():          # mais recentes primeiro
            meta = op.get('metadata', {})
            if meta.get('description') == desc:
                return meta.get('state'), op.get('error', {}).get('message')
    except ee.EEException:
        pass
    return None, None


def modelo_salvo(clf, nome, aid, prontos, rodando, esperar, max_min=60):
    """Classificador a usar no mapa: ee.Classifier.load do asset salvo.

    Asset ausente: exporta (se nao ha task) e, com esperar, aguarda ficar
    pronto. Task falhou: devolve o clf treinado direto (fallback). Sem
    esperar (ou estourou max_min): None = mapas dele na proxima rodada.
    """
    if nome in prontos:
        print(f'  modelo {nome}: carregado do asset')
        return ee.Classifier.load(aid)
    if nome not in rodando:
        kw = dict(classifier=clf, description=nome[:100], assetId=aid)
        try:
            try:
                ee.batch.Export.classifier.toAsset(**kw, priority=PRIORIDADE_MODELO).start()
            except ee.EEException as e:
                # projeto nao comercial: 'Custom priority can only be set on tasks in
                # registered commercial projects.' -> exporta sem prioridade
                if 'priority' not in str(e).lower():
                    raise
                ee.batch.Export.classifier.toAsset(**kw).start()
            rodando.add(nome)
            print(f'  modelo {nome}: -> exportando')
        except ee.EEException as e:
            print(f'  modelo {nome}: [aviso] export do modelo falhou ({e}); usando treino direto')
            return clf
    if not esperar:
        print(f'  modelo {nome}: task rodando; mapas dele na proxima rodada')
        return None
    t0 = time.time()
    while time.time() - t0 < max_min * 60:
        try:
            ee.data.getAsset(aid)
            prontos.add(nome)
            rodando.discard(nome)
            print(f'  modelo {nome}: pronto ({time.time() - t0:.0f}s); carregado do asset')
            return ee.Classifier.load(aid)
        except ee.EEException:
            pass
        estado, msg = _estado_task(nome[:100])
        if estado in ('FAILED', 'CANCELLED'):
            rodando.discard(nome)
            print(f'  modelo {nome}: [aviso] task {estado} ({msg}); usando treino direto')
            return clf
        print(f'  modelo {nome}: aguardando ({estado or "?"}, {time.time() - t0:.0f}s) ...', end='\r')
        time.sleep(20)
    print(f'\n  modelo {nome}: passou de {max_min} min; mapas dele na proxima rodada')
    return None


def pilha(obj, geom, info, proj30, vars_):
    """Pilha com as vars do modelo na resolucao do cenario."""
    st = obj.buildStack(geom)
    if info['res'] == 100:
        st = st.addBands(obj.buildLulcPerc())
    st = st.select(vars_)
    if info['res'] == 30:
        return st
    proj100 = proj30.atScale(100)
    cat = [v for v in vars_ if v in CATEGORICAS]
    cont = [v for v in vars_ if v not in cat]
    base = st.reproject(proj30)
    out = (base.select(cont)
           .reduceResolution(ee.Reducer.mean(), maxPixels=64).reproject(proj100))
    if cat:
        moda = (base.select(cat)
                .reduceResolution(ee.Reducer.mode(), maxPixels=64).reproject(proj100))
        out = out.addBands(moda)
    return out.select(vars_)


def mascara(obj, ano, info, proj30):
    limiar = float(info['filtro_nativo'][str(info['res'])])
    nat = obj.nativo_img(ano)          # 100 nativo / 0 nao
    if info['res'] == 30:
        return nat.gte(limiar).selfMask()
    pct = (nat.reproject(proj30).reduceResolution(ee.Reducer.mean(), maxPixels=64)
           .reproject(proj30.atScale(100)))
    return pct.gte(limiar).selfMask()


def checar_ano(obj, aoi, vars_):
    """Vars do modelo que faltam na pilha do ano (getInfo leve num aoi pequeno)."""
    try:
        bandas = set(obj.buildStack(aoi).addBands(obj.buildLulcPerc())
                     .bandNames().getInfo())
    except ee.EEException as e:
        return None, str(e)
    return [v for v in vars_ if v not in bandas], None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        iniciar_conta(conta)

    fin = os.path.join(SAIDA_BASE, bioma_u, 'final')
    jsons = sorted(glob.glob(os.path.join(fin, '*.json')))
    if not jsons:
        sys.exit(f'[erro] nenhum JSON em {fin}; rode o 5C.')
    for i, j in enumerate(jsons):
        print(f'  [{i}] {os.path.basename(j)[:-5]}')
    txt = perg('cenarios (indices)', 'todos')
    if txt != 'todos':
        jsons = [jsons[int(i)] for i in txt.split(',')]
    infos = []
    for j in jsons:
        with open(j, encoding='utf-8') as fp:
            infos.append(json.load(fp))

    anos_mod = sorted({int(a) for i in infos for a in (i.get('modelos') or {})})
    padrao = f'{anos_mod[0]}-{anos_mod[-1]}' if anos_mod else ANOS_PADRAO
    anos = ler_anos(perg('anos do mapa (lista ou faixa)', padrao))
    lulc = ee.Image(ClassCollectGEDICovars.options['lulc_asset'])
    lulc_bandas = set(lulc.bandNames().getInfo())
    sem = [a for a in anos if f'classification_{a}' not in lulc_bandas]
    if sem:
        print(f'[aviso] anos sem LULC: {sem} -> LULC/mascara do ano mais proximo'
              f' ({", ".join(f"{a}->{ano_lulc(a)}" for a in sem)})')
    proj30 = lulc.select(0).projection()

    cfg_reg = cfg_regioes(bioma_u)
    if not cfg_reg or cfg_reg.get('whole_biome'):
        sys.exit('[erro] bioma sem regioes (asset/prop) em REGIONS.')
    regs_bioma = bacias_do_escopo(bioma_u, 'bioma', cfg_reg)
    aoi_bioma = geom_bacias(cfg_reg, regs_bioma).bounds(1)
    print('verificando fontes por ano ...')
    fontes = fontes_por_ano(aoi_bioma, anos)
    imprimir_fontes(fontes)

    exportar = perg('exportar os mapas? [s/n]', 's').lower() == 's'
    ic = f'{_bioma_samples_dir(bioma_u)}/ifn_anual/mapas_agb'
    if exportar:
        criar_ic(ic)
    feitos = listar_nomes(ic)
    ativas = tasks_ativas([i['tag'] for i in infos])
    salvar_mod = exportar and perg(
        'classificador: [s]alvo em asset (treina 1x; recomendado) / [d]ireto no export',
        's').lower().startswith('s')
    dir_mod = f'{_bioma_samples_dir(bioma_u)}/{DIR_MODELOS}'
    mod_prontos, mod_rodando = set(), set()
    if salvar_mod:
        try:
            ee.data.createAsset({'type': 'FOLDER'}, dir_mod)
            print('pasta criada ->', dir_mod)
        except ee.EEException:
            pass
        mod_prontos = set(listar_nomes(dir_mod))
        mod_rodando = set(tasks_ativas(['mod5D_']))
        print(f'modelos em {dir_mod}: {len(mod_prontos)} prontos, {len(mod_rodando)} rodando')
    esperar_mod = salvar_mod and perg(
        'esperar o modelo salvo ficar pronto e exportar os mapas na mesma rodada? [s/n]',
        's').lower().startswith('s')

    def clf_salvo(info, m):
        """(clf, args, vars); clf None = modelo salvo ainda nao pronto."""
        clf, args, vars_ = classificador(info, bioma_u, m)
        if not salvar_mod:
            return clf, args, vars_
        nome = nome_modelo(info, m, args)
        clf = modelo_salvo(clf, nome, f'{dir_mod}/{nome}', mod_prontos, mod_rodando, esperar_mod)
        return clf, args, vars_

    for info in infos:
        tag = info['tag'] + info.get('sufixo_mapa', '')     # _v80: JSON do 5K (top N vars)
        lote_padrao = 'e' if info['res'] == 100 else 'b'
        lote = perg(f'\n{tag}: lote [e]scopo inteiro / por [b]acia', lote_padrao).lower()
        shard = int(perg(f'{tag}: shardSize do export (menor = menos memoria por tile)',
                         str(SHARD_PADRAO.get(info['res'], 256))))
        regs = bacias_do_escopo(bioma_u, info['escopo'], cfg_reg)
        print(f'== {tag} | {info["modelo"]} | {len(info["vars"])} vars | '
              f'treino {info["n_treino"]} | {len(regs)} bacias | lote {lote}')
        modelos = info.get('modelos')
        clfs = {}                       # ano_covar do treino -> (clf, args, vars)
        if not modelos:
            clfs[None] = clf_salvo(info, None)
        met = (info.get('metricas_5B') or {}).get('test_fixo_ua', {})
        # quadrado de 10 km no centro da 1a bacia (a bacia inteira estoura memoria no getInfo)
        aoi_teste = geom_bacias(cfg_reg, regs[:1]).centroid(100).buffer(5000).bounds(100)

        for ano in anos:
            m = None
            if modelos:
                m = modelos.get(str(ano))
                if m is None:
                    print(f'  {ano}: sem modelo no JSON; pulado.')
                    continue
            chave = m['ano_covar'] if m else None
            if chave not in clfs:
                clfs[chave] = clf_salvo(info, m)
            clf, args, vars_ = clfs[chave]
            if clf is None:
                print(f'  {ano}: aguardando modelo salvo; pulado.')
                continue
            anos_tr = str(m['ano_covar']) if m else ','.join(map(str, info['anos_treino']))
            c = fontes[ano]
            obj = PilhaMapa(bioma_u.capitalize(), ano, list(FAMILIAS_TEMPO),
                            palsar_ano=c['palsar_ano'], soc_ano=c['soc_ano'])
            faltam, erro = checar_ano(obj, aoi_teste, vars_)
            if erro:
                print(f'  {ano}: [erro] pilha ({erro}); pulado.')
                continue
            if faltam:
                print(f'  {ano}: faltam {len(faltam)} vars do modelo '
                      f'({", ".join(faltam[:5])}...); pulado.')
                continue
            props = {
                'tag': tag, 'conj': info['conj'], 'res': info['res'],
                'escopo': info['escopo'], 'janela': info['janela'],
                'anos_treino': anos_tr, 'lulc_ano': obj.lulc_ano,
                'modelo': info['modelo'], 'year': ano,
                'n_treino': info['n_treino'], 'n_vars': len(vars_),
                'vars': ','.join(vars_), 'params': json.dumps(args),
                'palsar_ano': c['palsar_ano'], 'soc_ano': c['soc_ano'],
                's1_preench_anos': ','.join(map(str, s1_vizinhos(ano))),
                'filtro_nativo': info['filtro_nativo'][str(info['res'])],
                'escala': ESCALA, 'unidade': f'Mg/ha x {ESCALA} (int32)',
                'system:time_start': ee.Date.fromYMD(ano, 1, 1).millis()}
            for k in ('R2', 'RMSE', 'RMSE_rel_pct', 'vies', 'n'):
                if met.get(k) is not None:
                    props[f'{k}_test_fixo_ua'] = met[k]

            unidades = ([(None, regs)] if lote == 'e' else [(r, [r]) for r in regs])
            for reg, rr in unidades:
                nome = f'{tag}_{ano}' + (f'_{reg}' if reg else '')
                if nome in feitos or nome in ativas:
                    print(f'  {nome}: ja existe / rodando; pulando.')
                    continue
                geom = geom_bacias(cfg_reg, rr)
                # pilha no retangulo (clip poligonal so no fim) e mascara antes do classify
                img = (pilha(obj, geom.bounds(1), info, proj30, vars_)
                       .updateMask(mascara(obj, ano, info, proj30))
                       .classify(clf, 'AGB')
                       .multiply(ESCALA).round().toInt32()
                       .clip(geom)
                       .set(props).set('regiao', reg or info['escopo']))
                if not exportar:
                    print(f'  {nome}: pronto (sem exportar)')
                    continue
                task = ee.batch.Export.image.toAsset(
                    image=img, description=nome[:100], assetId=f'{ic}/{nome}',
                    region=geom.bounds(1) if reg is None else geom,
                    scale=info['res'], crs='EPSG:4326', maxPixels=1e13,
                    pyramidingPolicy={'.default': 'mean'}, shardSize=shard)
                try:
                    task.start()
                    print(f'  {nome}: -> exportando')
                except ee.EEException as e:
                    print(f'  {nome}: [aviso] nao submetido ({e})')


if __name__ == '__main__':
    main()
