"""Slide síntese da integração (16:9), versão simples para qualquer público.

Esquerda: carbono acima do solo do Brasil (grosseiro, 0,04°) com o limite dos biomas do IBGE.
Centro: uma área de exemplo se desfazendo em camadas, um grupo de cobertura por camada.
Direita: os grupos e as classes do MapBiomas que cada um cobre.
Mostra só os grupos de cobertura; os créditos de cada entrega estão no README da integração.

Lê tudo em memória (computePixels), não salva nada no GEE.
Saídas em ../figuras/:
  slide_integracao_2020.png   estático (slide e ATBD)
  slide_integracao_2020.gif   o mesmo slide com as camadas se abrindo (só apresentação)
Uso:
  python integ_06_slide_sintese.py            usa o cache _dados/brasil_carbono_2020.npy (gera se faltar)
  python integ_06_slide_sintese.py --brasil   refaz o mapa do Brasil
  python integ_06_slide_sintese.py --gif      também gera o GIF
As herbáceas usam o Jong (CD) v4 como substituto até a v5 existir.
"""
import os, sys, json
import numpy as np
import ee
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.transforms import Affine2D
from matplotlib.patches import Polygon, FancyBboxPatch, Rectangle, Circle, ConnectionPatch

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
ee.Initialize(project='mapbiomas-brazil')
import integ_04_figuras_algebra as F
import integ_02_ft01_gapfill as I2
I1 = F.I1

FIG = os.path.join(AQUI, '..', 'figuras')
DADOS = os.path.join(FIG, '_dados')
ANO = 2020
JANELA = [-53.4, -17.5, -53.2, -17.3]       # sul de MT: tem todos os grupos juntos
LOCAL = 'Sul de Mato Grosso, 2020'
GRADE = (-74.1, 5.4, 0.04, 982, 1010)       # x0, y1, passo, linhas, colunas (mesma de brasil_vetores.json)
# paleta oficial do MapBiomas Carbono (t C/ha): cinza = 0 exato, depois faixas
PAL_CORES = ['#D9D9D4', '#FFF5B8', '#F3DF7E', '#D6D27A', '#B2C47F', '#98B98D', '#7FA99B', '#5F9590',
             '#40807F', '#2C6A70', '#2C5A63', '#2F444A', '#3B332E']
PAL_LIM = [0, 0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]     # limites superiores das faixas > 0
PAL_ROT = ['0', '0,25', '0,5', '0,75', '1', '2', '5', '10', '25', '50', '100', '150', '']


def cor_carbono(a):
    """RGBA na paleta oficial; NaN fica transparente."""
    a = np.asarray(a, dtype='float64')
    idx = np.where(a <= 0, 0, np.searchsorted(PAL_LIM[1:], np.nan_to_num(a), side='left') + 1)
    rgba = np.array([matplotlib.colors.to_rgba(c) for c in PAL_CORES])[np.clip(idx, 0, 12)]
    rgba[np.isnan(a), 3] = 0
    return rgba

# grupo (código de I2.grupo): nome, descrição curta, cor, classes da Col. 11
GRUPOS = {
    1: ('Formações florestais', 'florestas e savanas · um grupo por bioma', '#1f7a3a', I1.C_FLOR),
    2: ('Formações campestres', 'campos nativos', '#c58b2b', I1.C_HERB),
    3: ('Pastagem', 'pastagens e mosaicos de usos', '#e9d66b', I1.C_PAST),
    4: ('Agricultura', 'lavouras e silvicultura', '#d6457a', I1.C_AGRI),
    5: ('Sem vegetação', 'cidades, água, mineração · carbono = 0', '#9aa0a6', I1.C_ZERO),
}
INCL = 0.42
CANTOS = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])


def iso(z):
    return Affine2D().rotate_deg(45).scale(1, INCL).translate(0, z)


def rgb_grupo(g):
    out = np.zeros(g.shape + (4,))
    for k, (_, _, cor, _) in GRUPOS.items():
        out[g == k] = matplotlib.colors.to_rgba(cor)
    return out


def escurecer(cor, f=0.72):
    c = np.array(matplotlib.colors.to_rgb(cor))
    lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    return tuple(c * f) if lum > 0.55 else tuple(c)


# ---------------------------------------------------------------- dados

def brasil_carbono(refazer=False):
    """Carbono 2020 do Brasil na grade de 0,04°: pede a 0,02° e tira a média 2×2."""
    arq = os.path.join(DADOS, f'brasil_carbono_{ANO}.npy')
    if os.path.exists(arq) and not refazer:
        return np.load(arq)
    x0, y1, s, h, w = GRADE
    agb, _ = I1.montar_ano(ANO, herb_teste=True)
    biomas = ee.FeatureCollection(I1.AUX + 'biomas_ibge_2026')
    img = agb.updateMask(ee.Image(0).paint(biomas, 1).eq(1)).unmask(F.ND).rename('agb').toFloat()
    s2 = s / 2
    blocos = []
    for i in range(2):                      # duas metades norte/sul para não estourar o limite de 48 MB
        a = ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY',
                                   'grid': {'dimensions': {'width': w * 2, 'height': h},
                                            'crsCode': 'EPSG:4326',
                                            'affineTransform': {'scaleX': s2, 'shearX': 0, 'translateX': x0,
                                                                'shearY': 0, 'scaleY': -s2,
                                                                'translateY': y1 - i * h * s2}}})
        blocos.append(a['agb'].astype('float32'))
    a = np.concatenate(blocos, axis=0)
    a[a == F.ND] = np.nan
    a = np.nanmean(a.reshape(h, 2, w, 2), axis=(1, 3)).astype('float32')
    np.save(arq, a)
    return a


def dados_janela(vmax):
    agb, _ = I1.montar_ano(ANO, herb_teste=True)
    a = F.baixar(ee.Image.cat(agb.rename('agb').unmask(F.ND), I2.grupo(ANO).rename('grupo').toFloat()), JANELA)
    a = {n: v[::2, ::2] for n, v in a.items()}
    g = np.nan_to_num(a['grupo']).astype(int)
    camadas = [('O que há em cada lugar', 'mapa de cobertura do MapBiomas', '#343a40', rgb_grupo(g), 'classe')]
    for k, (nome, _, cor, _) in GRUPOS.items():
        m = g == k
        if m.mean() < 0.005:
            continue
        v = np.where(m, a['agb'], np.nan)
        c = np.array(matplotlib.colors.to_rgb(cor))
        rampa = matplotlib.colors.LinearSegmentedColormap.from_list('r', [c * 0.2 + 0.8, c, c * 0.4])
        p98 = float(np.nanpercentile(v, 98)) if np.nanmax(np.nan_to_num(v)) > 0 else 1.0
        img = rampa(np.clip(np.nan_to_num(v) / (p98 or 1), 0, 1))
        if k == 5:
            img[..., :3] = c
        img[..., 3] = m.astype(float)
        camadas.append((nome, '', cor, img, 'fonte'))
    fim = cor_carbono(a['agb'])
    camadas.append(('Carbono acima do solo', f'média {np.nanmean(a["agb"]):.0f} t C/ha nesta área', '#14532d', fim,
                    'final'))
    return camadas


# ---------------------------------------------------------------- desenho

def pilha(ax, camadas, abertura=1.0, texto=True):
    n = len(camadas)
    gap = 0.03 + 0.47 * abertura
    topo_fixo = (n - 1) * 0.5 + 2 * INCL * 0.707
    ax.set_xlim(-0.78, 1.95)
    ax.set_ylim(-0.08, topo_fixo + 0.08)
    ax.set_aspect('equal')
    ax.axis('off')
    pos = {}
    for i, (rot, sub, cor, img, tipo) in enumerate(reversed(camadas)):
        z = i * gap
        alfa = {'classe': abertura, 'fonte': min(1.0, abertura * 1.6), 'final': 1.0}[tipo]
        if alfa <= 0.01:
            continue
        cant = iso(z).transform(CANTOS)
        pos[tipo if tipo != 'fonte' else rot] = cant
        ax.add_patch(Polygon(cant, closed=True, facecolor=cor, alpha=0.05 * alfa, edgecolor='none', zorder=3 * i))
        ax.imshow(img, extent=(0, 1, 0, 1), origin='upper', transform=iso(z) + ax.transData,
                  interpolation='nearest', zorder=3 * i + 1, alpha=alfa)
        ax.add_patch(Polygon(cant, closed=True, fill=False, edgecolor=cor, lw=2.0 if tipo != 'fonte' else 1.3,
                             alpha=alfa, zorder=3 * i + 2))
        if abertura > 0.4 and texto:
            xr, yr = cant[1]
            a2 = min(1, (abertura - 0.4) / 0.4)
            ax.plot([xr + 0.03, xr + 0.12], [yr, yr], color=cor, lw=1, alpha=a2, zorder=90)
            passo = {'classe': '1', 'final': '3'}.get(tipo, '2' if rot == camadas[1][0] else '')
            xt = xr + 0.15
            if passo:
                ax.add_patch(Circle((xt + 0.045, yr), 0.045, color='#212529', alpha=a2, zorder=95))
                ax.text(xt + 0.045, yr, passo, color='white', fontsize=12, fontweight='bold', ha='center',
                        va='center', alpha=a2, zorder=96)
            xt += 0.12
            cor_txt = escurecer(cor) if tipo == 'fonte' else '#212529'
            ax.text(xt, yr + (0.03 if sub else 0), rot, fontsize=13 if tipo != 'fonte' else 12.5,
                    fontweight='bold', color=cor_txt, va='center', alpha=a2)
            if sub:
                ax.text(xt, yr - 0.055, sub, fontsize=10, color='#495057', va='center', alpha=a2)
            xl, yl = cant[3]
            if tipo == 'final':
                ax.text(xl - 0.09, yl + gap * 0.55, '=', fontsize=26, color='#868e96', ha='center', va='center', alpha=a2)
            elif tipo == 'fonte' and rot != camadas[1][0]:
                ax.text(xl - 0.09, yl + gap * 0.55, '+', fontsize=24, color='#adb5bd', ha='center', va='center', alpha=a2)
    return pos


def mapa_brasil(ax, carb, vmax, texto=True):
    v = json.load(open(os.path.join(DADOS, 'brasil_vetores.json'), encoding='utf-8'))
    x0, y1, s, h, w = GRADE
    ax.imshow(cor_carbono(carb), extent=(x0, x0 + w * s, y1 - h * s, y1), interpolation='nearest', zorder=1)

    def aneis(geom):
        if geom['type'] == 'Polygon':
            return [geom['coordinates'][0]]
        if geom['type'] == 'MultiPolygon':
            return [p[0] for p in geom['coordinates']]
        if geom['type'] == 'GeometryCollection':
            return [a for g in geom['geometries'] for a in aneis(g)]
        return []
    for f in v['biomas']['features']:
        for anel in aneis(f['geometry']):
            ax.add_patch(Polygon(anel, closed=True, fill=False, edgecolor='#343a40', lw=0.9, zorder=3))
    rotulos = {'Amazônia': (-63, -4.5), 'Cerrado': (-47.5, -12.5), 'Caatinga': (-40.5, -7.5),
               'Mata Atlântica': (-46.5, -23.8), 'Pampa': (-54.3, -31.2), 'Pantanal': (-60.4, -19.3)}
    for nome, (x, y) in (rotulos.items() if texto else []):
        ax.text(x, y, nome, fontsize=10.5, color='#212529', ha='center', va='center', fontweight='bold', zorder=6,
                path_effects=[pe.withStroke(linewidth=3, foreground='white')])
    cx, cy = (JANELA[0] + JANELA[2]) / 2, (JANELA[1] + JANELA[3]) / 2
    ax.add_patch(Rectangle((cx - 0.9, cy - 0.9), 1.8, 1.8, fill=False, edgecolor='#e03131', lw=2.2, zorder=7))
    ax.set_xlim(-74.2, -34.5)
    ax.set_ylim(-34.0, 5.5)
    ax.set_aspect('equal')
    ax.axis('off')
    return (cx + 0.9, cy)


def legenda_grupos(ax):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.text(0.0, 0.985, 'Um grupo para cada tipo de cobertura', fontsize=15, fontweight='bold', color='#212529',
            va='top')
    ax.text(0.0, 0.925, 'números = classes do MapBiomas', fontsize=9.5, color='#868e96', va='top')
    alt = 0.17
    for i, (k, (nome, desc, cor, cls)) in enumerate(GRUPOS.items()):
        y = 0.88 - i * alt
        meio = y - alt / 2
        ax.add_patch(FancyBboxPatch((0.0, y - alt + 0.01), 1.0, alt - 0.02, boxstyle='round,pad=0,rounding_size=0.015',
                                    facecolor='#f1f3f5' if i % 2 == 0 else '#fafafa', edgecolor='none'))
        ax.add_patch(FancyBboxPatch((0.025, meio - 0.035), 0.06, 0.07, boxstyle='round,pad=0,rounding_size=0.01',
                                    facecolor=cor, edgecolor='none'))
        ax.text(0.12, meio + 0.04, nome, fontsize=13, fontweight='bold', color='#212529', va='center')
        ax.text(0.12, meio + 0.002, desc, fontsize=10, color='#495057', va='center')
        ax.text(0.12, meio - 0.038, '  '.join(str(c) for c in cls), fontsize=10, color=escurecer(cor, 0.6),
                fontweight='bold', va='center', family='monospace')


def slide(camadas, carb, vmax, abertura=1.0, arq=None, dpi=150, texto=True):
    fig = plt.figure(figsize=(20, 11.25), facecolor='white')
    if not texto:
        return slide_figura(fig, camadas, carb, vmax, arq, dpi)
    fig.text(0.02, 0.955, 'Como o mapa de carbono do Brasil é montado', fontsize=26, fontweight='bold',
             color='#212529', va='center')
    fig.text(0.02, 0.91, 'Cada tipo de cobertura tem a sua estimativa de carbono. Somando as partes, temos o país.',
             fontsize=14, color='#495057', va='center')
    axm = fig.add_axes([0.005, 0.11, 0.33, 0.76])
    ponto = mapa_brasil(axm, carb, vmax)
    axs = fig.add_axes([0.33, 0.03, 0.36, 0.86])
    pos = pilha(axs, camadas, abertura)
    alvo = pos.get('classe', pos.get('final'))
    if alvo is not None:
        xl, yl = alvo[0]
        seta = ConnectionPatch(xyA=ponto, coordsA=axm.transData, xyB=(xl - 0.02, yl + 0.02), coordsB=axs.transData,
                               arrowstyle='-|>', mutation_scale=22, color='#e03131', lw=1.8,
                               connectionstyle='arc3,rad=-0.25', zorder=100)
        fig.add_artist(seta)
    fig.text(0.17, 0.115, 'Área em destaque: ' + LOCAL, fontsize=10.5, color='#e03131', ha='center')
    cax = fig.add_axes([0.03, 0.06, 0.28, 0.02])
    n = len(PAL_CORES)
    for i, c in enumerate(PAL_CORES):
        cax.add_patch(Rectangle((i + (0.25 if i else 0), 0), 1 - (0.25 if i == 0 else 0), 1, facecolor=c,
                                edgecolor='white', lw=0.8))
    for i, r in enumerate(PAL_ROT[1:12], start=1):
        cax.text(i + 1, -0.35, r, fontsize=8.5, ha='center', va='top', color='#343a40')
    cax.text(0.375, -0.35, '0', fontsize=8.5, ha='center', va='top', color='#343a40')
    cax.text(n + 0.15, 0.5, 'mais', fontsize=8.5, ha='left', va='center', color='#343a40')
    cax.set_xlim(0, n)
    cax.set_ylim(0, 1)
    cax.axis('off')
    fig.text(0.17, 0.088, 'carbono acima do solo (toneladas de carbono por hectare)', fontsize=9.5,
             color='#343a40', ha='center')
    fig.text(0.17, 0.02, 'linhas: limite dos biomas (IBGE)', fontsize=9, color='#868e96', ha='center')
    axt = fig.add_axes([0.71, 0.10, 0.28, 0.78])
    legenda_grupos(axt)
    fig.text(0.985, 0.018, 'MapBiomas Carbono · Coleção 11 · versão de teste: formações campestres provisórias',
             fontsize=8.5, color='#adb5bd', ha='right')
    if arq:
        fig.savefig(arq, dpi=dpi, facecolor='white')
        plt.close(fig)
    return fig


def slide_figura(fig, camadas, carb, vmax, arq, dpi):
    """Só a parte gráfica, sem nenhum texto e sem a seta vermelha, no mesmo lugar da prévia (16:9).
    O deck monta título, rótulos, seta, números da legenda e o painel dos grupos como texto e formas editáveis."""
    axm = fig.add_axes([0.005, 0.11, 0.33, 0.76])
    mapa_brasil(axm, carb, vmax, texto=False)
    axs = fig.add_axes([0.33, 0.03, 0.36, 0.86])
    pilha(axs, camadas, 1.0, texto=False)
    cax = fig.add_axes([0.03, 0.06, 0.28, 0.02])
    for i, c in enumerate(PAL_CORES):
        cax.add_patch(Rectangle((i + (0.25 if i else 0), 0), 1 - (0.25 if i == 0 else 0), 1, facecolor=c,
                                edgecolor='white', lw=0.8))
    cax.set_xlim(0, len(PAL_CORES))
    cax.set_ylim(0, 1)
    cax.axis('off')
    if arq:
        fig.savefig(arq, dpi=dpi, facecolor='white')
        plt.close(fig)
    return fig


def animar(camadas, carb, vmax, arq, quadros=22):
    from PIL import Image
    ease = lambda t: 0.5 - 0.5 * np.cos(np.pi * t)
    seq = [0.0] * 8 + [ease(t) for t in np.linspace(0, 1, quadros)] + [1.0] * 30
    imgs = []
    for ab in seq:
        fig = slide(camadas, carb, vmax, abertura=ab)
        fig.set_dpi(64)
        fig.canvas.draw()
        imgs.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).convert('P', palette=Image.ADAPTIVE))
        plt.close(fig)
    imgs[0].save(arq, save_all=True, append_images=imgs[1:], duration=80, loop=0)


if __name__ == '__main__':
    carb = brasil_carbono(refazer='--brasil' in sys.argv)
    vmax = float(np.ceil(np.nanpercentile(carb, 98) / 10) * 10)
    print('Brasil: média %.1f, p98 %.1f t C/ha' % (np.nanmean(carb), np.nanpercentile(carb, 98)))
    camadas = dados_janela(vmax)
    base = os.path.join(FIG, f'slide_integracao_{ANO}')
    slide(camadas, carb, vmax, arq=base + '.png')
    print('salvo', base + '.png')
    slide(camadas, carb, vmax, arq=base + '_figura.png', texto=False)   # para o deck: sem texto
    print('salvo', base + '_figura.png')
    if '--gif' in sys.argv:
        animar(camadas, carb, vmax, base + '.gif')
        print('salvo', base + '.gif')
