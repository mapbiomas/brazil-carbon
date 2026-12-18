#!/usr/bin/env python
"""5Q_area_carbono.py

Estoque e area de CARBONO do mapa final do 5P (CARBONO_ifn_px30_aj_lt, versao A =
AGB ajustado -> LandTrendr -> x 0.47; ou a versao B, CARBONO_ifn_px30_lt) por
bacia x ano x classe MapBiomas, somado depois para macro-regiao e bioma.

Por pixel (30 m, grade MapBiomas):
  C (Mg C/ha)      = banda C / 100
  area (ha)        = ee.Image.pixelArea() / 1e4
  estoque (Mg C)   = C x area                      (densidade x area; nunca media x area nominal)
  So pixels do limite do bioma (mascara raster: [b] buffer 3 km, padrao, ou [i] IBGE) e das
  classes do mapa de carbono CLS_CARBONO = [3, 5, 6, 49, 4, 7, 12, 77] no MapBiomas do ano
  (ano sem LULC -> o mais proximo, como no 5P). Grupos: floresta 3/5/6/49, savana 4/7,
  arbustiva 12/77.
  Soma por classe sem reducer agrupado: bandas <var>_c<classe> = var x (classe == c),
  unmask(0) (como o 5L).

Por bacia x ano (1 reduceRegion(sum) + getInfo; N em paralelo; retomada pelo CSV):
  mosaico das imagens do ano que tocam a bacia, somado no POLIGONO da bacia (pixel de borda
  ponderado pela fracao dentro, entao as bacias particionam o bioma sem dupla contagem).
  Variaveis por classe:
    c_Mg        estoque de carbono (Mg C)
    area_c_ha   area com valor de carbono (ha)
    area_cls_ha area da classe no limite do bioma (ha), com ou sem mapa -> cobertura do mapa

Saidas em regressao/saidas/cenarios_ifn/<BIOMA>/carbono_areas/<versao>_<sel>_<pref>_<rec>/:
  bacia_ano/<bacia>_<ano>.csv      1 linha por classe (somas brutas)
  _carbono_bacias_classes.csv      todas as bacias x ano x classe
  _carbono_bacias.csv              bacia x ano x grupo (+ 'total')
  _carbono_macro.csv               macro x ano x grupo (+ 'total')
  _carbono_bioma.csv               ano x grupo (+ 'total'), n_bacias, completo
  colunas de saida: c_Mg, c_Tg (= Mg / 1e6), area_c_ha, area_cls_ha, c_medio_Mg_ha
  (= c_Mg / area_c_ha), cobertura (= area_c_ha / area_cls_ha).
Macro de cada bacia: Florestas/dados/grids/dict_macro_<bioma>.json (o mesmo do 5L/4J).

Uso (de Florestas/regressao/posprocesamento/):
  python 5Q_area_carbono.py      # responde as perguntas (ENTER = padrao)
  so juntar os CSVs ja feitos: responda [n] em 'calcular o que falta'.
"""
from __future__ import annotations

import csv
import glob
import importlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

_REG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # Florestas/regressao
sys.path.insert(0, _REG)
D5 = importlib.import_module('5D_mapa_cenario_final')   # ee.Initialize + caminhos
ee, perg = D5.ee, D5.perg
from collect_covars_IFN_anual import ano_lulc  # noqa: E402  (path posto pelo 5D)

GRUPOS = {'floresta': [3, 5, 6, 49], 'savana': [4, 7], 'arbustiva': [12, 77]}
CLS_CARBONO = [c for g in GRUPOS.values() for c in g]          # igual ao 5P
GRUPO = {c: g for g, cs in GRUPOS.items() for c in cs}
IC_SAIDA_5P = {'A': ('CARBONO_ifn_px30_aj_lt', 'aj_lt'), 'B': ('CARBONO_ifn_px30_lt', 'lt')}
LIMITES = {
    'b': {'CAATINGA': 'users/CartasSol/shapes/nCaatingaBff3000'},     # buffer 3 km (4H/5L)
    'i': 'projects/ee-ipam/assets/ORIGINAIS/IBGE/limite_biomas_IBGE_2026',
}
NOME_IBGE = {'AMAZONIA': 'Amazônia', 'CAATINGA': 'Caatinga', 'CERRADO': 'Cerrado',
             'MATAATLANTICA': 'Mata Atlântica', 'PAMPA': 'Pampa', 'PANTANAL': 'Pantanal'}
ANOS_PADRAO = '2013-2025'
ESCALA = 100                   # banda C: Mg C/ha x 100
CONTA_PADRAO = 'superconta'    # mesma do 5P
VARS = ['c_Mg', 'area_c_ha', 'area_cls_ha']
TILE_SCALE = 4


# ---------------------------------------------------------------------------
# Imagem e reducao
# ---------------------------------------------------------------------------
def limite_fc(bioma_u, tipo):
    if tipo == 'b' and bioma_u in LIMITES['b']:
        return ee.FeatureCollection(LIMITES['b'][bioma_u]), 'buf3km'
    return (ee.FeatureCollection(LIMITES['i']).filter(ee.Filter.eq('Bioma', NOME_IBGE[bioma_u])), 'ibge')


def img_classes(col_ano, geom, ano, cfg):
    """Bandas <var>_c<classe> (Mg C e ha) no ano, so dentro do limite do bioma."""
    col = col_ano.filterBounds(geom)
    vazia = ee.Image.constant(0).toFloat().rename('C').updateMask(0)
    c = ee.Image(ee.Algorithms.If(col.size().gt(0),
                                  col.select('C').mosaic().toFloat().divide(ESCALA), vazia)).rename('C')
    area = ee.Image.pixelArea().divide(1e4)
    cl = cfg['lulc'].select(f'classification_{ano_lulc(ano)}')
    lim = cfg['mask_lim']
    bandas = []
    for k in CLS_CARBONO:
        m = cl.eq(k).And(lim)
        bandas += [c.multiply(area).updateMask(m).unmask(0).rename(f'c_Mg_c{k}'),
                   area.updateMask(c.mask()).updateMask(m).unmask(0).rename(f'area_c_ha_c{k}'),
                   area.updateMask(m).unmask(0).rename(f'area_cls_ha_c{k}')]
    return ee.Image.cat(bandas)


def reduzir(img, geom, proj30):
    """(dict, erro) do reduceRegion(sum) na grade de 30 m; 2a tentativa com tileScale 16."""
    erro = ''
    for ts in (TILE_SCALE, 16):
        try:
            return img.reduceRegion(ee.Reducer.sum(), geom, crs=proj30, maxPixels=1e13,
                                    tileScale=ts).getInfo(), ''
        except ee.EEException as e:
            erro = str(e)[:150]
    return None, erro


def classes_de(d):
    """{classe: {var: soma}} das bandas <var>_c<classe>."""
    out = {}
    for k, v in d.items():
        m = re.match(r'^(.+)_c(\d+)$', k)
        if m:
            out.setdefault(int(m.group(2)), {})[m.group(1)] = float(v or 0)
    return out


# ---------------------------------------------------------------------------
# CSVs
# ---------------------------------------------------------------------------
def gravar_csv(path, linhas):
    if not linhas:
        return
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


def ler_csvs(dir_ba):
    linhas = []
    for p in sorted(glob.glob(os.path.join(dir_ba, '*.csv'))):
        with open(p, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                for k in VARS:
                    r[k] = float(r[k] or 0)
                r['ano'], r['classe'] = int(r['ano']), int(r['classe'])
                linhas.append(r)
    return linhas


def resumo(chave, linhas, extra=None):
    """Soma VARS por chave (tupla de colunas) + linha 'total' de grupo; medias no fim."""
    acc = {}
    for r in linhas:
        for g in (r['grupo'], 'total'):
            k = tuple(r[c] for c in chave) + (g,)
            s = acc.setdefault(k, {v: 0.0 for v in VARS})
            for v in VARS:
                s[v] += r[v]
    out = []
    for k in sorted(acc, key=lambda t: tuple(str(x) for x in t)):
        s = acc[k]
        lin = dict(zip(list(chave) + ['grupo'], k))
        lin.update({'c_Mg': round(s['c_Mg'], 1), 'c_Tg': round(s['c_Mg'] / 1e6, 4),
                    'area_c_ha': round(s['area_c_ha'], 1), 'area_cls_ha': round(s['area_cls_ha'], 1),
                    'c_medio_Mg_ha': round(s['c_Mg'] / s['area_c_ha'], 3) if s['area_c_ha'] else None,
                    'cobertura': round(s['area_c_ha'] / s['area_cls_ha'], 4) if s['area_cls_ha'] else None})
        if extra:
            lin.update(extra(k))
        out.append(lin)
    return out


def juntar(out_dir, dir_ba, bacias, anos):
    linhas = ler_csvs(dir_ba)
    if not linhas:
        print('  nenhum CSV bacia x ano ainda.')
        return
    gravar_csv(os.path.join(out_dir, '_carbono_bacias_classes.csv'), linhas)
    gravar_csv(os.path.join(out_dir, '_carbono_bacias.csv'), resumo(('bacia', 'macro', 'ano'), linhas))
    gravar_csv(os.path.join(out_dir, '_carbono_macro.csv'), resumo(('macro', 'ano'), linhas))
    n_por_ano = {}
    for r in linhas:
        n_por_ano.setdefault(r['ano'], set()).add(r['bacia'])
    bio = resumo(('ano',), linhas, extra=lambda k: {
        'n_bacias': len(n_por_ano.get(k[0], ())), 'completo': int(len(n_por_ano.get(k[0], ())) == len(bacias))})
    gravar_csv(os.path.join(out_dir, '_carbono_bioma.csv'), bio)
    print(f'\ncarbono do bioma (Tg C; area com carbono em Mha) -> {out_dir}')
    print(f'{"ano":>5} {"bacias":>7} {"floresta":>9} {"savana":>9} {"arbustiva":>9} {"total":>9} {"Mha":>7}')
    tab = {(r['ano'], r['grupo']): r for r in bio}
    for a in anos:
        if (a, 'total') not in tab:
            print(f'{a:>5} {"-":>7}')
            continue
        t = tab[(a, 'total')]
        vals = ' '.join(f'{tab.get((a, g), {}).get("c_Tg", 0):>9.2f}' for g in GRUPOS)
        print(f'{a:>5} {t["n_bacias"]:>3}/{len(bacias):<3} {vals} {t["c_Tg"]:>9.2f} '
              f'{t["area_c_ha"] / 1e6:>7.2f}{"" if t["completo"] else "  (incompleto)"}')


# ---------------------------------------------------------------------------
def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    conta = perg('conta GEE (pasta em ~/.config/earthengine; "-" = padrao)', CONTA_PADRAO)
    if conta != '-':
        D5.iniciar_conta(conta)
    versao = perg('mapa de carbono do 5P: [A] ajustado + LT (aj_lt) / [B] so LT (lt)', 'A').upper()
    if versao not in IC_SAIDA_5P:
        sys.exit(f'[erro] versao {versao}')
    sel = perg('selecao do 5P: [h1] / [final]', 'h1')
    pref = perg('prefixo do 5I (<res>_<modelo>[_v<N>])', 'px30_RF')
    anos = D5.ler_anos(perg('anos', ANOS_PADRAO))
    tipo_lim = perg('recorte: [b] bioma com buffer 3 km (como o 4H/5L) / [i] IBGE exato', 'b').lower()[:1]
    calcular = perg('calcular o que falta no GEE? [s/n] (n = so juntar os CSVs)', 's').lower().startswith('s')
    n_par, refazer = 6, False
    if calcular:
        n_par = int(perg('pares bacia x ano em paralelo', '6'))
        refazer = perg('refazer CSVs que ja existem? [s/n]', 'n').lower().startswith('s')

    nome_ic, pre = IC_SAIDA_5P[versao]
    ic = f'{D5._bioma_samples_dir(bioma_u)}/{nome_ic}'
    lim_fc, rec = limite_fc(bioma_u, tipo_lim)
    with open(os.path.join(D5._DADOS, f'dict_macro_{bioma_u.lower()}.json'), encoding='utf-8') as fp:
        reg_macro = {r: str(v['macro']) for r, v in json.load(fp)['regioes'].items()}
    bacias = sorted(reg_macro)
    out_dir = os.path.join(D5.SAIDA_BASE, bioma_u, 'carbono_areas', f'{pre}_{sel}_{pref}_{rec}')
    dir_ba = os.path.join(out_dir, 'bacia_ano')
    os.makedirs(dir_ba, exist_ok=True)

    if calcular:
        print(f'lendo os nomes de {ic} ...')
        nomes = set(D5.listar_nomes(ic))
        base = f'{pre}_{sel}_{pref}_'
        tem = {}
        for n in nomes:
            m = re.match(r'^(\d{4})_(.+)$', n[len(base):]) if n.startswith(base) else None
            if m:
                tem.setdefault(int(m.group(1)), set()).add(m.group(2))
        print(f'{"ano":>5} {"bacias com carbono":>19}')
        for a in anos:
            falta = [b for b in bacias if b not in tem.get(a, set())]
            print(f'{a:>5} {len(bacias) - len(falta):>12}/{len(bacias)}'
                  + (f'  faltam {",".join(falta)}' if falta else ''))

        cfg_reg = D5.cfg_regioes(bioma_u)
        prop = cfg_reg['prop']
        lulc = ee.Image(D5.ClassCollectGEDICovars.options['lulc_asset'])
        print('  LULC usado por ano: ' + ', '.join(f'{a}->{ano_lulc(a)}' for a in anos))  # 1 getInfo antes das threads
        cfg ={'lulc': lulc, 'mask_lim': ee.Image(0).paint(lim_fc, 1).gt(0)}
        proj30 = lulc.select(0).projection()
        fc_b = ee.FeatureCollection(cfg_reg['asset'])
        ic_ee = ee.ImageCollection(ic)

        def um(par):
            reg, ano = par
            geom = fc_b.filter(ee.Filter.inList(prop, [int(reg) if reg.isdigit() else reg, reg])).geometry()
            col = ic_ee.filter(ee.Filter.stringStartsWith('system:index', f'{base}{ano}_'))
            d, erro = reduzir(img_classes(col, geom, ano, cfg), geom, proj30)
            if d is None:
                return f'{reg} {ano}: [erro] {erro}'
            cls = classes_de(d)
            linhas = [{'bacia': reg, 'macro': reg_macro[reg], 'ano': ano, 'classe': k, 'grupo': GRUPO[k],
                       **{v: round(cls.get(k, {}).get(v, 0.0), 3) for v in VARS}}
                      for k in CLS_CARBONO]
            gravar_csv(os.path.join(dir_ba, f'{reg}_{ano}.csv'), linhas)
            ctot = sum(x['c_Mg'] for x in linhas)
            aviso = '' if reg in tem.get(ano, set()) else ' (sem imagem de carbono da bacia: so area)'
            return f'{reg} {ano}: ok, {ctot / 1e6:.3f} Tg C{aviso}'

        pares = [(r, a) for a in anos for r in bacias
                 if refazer or not os.path.exists(os.path.join(dir_ba, f'{r}_{a}.csv'))]
        print(f'\n{len(pares)} bacia x ano a calcular ({n_par} em paralelo) ...')
        n = 0
        with ThreadPoolExecutor(max_workers=n_par) as ex:
            futs = {ex.submit(um, p): p for p in pares}
            for f in as_completed(futs):
                n += 1
                try:
                    msg = f.result()
                except Exception as e:  # noqa: BLE001 - segue com os outros pares
                    msg = f'{futs[f][0]} {futs[f][1]}: [erro] {str(e)[:150]}'
                print(f'  [{n}/{len(pares)}] {msg}', flush=True)

    juntar(out_dir, dir_ba, bacias, anos)
    print('=' * 60)
    print(f'mapa  : {ic} | {sel} | {pref} | recorte {rec} | classes {CLS_CARBONO}')
    print(f'saida : {out_dir}')
    print('=' * 60)


if __name__ == '__main__':
    main()
