"""Figuras de "álgebra de mapas" da integração, para slide. Lê tudo em memória (computePixels), não salva no GEE.

Cada figura mostra, numa janela pequena e num ano:
  linha 1: a camada de cada fonte, inteira;
  linha 2: a mesma fonte × a máscara da regra (classe × bioma × BAP), que é a contribuição dela;
  à direita: a soma das contribuições = integrado, e o mapa de fontes.
As herbáceas usam o Jong (CD) v4 como substituto até a v5 existir.
Saída: ../figuras/algebra_<janela>_<ano>.png
"""
import os, sys
import numpy as np
import ee
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
ee.Initialize(project='mapbiomas-brazil')
import integ_01_beta_v1_0 as I1

SAIDA = os.path.join(AQUI, '..', 'figuras')
os.makedirs(SAIDA, exist_ok=True)
PX = 0.00026949458523585647
ND = -9999.0

COR_CLASSE = {3: '#1f8d49', 4: '#7dc975', 5: '#04381d', 6: '#007785', 49: '#02d659', 11: '#519799', 12: '#d6bc74',
              29: '#ffaa5f', 50: '#ad5100', 77: '#ecb168', 7: '#bdb76b', 84: '#c9a0dc', 15: '#edde8e', 21: '#ffefc3',
              9: '#7a5900', 20: '#db7093', 35: '#9065d0', 39: '#f5b3c8', 40: '#c71585', 41: '#f54ca9', 46: '#d68fe2',
              47: '#9932cc', 48: '#e6ccff', 62: '#ff69b4', 23: '#ffa07a', 24: '#d4271e', 25: '#db4d4f', 30: '#9c0027',
              31: '#091077', 32: '#fc8114', 33: '#2532e4', 75: '#c12100'}
NOME_CLASSE = {3: 'Floresta', 4: 'Savana', 5: 'Mangue', 6: 'Floresta alagável', 9: 'Silvicultura', 11: 'Campo alagado',
               12: 'Campestre', 15: 'Pastagem', 21: 'Mosaico de usos', 24: 'Área urbana', 25: 'Outra não vegetada',
               33: 'Água', 39: 'Soja', 41: 'Outras temporárias', 46: 'Café', 48: 'Outras perenes', 29: 'Afloramento',
               77: 'Herbáceo-arbustiva', 50: 'Restinga herbácea', 49: 'Restinga arbórea', 20: 'Cana', 40: 'Arroz',
               62: 'Algodão', 30: 'Mineração', 23: 'Praia/duna', 31: 'Aquicultura'}
COR_FONTE = {0: ('#ffffff', 'sem dado'), 1: ('#0b6e3a', 'GT Amazônia'), 2: ('#2f9e44', 'GT Cerrado'),
             3: ('#74b816', 'GT Caatinga'), 4: ('#087f5b', 'GT Mata Atlântica'), 5: ('#5c940d', 'GT Pampa'),
             10: ('#1c7ed6', 'BAP (Pantanal)'), 20: ('#e8a33d', 'Jong CD'), 21: ('#c2410c', 'Jong Bagé'),
             30: ('#f2d16b', 'LAPIG uGPP'), 40: ('#d6336c', 'Embrapa'), 90: ('#adb5bd', 'zero')}


def baixar(img, bb):
    x0, y0, x1, y1 = bb
    w, h = int(round((x1 - x0) / PX)), int(round((y1 - y0) / PX))
    arr = ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY',
                                 'grid': {'dimensions': {'width': w, 'height': h}, 'crsCode': 'EPSG:4326',
                                          'affineTransform': {'scaleX': PX, 'shearX': 0, 'translateX': x0,
                                                              'shearY': 0, 'scaleY': -PX, 'translateY': y1}}})
    return {n: np.where(arr[n] == ND, np.nan, arr[n].astype('float32')) for n in arr.dtype.names}


def figura(nome, bb, ano, termos):
    """termos: lista de (rótulo, código da fonte, imagem crua da fonte, máscara da regra)"""
    agb, fon = I1.montar_ano(ano, herb_teste=True)
    k = I1.COL11.select(f'classification_{ano}').rename('classe')
    bap = ee.Image(0).paint(ee.FeatureCollection(I1.AUX + 'bap_pantanal_planalto')
                            .filter(ee.Filter.eq('FEATURE_ID', 3)), 1, 3).rename('bap_linha')
    bandas = [k.unmask(0).toFloat(), bap.toFloat(), agb.rename('agb').unmask(ND), fon.rename('fonte').toFloat()]
    for i, (_, _, crua, _) in enumerate(termos):
        bandas.append(crua.rename(f'crua{i}').unmask(ND).toFloat())
    a = baixar(ee.Image.cat(bandas), bb)
    fonte = np.nan_to_num(a['fonte']).astype(int)

    vmax = float(np.nanpercentile(a['agb'], 98)) or 1
    cm = plt.get_cmap('YlGn').copy()
    cm.set_bad('#f1f3f5')
    n = len(termos)
    fig, ax = plt.subplots(2, n + 3, figsize=(2.6 * (n + 3), 6.2), gridspec_kw={'wspace': 0.32, 'hspace': 0.18})
    for x in ax.ravel():
        x.set_xticks([]); x.set_yticks([])
        for s in x.spines.values():
            s.set_visible(False)

    # coluna 0: as regras
    cls = np.nan_to_num(a['classe']).astype(int)
    rgb = np.ones(cls.shape + (3,))
    for c, cor in COR_CLASSE.items():
        rgb[cls == c] = matplotlib.colors.to_rgb(cor)
    ax[0, 0].imshow(rgb); ax[0, 0].set_title(f'Classe Col. 11 ({ano})', fontsize=10)
    lin = a['bap_linha'] > 0
    if lin.any():
        ax[1, 0].imshow(rgb); ax[1, 0].contour(lin, levels=[0.5], colors='#1c7ed6', linewidths=1.4)
        ax[1, 0].set_title('Limite da BAP', fontsize=10)
    else:
        vals, cnt = np.unique(cls[cls > 0], return_counts=True)
        top = [v for v, _ in sorted(zip(vals, cnt), key=lambda t: -t[1]) if v in COR_CLASSE][:7]
        ax[1, 0].legend(handles=[matplotlib.patches.Patch(color=COR_CLASSE[v], label=NOME_CLASSE.get(v, str(v)))
                                 for v in top], loc='center', fontsize=8.5, frameon=False, title='Classes', title_fontsize=9)

    # termos
    for i, (rot, cod, _, _) in enumerate(termos):
        crua = a[f'crua{i}']
        contrib = np.where(fonte == cod, a['agb'], np.nan)
        ax[0, i + 1].imshow(crua, cmap=cm, vmin=0, vmax=vmax)
        ax[0, i + 1].set_title(rot, fontsize=10)
        ax[1, i + 1].imshow(contrib, cmap=cm, vmin=0, vmax=vmax)
        ax[1, i + 1].set_title(f'× máscara → {np.mean(fonte == cod):.0%} dos px', fontsize=9)
        if i > 0:
            ax[1, i + 1].text(-0.16, 0.5, '+', transform=ax[1, i + 1].transAxes, fontsize=22, ha='center', va='center')
    # resultado
    im = ax[1, n + 1].imshow(a['agb'], cmap=cm, vmin=0, vmax=vmax)
    ax[1, n + 1].set_title('= Integrado (t C/ha)', fontsize=10, fontweight='bold')
    ax[1, n + 1].text(-0.16, 0.5, '=', transform=ax[1, n + 1].transAxes, fontsize=22, ha='center', va='center')
    cods = sorted(set(np.unique(fonte)) & set(COR_FONTE))
    cmap_f = ListedColormap([COR_FONTE[c][0] for c in cods])
    norm_f = BoundaryNorm(np.arange(len(cods) + 1) - 0.5, len(cods))
    idx = np.searchsorted(cods, fonte)
    ax[1, n + 2].imshow(idx, cmap=cmap_f, norm=norm_f, interpolation='nearest')
    ax[1, n + 2].set_title('Fonte de cada pixel', fontsize=10)
    ax[0, n + 2].legend(handles=[matplotlib.patches.Patch(facecolor=COR_FONTE[c][0], edgecolor='#868e96',
                                                          linewidth=0.6, label=COR_FONTE[c][1]) for c in cods],
                        loc='center', fontsize=8.5, frameon=False)
    cb = fig.colorbar(im, ax=ax[0, n + 1], orientation='horizontal', fraction=0.5, aspect=12)
    cb.set_label('t C/ha', fontsize=8)
    ax[0, n + 1].set_title('Escala', fontsize=10)
    fig.suptitle(f'{nome}: como a integração monta o pixel', fontsize=13, fontweight='bold', y=0.99)
    fig.text(0.5, 0.005, 'Linha de cima: a fonte inteira. Linha de baixo: só onde a regra (classe × bioma × BAP) '
             'escolhe aquela fonte. Herbáceas: Jong (CD) v4 como substituto até a v5.', ha='center', fontsize=8.5,
             color='#495057')
    arq = os.path.join(SAIDA, f'algebra_{nome.split(",")[0].lower().replace(" ", "_")}_{ano}.png')
    fig.savefig(arq, dpi=170, bbox_inches='tight', facecolor='white')
    print('salvo', arq)


def b(f, y):
    return I1.banda(f, y)


def bap_soma(ano):
    return (b(I1.BAP_FL, ano).unmask(0).add(b(I1.BAP_HB, ano).unmask(0))
            .updateMask(b(I1.BAP_FL, ano).mask().Or(b(I1.BAP_HB, ano).mask())))


def principal():
  ANO = 2020
  figura('Borda da BAP, Cerrado (MT)', [-54.8, -15.0, -54.6, -14.8], ANO, [
    ('Floresta: GT Cerrado', 2, b(I1.FLORESTA['Cerrado'], ANO), None),
    ('BAP: florestal + herbáceo', 10, bap_soma(ANO), None),
    ('Herbácea: Jong (CD)', 20, b(I1.HERB_V4, ANO), None),
    ('Pastagem/mosaico: uGPP', 30, b(I1.PAST, ANO), None),
  ])
  figura('Amazônia, Novo Progresso (PA)', [-55.45, -7.15, -55.25, -6.95], ANO, [
    ('Floresta: GT Amazônia', 1, b(I1.FLORESTA['Amazônia'], ANO), None),
    ('Herbácea: Jong (CD)', 20, b(I1.HERB_V4, ANO), None),
    ('Pastagem/mosaico: uGPP', 30, b(I1.PAST, ANO), None),
    ('Agricultura: Embrapa', 40, b(I1.AGRI, ANO), None),
  ])
  figura('Campos Gerais, Mata Atlântica (PR)', [-50.15, -25.25, -49.95, -25.05], ANO, [
    ('Floresta: GT Mata Atlântica', 4, b(I1.FLORESTA['Mata Atlântica'], ANO), None),
    ('Herbácea: Jong (Bagé)*', 21, b(I1.HERB_V4, ANO), None),
    ('Pastagem/mosaico: uGPP', 30, b(I1.PAST, ANO), None),
    ('Agricultura: Embrapa', 40, b(I1.AGRI, ANO), None),
  ])


if __name__ == '__main__':
    principal()
