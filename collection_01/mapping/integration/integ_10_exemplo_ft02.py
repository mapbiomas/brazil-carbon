"""Exemplo real do _ft01 + _ft02 (proposta) em duas janelas de mangue, 2020. Lê em memória, não salva nada no GEE.

Linhas: Paranaguá (PR, Mata Atlântica) e Jaguaribe (CE, Caatinga).
Colunas: o que há em cada lugar (grupo), carbono antes (base), carbono depois (_ft01 + _ft02), de onde veio cada pixel.
Mais um mapa do Brasil com o limite dos biomas do IBGE 2026 e a posição das janelas.
Saída: ../figuras/exemplo_ft02_2020.png
"""
import os, sys, json
import numpy as np
import ee
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Patch

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_06_slide_sintese as S            # paleta, grupos, vetores (inicializa o ee)
import integ_08_ft02_espacial as E
F, I1, I2 = S.F, S.I1, S.I2

ANO = 2020
JAN = {'Mangue de Paranaguá (PR)': [-48.60, -25.55, -48.50, -25.45],
       'Mangue do Jaguaribe (CE)': [-37.80, -4.50, -37.70, -4.40]}
ORIGEM = [(0, 'valor original', '#e9ecef'), (1, 'herdado no tempo', '#74c0fc'),
          (2, 'vizinhos 3×3 a 9×9', '#ffa94d'), (3, 'vizinhos 17×17 a 33×33', '#e8590c'),
          (4, 'continua sem dado', '#e03131')]


def baixar(bb):
    beta = I1.montar(herb_teste=True)
    ft01 = I2.preencher(beta)
    g = ee.Geometry.Rectangle(bb)
    k = I1.COL11.select(f'classification_{ANO}')
    pres = k.reduceRegion(ee.Reducer.frequencyHistogram(), g, 30, maxPixels=1e9).getInfo()[f'classification_{ANO}']
    cls = [int(c) for c in pres if int(c) in E.CLASSES]
    agb2, _, nivel = E.preencher_ano(ft01, ANO, cls)
    f1 = ft01.select(f'fonte_{ANO}')
    org = ee.Image(0).where(f1.gte(200), 1).where(nivel.gte(1).And(nivel.lte(3)), 2) \
        .where(nivel.gte(4).And(nivel.lte(5)), 3).where(nivel.eq(9), 4)
    img = ee.Image.cat(beta.select(f'agb_{ANO}').unmask(F.ND).rename('antes'), agb2.unmask(F.ND).rename('depois'),
                       I2.grupo(ANO).rename('grupo').toFloat(), org.rename('origem').toFloat())
    a = F.baixar(img, bb)
    for n in ('antes', 'depois'):
        a[n] = np.where(a[n] == F.ND, np.nan, a[n])
    return a


def principal():
    dados = {n: baixar(bb) for n, bb in JAN.items()}
    fig = plt.figure(figsize=(20, 11.25), facecolor='white')
    fig.text(0.02, 0.955, 'Exemplo real: mangues em 2020', fontsize=26, fontweight='bold', color='#212529', va='center')
    fig.text(0.02, 0.91, 'Vizinhos resolvem buracos pequenos. Uma área grande sem nenhum vizinho com valor continua vazia.',
             fontsize=14, color='#495057', va='center')
    cols = ['O que há em cada lugar', 'Carbono antes', 'Carbono depois', 'De onde veio cada pixel']
    x0, w, h = 0.2, 0.185, 0.35
    for i, (nome, a) in enumerate(dados.items()):
        y = 0.5 - i * 0.405
        fig.text(x0 - 0.012, y + h / 2, nome, fontsize=14, fontweight='bold', ha='right', va='center', color='#212529')
        for j, c in enumerate(cols):
            ax = fig.add_axes([x0 + j * (w + 0.008), y, w, h])
            ax.axis('off')
            if i == 0:
                ax.set_title(c, fontsize=14, fontweight='bold', color='#212529', pad=10)
            if j == 0:
                ax.imshow(S.rgb_grupo(np.nan_to_num(a['grupo']).astype(int)), interpolation='nearest')
            elif j in (1, 2):
                rgba = S.cor_carbono(a['antes' if j == 1 else 'depois'])
                ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor='white', hatch='////',
                                       edgecolor='#ced4da', lw=0, zorder=0))
                ax.imshow(rgba, interpolation='nearest', zorder=1)
            else:
                o = np.nan_to_num(a['origem']).astype(int)
                rgb = np.zeros(o.shape + (3,))
                for cod, _, cc in ORIGEM:
                    rgb[o == cod] = matplotlib.colors.to_rgb(cc)
                ax.imshow(rgb, interpolation='nearest')

    # legendas
    lg = [Patch(facecolor=cor, label=n) for _, (n, _, cor, _) in S.GRUPOS.items()]
    fig.legend(handles=lg, loc='lower left', bbox_to_anchor=(0.19, 0.045), ncol=5, frameon=False, fontsize=10.5)
    lo = [Patch(facecolor=c, edgecolor='#adb5bd', label=r) for _, r, c in ORIGEM]
    fig.legend(handles=lo, loc='lower left', bbox_to_anchor=(0.19, 0.005), ncol=5, frameon=False, fontsize=10.5)
    # mapa de localização com biomas IBGE
    axm = fig.add_axes([0.005, 0.32, 0.12, 0.3])
    v = json.load(open(os.path.join(S.DADOS, 'brasil_vetores.json'), encoding='utf-8'))

    def aneis(geom):
        if geom['type'] == 'Polygon':
            return [geom['coordinates'][0]]
        if geom['type'] == 'MultiPolygon':
            return [p[0] for p in geom['coordinates']]
        if geom['type'] == 'GeometryCollection':
            return [r for g in geom['geometries'] for r in aneis(g)]
        return []
    for f in v['biomas']['features']:
        for an in aneis(f['geometry']):
            axm.add_patch(Polygon(an, closed=True, facecolor='#f1f3f5', edgecolor='#495057', lw=0.5))
    for nome, bb in JAN.items():
        axm.plot((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 'o', color='#e03131', ms=7)
    axm.set_xlim(-74.2, -34.5)
    axm.set_ylim(-34, 5.5)
    axm.set_aspect('equal')
    axm.axis('off')
    axm.set_title('limite dos biomas (IBGE)', fontsize=9, color='#868e96')
    fig.text(0.985, 0.975, 'MapBiomas Carbono · teste em memória · filtro no espaço: proposta · campos nativos provisórios',
             fontsize=8.5, color='#adb5bd', ha='right')
    arq = os.path.join(S.FIG, f'exemplo_ft02_{ANO}.png')
    fig.savefig(arq, dpi=150, facecolor='white')
    print('salvo', arq)


if __name__ == '__main__':
    principal()
