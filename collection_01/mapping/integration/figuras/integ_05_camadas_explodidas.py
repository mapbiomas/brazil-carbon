"""Vista explodida da integração: o mapa integrado se abre em camadas empilhadas em perspectiva, uma por fonte.

Lê tudo em memória (computePixels), não salva nada no GEE. Gera, para cada janela:
  ../figuras/camadas_<janela>_<ano>.png   figura estática (slide e ATBD)
  ../figuras/camadas_<janela>_<ano>.gif   animação: o mapa integrado se desfaz nas camadas e volta
Ordem, de cima para baixo: classe da Col. 11 (a regra) → uma camada por fonte (só onde a regra a escolhe) → integrado.
As herbáceas usam o Jong (CD) v4 como substituto até a v5 existir.
"""
import os, sys
import numpy as np
import ee
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.transforms import Affine2D
from matplotlib.patches import Polygon

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_04_figuras_algebra as F
I1 = F.I1

PASSO = 2            # 1 de cada 2 pixels (figura mais leve)
INCL = 0.42          # achatamento vertical da perspectiva
CANTOS = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])


def iso(z):
    return Affine2D().rotate_deg(45).scale(1, INCL).translate(0, z)


def baixar_camadas(bb, ano, fontes):
    agb, fon = I1.montar_ano(ano, herb_teste=True)
    k = I1.COL11.select(f'classification_{ano}').rename('classe')
    a = F.baixar(ee.Image.cat(k.unmask(0).toFloat(), agb.rename('agb').unmask(F.ND), fon.rename('fonte').toFloat()), bb)
    a = {n: v[::PASSO, ::PASSO] for n, v in a.items()}
    cls = np.nan_to_num(a['classe']).astype(int)
    fonte = np.nan_to_num(a['fonte']).astype(int)
    vmax = float(np.nanpercentile(a['agb'], 98)) or 1
    cm = plt.get_cmap('YlGn')

    def rgba_agb(m):
        out = cm(np.clip(np.nan_to_num(a['agb']) / vmax, 0, 1))
        out[..., 3] = m.astype(float)
        return out

    rgb_cls = np.zeros(cls.shape + (4,))
    for c, cor in F.COR_CLASSE.items():
        rgb_cls[cls == c] = matplotlib.colors.to_rgba(cor)
    camadas = [('Classe Col. 11 (' + str(ano) + ')', 'a regra: qual tema é cada pixel', '#495057', rgb_cls, 'classe')]
    for cod in fontes:
        m = fonte == cod
        if m.mean() < 0.005:
            continue
        cor, rot = F.COR_FONTE[cod]
        v = np.where(m, a['agb'], np.nan)
        val = np.nanmean(v)
        # cada camada com a rampa da cor da própria fonte, normalizada no p98 dela (senão 2 t C/ha some)
        c = np.array(matplotlib.colors.to_rgb(cor))
        rampa = matplotlib.colors.LinearSegmentedColormap.from_list('r', [c * 0.25 + 0.75, c, c * 0.45])
        p98 = float(np.nanpercentile(v, 98)) if np.isfinite(val) and val > 0 else 1.0
        img = rampa(np.clip(np.nan_to_num(v) / (p98 or 1), 0, 1))
        img[..., 3] = m.astype(float)
        camadas.append((rot, f'{m.mean():.0%} dos pixels · média {val:.1f} t C/ha', cor, img, 'fonte'))
    camadas.append(('Integrado', f'média {np.nanmean(a["agb"]):.1f} t C/ha', '#212529',
                    rgba_agb(~np.isnan(a['agb'])), 'final'))
    return camadas, vmax


def desenhar(camadas, vmax, titulo, abertura=1.0, alfa_classe=1.0, arq=None, nota=True):
    n = len(camadas)
    gap = 0.03 + 0.6 * abertura
    fig = plt.figure(figsize=(9, 12.5), facecolor='white')
    ax = fig.add_axes([0, 0.03, 1, 0.9])
    ax.set_xlim(-0.95, 2.05)
    topo = (n - 1) * 0.63 + 2 * INCL * 0.707 + 0.12
    ax.set_ylim(-0.15, topo)
    ax.axis('off')
    for i, (rot, sub, cor, img, tipo) in enumerate(reversed(camadas)):   # de baixo para cima
        z = i * gap
        t = iso(z) + ax.transData
        # fechado, só o integrado aparece; ao abrir, as camadas das fontes surgem de dentro dele
        alfa = {'classe': alfa_classe, 'fonte': min(1.0, abertura * 1.6), 'final': 1.0}[tipo]
        if alfa <= 0.01:
            continue
        cant = iso(z).transform(CANTOS)
        ax.add_patch(Polygon(cant, closed=True, facecolor=cor, alpha=0.06 * alfa, edgecolor='none', zorder=2 * i))
        im = ax.imshow(img, extent=(0, 1, 0, 1), origin='upper', transform=t, interpolation='nearest',
                       zorder=2 * i + 1, alpha=alfa)
        ax.add_patch(Polygon(cant, closed=True, fill=False, edgecolor=cor, linewidth=1.6 if tipo != 'fonte' else 1.2,
                             alpha=alfa, zorder=2 * i + 1.5))
        if abertura > 0.35:
            xr, yr = cant[1]
            ax.plot([xr + 0.02, xr + 0.16], [yr, yr], color=cor, lw=0.8, alpha=alfa, zorder=50)
            ax.text(xr + 0.19, yr + 0.035, rot, fontsize=12, fontweight='bold', color=cor, va='center', alpha=alfa)
            ax.text(xr + 0.19, yr - 0.045, sub, fontsize=9, color='#495057', va='center', alpha=alfa)
            xl, yl = cant[3]
            sinal = '=' if tipo == 'final' else ('+' if tipo == 'fonte' else '')
            primeira_fonte = (tipo == 'fonte' and camadas[1][0] == rot)
            if sinal and not primeira_fonte:
                ax.text(xl - 0.12, yl + gap / 2, sinal, fontsize=22, color='#868e96', ha='center', va='center',
                        alpha=min(1, abertura * 1.5))
    ax.text(0.5, topo - 0.02, titulo, fontsize=15, fontweight='bold', ha='center', va='top', color='#212529',
            transform=ax.transData)
    sm = plt.cm.ScalarMappable(cmap='YlGn', norm=plt.Normalize(0, vmax))
    cax = fig.add_axes([0.08, 0.035, 0.3, 0.012])
    cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
    cb.set_label('carbono acima do solo (t C/ha)', fontsize=9)
    if nota:
        fig.text(0.98, 0.02, 'Cada camada na cor da sua fonte (escala própria); o integrado na escala comum.\n'
                 'Herbáceas: Jong (CD) v4 como substituto até a v5', ha='right', fontsize=8, color='#868e96')
    if arq:
        fig.savefig(arq, dpi=150, facecolor='white')
        plt.close(fig)
    return fig


def animar(camadas, vmax, titulo, arq, quadros=24):
    from PIL import Image
    ease = lambda t: 0.5 - 0.5 * np.cos(np.pi * t)
    seq = ([0.0] * 6 + [ease(t) for t in np.linspace(0, 1, quadros)] + [1.0] * 14
           + [ease(t) for t in np.linspace(1, 0, quadros)])
    imgs = []
    for ab in seq:
        fig = desenhar(camadas, vmax, titulo, abertura=ab, alfa_classe=ab)
        fig.set_dpi(70)
        fig.canvas.draw()
        imgs.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).convert('P', palette=Image.ADAPTIVE))
        plt.close(fig)
    imgs[0].save(arq, save_all=True, append_images=imgs[1:], duration=70, loop=0)


JANELAS = [
    ('borda_bap', 'Borda da BAP, Cerrado (MT)', [-54.8, -15.0, -54.6, -14.8], [2, 10, 20, 30, 40, 90]),
    ('campos_gerais', 'Campos Gerais, Mata Atlântica (PR)', [-50.15, -25.25, -49.95, -25.05], [4, 21, 30, 40, 90]),
    ('novo_progresso', 'Novo Progresso, Amazônia (PA)', [-55.45, -7.15, -55.25, -6.95], [1, 20, 30, 40, 90]),
]

if __name__ == '__main__':
    ANO = 2020
    so = sys.argv[1:]
    for chave, titulo, bb, fontes in JANELAS:
        if so and chave not in so:
            continue
        camadas, vmax = baixar_camadas(bb, ANO, fontes)
        base = os.path.join(F.SAIDA, f'camadas_{chave}_{ANO}')
        desenhar(camadas, vmax, titulo, arq=base + '.png')
        print('salvo', base + '.png')
        animar(camadas, vmax, titulo, base + '.gif')
        print('salvo', base + '.gif')
