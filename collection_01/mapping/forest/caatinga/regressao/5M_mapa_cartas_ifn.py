#!/usr/bin/env python
"""5M_mapa_cartas_ifn.py

Mapa de AGB do IFN anual exportado por CARTA (1:250.000, como o regressao_MA.js),
em vez de por bacia (5I). Feito para o px100 (cruz de malta), que segue dando
erro por bacia: a carta e um retangulo (tile regular, sem poligono grande de
bacia no export) e pode ser dividida em 2x2 / 3x3 pedacos quando falha.

So H1 (modelo do bioma, treino = todas as macros) e a otimizacao do 5I:
  - classificador salvo em asset (mesmo nome do 5I: mod_<tag>_<modelo>_bioma_
    <t|a>_<hash> em SAMPLES/ifn_anual/modelos_5I -> o modelo ja treinado pelo
    5I e reaproveitado, nao treina de novo);
  - pilha MINIMA (pilha_minima.py: so as familias das vars do modelo, select
    antes do reduce, S1 sem ee.Algorithms.If), no retangulo da carta;
  - mascara nativa SEMPRE, antes do classify (limiar = max(JSON, minimo));
  - saida 100 (padrao: reprojeta, media / moda nas categoricas) ou 30 (sem
    reprojetar); export na grade MapBiomas (crs + crsTransform), shardSize 64.
Recorte: limite do bioma (Caatinga: nCaatingaBff3000, buffer 3 km, o mesmo do
4H/5L; outros: IBGE 2026) como mascara raster (paint), nao como clip poligonal.

Cenarios: os mesmos JSONs do 5C que o 5I usa (ENTER = c1 + c2 do px100);
ano < 2017 -> c1, senao c2. Treino: ENTER = so is_train (test reservado para
validar o mapa).

Saida (colecao NOVA, nao mistura com as de bacia do 5I):
  SAMPLES/AGB_ifn_cartas_px100            (modelo px100, saida 100 m)
  SAMPLES/AGB_ifn_cartas_px100_o30        (modelo px100, saida 30 m), etc.
  nome : h1_<pref>_<ano>_<carta>[_p<k>]   ex.: h1_px100_RF_2018_SC_24_V_A
  props: as do 5I (hipotese, tag, conj, res, res_saida, year, vars, params,
         filtro_nativo, pilha, treino_amostras, n_treino, mapa_final 1, ...)
         + carta, pedaco, lote 'carta', bioma.
  Mapa do ano: ee.ImageCollection(<ic>).filter(ee.Filter.eq('year', <ano>)).mosaic()
Retomada: pula nome com asset pronto ou task ativa. Carta que falhou (nao
gera asset): rode de novo so com ela (lista no menu) e subdividir 2; os
pedacos ganham _p0.._p3 e nao colidem com a carta inteira.

Uso (de dentro de Florestas/regressao/):
  python 5M_mapa_cartas_ifn.py       # responde as perguntas (ENTER = padrao)
"""
from __future__ import annotations

import importlib
import json
import os
import re
import sys

I5 = importlib.import_module('5I_mapa_hipoteses_ifn')   # D5 (ee.Initialize), amostras, modelo
D5 = I5.D5
PM = I5.PM
ee = D5.ee
perg = D5.perg

CARTAS_ASSET = 'projects/mapbiomas-workspace/AUXILIAR/cartas'   # o mesmo do regressao_MA.js
CARTAS_PROP = 'grid_name'
LIMITE_BIOMA = {'CAATINGA': 'users/CartasSol/shapes/nCaatingaBff3000'}   # buffer 3 km (4H/5L)
IBGE = 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026'
NOME_IBGE = {'AMAZONIA': 'Amazônia', 'CAATINGA': 'Caatinga', 'CERRADO': 'Cerrado',
             'MATAATLANTICA': 'Mata Atlântica', 'PAMPA': 'Pampa', 'PANTANAL': 'Pantanal'}
IC_NOME = 'AGB_ifn_cartas_px{res}'
SHARD_PADRAO = {30: 256, 100: 64}
HIP = 'h1'
S1_VIZINHOS = ()       # S1 so do ano do mapa (como nas parcelas); era D5.s1_vizinhos(ano)


def limite_bioma(bioma_u):
    if bioma_u in LIMITE_BIOMA:
        return ee.FeatureCollection(LIMITE_BIOMA[bioma_u])
    if bioma_u not in NOME_IBGE:
        sys.exit(f'[erro] bioma {bioma_u} sem limite (LIMITE_BIOMA / NOME_IBGE)')
    return ee.FeatureCollection(IBGE).filter(ee.Filter.eq('Bioma', NOME_IBGE[bioma_u]))


def id_carta(c):
    return re.sub(r'[^A-Za-z0-9]+', '_', str(c)).strip('_')


def cartas_do_bioma(lim):
    """{carta: [xmin, ymin, xmax, ymax]} das cartas que tocam o limite (1 getInfo)."""
    fc = (ee.FeatureCollection(CARTAS_ASSET).filterBounds(lim.geometry())
          .map(lambda f: ee.Feature(None, {'c': f.get(CARTAS_PROP),
                                           'bb': f.geometry().bounds(1).coordinates().get(0)})))
    out = {}
    for f in fc.getInfo()['features']:
        p = f['properties']
        xs = [pt[0] for pt in p['bb']]
        ys = [pt[1] for pt in p['bb']]
        out[str(p['c'])] = [min(xs), min(ys), max(xs), max(ys)]
    return dict(sorted(out.items()))


def pedacos(bb, n):
    """Carta inteira (n=1) ou n x n retangulos: [(sufixo, ee.Geometry)]."""
    x0, y0, x1, y1 = bb
    if n <= 1:
        return [('', ee.Geometry.Rectangle([x0, y0, x1, y1], None, False))]
    dx, dy = (x1 - x0) / n, (y1 - y0) / n
    return [(f'_p{i * n + j}',
             ee.Geometry.Rectangle([x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy],
                                   None, False))
            for i in range(n) for j in range(n)]


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    fin = os.path.join(D5.SAIDA_BASE, bioma_u, 'final')
    infos = I5.escolher_jsons(fin)
    res_set = {i['res'] for i in infos}
    if len(res_set) > 1:
        sys.exit(f'[erro] escolha cenarios de 1 resolucao so (veio {sorted(res_set)}); rode 1x por resolucao.')
    res = res_set.pop()
    cens = {i['conj']: i for i in infos}
    if len(cens) != len(infos):
        sys.exit('[erro] 2 JSONs do mesmo cenario (c1/c2); escolha 1 de cada.')
    sufs = {i.get('sufixo_mapa', '') for i in infos}
    if len(sufs) > 1:
        sys.exit(f'[erro] c1 e c2 com selecoes de vars diferentes {sufs}.')

    sigla = perg('modelo [RF/GTB] (PARAMS do 5B)', 'RF').upper()
    if sigla not in I5.NOME_MC:
        sys.exit(f'[erro] modelo {sigla}')
    for info in infos:
        info['modelo'] = sigla
        info['gee'] = I5.mc.traduzir_gee(I5.NOME_MC[sigla], I5._B.PARAMS[sigla], len(info['vars']))
        info['gee']['args'].update(I5.GEE_AJUSTE.get(sigla, {}))
        print(f'  {info["tag"]}: {sigla} {len(info["vars"])} vars | {PM.resumo(info["vars"])}')
    todas = perg('treino: [t] so is_train (test reservado p/ validar o mapa) / [a] train + test',
                 't').lower().startswith('a')
    anos = D5.ler_anos(perg('anos do mapa (lista ou faixa)', I5.ANOS_PADRAO))
    falta = [cj for cj, cond in ((I5.CONJ_ANTES, any(a < I5.ANO_CORTE for a in anos)),
                                 (I5.CONJ_DEPOIS, any(a >= I5.ANO_CORTE for a in anos)))
             if cond and cj not in cens]
    if falta:
        print(f'[aviso] px{res}: sem cenario {falta}; esses anos ficam fora.')

    res_saida = int(perg('resolucao de saida [100] reprojetar (agrega para 100 m) / '
                         '[30] sem reprojetar', '100' if res == 100 else str(res)))
    if res_saida not in (30, 100):
        sys.exit(f'[erro] resolucao de saida {res_saida}')
    lim_min = float(perg(f'% nativo minimo da mascara na saida {res_saida} m (sempre aplicada; '
                         'vale o maior entre este e o do JSON)', str(I5.LIMIAR_NATIVO_MIN[res_saida])))
    if lim_min <= 0:
        sys.exit('[erro] limiar da mascara nativa precisa ser > 0.')
    suf_o = '' if res_saida == res else f'_o{res_saida}'
    pref = f'px{res}_{sigla}' + sufs.pop() + suf_o
    ic = f'{D5._bioma_samples_dir(bioma_u)}/{IC_NOME.format(res=res)}{suf_o}'

    print('lendo as cartas que tocam o bioma ...')
    lim = limite_bioma(bioma_u)
    cartas = cartas_do_bioma(lim)
    print(f'  {len(cartas)} cartas: {", ".join(list(cartas)[:12])}{" ..." if len(cartas) > 12 else ""}')
    txt = perg('cartas a exportar (lista de grid_name, ex.: SC-24-V-A; "todas")', 'todas')
    if txt != 'todas':
        pedidas = [t.strip() for t in txt.split(',') if t.strip()]
        fora = [c for c in pedidas if c not in cartas]
        if fora:
            sys.exit(f'[erro] cartas fora do bioma / inexistentes: {fora}')
        cartas = {c: cartas[c] for c in pedidas}
    n_sub = int(perg('subdividir cada carta: 1 = inteira; 2 = 4 pedacos; 3 = 9 pedacos', '1'))
    shard = int(perg('shardSize do export (menor = menos memoria por tile)', str(SHARD_PADRAO[res_saida])))

    exportar = perg('exportar os mapas? [s/n]', 's').lower() == 's'
    esperar_mod = exportar and perg('esperar o modelo salvo ficar pronto e exportar na mesma rodada? [s/n]',
                                    's').lower().startswith('s')

    lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
    proj30 = lulc.select(0).projection()
    grade = PM.grade_export(proj30, res_saida)
    m_bioma = ee.Image(0).paint(lim, 1).selfMask()      # mascara raster do limite (sem clip poligonal)

    # fontes por ano e vars ok: o mesmo cache do 5I (consultado 1x)
    path_cache = os.path.join(fin, f'_cache_5I_{bioma_u.lower()}.json')
    try:
        with open(path_cache, encoding='utf-8') as fp:
            cache = json.load(fp)
    except (OSError, ValueError):
        cache = {}
    fontes = {int(a): v for a, v in cache.get('fontes', {}).items()}
    novos = [a for a in anos if a not in fontes]
    if novos:
        print(f'verificando fontes dos anos {novos} (1x; cache {os.path.basename(path_cache)}) ...')
        fontes.update(D5.fontes_por_ano(lim.geometry().bounds(1000), novos))
        cache['fontes'] = {str(a): v for a, v in fontes.items()}
        with open(path_cache, 'w', encoding='utf-8') as fp:
            json.dump(cache, fp, indent=1, default=str)
    D5.imprimir_fontes({a: fontes[a] for a in anos})
    checados = cache.setdefault('vars_ok', {})

    dir_mod = f'{D5._bioma_samples_dir(bioma_u)}/{I5.DIR_MODELOS}'
    if exportar:
        D5.criar_ic(ic)
        try:
            ee.data.createAsset({'type': 'FOLDER'}, dir_mod)
        except ee.EEException:
            pass
    mod_prontos = set(D5.listar_nomes(dir_mod))
    mod_rodando = set(D5.tasks_ativas(['mod_']))
    print(f'{ic}\nmodelos em {dir_mod}: {len(mod_prontos)} prontos, {len(mod_rodando)} rodando')
    pular = set(D5.listar_nomes(ic)) | set(D5.tasks_ativas([f'{HIP}_{pref}_']))

    clfs = {}

    def clf_de(info):
        if info['tag'] not in clfs:
            fc = I5.amostras(info, bioma_u, todas)
            clf, args, n_tr = I5.classificador(info, fc, None, {})
            if exportar:
                nome = I5.nome_modelo(info, None, args, todas)     # mesmo nome do 5I -> reaproveita
                clf = D5.modelo_salvo(clf, nome, f'{dir_mod}/{nome}', mod_prontos, mod_rodando, esperar_mod)
            clfs[info['tag']] = (clf, args, n_tr)
        return clfs[info['tag']]

    # checagem das vars: quadrado de 10 km no centro da 1a carta
    bb0 = next(iter(cartas.values()))
    aoi_teste = ee.Geometry.Point([(bb0[0] + bb0[2]) / 2, (bb0[1] + bb0[3]) / 2]).buffer(5000).bounds(100)
    n_tasks = 0
    for ano in anos:
        info = cens.get(I5.CONJ_ANTES if ano < I5.ANO_CORTE else I5.CONJ_DEPOIS)
        if info is None:
            continue
        tag = info['tag']
        todos = [(c, s, g) for c, bb in cartas.items() for s, g in pedacos(bb, n_sub)]
        alvo = [(c, s, g) for c, s, g in todos if f'{HIP}_{pref}_{ano}_{id_carta(c)}{s}' not in pular]
        if not alvo:
            print(f'  {ano} ({tag}): {len(todos)} ja existem / rodando; ano pulado.')
            continue
        c_src = fontes[ano]
        obj = D5.PilhaMapa(bioma_u.capitalize(), ano, list(D5.FAMILIAS_TEMPO),
                           palsar_ano=c_src['palsar_ano'], soc_ano=c_src['soc_ano'])
        chave = f'{tag}|{ano}'
        if chave in checados:
            faltam, erro = checados[chave], None
        else:
            faltam, erro = D5.checar_ano(obj, aoi_teste, info['vars'])
            if not erro:
                checados[chave] = faltam
                with open(path_cache, 'w', encoding='utf-8') as fp:
                    json.dump(cache, fp, indent=1, default=str)
        if erro or faltam:
            print(f'  {ano} ({tag}): pulado ({erro or f"faltam {len(faltam)} vars: {faltam[:5]}"})')
            continue
        clf, args, n_tr = clf_de(info)
        if clf is None:
            print(f'  {ano} ({tag}): aguardando modelo salvo; pulando.')
            continue
        fn = info['filtro_nativo']
        lim_json = float(fn.get(str(res_saida), fn[str(info['res'])]))
        limiar = max(lim_json, lim_min)
        msk = PM.mascara(obj, ano, limiar, res_saida, proj30).updateMask(m_bioma)
        props = {
            'hipotese': HIP.upper(), 'tag': tag, 'conj': info['conj'], 'res': info['res'],
            'janela': info['janela'], 'macro': 'bioma', 'macros_treino': 'bioma', 'mapa_final': 1,
            'anos_treino': ','.join(map(str, info['anos_treino'])),
            'treino_amostras': 'train+test' if todas else 'train', 'n_treino': n_tr,
            'lulc_ano': obj.lulc_ano, 'modelo': info['modelo'], 'year': ano,
            'n_vars': len(info['vars']), 'vars': ','.join(info['vars']), 'params': json.dumps(args),
            'palsar_ano': c_src['palsar_ano'], 'soc_ano': c_src['soc_ano'],
            's1_preench_anos': '',      # S1 so do ano do mapa (como nas parcelas)
            'filtro_nativo': limiar, 'filtro_nativo_json': lim_json, 'res_saida': res_saida,
            'pilha': 'minima', 'lote': 'carta', 'bioma': bioma_u,
            'escala': I5.ESCALA, 'unidade': f'Mg/ha x {I5.ESCALA} (int32)',
            'system:time_start': ee.Date.fromYMD(ano, 1, 1).millis()}
        print(f'  {ano}: {tag} | {len(alvo)}/{len(todos)} cartas{"/pedacos" if n_sub > 1 else ""} | '
              f'mascara {limiar:g}')
        for carta, s, g in alvo:
            nome = f'{HIP}_{pref}_{ano}_{id_carta(carta)}{s}'
            st = PM.pilha(obj, g, info['vars'], res_saida, proj30, S1_VIZINHOS).updateMask(msk)
            img = (st.classify(clf, 'AGB')
                   .multiply(I5.ESCALA).round().toInt32()
                   .set(props).set({'carta': carta, 'pedaco': s.lstrip('_') or 'inteira',
                                    'regiao': id_carta(carta) + s}))
            if not exportar:
                print(f'    {nome}: pronto (sem exportar)')
                continue
            task = ee.batch.Export.image.toAsset(
                image=img, description=nome[:100], assetId=f'{ic}/{nome}', region=g,
                maxPixels=1e13, pyramidingPolicy={'.default': 'mean'}, shardSize=shard, **grade)
            try:
                task.start()
                pular.add(nome)
                n_tasks += 1
                print(f'    {nome}: -> exportando')
            except ee.EEException as e:
                print(f'    {nome}: [aviso] nao submetido ({e})')

    print(f'\n{n_tasks} tasks criadas.')
    if exportar:
        print(f"Mapa do ano: ee.ImageCollection('{ic}').filter(ee.Filter.eq('year', <ano>)).mosaic()")


if __name__ == '__main__':
    main()
