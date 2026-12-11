"""v2 (pedido do usuário: sem agricultura, que não tem buraco a preencher). Slide dos filtros pós-integração, explicado por figuras: _ft01 (no tempo) e _ft02 (no espaço, proposta).

Esquemas desenhados (não lê o GEE), na paleta oficial do carbono. Saídas em ../figuras/:
  slide_filtros.png   estático (slide e ATBD)
  slide_filtros.gif   as setas de herança e as janelas aparecendo em sequência (só apresentação)
Uso: py integ_09_slide_filtros.py [--gif]
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, '..', 'figuras')

PAL_CORES = ['#D9D9D4', '#FFF5B8', '#F3DF7E', '#D6D27A', '#B2C47F', '#98B98D', '#7FA99B', '#5F9590',
             '#40807F', '#2C6A70', '#2C5A63', '#2F444A', '#3B332E']
PAL_LIM = [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]
GRUPO = {'F': ('Formação florestal', '#1f7a3a'), 'P': ('Pastagem', '#c9b23a'), 'A': ('Agricultura', '#d6457a')}
CINZA, VERM, AZUL = '#868e96', '#e03131', '#1c7ed6'


def cor(v):
    if v is None:
        return 'white'
    if v <= 0:
        return PAL_CORES[0]
    return PAL_CORES[int(np.searchsorted(PAL_LIM, v, side='left')) + 1]


def txt_cor(v):
    return 'white' if v is not None and v > 10 else '#212529'


def fmt(v):
    return f'{v:.0f}' if v >= 10 else f'{v:.1f}'.replace('.', ',')


# ------------------------------------------------------------------ _ft01

ANOS = list(range(2013, 2026))
#          grupo, valor na base (None = sem dado)
PIXEL = [('F', 120), ('F', 118), ('F', None), ('F', 121), ('F', None), ('P', None), ('P', 3.1), ('P', 3.0),
         ('P', None), ('P', 2.9), ('P', 3.2), ('P', 3.3), ('P', None)]
# (ano preenchido, ano de onde herda)
HERANCA = [(2015, 2014), (2017, 2016), (2018, 2019), (2021, 2020), (2025, 2024)]
BLOQUEIO = (2018, 2016)          # floresta → pastagem: não herda


def painel_tempo(ax, t=1.0):
    ax.set_xlim(-1.6, 13.3)
    ax.set_ylim(-3.8, 4.3)
    ax.set_aspect('equal')
    ax.axis('off')
    yA, yD = 1.2, -1.4
    ax.text(-0.35, yA + 0.45, 'antes', fontsize=12, color=CINZA, ha='right', va='center', fontweight='bold')
    ax.text(-0.35, yD + 0.45, 'depois', fontsize=12, color='#212529', ha='right', va='center', fontweight='bold')
    val = dict(zip(ANOS, [v for _, v in PIXEL]))
    herdado = {a: val[b] for a, b in HERANCA}
    n_set = len(HERANCA)
    for i, (y, (g, v)) in enumerate(zip(ANOS, PIXEL)):
        ax.text(i + 0.45, yA + 1.25, str(y)[2:] if i else str(y), fontsize=10.5, color=CINZA, ha='center')
        # antes
        ax.add_patch(Rectangle((i, yA), 0.9, 0.9, facecolor=cor(v), edgecolor=GRUPO[g][1], lw=2.2,
                               hatch=None if v is not None else '////'))
        ax.text(i + 0.45, yA + 0.45, fmt(v) if v is not None else '?', fontsize=11 if v is not None else 15,
                ha='center', va='center', color=txt_cor(v) if v is not None else CINZA, fontweight='bold')
        # depois
        k = [a for a, _ in HERANCA].index(y) if y in herdado else -1
        mostra = k >= 0 and t * n_set >= k + 0.999
        vv = v if v is not None else (herdado[y] if mostra else None)
        ax.add_patch(Rectangle((i, yD), 0.9, 0.9, facecolor=cor(vv), edgecolor=GRUPO[g][1], lw=2.2,
                               ls='-' if v is not None else (0, (2, 1.5)), hatch=None if vv is not None else '////'))
        ax.text(i + 0.45, yD + 0.45, fmt(vv) if vv is not None else '?', fontsize=11 if vv is not None else 15,
                ha='center', va='center', color=txt_cor(vv) if vv is not None else CINZA, fontweight='bold')
    # setas de herança (do "antes" de origem para o "depois" do ano preenchido)
    for k, (a, b) in enumerate(HERANCA):
        f = min(1, max(0, t * n_set - k))
        if f <= 0:
            continue
        ia, ib = ANOS.index(a), ANOS.index(b)
        cor_s = AZUL if b > a else '#2b8a3e'
        ax.add_patch(FancyArrowPatch((ib + 0.45, yA - 0.05), (ia + 0.45, yD + 0.95), arrowstyle='-|>',
                                     mutation_scale=16, color=cor_s, lw=2, alpha=f,
                                     connectionstyle='arc3,rad=0.0'))
    # bloqueio floresta → pastagem
    if t >= 0.5:
        ia, ib = ANOS.index(BLOQUEIO[0]), ANOS.index(BLOQUEIO[1])
        ax.add_patch(FancyArrowPatch((ib + 0.45, yA - 0.05), (ia + 0.2, yD + 0.95), arrowstyle='-|>',
                                     mutation_scale=14, color=VERM, lw=1.8, ls=(0, (3, 2)), alpha=0.9))
        xm, ym = (ib + 0.45 + ia + 0.2) / 2, (yA - 0.05 + yD + 0.95) / 2
        ax.text(xm - 0.05, ym, '✕', fontsize=22, color=VERM, ha='center', va='center', fontweight='bold')
        ax.text(ia + 0.45, yD - 1.35, 'virou pastagem: não herda o carbono da floresta', fontsize=11.5, color=VERM,
                ha='center', va='center', fontweight='bold')
    # faixa do grupo
    trechos = [('F', 0, 4), ('P', 5, 12)]
    for g, a, b in trechos:
        ax.plot([a + 0.05, b + 0.85], [yD - 0.35, yD - 0.35], color=GRUPO[g][1], lw=5, solid_capstyle='butt')
        ax.text((a + b + 0.9) / 2, yD - 0.7, GRUPO[g][0], fontsize=11, color=GRUPO[g][1], ha='center',
                va='center', fontweight='bold')
    # legenda das setas
    ax.add_patch(FancyArrowPatch((0.0, -3.3), (0.6, -3.3), arrowstyle='-|>', mutation_scale=14, color='#2b8a3e', lw=2))
    ax.text(0.75, -3.3, 'herda do ano anterior mais próximo', fontsize=11, va='center', color='#343a40')
    ax.add_patch(FancyArrowPatch((7.0, -3.3), (7.6, -3.3), arrowstyle='-|>', mutation_scale=14, color=AZUL, lw=2))
    ax.text(7.75, -3.3, 'se não houver, do seguinte', fontsize=11, va='center', color='#343a40')


# ------------------------------------------------------------------ _ft02

N = 9
rng = np.random.default_rng(3)
CLASSE = np.full((N, N), 'P', dtype=object)
CLASSE[:, :4] = 'F'
CLASSE[0:3, 4:6] = 'F'
CLASSE[6:9, 4] = 'F'
VAL = np.where(CLASSE == 'F', rng.normal(95, 12, (N, N)), rng.normal(3, 0.4, (N, N)))
SEM = np.zeros((N, N), bool)
c0 = N // 2
SEM[c0, c0] = True
CLASSE[c0, c0] = 'F'
for (r, c) in [(3, 3), (4, 3), (5, 3), (3, 4), (5, 4)]:  # mancha sem dado em volta (floresta sem valor)
    CLASSE[r, c] = 'F'
    SEM[r, c] = True


def painel_espaco(ax, t=1.0):
    ax.set_xlim(-0.6, 15.6)
    ax.set_ylim(-3.4, 10.3)
    ax.set_aspect('equal')
    ax.axis('off')
    ox, oy = 0.0, 0.0
    r3 = t >= 0.2
    r5 = t >= 0.55
    fim = t >= 0.9
    viz5 = [(r, c) for r in range(c0 - 2, c0 + 3) for c in range(c0 - 2, c0 + 3)
            if (r, c) != (c0, c0) and CLASSE[r, c] == 'F' and not SEM[r, c]]
    med = float(np.median([VAL[r, c] for r, c in viz5]))
    for r in range(N):
        for c in range(N):
            x, y = ox + c, oy + (N - 1 - r)
            cl = CLASSE[r, c]
            dentro5 = abs(r - c0) <= 2 and abs(c - c0) <= 2
            apaga = r5 and dentro5 and cl != 'F'
            if (r, c) == (c0, c0):
                v = med if fim else None
            else:
                v = None if SEM[r, c] else VAL[r, c]
            ax.add_patch(Rectangle((x, y), 0.92, 0.92, facecolor=cor(v), edgecolor=GRUPO[cl][1], lw=1.8,
                                   alpha=0.25 if apaga else 1, hatch='////' if v is None else None))
            if (r, c) == (c0, c0):
                ax.text(x + 0.46, y + 0.46, fmt(med) if fim else '?', fontsize=12 if fim else 16, ha='center',
                        va='center', fontweight='bold', color=txt_cor(med) if fim else '#212529')
                if fim:
                    ax.add_patch(Rectangle((x - 0.06, y - 0.06), 1.04, 1.04, fill=False, edgecolor=VERM, lw=2.4))
            elif r5 and (r, c) in viz5:
                ax.add_patch(Rectangle((x + 0.06, y + 0.06), 0.8, 0.8, fill=False, edgecolor='white', lw=1.8))
    if r3:
        ax.add_patch(Rectangle((ox + c0 - 1 - 0.08, oy + c0 - 1 - 0.08), 3.08, 3.08, fill=False, edgecolor='#212529',
                               lw=2, ls=(0, (3, 2))))
    if r5:
        ax.add_patch(Rectangle((ox + c0 - 2 - 0.12, oy + c0 - 2 - 0.12), 5.16, 5.16, fill=False, edgecolor='#212529',
                               lw=2.6))
    # texto dos passos
    xt = N + 0.6
    passos = [(r3, '3 × 3', 'nenhum vizinho da\nmesma classe com valor', CINZA),
              (r5, '5 × 5', f'{len(viz5)} vizinhos de floresta\ncom valor (os pastos não contam)', '#212529'),
              (fim, '=', f'mediana deles:\n{fmt(med)} t C/ha', VERM)]
    for i, (vis, a, b, cc) in enumerate(passos):
        if not vis:
            continue
        y = 7.3 - i * 2.6
        ax.text(xt, y, a, fontsize=17, fontweight='bold', color=cc, va='center')
        ax.text(xt, y - 0.95, b, fontsize=11.5, color='#343a40', va='top', linespacing=1.3)
    ax.text(N / 2, -0.75, 'a janela cresce de 3 × 3 até 33 × 33 pixels (≈ 1 km)', fontsize=11, color='#495057', ha='center')
    for i, (g, (nome, cc)) in enumerate([('F', GRUPO['F']), ('P', GRUPO['P'])]):
        ax.add_patch(Rectangle((0.3 + i * 4.6, -2.1), 0.5, 0.5, facecolor='white', edgecolor=cc, lw=2))
        ax.text(0.95 + i * 4.6, -1.85, nome, fontsize=11, color=cc, va='center', fontweight='bold')
    ax.add_patch(Rectangle((0.3, -3.1), 0.5, 0.5, facecolor='white', edgecolor=CINZA, lw=1.4, hatch='////'))
    ax.text(0.95, -2.85, 'sem dado', fontsize=11, color='#343a40', va='center')


# ------------------------------------------------------------------ slide

def legenda(fig):
    cax = fig.add_axes([0.06, 0.05, 0.38, 0.022])
    n = len(PAL_CORES)
    for i, c in enumerate(PAL_CORES):
        cax.add_patch(Rectangle((i + (0.25 if i else 0), 0), 1 - (0.25 if i == 0 else 0), 1, facecolor=c,
                                edgecolor='white', lw=0.8))
    rot = ['0,25', '0,5', '0,75', '1', '2', '5', '10', '25', '50', '100', '150']
    for i, r in enumerate(rot, start=1):
        cax.text(i + 1, -0.35, r, fontsize=9, ha='center', va='top', color='#343a40')
    cax.text(0.375, -0.35, '0', fontsize=9, ha='center', va='top', color='#343a40')
    cax.text(n + 0.15, 0.5, 'mais', fontsize=9, ha='left', va='center', color='#343a40')
    cax.set_xlim(0, n)
    cax.set_ylim(0, 1)
    cax.axis('off')
    fig.text(0.25, 0.085, 'carbono acima do solo (t C/ha)', fontsize=10, color='#343a40', ha='center')


def slide(t=1.0, arq=None, dpi=150):
    fig = plt.figure(figsize=(20, 11.25), facecolor='white')
    fig.text(0.02, 0.955, 'Como os vazios do mapa são preenchidos', fontsize=26, fontweight='bold', color='#212529',
             va='center')
    fig.text(0.02, 0.91, 'Alguns pixels ficam sem valor por falta de observação de satélite nos métodos e fontes '
             'que cada grupo escolheu.', fontsize=14, color='#212529', va='center')
    fig.text(0.02, 0.875, 'Só preenchemos pixels sem valor, sempre com dados da mesma classe, '
             'em dois passos, nesta ordem. Nenhum valor existente é alterado.', fontsize=12.5, color='#495057',
             va='center')
    ax1 = fig.add_axes([0.015, 0.12, 0.5, 0.66])
    painel_tempo(ax1, min(1, t * 1.6))
    fig.add_artist(plt.Line2D([0.535, 0.535], [0.14, 0.74], color='#dee2e6', lw=1.5))
    ax2 = fig.add_axes([0.56, 0.10, 0.43, 0.64])
    painel_espaco(ax2, max(0, t * 1.6 - 0.6))
    # ordem dos filtros: 1 → 2, títulos dos dois painéis na mesma linha
    TEAL = '#2C6A70'
    for x, n, tit, sub in ((0.02, '1', 'Filtro temporal (_ft01)',
                            'mesmo pixel e mesma classe em outro ano:\nprimeiro o passado, depois o futuro'),
                           (0.575, '2', 'Filtro espacial (_ft02)',
                            'o que continuou vazio recebe a mediana dos vizinhos\nda mesma classe, numa janela de 3 × 3 até 33 × 33 pixels (≈ 1 km)')):
        fig.text(x + 0.012, 0.81, n, fontsize=20, fontweight='bold', color='white', ha='center', va='center',
                 bbox=dict(boxstyle='circle,pad=0.35', facecolor=TEAL, edgecolor='none'))
        fig.text(x + 0.034, 0.81, tit, fontsize=20, fontweight='bold', color='#212529', va='center')
        fig.text(x + 0.034, 0.765, sub, fontsize=12.5, color='#495057', va='center', linespacing=1.35)
    fig.add_artist(FancyArrowPatch((0.40, 0.81), (0.555, 0.81), transform=fig.transFigure, arrowstyle='-|>',
                                   mutation_scale=30, color=TEAL, lw=3.5))
    fig.text(0.4775, 0.835, 'depois', fontsize=12, color=TEAL, ha='center', va='center', fontweight='bold')
    legenda(fig)
    fig.text(0.985, 0.018, 'MapBiomas Carbono · filtros aplicados nesta ordem: 1 temporal → 2 espacial',
             fontsize=8.5, color='#adb5bd', ha='right')
    if arq:
        fig.savefig(arq, dpi=dpi, facecolor='white')
        plt.close(fig)
    return fig


def animar(arq, quadros=40):
    from PIL import Image
    seq = [0.0] * 4 + list(np.linspace(0, 1, quadros)) + [1.0] * 30
    imgs = []
    for t in seq:
        fig = slide(t)
        fig.set_dpi(64)
        fig.canvas.draw()
        imgs.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).convert('P', palette=Image.ADAPTIVE))
        plt.close(fig)
    imgs[0].save(arq, save_all=True, append_images=imgs[1:], duration=110, loop=0)


if __name__ == '__main__':
    base = os.path.join(FIG, 'slide_filtros_v3')
    if os.path.exists(base + '.png'):
        sys.exit('já existe ' + base + '.png (não sobrescrevo)')
    slide(arq=base + '.png')
    print('salvo', base + '.png')
    if '--gif' in sys.argv:
        animar(base + '.gif')
        print('salvo', base + '.gif')
