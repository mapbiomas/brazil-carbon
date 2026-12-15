"""Ferramentas de cor: OKLab, simulação de daltonismo (Machado et al. 2009, severidade 1) e distâncias.

Usado para comparar paletas do mapa de carbono. Sem dependências além de numpy.
"""
import numpy as np

# Machado, Oliveira & Fernandes (2009), severidade 1.0, em RGB linear
CVD = {
    'normal': np.eye(3),
    'protan': np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
    'deutan': np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
    'tritan': np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]),
    'cinza': None,  # acromatopsia / impressão em preto e branco
}


def hex2rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def rgb2hex(c):
    c = np.clip(np.round(np.asarray(c) * 255), 0, 255).astype(int)
    return '#%02X%02X%02X' % tuple(c)


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def delin(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def oklab(c):
    r, g, b = lin(c).T
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


def oklab2rgb(L):
    L = np.asarray(L, float)
    l = L[..., 0] + 0.3963377774 * L[..., 1] + 0.2158037573 * L[..., 2]
    m = L[..., 0] - 0.1055613458 * L[..., 1] - 0.0638541728 * L[..., 2]
    s = L[..., 0] - 0.0894841775 * L[..., 1] - 1.2914855480 * L[..., 2]
    l, m, s = l ** 3, m ** 3, s ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return delin(np.stack([r, g, b], -1))


def simula(rgb, tipo):
    rgb = np.atleast_2d(rgb)
    if tipo == 'cinza':
        y = lin(rgb) @ np.array([0.2126, 0.7152, 0.0722])
        return delin(np.repeat(y[:, None], 3, 1))
    return delin(lin(rgb) @ CVD[tipo].T)


def avalia(cores):
    """Para cada visão: menor distância OKLab (x100) entre faixas vizinhas e se a claridade é monotônica."""
    rgb = np.array([hex2rgb(h) for h in cores])
    out = {}
    for t in CVD:
        L = oklab(simula(rgb, t)) * 100
        d = np.linalg.norm(np.diff(L, axis=0), axis=1)
        dl = np.diff(L[:, 0])
        out[t] = dict(min_viz=round(float(d.min()), 1), pior=int(d.argmin()), monotona=bool((dl < 0).all() or (dl > 0).all()),
                      menor_passo_L=round(float(np.abs(dl).min()), 1))
    return out


def rampa(ancoras, n, pos=None):
    """n cores interpoladas em OKLab entre âncoras (hex), nas posições pos (0..1)."""
    A = oklab(np.array([hex2rgb(h) for h in ancoras]))
    pos = np.linspace(0, 1, len(ancoras)) if pos is None else np.asarray(pos)
    t = np.linspace(0, 1, n)
    L = np.stack([np.interp(t, pos, A[:, i]) for i in range(3)], -1)
    return [rgb2hex(c) for c in oklab2rgb(L)]


def rampa_uniforme(ancoras, n, amostras=2000):
    """n cores com o mesmo passo em OKLab ao longo do caminho entre as âncoras (passo igual entre vizinhas)."""
    A = oklab(np.array([hex2rgb(h) for h in ancoras]))
    t = np.linspace(0, len(A) - 1, amostras)
    P = np.stack([np.interp(t, np.arange(len(A)), A[:, i]) for i in range(3)], -1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    alvo = np.linspace(0, s[-1], n)
    Q = np.stack([np.interp(alvo, s, P[:, i]) for i in range(3)], -1)
    return [rgb2hex(c) for c in oklab2rgb(Q)]
