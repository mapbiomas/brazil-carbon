"""Análises das faixas a partir do histograma de área (mapa inteiro, 2025), sem amostra.

Entrada: hist/{bioma}_2025.csv (saída de histograma_area.py: chave = grupo*10000 + caixa, sum = área em ha).
Caixa 0 = sem carbono (zero); caixa b>0 cobre valores v (g C/m²) com 1 + floor(ln v / 0,005) = b.
Valor representativo da caixa: a média geométrica dos inteiros que caem nela, em t C/ha (g C/m² / 100).
Saída: numeros_histograma.json e tabelas no terminal.
"""
import numpy as np, pandas as pd, json, glob, os, sys
import ee
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metodos import fisher_jenks, cabeca_cauda, wquant

BIOMAS = {'amazonia': 'Amazônia', 'caatinga': 'Caatinga', 'cerrado': 'Cerrado', 'mata_atlantica': 'Mata Atlântica', 'pampa': 'Pampa', 'pantanal': 'Pantanal'}
GRUPO = {0: 'Outros', 1: 'Floresta e savana', 2: 'Herbácea nativa', 3: 'Pastagem e mosaico', 4: 'Agricultura', 5: 'Silvicultura'}
ADOT = [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]
ANT = [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]


def baixa(cod, ano=2025):
    """Baixa a tabela do asset (prefere a versão que terminou: _v2 ou _v2_rm)."""
    arq = f'hist/{cod}_{ano}.csv'
    if os.path.exists(arq):
        return pd.read_csv(arq)
    ee.Initialize(project='mapbiomas-brazil')
    D = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/_trabalho/hist_paleta_'
    for suf in ('_v2', '_v2_rm'):
        try:
            f = ee.FeatureCollection(D + f'{cod}_{ano}{suf}').getInfo()['features']
            d = pd.DataFrame([x['properties'] for x in f]); d['grupo'] = d.k // 10000; d['caixa'] = d.k % 10000
            d.to_csv(arq, index=False); return d
        except Exception:
            pass
    return None


def valor_caixa(b):
    """Média geométrica, em t C/ha, dos inteiros (g C/m²) que caem na caixa b."""
    out = np.zeros(len(b))
    for i, x in enumerate(b):
        if x == 0:
            continue
        lo, hi = np.exp((x - 1) * 0.005), np.exp(x * 0.005)
        ints = np.arange(max(1, int(np.ceil(lo - 1e-9))), int(np.ceil(hi - 1e-9)))
        ints = ints[(np.floor(np.log(ints) / 0.005) + 1) == x]
        out[i] = (np.exp(np.log(ints).mean()) if len(ints) else np.sqrt(lo * hi)) / 100
    return out


def carrega():
    """Junta as seis tabelas. Sem a pasta hist/, lê o CSV publicado com o estudo (histograma_area_2025.csv)."""
    if not os.path.isdir('hist') and os.path.exists('histograma_area_2025.csv'):
        h = pd.read_csv('histograma_area_2025.csv').rename(columns={'t_c_ha': 'c', 'area_ha': 'area'})
        h['g'] = h.grupo.map(GRUPO)
        return h
    partes = []
    for cod, nome in BIOMAS.items():
        d = baixa(cod)
        if d is None:
            print('falta', nome); continue
        d = d.assign(bioma=nome); partes.append(d)
    h = pd.concat(partes)
    cx = np.sort(h.caixa.unique()); vc = dict(zip(cx, valor_caixa(cx)))
    h['c'] = h.caixa.map(vc); h['area'] = h['sum']; h['g'] = h.grupo.map(GRUPO)
    return h


def efetivo(c, a, lim):
    i = np.searchsorted(lim, c, side='left'); p = np.bincount(i, a, len(lim) + 1); p = p[p > 0] / p.sum()
    return float(np.exp(-(p * np.log(p)).sum())), float(p.max())


def gvf(c, a, lim, log=False):
    t = np.log(c) if log else c
    i = np.searchsorted(lim, c, side='left')
    m = np.average(t, weights=a); tot = (a * (t - m) ** 2).sum(); den = 0
    for k in np.unique(i):
        s = i == k; mk = np.average(t[s], weights=a[s]); den += (a[s] * (t[s] - mk) ** 2).sum()
    return 1 - den / tot


def celulas(h, min_ha=1e5):
    """Grupo × bioma (floresta, herbácea, pastagem) com pelo menos 100 mil ha."""
    p = h[(h.caixa > 0) & h.grupo.isin([1, 2, 3])]
    return [(g, b, s.c.values, s.area.values) for (g, b), s in p.groupby(['g', 'bioma']) if s.area.sum() >= min_ha]


def mede(h, lim, cel=None):
    p = h[h.caixa > 0]; c, a = p.c.values, p.area.values
    lim = np.unique(np.asarray(lim, float)); cel = celulas(h) if cel is None else cel
    e, mx = efetivo(c, a, lim)
    ec = [efetivo(x, w, lim)[0] for _, _, x, w in cel]; pesos = [w.sum() for _, _, _, w in cel]
    return dict(faixas=len(lim) + 1, GVF=round(gvf(c, a, lim), 3), GVF_log=round(gvf(c, a, lim, True), 3),
                efetivas=round(e, 1), maior=round(100 * mx), grupo_bioma=round(float(np.mean(ec)), 2),
                grupo_bioma_pond=round(float(np.average(ec, weights=pesos)), 2), pior=round(float(np.min(ec)), 1))


def limites(h, k):
    p = h[h.caixa > 0]; c, a = p.c.values, p.area.values; w = a / a.sum()
    p995 = wquant(c, w, [.995])[0]
    return {'Intervalos iguais': np.linspace(0, p995, k + 1)[1:-1], 'Mesma área': wquant(c, w, np.arange(1, k) / k),
            'Mesmo carbono': wquant(c, w * c, np.arange(1, k) / k), 'Progressão geométrica': np.geomspace(0.25, p995, k - 1),
            'Jenks': fisher_jenks(c, w, k), 'Jenks em log': fisher_jenks(c, w, k, log=True), 'Cabeça e cauda': cabeca_cauda(c, w, k)}


if __name__ == '__main__':
    h = carrega(); print('biomas:', sorted(h.bioma.unique()), 'área (Mha):', round(h.area.sum() / 1e6, 1))
    out = {'adotadas': mede(h, ADOT), 'anteriores': mede(h, ANT)}
    met = limites(h, 13)
    for n, l in met.items():
        out[n] = mede(h, l) | {'limites': [round(float(x), 2) for x in l]}
    t = pd.DataFrame(out).T; pd.set_option('display.width', 220); print(t.drop(columns='limites', errors='ignore').to_string())
    print('Jenks em log:', out['Jenks em log']['limites'])
    # tirar uma faixa das adotadas
    print('\nTirando um limite das adotadas:')
    for x in ADOT:
        m = mede(h, [y for y in ADOT if y != x]); print(f'  sem {x:>6}: grupo×bioma {m["grupo_bioma"]}  pior {m["pior"]}  GVF_log {m["GVF_log"]}')
    # área por faixa e bioma (faixas quase vazias)
    p = h[h.caixa > 0]; i = np.searchsorted(ADOT, p.c.values, side='left')
    tab = pd.crosstab(i, p.bioma, values=p.area, aggfunc='sum').fillna(0); tab = 100 * tab / tab.sum()
    rot = ['0–0,25'] + [f'{a}–{b}' for a, b in zip(ADOT[:-1], ADOT[1:])] + ['>120']
    tab.index = [rot[k] for k in tab.index]; print('\n% da área com carbono de cada bioma por faixa:\n', tab.round(1).to_string())
