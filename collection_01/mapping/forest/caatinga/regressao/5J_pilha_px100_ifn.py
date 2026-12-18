#!/usr/bin/env python
"""5J_pilha_px100_ifn.py

Grava em asset a pilha de covariaveis px100 (ja agregada para 100 m) por
ano x bacia x GRUPO de bandas, para o 5I classificar a partir dela.

Por que: o mapa px100 calculado direto (pilha HLS/Landsat/S1 a 30 m ->
reduceResolution -> RF) estoura memoria no GEE ('User memory limit exceeded',
'out of memory') mesmo com shardSize 64, gastando 250-700 mil EECU-s por
bacia. Aqui cada task calcula so 1 grupo de bandas (menos memoria por tile) e
a pilha e calculada 1x por ano: H1, H2, novos modelos e testes reaproveitam.

Grupos (por nome da var; o que nao casa vai para 'resto'):
  hlsidx   percentis/amplitude dos indices HLS                 24 bandas
  hlsraw   percentis das bandas cruas HLS                      18
  hlsx     HLS seca + SMA/NDFI do HLS                           9
  landsat  ls_* (SMA Landsat, ano e seca)                      12
  radar    PALSAR + Sentinel-1 (S1 preenchido como no 5D)      18 (so c2)
  clima    CWD, T, precipitacao, VPD, PET, aridez              15
  lulc     MapBiomas: props de vizinhanca, historico, % classe 26
  resto    topo/HAND, solo, fito                               12
Vars por ano = as do cenario do ano (ano < 2017: c1; senao c2), lidas dos
JSONs do 5C (final/c1|c2_px100_bioma_*.json).

Agregacao 30 -> 100 m: a mesma do 5D (D5.pilha: media; moda nas categoricas).
Mascara: vegetacao nativa do ano (mesmo limiar do 5A/5D) -> reduz o asset.
Grade: EPSG:4326, scale 100 (a mesma do export do 5I).

Saida: ImageCollection SAMPLES/ifn_anual/pilha_px100
  nome : <grupo>_<ano>_<bacia>
  props: grupo, year, regiao, conj, tag, bandas, palsar_ano, soc_ano, lulc_ano
Retomada: pula nome que ja existe ou com task ativa.
Uso no 5I: pergunta 'pilha px100: [g]ravada (5J)'; o 5I so exporta a bacia x
ano quando TODOS os grupos dela existem.

Uso (de dentro de Florestas/regressao/):
  python 5J_pilha_px100_ifn.py       # responde as perguntas
"""
from __future__ import annotations

import glob
import importlib
import json
import os
import sys

D5 = importlib.import_module('5D_mapa_cenario_final')   # faz ee.Initialize
ee = D5.ee
perg = D5.perg

IC_PILHA = 'ifn_anual/pilha_px100'
ANO_CORTE = 2017
CONJ_ANTES, CONJ_DEPOIS = 'c1', 'c2'
ANOS_PADRAO = '2013-2025'
SHARD = 64

from grupos_pilha import GRUPOS, grupo_da_var, grupos_das_vars  # noqa: E402,F401


def nome_asset(grupo, ano, bacia):
    return f'{grupo}_{ano}_{bacia}'


def ic_pilha(bioma_u):
    return f'{D5._bioma_samples_dir(bioma_u)}/{IC_PILHA}'


def cenarios_px100(fin):
    """{'c1': info, 'c2': info} dos JSONs px100 do bioma (5C ou 5K _top<N>).
    Mais de 1 por conjunto: pergunta (ENTER = o _top<N>, menos bandas a calcular)."""
    cands = {}
    for j in sorted(glob.glob(os.path.join(fin, '*_px100_bioma_*.json'))):
        if os.path.basename(j).endswith('_importancia.json'):
            continue
        with open(j, encoding='utf-8') as fp:
            info = json.load(fp)
        if info.get('modelos') or info.get('conj') not in (CONJ_ANTES, CONJ_DEPOIS):
            continue
        cands.setdefault(info['conj'], []).append((os.path.basename(j)[:-5], info))
    out = {}
    for cj, lst in sorted(cands.items()):
        if len(lst) == 1:
            out[cj] = lst[0][1]
            continue
        for i, (n, inf) in enumerate(lst):
            print(f'  {cj} [{i}] {n} ({len(inf["vars"])} vars)')
        pad = next((i for i, (n, _) in enumerate(lst) if '_top' in n), 0)
        out[cj] = lst[int(perg(f'  {cj}: qual JSON', pad))][1]
    return out


def pilha_gravada(bioma_u, ano, vars_):
    """Pilha px100 lida do 5J: mosaico por grupo do ano, so as vars pedidas."""
    ic = ee.ImageCollection(ic_pilha(bioma_u)).filter(ee.Filter.eq('year', ano))
    partes = [ic.filter(ee.Filter.eq('grupo', g)).mosaic().select(vs)
              for g, vs in grupos_das_vars(vars_).items()]
    return ee.Image.cat(partes).select(vars_)


def faltando(bioma_u, ano, bacias, vars_, existentes):
    """Nomes 5J que faltam para essas bacias x ano (existentes = set de nomes)."""
    return [nome_asset(g, ano, b) for g in grupos_das_vars(vars_) for b in bacias
            if nome_asset(g, ano, b) not in existentes]


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    fin = os.path.join(D5.SAIDA_BASE, bioma_u, 'final')
    cens = cenarios_px100(fin)
    if not cens:
        sys.exit(f'[erro] nenhum JSON c1/c2 px100 bioma em {fin}; rode o 5C.')
    for cj, info in cens.items():
        print(f'  {cj}: {info["tag"]} | {len(info["vars"])} vars | '
              f'{ {g: len(v) for g, v in grupos_das_vars(info["vars"]).items()} }')

    anos = D5.ler_anos(perg('anos (lista ou faixa)', ANOS_PADRAO))
    todos_g = [g for g, _ in GRUPOS] + ['resto']
    txt = perg(f'grupos ({",".join(todos_g)})', 'todos')
    grupos_sel = todos_g if txt == 'todos' else [g.strip() for g in txt.split(',')]
    shard = int(perg('shardSize do export (menor = menos memoria por tile)', SHARD))

    cfg_reg = D5.cfg_regioes(bioma_u)
    if not cfg_reg or cfg_reg.get('whole_biome'):
        sys.exit('[erro] bioma sem regioes (asset/prop) em REGIONS.')
    bacias = D5.bacias_do_escopo(bioma_u, 'bioma', cfg_reg)
    txt = perg(f'bacias ({len(bacias)}; lista ou "todas")', 'todas')
    if txt != 'todas':
        bacias = [b.strip() for b in txt.split(',') if b.strip()]

    lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
    proj30 = lulc.select(0).projection()
    # fontes por ano: cache do 5I se existir
    path_cache = os.path.join(fin, f'_cache_5I_{bioma_u.lower()}.json')
    try:
        with open(path_cache, encoding='utf-8') as fp:
            fontes = {int(a): v for a, v in json.load(fp).get('fontes', {}).items()}
    except (OSError, ValueError):
        fontes = {}
    novos = [a for a in anos if a not in fontes]
    if novos:
        print(f'verificando fontes dos anos {novos} ...')
        fontes.update(D5.fontes_por_ano(D5.geom_bacias(cfg_reg, bacias).bounds(1), novos))

    exportar = perg('exportar? [s/n]', 's').lower() == 's'
    ic = ic_pilha(bioma_u)
    if exportar:
        D5.criar_ic(ic)
    pular = set(D5.listar_nomes(ic)) | set(D5.tasks_ativas(grupos_sel))
    print(f'{ic}: {len(pular)} ja existem / rodando')

    n_sub = 0
    for ano in anos:
        info = cens.get(CONJ_ANTES if ano < ANO_CORTE else CONJ_DEPOIS)
        if info is None:
            print(f'  {ano}: sem cenario px100; pulado.')
            continue
        gv = {g: v for g, v in grupos_das_vars(info['vars']).items() if g in grupos_sel}
        c = fontes[ano]
        obj = D5.PilhaMapa(bioma_u.capitalize(), ano, list(D5.FAMILIAS_TEMPO),
                           palsar_ano=c['palsar_ano'], soc_ano=c['soc_ano'])
        msk = D5.mascara(obj, ano, info, proj30)
        print(f'  {ano}: {info["tag"]} | grupos {list(gv)}')
        for b in bacias:
            geom = None
            for g, vs in gv.items():
                nome = nome_asset(g, ano, b)
                if nome in pular:
                    continue
                geom = geom or D5.geom_bacias(cfg_reg, [b])
                img = (D5.pilha(obj, geom.bounds(1), info, proj30, vs)
                       .updateMask(msk).toFloat().clip(geom)
                       .set({'grupo': g, 'year': ano, 'regiao': b, 'conj': info['conj'],
                             'tag': info['tag'], 'bandas': ','.join(vs),
                             'palsar_ano': c['palsar_ano'], 'soc_ano': c['soc_ano'],
                             'lulc_ano': obj.lulc_ano,
                             's1_preench_anos': ','.join(map(str, D5.s1_vizinhos(ano))),
                             'system:time_start': ee.Date.fromYMD(ano, 1, 1).millis()}))
                if not exportar:
                    print(f'    {nome}: pronto (sem exportar)')
                    continue
                try:
                    ee.batch.Export.image.toAsset(
                        image=img, description=nome[:100], assetId=f'{ic}/{nome}',
                        region=geom, scale=100, crs='EPSG:4326', maxPixels=1e13,
                        pyramidingPolicy={'.default': 'mean'}, shardSize=shard).start()
                    pular.add(nome)
                    n_sub += 1
                    print(f'    {nome}: -> exportando')
                except ee.EEException as e:
                    print(f'    {nome}: [aviso] nao submetido ({e})')
    print(f'\n{n_sub} tasks submetidas -> {ic}')


if __name__ == '__main__':
    main()
