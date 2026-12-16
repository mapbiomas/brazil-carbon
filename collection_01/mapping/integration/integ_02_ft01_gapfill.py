"""Integração v1: _ft01, o gapfill temporal sobre a beta_v1_0 (rascunho de 10/12/2026).

Regra (definida pela equipe em 10/12/2026): o pixel sem valor no ano Y herda o valor do ano mais próximo em que ele
estava **no mesmo grupo de classe** e tinha valor. Primeiro procura no passado (Y-1, Y-2, …), depois no futuro
(Y+1, …). Se o pixel nunca teve valor naquele grupo, fica sem dado.
Grupos: 1 floresta, 2 herbácea, 3 pastagem e mosaico, 4 agricultura, 5 sem vegetação (as classes da integ_01).
A banda fonte_YYYY recebe o código do ano doador + 200 (veio do passado) ou + 300 (veio do futuro).

Uso: a função preencher(base) recebe a imagem da integ_01 (asset ou em memória). Teste: integ_00_teste_memoria.py.
"""
import ee
from integ_01_beta_v1_0 import ANOS, COL11, C_FLOR, C_HERB, C_PAST, C_AGRI, C_ZERO

GRUPOS = {1: C_FLOR, 2: C_HERB, 3: C_PAST, 4: C_AGRI, 5: C_ZERO}


def grupo(y):
    cls, val = [], []
    for g, cc in GRUPOS.items():
        cls += cc
        val += [g] * len(cc)
    return COL11.select(f'classification_{y}').remap(cls, val, 0).toByte()


def preencher(base):
    G = {y: grupo(y) for y in ANOS}
    tem = {y: base.select(f'agb_{y}').mask().gt(0) for y in ANOS}
    agb_out, fon_out = [], []
    for y in ANOS:
        v, f = base.select(f'agb_{y}'), base.select(f'fonte_{y}').toInt16()
        cv = ee.Image(0).toFloat()
        cf = ee.Image(0).toInt16()
        achou = ee.Image(0).eq(1)
        # ordem de aplicação: futuro do mais longe ao mais perto, depois passado do mais longe ao mais perto;
        # cada candidato sobrescreve o anterior, então vence o passado mais próximo, depois o futuro mais próximo.
        ordem = [(k, 300) for k in reversed(ANOS) if k > y] + [(k, 200) for k in ANOS if k < y]
        for k, soma in ordem:
            ok = tem[k].And(G[k].eq(G[y]))
            cv = cv.where(ok, base.select(f'agb_{k}').unmask(0))
            cf = cf.where(ok, base.select(f'fonte_{k}').toInt16().add(soma))
            achou = achou.Or(ok)
        falta = tem[y].Not().And(G[y].gt(0)).And(achou)
        agb_out.append(v.unmask(0).where(falta, cv).updateMask(tem[y].Or(falta)).toFloat().rename(f'agb_{y}'))
        fon_out.append(f.where(falta, cf).rename(f'fonte_{y}'))
    return ee.Image(ee.Image.cat(agb_out + fon_out).copyProperties(base, ['herb_ma_pampa']))
