#!/usr/bin/env python
"""5P_carbono_pos_classificacao.py

Pos-classificacao do mapa de AGB do IFN anual (5I, SAMPLES/AGB_ifn_px30) para
CARBONO, em 2 ETAPAS (menu), cada uma exporta e salva antes da seguinte:

  ETAPA 1  ajuste do AGB (sem LandTrendr, sem carbono)
           AGB do mapa -> filtro de classes -> M0 esticado + piso + reducao
           -> SAMPLES/AGB_ifn_px30_ajustado
              nome  : aj_<sel>_<pref>_<ano>_<bacia | carta[_p<k>]>
              banda : AGB (Mg/ha x 100, int32), como o px30 de entrada
              props : year, regiao, ajuste (JSON), fonte, sel, pref, cls_carbono, ...
  ETAPA 2  LandTrendr + carbono (x 0.47), 2 versoes em 2 colecoes:
           A  AGB_ifn_px30_ajustado (etapa 1) -> LT -> x 0.47
              -> SAMPLES/CARBONO_ifn_px30_aj_lt
           B  AGB_ifn_px30 (mapa, com o filtro de classes) -> LT -> x 0.47
              -> SAMPLES/CARBONO_ifn_px30_lt
           formato [a] por ano (padrao): <aj_lt | lt>_<sel>_<pref>_<ano>_<regiao>,
                   bandas C (Mg C/ha x 100, int32) + n_anos, prop year; cada task
                   recalcula o LT da serie toda;
                   [m] multibanda: <aj_lt | lt>_<sel>_<pref>_<regiao>, C_<ano> + n_anos.
           A versao A so roda com a etapa 1 pronta para todos os anos da regiao
           (ano sem imagem ajustada = ano faltante no LT).

Passos por pixel (30 m, grade MapBiomas):
  1. AGB do mapa por ano: imagens h1_<pref>_<ano>_<bacia> (ou h1/h2 com
     mapa_final = 1), 1a banda (AGB ou classification) / 100 -> Mg/ha.
  2. Filtro de classes: MapBiomas do ano, CLS_CARBONO = florestais e savanicas
     do 5I + so 12 e 77 das herbaceas/arbustivas (ano sem LULC -> o mais
     proximo) + limite do bioma (mascara raster). Pixel fora = sem valor no ano.
  3. (etapa 1) Ajuste, metodologia do notebook 5O (4.1 D / E / E2):
       esticado  agb_est = a + c * mapa   (M0 esticado; media dos anos IFN)
                 c = dp(IFN) / dp(mapa), a = media(IFN) - c * media(mapa),
                 nas parcelas de TEST do _parcelas.csv do 5O, por ano
                 (2017, 2024); usa-se a media de a e de c entre os anos.
       piso      agb_est < PISO (5 Mg/ha) -> AGB original do mapa
       reducao   agb_aj = agb_est - b * max(agb_est - A0, 0)^p
                 com b tal que o esticado X vira Y (ENTER: A0 20, p 1.5,
                 200 -> 170). Funcao crescente (nao inverte a ordem).
     M0 (so o mapa) no lugar do M2 (mapa x NDMI_p10): no notebook os dois
     esticados ficam quase iguais, e o M0 nao precisa do HLS no mapa inteiro.
  4. (etapa 2) LandTrendr sobre a serie anual (como o viewer):
     banda 1 = AGB x -1 (segmentacao), banda 2 = AGB (sai em AGB_fit).
     Antes do LT os anos sem valor sao PREENCHIDOS com o ano valido anterior
     (no inicio, com o seguinte): com anos mascarados o LT devolve arrays de
     tamanhos diferentes por pixel ("Array arguments must have same length
     along one axis"). Depois do LT o ano volta a ser mascarado.
     Ano sem ajuste do LT (menos de minObservationsNeeded anos validos) ->
     fica o valor de entrada, sem suavizar.
  5. (etapa 2) Carbono = AGB x 0.47 (Mg C/ha).

Unidade de export (menu): [b] BACIA (padrao) ou [c] CARTA 1:250.000
(retangulo, como o 5M; pode subdividir em pedacos _p<k> quando falha).
Por bacia le direto as imagens da bacia (propriedade regiao + prefixo do ano);
a regiao do export e o footprint da imagem da bacia no px30.
Retomada: pula nome com asset pronto ou task ativa.

Uso (de dentro de Florestas/regressao/posprocesamento/ ou de regressao/):
  python 5P_carbono_pos_classificacao.py   # responde as perguntas (ENTER = padrao)
"""
from __future__ import annotations

import glob
import importlib
import json
import os
import sys

import numpy as np
import pandas as pd

_REG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # Florestas/regressao
sys.path.insert(0, _REG)
M5 = importlib.import_module('5M_mapa_cartas_ifn')     # cartas, limite do bioma, D5 (ee.Initialize), PM
D5, PM, ee, perg = M5.D5, M5.PM, M5.ee, M5.perg
from collect_covars_IFN_anual import CLS_FLORESTA, CLS_SAVANA, ano_lulc  # noqa: E402  (path posto pelo 5D)

# Classes MapBiomas mantidas no mapa de carbono. Mais restrito que o CLS_NATIVO do 5I: das
# herbaceas/arbustivas so 12 (formacao campestre) e 77; saem 11 (campo alagado), 32 (apicum),
# 29 (afloramento rochoso), 50 (restinga herbacea) e 84.
CLS_ARBUSTIVA_C = [12, 77]
CLS_CARBONO = CLS_FLORESTA + CLS_SAVANA + CLS_ARBUSTIVA_C     # [3, 5, 6, 49, 4, 7, 12, 77]

IC_ENTRADA = 'AGB_ifn_px{res}'
IC_AJUSTE = 'AGB_ifn_px{res}_ajustado'     # etapa 1
PREF_AJUSTE = 'aj'
IC_SAIDA = {'A': 'CARBONO_ifn_px{res}_aj_lt', 'B': 'CARBONO_ifn_px{res}_lt'}
PREF_NOME = {'A': 'aj_lt', 'B': 'lt'}
DESC_VERSAO = {'A': 'AGB ajustado (M0 esticado + piso + reducao) + LandTrendr x fator',
               'B': 'AGB do mapa + LandTrendr x fator'}
ANOS_PADRAO = '2013-2025'
BACIAS = [   # regioes da Caatinga no px30 (propriedade regiao)
    '7411', '7754', '7691', '7581', '7625', '7584', '751', '7614',
    '752', '7616', '745', '7424', '773', '7612', '7613',
    '7618', '7561', '755', '7617', '7564', '761111', '761112',
    '7741', '7422', '76116', '7761', '7671', '7615',
    '7764', '757', '771', '7712', '766', '7746', '753', '764',
    '7721', '772', '7619', '765', '7438', '7591', '7592', '7622',
    '746', '7541', '7443', '7544', '763',
]
ANOS_IFN = (2017, 2024)        # anos com ajuste no notebook 5O (media dos coeficientes)
ESCALA_IN = 100                # AGB int32 -> Mg/ha
ESCALA_OUT = 100               # carbono Mg C/ha x 100 (int32)
FATOR_C = 0.47
PISO = 5.0                     # Mg/ha
RED_ALVO = (20, 1.5, 200, 170)  # (A0, p, x, y): esticado x vira y
# LandTrendr: os mesmos do viewer (6 vertices = maxSegments 5)
LT_PARAMS = {
    'maxSegments': 5, 'spikeThreshold': 0.9, 'vertexCountOvershoot': 3,
    'preventOneYearRecovery': False, 'recoveryThreshold': 0.5, 'pvalThreshold': 0.05,
    'bestModelProportion': 0.75, 'minObservationsNeeded': 6,
}
SHARD_PADRAO = 256
CONTA_PADRAO = 'superconta'


# ---------------------------------------------------------------------------
# Ajuste: coeficientes do esticamento a partir do _parcelas.csv do 5O
# ---------------------------------------------------------------------------
def escolher_rodada(bioma_u):
    base = os.path.join(D5.SAIDA_BASE, bioma_u, 'mapa_vs_ifn_anos')
    csvs = sorted(glob.glob(os.path.join(base, '*', '_parcelas.csv')), key=os.path.getmtime)
    if not csvs:
        sys.exit(f'[erro] nenhum _parcelas.csv em {base} (rode o 5O antes)')
    rods = [os.path.basename(os.path.dirname(p)) for p in csvs]
    print('rodadas do 5O:', ', '.join(rods))
    rod = perg('rodada do 5O para o ajuste (mesmo mapa que vai exportar)', rods[-1])
    if rod not in rods:
        sys.exit(f'[erro] rodada {rod} inexistente')
    return rod, os.path.join(base, rod, '_parcelas.csv')


def coef_esticado(path):
    """a, c por ano (test) e a media. Mesmas parcelas do notebook (4.1 D/E): AGB IFN, AGB do
    mapa e NDMI_p10 validos, grupo test. dp com ddof 0 (numpy), como no notebook."""
    df = pd.read_csv(path)
    df['grupo'] = df['grupo'].fillna('fora')
    ok = df['agb_ifn'].notna() & df['agb_mapa'].notna() & (df['grupo'] == 'test')
    if 'NDMI_p10' in df:
        ok &= df['NDMI_p10'].notna()
    por_ano = {}
    for ano in ANOS_IFN:
        d = df[ok & (df['ano'] == ano)]
        if len(d) < 30:
            print(f'  [aviso] {ano}: so {len(d)} parcelas de test; ano fora da media')
            continue
        y, m = d['agb_ifn'].to_numpy(float), d['agb_mapa'].to_numpy(float)
        c = y.std() / m.std()
        por_ano[ano] = {'n': len(d), 'a': float(y.mean() - c * m.mean()), 'c': float(c),
                        'media_ifn': float(y.mean()), 'dp_ifn': float(y.std()),
                        'media_mapa': float(m.mean()), 'dp_mapa': float(m.std())}
    if not por_ano:
        sys.exit('[erro] sem parcelas de test para o ajuste')
    a = float(np.mean([v['a'] for v in por_ano.values()]))
    c = float(np.mean([v['c'] for v in por_ano.values()]))
    return a, c, por_ano


def coef_reducao(a0, p, x, y):
    b = (x - y) / (x - a0) ** p
    # derivada 1 - b p (agb - A0)^(p-1) = 0 -> limite em que a funcao deixa de crescer
    lim = a0 + (1 / (b * p)) ** (1 / (p - 1)) if p > 1 and b > 0 else (np.inf if b < 1 else a0)
    return b, lim


# ---------------------------------------------------------------------------
# Imagens
# ---------------------------------------------------------------------------
def col_ano(ic, sel, pref, ano='', pre=None):
    """Imagens do mapa (h1, ou h1/h2 com mapa_final = 1); ano '' = todos os anos.
    pre (ex. 'aj'): colecao da etapa 1, nomes <pre>_<sel>_<pref>_<ano>_<regiao>."""
    if pre:
        return ic.filter(ee.Filter.stringStartsWith('system:index', f'{pre}_{sel}_{pref}_{ano}'))
    h1 = ee.Filter.stringStartsWith('system:index', f'h1_{pref}_{ano}')
    if sel == 'h1':
        return ic.filter(h1)
    h2 = ee.Filter.stringStartsWith('system:index', f'h2_{pref}_{ano}')
    return ic.filter(ee.Filter.Or(h1, h2)).filter(ee.Filter.eq('mapa_final', 1))


def f_regiao(bacia):
    """regiao = bacia, gravada como texto ou numero."""
    b = str(bacia)
    return ee.Filter.inList('regiao', [b, int(b)] if b.isdigit() else [b])


def banda_agb(img):
    """1a banda como 'AGB': os px30 do 5I saem com a banda 'classification' (outros com 'AGB')."""
    return ee.Image(img).select([0]).rename('AGB')


def agb_ano(ic, sel, pref, ano, lulc, m_bioma, geom=None, bacia=None, pre=None):
    """AGB (Mg/ha) no ano, so pixel das classes CLS_CARBONO dentro do bioma. Ano sem asset =
    mascarada. bacia: so a(s) imagem(ns) da bacia (propriedade regiao); senao, as que tocam geom.
    pre: le a colecao da etapa 1 (ajustado)."""
    col = col_ano(ic, sel, pref, f'{ano}_', pre)
    col = col.filter(f_regiao(bacia)) if bacia is not None else col.filterBounds(geom)
    vazia = ee.Image.constant(0).toFloat().rename('AGB').updateMask(0)
    img = ee.Image(ee.Algorithms.If(col.size().gt(0),
                                    col.map(banda_agb).mosaic().toFloat().divide(ESCALA_IN), vazia))
    nat = (lulc.select(f'classification_{ano_lulc(ano)}')
           .remap(CLS_CARBONO, [1] * len(CLS_CARBONO), 0).eq(1))
    return img.rename('AGB').updateMask(nat).updateMask(m_bioma)


def ajustar(agb, a, c, a0, b, p):
    """M0 esticado (a + c*mapa) -> piso -> reducao progressiva."""
    est = agb.multiply(c).add(a)
    est = est.where(est.lt(PISO), agb)
    red = est.subtract(est.subtract(a0).max(0).pow(p).multiply(b))
    return red.max(0).rename('AGB')


def preencher(series):
    """Ano mascarado -> valor do ano valido anterior; anos iniciais sem valor -> o seguinte.
    Pixel sem nenhum ano valido continua mascarado em todos."""
    imgs = [img for _, img in series]
    fwd, prev = [], None
    for img in imgs:
        prev = img if prev is None else img.unmask(prev)
        fwd.append(prev)
    out, nxt = [None] * len(fwd), None
    for i in range(len(fwd) - 1, -1, -1):
        nxt = fwd[i] if nxt is None else fwd[i].unmask(nxt)
        out[i] = nxt
    return [(ano, img) for (ano, _), img in zip(series, out)]


def landtrendr(series):
    """series = [(ano, img AGB)] -> {ano: AGB suavizado}, mascarado como a entrada.
    Serie preenchida antes do LT (todos os pixels com os mesmos anos) -> AGB_fit tem 1 valor
    por ano, na ordem: pega por indice. Sem ajuste do LT = valor de entrada."""
    cheia = preencher(series)
    col = ee.ImageCollection([
        img.multiply(-1).rename('seg').addBands(img.rename('AGB'))
        .set('system:time_start', ee.Date.fromYMD(ano, 7, 1).millis())
        for ano, img in cheia])
    lt = ee.Algorithms.TemporalSegmentation.LandTrendr(timeSeries=col, **LT_PARAMS)
    fit_arr = lt.select('AGB_fit')
    n = len(series)
    out = {}
    for i, (ano, img) in enumerate(series):
        v = fit_arr.arrayPad([n], -9999).arrayGet([i])
        fit = v.updateMask(v.neq(-9999)).max(0)
        out[ano] = fit.unmask(img).updateMask(img.mask()).rename('AGB')
    return out


def carbono(agb):
    return agb.multiply(FATOR_C * ESCALA_OUT).round().toInt32()


def n_validos(series, anos):
    n = ee.Image(0)
    for a in anos:
        n = n.add(series[a].mask().gt(0).unmask(0))
    return n.toInt32().rename('n_anos')


def montar(series, anos):
    """{ano: AGB} -> imagem C_<ano> (Mg C/ha x 100, int32) + n_anos."""
    return ee.Image.cat([carbono(series[a]).rename(f'C_{a}') for a in anos] + [n_validos(series, anos)])


# ---------------------------------------------------------------------------
def escolher_conta():
    """Conta GEE: nome ou numero da lista (pastas com credentials em ~/.config/earthengine);
    '-' = credencial padrao (a ultima do earthengine authenticate)."""
    contas = sorted(d for d in os.listdir(D5.DIR_CRED)
                    if os.path.isfile(os.path.join(D5.DIR_CRED, d, 'credentials')))
    print('contas GEE: ' + '  '.join(f'[{i}] {c}' for i, c in enumerate(contas)))
    r = perg('conta GEE (nome ou numero; "-" = credencial padrao)', CONTA_PADRAO)
    if r.isdigit() and int(r) < len(contas):
        r = contas[int(r)]
    if r != '-' and r not in contas:
        sys.exit(f'[erro] conta {r} sem credentials em {D5.DIR_CRED}')
    return r


def escolher_unidades(bioma_u, lim_fc, col_sel, sel, pref):
    """[(rotulo, carta, pedaco, geometria do export, bacia | None)]."""
    unid = perg('unidade de export: [b] bacia (como o px30) / [c] carta 1:250.000', 'b').lower()[:1]
    if unid == 'b':
        bacias = list(BACIAS)
        print(f'  {len(bacias)} bacias: {", ".join(bacias[:15])}{" ..." if len(bacias) > 15 else ""}')
        txt = perg('bacias a exportar (lista; "todas")', 'todas')
        if txt != 'todas':
            pedidas = [t.strip() for t in txt.split(',') if t.strip()]
            fora = [k for k in pedidas if k not in bacias]
            if fora:
                sys.exit(f'[erro] bacias fora da lista BACIAS: {fora}')
            bacias = pedidas
        tem = {str(r) for r in col_sel.aggregate_array('regiao').distinct().getInfo()}   # 1 getInfo
        sem = [b for b in bacias if b not in tem]
        if sem:
            print(f'  [aviso] sem imagem {sel}_{pref} no px30 (puladas): {sem}')
        return 'bacia', [(b, '', '', col_sel.filter(f_regiao(b)).first().geometry(), b)
                         for b in bacias if b in tem]
    if unid == 'c':
        print('lendo as cartas que tocam o bioma ...')
        cartas = M5.cartas_do_bioma(lim_fc)
        print(f'  {len(cartas)} cartas: {", ".join(list(cartas)[:12])}{" ..." if len(cartas) > 12 else ""}')
        txt = perg('cartas a exportar (lista de grid_name, ex.: SC-24-V-A; "todas")', 'todas')
        if txt != 'todas':
            pedidas = [t.strip() for t in txt.split(',') if t.strip()]
            fora = [k for k in pedidas if k not in cartas]
            if fora:
                sys.exit(f'[erro] cartas fora do bioma / inexistentes: {fora}')
            cartas = {k: cartas[k] for k in pedidas}
        n_sub = int(perg('subdividir cada carta: 1 = inteira; 2 = 4 pedacos; 3 = 9 pedacos', '1'))
        return 'carta', [(M5.id_carta(k) + s, k, s.lstrip('_') or 'inteira', g, None)
                         for k, bb in cartas.items() for s, g in M5.pedacos(bb, n_sub)]
    sys.exit(f'[erro] unidade {unid}')


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = escolher_conta()
    if conta != '-':
        D5.iniciar_conta(conta)
    etapa = perg('etapa: [1] ajuste do AGB (salva AGB_ifn_px30_ajustado) / '
                 '[2] LandTrendr + carbono (le o ajustado salvo)', '1')
    if etapa not in ('1', '2'):
        sys.exit(f'[erro] etapa {etapa}')

    versoes = ['AJ']
    if etapa == '2':
        txt = perg('versoes: [A] ajustado + LT x 0.47, [B] so LT x 0.47 (ex. A,B)', 'A,B').upper()
        versoes = [v.strip() for v in txt.split(',') if v.strip()]
        if not versoes or any(v not in IC_SAIDA for v in versoes):
            sys.exit(f'[erro] versoes {versoes}')

    rod, path_csv = escolher_rodada(bioma_u)
    partes = rod.split('_')          # <rot>_<sel>_<pref...>_<unid>, ex. px30_h1_px30_RF_sub
    res = int(partes[0].replace('px', '')) if partes[0].startswith('px') else 30
    sel = perg('mapa de entrada: [h1] so H1 / [final] mapa final', partes[1] if len(partes) > 3 else 'h1')
    if sel not in ('h1', 'final'):
        sys.exit(f'[erro] selecao {sel}')
    pref = perg('prefixo do 5I (<res>_<modelo>[_v<N>])', '_'.join(partes[2:-1]) if len(partes) > 3 else 'px30_RF')
    if partes[1:2] != [sel] or '_'.join(partes[2:-1]) != pref:
        print(f'  [aviso] a rodada {rod} nao e do mapa {sel} / {pref}: o ajuste foi feito em outro mapa')
    anos = D5.ler_anos(perg('anos', ANOS_PADRAO))

    ajuste = None
    if etapa == '1':
        a, c, por_ano = coef_esticado(path_csv)
        print('esticado (M0) por ano, parcelas de test: agb_est = a + c * mapa')
        for ano, v in por_ano.items():
            print(f'  {ano}: n {v["n"]}, a {v["a"]:.4f}, c {v["c"]:.4f} '
                  f'(IFN {v["media_ifn"]:.2f} +- {v["dp_ifn"]:.2f}; mapa {v["media_mapa"]:.2f} +- {v["dp_mapa"]:.2f})')
        print(f'  media usada: a {a:.4f}, c {c:.4f}')
        txt = perg('reducao A0, p, x, y (esticado x vira y)', ','.join(map(str, RED_ALVO)))
        a0, p, x, y = (float(t) for t in txt.split(','))
        b, lim = coef_reducao(a0, p, x, y)
        print(f'  reducao: b {b:.6f}; funcao crescente ate AGB esticado {lim:.0f} Mg/ha')
        ajuste = {'metodo': 'M0 esticado + piso + reducao progressiva', 'a': a, 'c': c,
                  'por_ano': por_ano, 'piso': PISO, 'A0': a0, 'p': p, 'b': b, 'alvo': [x, y],
                  'rodada_5O': rod}
    else:
        fator = float(perg('fator AGB -> carbono', str(FATOR_C)))
        if fator != FATOR_C:
            globals()['FATOR_C'] = fator

    samples = D5._bioma_samples_dir(bioma_u)
    ic_in = ee.ImageCollection(f'{samples}/{IC_ENTRADA.format(res=res)}')
    ic_aj_path = f'{samples}/{IC_AJUSTE.format(res=res)}'
    ic_aj = ee.ImageCollection(ic_aj_path)
    lim_fc = M5.limite_bioma(bioma_u)
    tipo_unid, unidades = escolher_unidades(bioma_u, lim_fc, col_ano(ic_in, sel, pref), sel, pref)
    shard = int(perg('shardSize do export (menor = menos memoria por tile)', str(SHARD_PADRAO)))
    formato = 'a'
    if etapa == '2':
        formato = perg('formato: [a] 1 imagem por ano (como o px30) / [m] multibanda (C_<ano>)', 'a').lower()[:1]
        if formato not in ('a', 'm'):
            sys.exit(f'[erro] formato {formato}')
    exportar = perg('exportar? [s/n]', 's').lower() == 's'

    lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
    proj30 = lulc.select(0).projection()
    grade = PM.grade_export(proj30, 30)
    m_bioma = ee.Image(0).paint(lim_fc, 1).selfMask()

    ics = ({'AJ': ic_aj_path} if etapa == '1'
           else {v: f'{samples}/{IC_SAIDA[v].format(res=res)}' for v in versoes})
    pref_nome = {'AJ': PREF_AJUSTE, **PREF_NOME}
    prontos = set()
    for v in versoes:
        if exportar:
            D5.criar_ic(ics[v])
        prontos |= set(D5.listar_nomes(ics[v]))
    rodando = set(D5.tasks_ativas([f'{pref_nome[v]}_{sel}_{pref}_' for v in versoes]))
    print(f'  ja existem {len(prontos)} assets nas colecoes de saida; {len(rodando)} tasks ativas '
          f'(PENDING/READY/RUNNING/CANCELLING) desta conta com o prefixo')
    if (prontos or rodando) and perg('refazer mesmo assim (ignora asset pronto e task ativa; asset pronto '
                                     'precisa ser apagado antes, senao o export falha)? [s/n]', 'n') == 's':
        prontos, rodando = set(), set()
    pular = prontos | rodando

    props_base = {'anos': ','.join(map(str, anos)), 'fonte': f'{samples}/{IC_ENTRADA.format(res=res)}',
                  'sel': sel, 'pref': pref, 'bioma': bioma_u, 'cls_carbono': ','.join(map(str, CLS_CARBONO)),
                  'unidade_export': tipo_unid}
    if etapa == '1':
        props_base.update({'etapa': 'ajuste', 'escala': ESCALA_IN, 'unidade': f'Mg/ha x {ESCALA_IN} (int32)',
                           'ajuste': json.dumps(ajuste),
                           'descricao': 'AGB ajustado (M0 esticado + piso + reducao), sem LandTrendr'})
    else:
        props_base.update({'etapa': 'lt_carbono', 'fator_carbono': FATOR_C, 'escala': ESCALA_OUT,
                           'unidade': f'Mg C/ha x {ESCALA_OUT} (int32)', 'lt_params': json.dumps(LT_PARAMS),
                           'fonte_ajustado': ic_aj_path})

    def nomes_de(v, reg):
        """[(nome, ano | None)] das imagens da versao v na regiao."""
        base = f'{pref_nome[v]}_{sel}_{pref}'
        return ([(f'{base}_{a}_{reg}', a) for a in anos] if formato == 'a' else [(f'{base}_{reg}', None)])

    def submeter(img, nome, v, g):
        nonlocal n_tasks
        if not exportar:
            print(f'  {nome}: pronto (sem exportar)')
            return
        task = ee.batch.Export.image.toAsset(
            image=img, description=nome[:100], assetId=f'{ics[v]}/{nome}', region=g,
            maxPixels=1e13, pyramidingPolicy={'.default': 'mean'}, shardSize=shard, **grade)
        try:
            task.start()
            pular.add(nome)
            n_tasks += 1
            print(f'  {nome}: -> exportando')
        except ee.EEException as e:
            print(f'  {nome}: [aviso] nao submetido ({e})')

    def com_ano(img, a):
        return img.set({'year': a, 'system:time_start': ee.Date.fromYMD(a, 1, 1).millis(),
                        'system:time_end': ee.Date.fromYMD(a, 12, 31).millis()})

    incomp = set()
    # versao A da etapa 2: regiao sem todos os anos no ajustado e pulada INTEIRA (A e B), sem
    # perguntar; roda de novo depois que a etapa 1 terminar (1 getInfo)
    if etapa == '2' and 'A' in versoes:
        feitos = set(D5.listar_nomes(ic_aj_path))
        falta = {reg: [a for a in anos if f'{PREF_AJUSTE}_{sel}_{pref}_{a}_{reg}' not in feitos]
                 for reg, *_ in unidades}
        incomp = {reg for reg, l in falta.items() if l}
        if incomp:
            print(f'  [aviso] {len(incomp)} regioes sem todos os anos no ajustado, puladas (A e B):')
            for reg in sorted(incomp):
                print(f'    {reg}: faltam {falta[reg]}')

    n_tasks = 0
    print(f'etapa {etapa}: {len(unidades)} {tipo_unid}s x {len(versoes)} versoes'
          + (f' x {len(anos)} anos' if formato == 'a' else ' (todos os anos em cada imagem)'))
    for reg, carta, pedaco, g, bacia in unidades:
        if reg in incomp:
            print(f'  {reg}: pulada (ajustado incompleto)')
            continue
        todos = [nm for v in versoes for nm, _ in nomes_de(v, reg)]
        alvo = {v: [(nm, a) for nm, a in nomes_de(v, reg) if nm not in pular] for v in versoes}
        alvo = {v: l for v, l in alvo.items() if l}
        if not alvo:
            n_p = sum(nm in prontos for nm in todos)
            n_r = sum(nm in rodando for nm in todos)
            print(f'  {reg}: pulada ({n_p} de {len(todos)} ja existem, {n_r} com task ativa'
                  + ')')
            if n_r:
                print(f'    ativas: {sorted(nm for nm in todos if nm in rodando)[:5]}')
            continue
        props_reg = dict(props_base, regiao=reg, carta=carta, pedaco=pedaco)

        if etapa == '1':
            for nome, a in alvo['AJ']:
                agb = agb_ano(ic_in, sel, pref, a, lulc, m_bioma, geom=g, bacia=bacia)
                img = (ajustar(agb, ajuste['a'], ajuste['c'], ajuste['A0'], ajuste['b'], ajuste['p'])
                       .multiply(ESCALA_IN).round().toInt32().rename('AGB'))
                submeter(com_ano(img.set(props_reg), a), nome, 'AJ', g)
            continue

        for v, lista in alvo.items():
            entrada = [(a, agb_ano(ic_aj if v == 'A' else ic_in, sel, pref, a, lulc, m_bioma, geom=g,
                                   bacia=bacia, pre=PREF_AJUSTE if v == 'A' else None)) for a in anos]
            suave = landtrendr(entrada)
            props = dict(props_reg, versao=v, descricao=DESC_VERSAO[v])
            if formato == 'm':
                submeter(montar(suave, anos).set(props), lista[0][0], v, g)
                continue
            n_val = n_validos(suave, anos)
            for nome, a in lista:
                submeter(com_ano(carbono(suave[a]).rename('C').addBands(n_val).set(props), a), nome, v, g)

    print(f'\n{n_tasks} tasks criadas.')
    for v in versoes:
        if v == 'AJ':
            print(f"ajustado: ee.ImageCollection('{ics[v]}').filter(ee.Filter.eq('year', <ano>))"
                  f".select('AGB').mosaic().divide({ESCALA_IN})  # Mg/ha")
        elif formato == 'a':
            print(f"{v}: ee.ImageCollection('{ics[v]}').filter(ee.Filter.eq('year', <ano>))"
                  f".select('C').mosaic().divide({ESCALA_OUT})  # Mg C/ha")
        else:
            print(f"{v}: ee.ImageCollection('{ics[v]}').select('C_<ano>').mosaic().divide({ESCALA_OUT})  # Mg C/ha")


if __name__ == '__main__':
    main()
