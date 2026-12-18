#!/usr/bin/env python
"""5R_graficos_carbono.py

Graficos do estoque de carbono calculado pelo 5Q (local, so pandas + matplotlib, sem GEE).
Le a pasta de uma rodada do 5Q:
  regressao/saidas/cenarios_ifn/<BIOMA>/carbono_areas/<versao>_<sel>_<pref>_<rec>/
    _carbono_bioma.csv, _carbono_macro.csv, _carbono_bacias.csv
e grava PNGs em <rodada>/graficos/:
  01_estoque_bioma_grupos.png    barras empilhadas: Tg C por grupo e ano + total no topo
  02_densidade_bioma_grupos.png  linhas: carbono medio (Mg C/ha) por grupo e no total
  03_area_bioma_grupos.png       linhas: area com carbono (Mha) por grupo
  04_estoque_macros.png          linhas: Tg C por macro-regiao (total)
  05_macros_grupos.png           4 paineis (1 por macro): Tg C por grupo
  06_variacao_macros.png         linhas: variacao do estoque em % do ano inicial, por macro
  07_densidade_bacias.png        mapa de calor bacia x ano: carbono medio (Mg C/ha), bacias
                                 ordenadas por macro e pela media
Linha tracejada em 2017 = troca de modelo c1 -> c2 (degrau possivel, nao e mudanca real).
Ano com bacias faltando (completo = 0) sai com marcador vazio / hachura.

Uso (de Florestas/regressao/posprocesamento/):
  python 5R_graficos_carbono.py      # ENTER = rodada mais recente
"""
from __future__ import annotations

import glob
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

_REG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # Florestas/regressao
BASE = os.path.join(_REG, 'saidas', 'cenarios_ifn')

# Cores categoricas em ordem fixa (paleta de referencia do skill dataviz, validada:
# CVD dE >= 11.8; contraste < 3:1 nas claras -> rotulos diretos nas linhas).
CAT = ['#257de0', '#f47230', '#00b894', '#f2a600']
GRUPOS = ['floresta', 'savana', 'arbustiva']
COR_G = dict(zip(GRUPOS, CAT))
COR_TOTAL = '#191919'
TXT, TXT2, GRADE = '#191919', '#666666', '#e6e6e6'
ANO_C2 = 2017
DPI = 150

plt.rcParams.update({
    'font.size': 10, 'axes.edgecolor': TXT2, 'axes.labelcolor': TXT2, 'xtick.color': TXT2,
    'ytick.color': TXT2, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRADE, 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.titlecolor': TXT,
    'legend.frameon': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white',
})


def perg(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or padrao


def marca_c2(ax, anos):
    if min(anos) < ANO_C2 <= max(anos):
        ax.axvline(ANO_C2 - 0.5, color=TXT2, lw=1, ls='--', zorder=0)
        ax.text(ANO_C2 - 0.4, 1, 'c1 | c2', transform=ax.get_xaxis_transform(), color=TXT2,
                fontsize=8, va='top', ha='left')


def eixo_anos(ax, anos):
    ax.set_xticks(anos)
    ax.set_xticklabels([str(a) for a in anos], rotation=45)
    ax.set_xlim(min(anos) - 0.6, max(anos) + 0.6)


def linha(ax, x, y, cor, rotulo, completo=None, lw=2, rot_dir=True):
    """Linha 2 px + marcadores; marcador vazio no ano incompleto; rotulo no fim da linha."""
    ax.plot(x, y, color=cor, lw=lw, zorder=3, label=rotulo)
    cheio = [True] * len(x) if completo is None else list(completo)
    xs = list(x)
    ys = list(y)
    ax.scatter([a for a, c in zip(xs, cheio) if c], [v for v, c in zip(ys, cheio) if c],
               s=28, color=cor, zorder=4, edgecolor='white', linewidth=1)
    ax.scatter([a for a, c in zip(xs, cheio) if not c], [v for v, c in zip(ys, cheio) if not c],
               s=28, facecolor='white', edgecolor=cor, linewidth=1.5, zorder=4)
    if rot_dir and xs:
        ax.annotate(rotulo, (xs[-1], ys[-1]), xytext=(6, 0), textcoords='offset points',
                    va='center', fontsize=9, color=TXT)


def salvar(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    print(f'  {os.path.basename(path)}')


# ---------------------------------------------------------------------------
def g01_estoque(bio, anos, out, titulo):
    fig, ax = plt.subplots(figsize=(10, 5))
    base = pd.Series(0.0, index=anos)
    for g in GRUPOS:
        v = bio[bio.grupo == g].set_index('ano')['c_Tg'].reindex(anos).fillna(0)
        ax.bar(anos, v, bottom=base, color=COR_G[g], width=0.7, label=g,
               edgecolor='white', linewidth=1)
        base += v
    tot = bio[bio.grupo == 'total'].set_index('ano').reindex(anos)
    for a in anos:
        inc = tot.loc[a, 'completo'] == 0
        ax.text(a, base[a], f'{tot.loc[a, "c_Tg"]:.0f}' + ('*' if inc else ''), ha='center',
                va='bottom', fontsize=8, color=TXT)
    marca_c2(ax, anos)
    eixo_anos(ax, anos)
    ax.set_ylabel('estoque de carbono (Tg C)')
    ax.set_title(f'Estoque de carbono da vegetacao por grupo - {titulo}')
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    if (tot['completo'] == 0).any():
        ax.text(0, -0.2, '* ano com bacias faltando', transform=ax.transAxes, fontsize=8, color=TXT2)
    salvar(fig, os.path.join(out, '01_estoque_bioma_grupos.png'))


def g_linhas_grupos(bio, anos, out, col, ylabel, titulo, nome, fator=1.0, total=True):
    fig, ax = plt.subplots(figsize=(10, 5))
    for g in GRUPOS + (['total'] if total else []):
        d = bio[bio.grupo == g].set_index('ano').reindex(anos)
        linha(ax, anos, d[col] * fator, COR_TOTAL if g == 'total' else COR_G[g], g,
              completo=d['completo'] == 1, lw=2.5 if g == 'total' else 2)
    marca_c2(ax, anos)
    eixo_anos(ax, anos)
    ax.set_xlim(min(anos) - 0.6, max(anos) + 1.8)
    ax.set_ylim(bottom=0)
    ax.set_ylabel(ylabel)
    ax.set_title(titulo)
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    salvar(fig, os.path.join(out, nome))


def g04_macros(mac, anos, out, titulo):
    fig, ax = plt.subplots(figsize=(10, 5))
    macros = sorted(mac.macro.unique())
    for i, m in enumerate(macros):
        d = mac[(mac.macro == m) & (mac.grupo == 'total')].set_index('ano').reindex(anos)
        linha(ax, anos, d['c_Tg'], CAT[i % len(CAT)], f'macro {m}')
    marca_c2(ax, anos)
    eixo_anos(ax, anos)
    ax.set_xlim(min(anos) - 0.6, max(anos) + 2.2)
    ax.set_ylim(bottom=0)
    ax.set_ylabel('estoque de carbono (Tg C)')
    ax.set_title(f'Estoque de carbono por macro-regiao - {titulo}')
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    salvar(fig, os.path.join(out, '04_estoque_macros.png'))


def g05_macros_grupos(mac, anos, out, titulo):
    macros = sorted(mac.macro.unique())
    n = len(macros)
    nc = 2 if n > 1 else 1
    nl = (n + nc - 1) // nc
    fig, axs = plt.subplots(nl, nc, figsize=(12, 3.6 * nl), sharex=True, squeeze=False)
    ymax = mac[mac.grupo.isin(GRUPOS)]['c_Tg'].max() * 1.1
    for ax, m in zip(axs.flat, macros):
        for g in GRUPOS:
            d = mac[(mac.macro == m) & (mac.grupo == g)].set_index('ano').reindex(anos)
            linha(ax, anos, d['c_Tg'], COR_G[g], g, rot_dir=False)
        marca_c2(ax, anos)
        eixo_anos(ax, anos)
        ax.set_ylim(0, ymax)
        ax.set_title(f'macro {m}')
        ax.set_ylabel('Tg C')
    for ax in list(axs.flat)[n:]:
        ax.set_visible(False)
    h, lb = axs.flat[0].get_legend_handles_labels()
    fig.legend(h, lb, loc='upper center', ncol=len(GRUPOS), bbox_to_anchor=(0.5, 1.0))
    fig.suptitle(f'Estoque de carbono por grupo em cada macro-regiao (mesma escala) - {titulo}',
                 y=1.04, fontweight='bold', color=TXT)
    salvar(fig, os.path.join(out, '05_macros_grupos.png'))


def g06_variacao(mac, bio, anos, out, titulo):
    fig, ax = plt.subplots(figsize=(10, 5))
    a0 = anos[0]
    macros = sorted(mac.macro.unique())
    for i, m in enumerate(macros):
        d = mac[(mac.macro == m) & (mac.grupo == 'total')].set_index('ano').reindex(anos)['c_Tg']
        linha(ax, anos, (d / d[a0] - 1) * 100, CAT[i % len(CAT)], f'macro {m}')
    d = bio[bio.grupo == 'total'].set_index('ano').reindex(anos)['c_Tg']
    linha(ax, anos, (d / d[a0] - 1) * 100, COR_TOTAL, 'bioma', lw=2.5)
    ax.axhline(0, color=TXT2, lw=1)
    marca_c2(ax, anos)
    eixo_anos(ax, anos)
    ax.set_xlim(min(anos) - 0.6, max(anos) + 2.2)
    ax.set_ylabel(f'variacao do estoque em relacao a {a0} (%)')
    ax.set_title(f'Variacao do estoque de carbono por macro-regiao - {titulo}')
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    salvar(fig, os.path.join(out, '06_variacao_macros.png'))


def g07_heat_bacias(bac, anos, out, titulo):
    d = bac[bac.grupo == 'total'].copy()
    d['bacia'] = d['bacia'].astype(str)
    piv = d.pivot_table(index='bacia', columns='ano', values='c_medio_Mg_ha').reindex(columns=anos)
    macro = d.groupby('bacia')['macro'].first()
    ordem = (pd.DataFrame({'macro': macro, 'm': piv.mean(axis=1)})
             .sort_values(['macro', 'm'], ascending=[True, False]).index)
    piv = piv.loc[ordem]
    fig, ax = plt.subplots(figsize=(10, max(6, 0.22 * len(piv) + 1.5)))
    im = ax.imshow(piv.values, aspect='auto', cmap='Blues', vmin=0)
    ax.set_xticks(range(len(anos)))
    ax.set_xticklabels([str(a) for a in anos], rotation=45)
    ax.set_yticks(range(len(piv)))
    ax.set_yticklabels([f'{b} ({macro[b]})' for b in piv.index], fontsize=7)
    ax.grid(False)
    if ANO_C2 in anos and anos[0] < ANO_C2:
        ax.axvline(anos.index(ANO_C2) - 0.5, color=TXT, lw=1, ls='--')
    # separador entre macros
    ms = [macro[b] for b in piv.index]
    for i in range(1, len(ms)):
        if ms[i] != ms[i - 1]:
            ax.axhline(i - 0.5, color='white', lw=2)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.set_label('carbono medio (Mg C/ha)', color=TXT2)
    ax.set_title(f'Carbono medio por bacia e ano (bacia (macro)) - {titulo}')
    salvar(fig, os.path.join(out, '07_densidade_bacias.png'))


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    raiz = os.path.join(BASE, bioma_u, 'carbono_areas')
    rods = sorted((p for p in glob.glob(os.path.join(raiz, '*'))
                   if os.path.exists(os.path.join(p, '_carbono_bioma.csv'))), key=os.path.getmtime)
    if not rods:
        sys.exit(f'[erro] nenhuma rodada do 5Q em {raiz}')
    nomes = [os.path.basename(p) for p in rods]
    print('rodadas do 5Q:', ', '.join(nomes))
    rod = perg('rodada', nomes[-1])
    if rod not in nomes:
        sys.exit(f'[erro] rodada {rod} inexistente')
    pasta = os.path.join(raiz, rod)
    out = os.path.join(pasta, 'graficos')
    os.makedirs(out, exist_ok=True)

    bio = pd.read_csv(os.path.join(pasta, '_carbono_bioma.csv'))
    mac = pd.read_csv(os.path.join(pasta, '_carbono_macro.csv'))
    bac = pd.read_csv(os.path.join(pasta, '_carbono_bacias.csv'))
    anos = sorted(bio.ano.unique().tolist())
    titulo = f'{bioma_u.capitalize()} ({rod})'
    print(f'{len(anos)} anos ({anos[0]}-{anos[-1]}), {mac.macro.nunique()} macros, '
          f'{bac.bacia.nunique()} bacias -> {out}')

    g01_estoque(bio, anos, out, titulo)
    g_linhas_grupos(bio, anos, out, 'c_medio_Mg_ha', 'carbono medio (Mg C/ha)',
                    f'Carbono medio por grupo - {titulo}', '02_densidade_bioma_grupos.png')
    g_linhas_grupos(bio, anos, out, 'area_c_ha', 'area com carbono (Mha)',
                    f'Area com carbono por grupo - {titulo}', '03_area_bioma_grupos.png', fator=1e-6)
    g04_macros(mac, anos, out, titulo)
    g05_macros_grupos(mac, anos, out, titulo)
    g06_variacao(mac, bio, anos, out, titulo)
    g07_heat_bacias(bac, anos, out, titulo)
    print('pronto.')


if __name__ == '__main__':
    main()
