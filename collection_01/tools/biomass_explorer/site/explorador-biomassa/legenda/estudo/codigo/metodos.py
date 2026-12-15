"""Como dividir o mapa de carbono (t C/ha, contínuo) em faixas: comparação de métodos de classificação.

Base: amostra_g.pkl (8 mil pixels de 30 m por bioma, 2025, mapa oficial V3), com peso pela área de cada bioma,
de modo que o conjunto representa o Brasil. Zero (sem vegetação) fica fora: é uma classe à parte.

Métodos (k faixas acima de zero):
  iguais      intervalos de mesmo tamanho, de 0 ao máximo
  quantil_area   cada faixa com a mesma área
  quantil_carbono  cada faixa com a mesma quantidade de carbono
  geometrica  limites em progressão geométrica (mesma razão), de 0,25 ao p99,5
  jenks       quebras naturais de Fisher-Jenks nos valores (minimiza a variância dentro das faixas)
  jenks_log   o mesmo, no logaritmo dos valores
  cabeca_cauda  head/tail breaks (Jiang 2013), para distribuições de cauda longa
  atual       faixas usadas hoje

Medidas:
  GVF         ajuste de variância (Jenks): 1 = cada faixa homogênea. Calculado nos valores e no log.
  faixas_efetivas  exp(entropia) da área por faixa, no Brasil: quantas faixas o mapa realmente mostra
  maior_faixa_area  % da área na faixa mais cheia
  media_grupo_bioma  média das faixas efetivas em cada grupo (floresta e savana, herbácea, pastagem) × bioma
  pior_grupo_bioma   o menor desses valores (sem as células com valor único, como herbácea da Caatinga)
"""
import numpy as np, pandas as pd, json

AREA_BIOMA = {'Amazônia': 421, 'Cerrado': 200, 'Mata Atlântica': 109, 'Caatinga': 86, 'Pampa': 19.4, 'Pantanal': 15.1}  # Mha (painel, 2025)
d = pd.read_pickle('amostra_g.pkl')
d = d[d.c > 0].copy()
d['w'] = d.bioma.map(AREA_BIOMA) / d.groupby('bioma').c.transform('size')
v, w = d.c.values.astype(float), d.w.values / d.w.sum()


def wquant(x, wt, q):
    o = np.argsort(x); xs = x[o]; c = np.cumsum(wt[o]); c /= c[-1]
    return np.array([xs[min(np.searchsorted(c, k), len(xs) - 1)] for k in q])


def fisher_jenks(x, wt, k, nb=1500, log=False):
    """Fisher (1958) por programação dinâmica sobre um histograma fino ponderado (nb caixas)."""
    t = np.log(x) if log else x
    lo, hi = np.quantile(t, [0.0005, 0.9995])
    edges = np.linspace(lo, hi, nb + 1)
    idx = np.clip(np.searchsorted(edges, t, side='right') - 1, 0, nb - 1)
    W = np.bincount(idx, wt, nb); S = np.bincount(idx, wt * t, nb); Q = np.bincount(idx, wt * t * t, nb)
    keep = W > 0; W, S, Q = W[keep], S[keep], Q[keep]; centro = (edges[:-1] + edges[1:])[keep] / 2
    n = len(W); cW, cS, cQ = np.r_[0, np.cumsum(W)], np.r_[0, np.cumsum(S)], np.r_[0, np.cumsum(Q)]
    def ssd(i, j):  # caixas i..j-1
        ww = cW[j] - cW[i]; ss = cS[j] - cS[i]; qq = cQ[j] - cQ[i]
        return np.where(ww > 0, qq - ss * ss / np.where(ww > 0, ww, 1), 0)
    D = np.full((k + 1, n + 1), np.inf); D[0, 0] = 0; B = np.zeros((k + 1, n + 1), int)
    for m in range(1, k + 1):
        for j in range(m, n + 1):
            i = np.arange(m - 1, j)
            c = D[m - 1, i] + ssd(i, j)
            a = int(np.argmin(c)); D[m, j] = c[a]; B[m, j] = i[a]
    cortes, j = [], n
    for m in range(k, 0, -1):
        i = B[m, j]
        if m > 1:
            cortes.append(centro[i - 1] if i > 0 else centro[0])
        j = i
    cortes = np.array(sorted(cortes))
    return np.exp(cortes) if log else cortes


def cabeca_cauda(x, wt, k):
    lim, sel = [], np.ones(len(x), bool)
    for _ in range(k - 1):
        if sel.sum() < 50:
            break
        m = np.average(x[sel], weights=wt[sel]); lim.append(m); sel &= x > m
    return np.array(lim)


def gvf(x, wt, lim, log=False):
    t = np.log(x) if log else x
    i = np.searchsorted(lim, x, side='left')
    tot = np.average((t - np.average(t, weights=wt)) ** 2, weights=wt)
    dentro = 0
    for c in np.unique(i):
        s = i == c; m = np.average(t[s], weights=wt[s]); dentro += (wt[s] * (t[s] - m) ** 2).sum()
    return 1 - dentro / (tot * wt.sum())


def efetivo(x, wt, lim):
    i = np.searchsorted(lim, x, side='left'); p = np.bincount(i, wt, len(lim) + 1); p = p[p > 0] / p.sum()
    return float(np.exp(-(p * np.log(p)).sum())), float(p.max())


CEL = [(g, b, s.c.values, np.ones(len(s))) for (g, b), s in d[d.g.isin(['Floresta e savana', 'Herbácea nativa', 'Pastagem e mosaico'])].groupby(['g', 'bioma'])
       if len(s) >= 150 and s.c.nunique() > 3]


def mede(nome, lim):
    lim = np.unique(np.asarray(lim, float))
    e, mx = efetivo(v, w, lim)
    cel = [efetivo(x, ww, lim)[0] for _, _, x, ww in CEL]
    pc = np.bincount(np.searchsorted(lim, v, side='left'), w * v, len(lim) + 1); pc /= pc.sum()
    return dict(metodo=nome, faixas=len(lim) + 1, limites=[round(float(x), 2) for x in lim],
                GVF=round(gvf(v, w, lim), 3), GVF_log=round(gvf(v, w, lim, True), 3),
                faixas_efetivas=round(e, 1), maior_faixa_area=round(100 * mx), maior_faixa_carbono=round(100 * pc.max()),
                media_grupo_bioma=round(float(np.mean(cel)), 2), pior_grupo_bioma=round(float(np.min(cel)), 1))


def limites(k):
    p995 = wquant(v, w, [.995])[0]
    return {
        'iguais': np.linspace(0, p995, k + 1)[1:-1],
        'quantil_area': wquant(v, w, np.arange(1, k) / k),
        'quantil_carbono': wquant(v, w * v, np.arange(1, k) / k),
        'geometrica': np.geomspace(0.25, p995, k - 1),
        'jenks': fisher_jenks(v, w, k),
        'jenks_log': fisher_jenks(v, w, k, log=True),
        'cabeca_cauda': cabeca_cauda(v, w, k),
    }


if __name__ == '__main__':
    out = [mede('atual', [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150])]
    for k in (12, 13):
        for nome, lim in limites(k).items():
            out.append(mede(f'{nome} ({k})', lim))
    t = pd.DataFrame(out); pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 120)
    print(t.drop(columns='limites').to_string(index=False))
    for r in out:
        print(f"{r['metodo']:22s}", r['limites'])
    t.to_csv('metodos_resultado.csv', index=False)
