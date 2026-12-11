"""_ft02: filtro espacial sobre o _ft01 (proposta de 10/12/2026; entrou na cadeia de export com OK do usuário em 11/12).

Só mexe nos pixels que continuam sem valor depois do gapfill temporal, numa classe que deveria ter carbono
(floresta, herbácea, pastagem e mosaico, agricultura). Nunca sobrescreve valor existente.
Para cada ano: o pixel recebe a MEDIANA DOS VIZINHOS DA MESMA CLASSE da Col. 11 naquele ano, em janelas
crescentes 3×3 → 5×5 → 9×9 → 17×17 → 33×33 pixels (≈ 1 km). A primeira janela que tem vizinho da mesma classe
com valor decide. O que sobra fica sem dado (o último recurso, a mediana da classe no bioma × ano, é opcional:
ver o teste).
fonte_YYYY: 400 + código da fonte dominante dos vizinhos usados (ex.: 401 = vizinhos do GT Amazônia).

Uso (teste em memória, sem salvar nada): py integ_08_ft02_espacial.py [--anos 2020]
"""
import argparse, os, sys, json
import ee
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ee.Initialize(project='mapbiomas-brazil')
import integ_01_beta_v1_0 as I1
import integ_02_ft01_gapfill as I2

RAIOS = [1, 2, 4, 8, 16]                 # meia-largura em pixels: 3×3, 5×5, 9×9, 17×17, 33×33
CLASSES = I1.C_FLOR + I1.C_HERB + I1.C_PAST + I1.C_AGRI


def preencher_ano(ft01, y, classes=CLASSES):
    """Devolve (agb, fonte, nivel) do ano y. nivel: 0 tinha valor, 1..5 janela usada, 9 continua sem dado."""
    k = I1.COL11.select(f'classification_{y}')
    v = ft01.select(f'agb_{y}')
    f = ft01.select(f'fonte_{y}').toInt16()
    deve = k.remap(classes, [1] * len(classes), 0).eq(1)
    falta = deve.And(v.mask().Not())
    cv, cf = v.unmask(0), f.unmask(0)
    nivel = ee.Image(0).toByte().where(falta, 9)
    for i, r in enumerate(RAIOS, start=1):
        for c in classes:
            mc = k.eq(c)
            viz = v.updateMask(mc).focalMedian(r, 'square', 'pixels')
            ok = falta.And(mc).And(viz.mask().gt(0))
            fviz = f.mod(100).updateMask(mc.And(v.mask())).focalMode(r, 'square', 'pixels')
            cv = cv.where(ok, viz)
            cf = cf.where(ok, fviz.add(400))
            nivel = nivel.where(ok, i)
            falta = falta.And(ok.Not())
    agb = cv.updateMask(v.mask().gt(0).Or(nivel.gt(0).And(nivel.lt(9)))).toFloat().rename(f'agb_{y}')
    return agb, cf.rename(f'fonte_{y}'), nivel.rename(f'nivel_{y}')


def preencher(ft01):
    """_ft02 de todos os anos: agb_2013..2025 (float32) + fonte_2013..2025 (inteiro), a partir do _ft01 salvo.
    Incluído na cadeia de export por OK do usuário (11/12 ~00h50, via orquestradora): vizinhos da mesma classe,
    3×3 → 33×33, fonte = 400 + fonte do vizinho, sem mediana de estrato."""
    pares = [preencher_ano(ft01, y) for y in I1.ANOS]
    return ee.Image.cat([p[0] for p in pares] + [p[1].toInt16() for p in pares])


JANELAS = {
    'Cerrado / borda BAP (MT)': [-54.95, -15.95, -54.85, -15.85],
    'Amazônia / Novo Progresso': [-55.40, -7.10, -55.30, -7.00],
    'Caatinga / sertão BA': [-40.50, -9.20, -40.40, -9.10],
    'Caatinga / mangue do Jaguaribe (CE)': [-37.80, -4.50, -37.70, -4.40],
    'Mata Atlântica / Campos Gerais': [-50.10, -25.20, -50.00, -25.10],
    'Mata Atlântica / mangue de Paranaguá (PR)': [-48.60, -25.55, -48.50, -25.45],
    'Pampa / Campanha': [-55.60, -30.90, -55.50, -30.80],
    'Pantanal / Nhecolândia': [-57.00, -18.50, -56.90, -18.40],
}


def teste(anos):
    beta = I1.montar(herb_teste=True)
    ft01 = I2.preencher(beta)
    linhas = []
    for nome, bb in JANELAS.items():
        g = ee.Geometry.Rectangle(bb)
        for y in anos:
            k = I1.COL11.select(f'classification_{y}')
            pres = k.reduceRegion(ee.Reducer.frequencyHistogram(), g, 30, maxPixels=1e9).getInfo()[f'classification_{y}']
            cls = [int(c) for c in pres if int(c) in CLASSES]
            if not cls:
                continue
            _, _, nivel = preencher_ano(ft01, y, cls)
            sem_base = beta.select(f'agb_{y}').mask().Not()
            img = ee.Image.cat(
                k.rename('k'),
                sem_base.rename('sem_base'),
                ft01.select(f'agb_{y}').mask().Not().rename('sem_ft01'),
                nivel.rename('nivel'))
            # contagem por classe: total, sem dado na base, sem dado após ft01, nível do ft02
            h = img.addBands(k.multiply(100).add(sem_base.multiply(10)).add(nivel.where(nivel.eq(9), 9)).rename('chave')) \
                .select('chave').reduceRegion(ee.Reducer.frequencyHistogram(), g, 30, maxPixels=1e9, tileScale=4).getInfo()['chave']
            h2 = k.multiply(10).add(img.select('sem_ft01')).rename('c2').reduceRegion(
                ee.Reducer.frequencyHistogram(), g, 30, maxPixels=1e9, tileScale=4).getInfo()['c2']
            for c in cls:
                tot = sum(n for ch, n in h.items() if int(float(ch)) // 100 == c)
                sb = sum(n for ch, n in h.items() if int(float(ch)) // 100 == c and (int(float(ch)) // 10) % 10 == 1)
                sf = h2.get(str(c * 10 + 1), 0) + h2.get(f'{c * 10 + 1}.0', 0)
                niv = {lv: sum(n for ch, n in h.items() if int(float(ch)) // 100 == c and int(float(ch)) % 10 == lv)
                       for lv in range(1, 10)}
                linhas.append(dict(janela=nome, ano=y, classe=c, px=round(tot), sem_base=round(sb), sem_ft01=round(sf),
                                   **{f'ft02_j{lv}': round(niv[lv]) for lv in range(1, 6)}, sobra=round(niv[9])))
                print(nome, y, linhas[-1], flush=True)
    return linhas


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--anos', type=int, nargs='+', default=[2020])
    a = ap.parse_args()
    linhas = teste(a.anos)
    saida = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs', 'teste_ft02.json')
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    json.dump(linhas, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('salvo', saida)
