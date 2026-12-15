"""Métodos de divisão de um dado contínuo em faixas, com pesos (área).

Funções usadas por analise_histograma.py e figuras_legenda.py. Todas recebem os valores (x),
os pesos (wt, por exemplo a área de cada valor) e devolvem os limites entre as faixas.

  wquant        quantis ponderados (mesma área ou mesmo carbono por faixa)
  fisher_jenks  quebras naturais de Fisher (1958) / Jenks (1967), nos valores ou no logaritmo
  cabeca_cauda  head/tail breaks (Jiang, 2013)
  gvf           ajuste de variância (Jenks & Caspall, 1971), de 0 a 1
  efetivo       número efetivo de faixas: exponencial da entropia de Shannon da área por faixa (Hill, 1973)

Regra de fechamento das faixas (igual no site e no Code Editor): um valor igual a um limite fica na
faixa de baixo. Cada faixa vai de mais de a até b, inclusive.
"""
import numpy as np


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


