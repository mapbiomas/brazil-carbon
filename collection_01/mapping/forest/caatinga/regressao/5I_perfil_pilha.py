#!/usr/bin/env python
"""5I_perfil_pilha.py

Mede quanto custa cada FAMILIA da pilha do mapa de 100 m (5I / 5M), para achar
o que deixa o export lento (o regressao_MA.js salva uma carta em ~18 min; o 5I
px100 leva 1 h+ ou nao salva).

Para cada familia das vars do modelo (pilha_minima.plano), monta SO aquela
parte da pilha, agregada para 100 m como no mapa (reproject 30 m ->
reduceResolution -> 100 m), e pede os pixels de um quadrado pequeno com
ee.data.computePixels, cronometrando. Depois: a pilha inteira, a pilha + o
classify (modelo salvo do 5I, se existir) e, para o S1, com e sem o
preenchimento pelos anos vizinhos.

Nao cria task, nao grava asset: so leitura interativa (cada pedido pode levar
alguns minutos; o GEE corta em ~5 min -> aparece 'erro/timeout', que tambem e
resposta: aquela familia e pesada).
Pedidos iguais ficam em cache no GEE: para repetir a medida, mude o quadrado.

Saida: tabela na tela + regressao/saidas/cenarios_ifn/<BIOMA>/final/_perfil_pilha_<tag>_<ano>.csv

Uso (de dentro de Florestas/regressao/):
  python 5I_perfil_pilha.py        # ENTER = c2_px100, 2022, quadrado de 10 km
"""
from __future__ import annotations

import csv
import glob
import importlib
import json
import os
import time

I5 = importlib.import_module('5I_mapa_hipoteses_ifn')   # D5 (ee.Initialize), modelo
D5 = I5.D5
PM = I5.PM
ee = D5.ee
perg = D5.perg


def medir(img, grid):
    """(segundos, erro) do computePixels de img no grid."""
    t0 = time.time()
    try:
        ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY', 'grid': grid})
        return round(time.time() - t0, 1), ''
    except Exception as e:  # noqa: BLE001 - timeout/memoria tambem e resultado
        return round(time.time() - t0, 1), str(e)[:120]


def a_100m(img, vs, proj30):
    """Mesmo caminho do PM.pilha para 100 m (media; moda nas categoricas)."""
    cat = [v for v in vs if v in PM.CATEGORICAS]
    cont = [v for v in vs if v not in cat]
    base = img.reproject(proj30)
    partes = []
    if cont:
        partes.append(base.select(cont).reduceResolution(ee.Reducer.mean(), maxPixels=64)
                      .reproject(proj30.atScale(100)))
    if cat:
        partes.append(base.select(cat).reduceResolution(ee.Reducer.mode(), maxPixels=64)
                      .reproject(proj30.atScale(100)))
    return ee.Image.cat(partes).select(vs)


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', '-')
    if conta != '-':
        D5.iniciar_conta(conta)
    fin = os.path.join(D5.SAIDA_BASE, bioma_u, 'final')
    js = [j for j in sorted(glob.glob(os.path.join(fin, 'c[12]_px*_bioma_*.json'))) if '_top' not in j]
    for i, j in enumerate(js):
        print(f'  [{i}] {os.path.basename(j)}')
    pad = next((str(i) for i, j in enumerate(js) if 'c2_px100' in j), '0')
    with open(js[int(perg('cenario (indice)', pad))], encoding='utf-8') as fp:
        info = json.load(fp)
    ano = int(perg('ano', '2022'))
    lado = float(perg('lado do quadrado de teste (km)', '10'))
    cfg_reg = D5.cfg_regioes(bioma_u)
    path_dm = os.path.join(D5._DADOS, f'dict_macro_{bioma_u.lower()}.json')
    with open(path_dm, encoding='utf-8') as fp:
        regs = sorted(json.load(fp)['regioes'])
    reg = perg(f'bacia onde fica o quadrado (centro dela; {len(regs)} bacias)', regs[0])
    c = D5.geom_bacias(cfg_reg, [reg]).centroid(100).coordinates().getInfo()

    lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
    proj30 = lulc.select(0).projection()
    p100 = proj30.atScale(100).getInfo()
    sx, sy = p100['transform'][0], p100['transform'][4]
    n = int(lado * 1000 / 100)
    grid = {'dimensions': {'width': n, 'height': n}, 'crsCode': p100['crs'],
            'affineTransform': {'scaleX': sx, 'shearX': 0, 'translateX': c[0] - n / 2 * sx,
                                'shearY': 0, 'scaleY': sy, 'translateY': c[1] - n / 2 * sy}}
    aoi = ee.Geometry.Point(c).buffer(lado * 1000 * 0.75).bounds(100)

    with open(os.path.join(fin, f'_cache_5I_{bioma_u.lower()}.json'), encoding='utf-8') as fp:
        fonte = json.load(fp)['fontes'][str(ano)]
    obj = D5.PilhaMapa(bioma_u.capitalize(), ano, list(D5.FAMILIAS_TEMPO),
                       palsar_ano=fonte['palsar_ano'], soc_ano=fonte['soc_ano'])
    viz = D5.s1_vizinhos(ano)
    vars_ = info['vars']
    pl = PM.plano(vars_)
    print(f'\n{info["tag"]} | {ano} | {len(vars_)} vars | quadrado {lado:g} km = {n}x{n} px de 100 m'
          f' | centro {c[0]:.3f}, {c[1]:.3f} (bacia {reg})')
    print(f'familias: {PM.resumo(vars_)}\n')

    linhas = []

    def reg_linha(nome, vs, img):
        s, e = medir(img, grid)
        linhas.append({'parte': nome, 'n_vars': len(vs), 'seg': s, 'erro': e})
        print(f'  {nome:<28} {len(vs):>4} vars {s:>8.1f} s  {e}', flush=True)

    for fam, vs in pl.items():
        if fam == 's1':
            reg_linha('s1 (so o ano)', vs, a_100m(PM.s1_preenchido(obj, aoi, vs, []), vs, proj30))
            if viz:
                reg_linha(f's1 preench {",".join(map(str, viz))}', vs,
                          a_100m(PM.s1_preenchido(obj, aoi, vs, viz), vs, proj30))
            continue
        reg_linha(fam, vs, a_100m(PM.construir(obj, aoi, fam, vs, []), vs, proj30))

    st = PM.pilha(obj, aoi, vars_, 100, proj30, viz)
    reg_linha('PILHA inteira', vars_, st)
    # classify com o modelo salvo do 5I (treino so is_train), se existir
    info['gee'] = I5.mc.traduzir_gee(I5.NOME_MC[info['modelo']], I5._B.PARAMS[info['modelo']], len(vars_))
    info['gee']['args'].update(I5.GEE_AJUSTE.get(info['modelo'], {}))
    args = {k: v for k, v in info['gee']['args'].items() if v is not None}
    nome = I5.nome_modelo(info, None, args, False)
    dir_mod = f'{D5._bioma_samples_dir(bioma_u)}/{I5.DIR_MODELOS}'
    if nome in D5.listar_nomes(dir_mod):
        reg_linha('PILHA + classify', vars_, st.classify(ee.Classifier.load(f'{dir_mod}/{nome}'), 'AGB'))
    else:
        print(f'  (sem modelo salvo {nome}: classify nao medido)')

    linhas.sort(key=lambda x: -x['seg'])
    print('\nmais caras primeiro:')
    for x in linhas[:8]:
        print(f'  {x["parte"]:<28} {x["seg"]:>8.1f} s  {x["erro"]}')
    out = os.path.join(fin, f'_perfil_pilha_{info["tag"]}_{ano}.csv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f'\nCSV: {out}')


if __name__ == '__main__':
    main()
