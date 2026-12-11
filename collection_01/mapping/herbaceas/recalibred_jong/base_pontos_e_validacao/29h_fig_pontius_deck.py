"""Figura do deck: MAD de Pontius (quantidade + alocação) por estrato, com os nomes do deck.

Lê 03_saidas/30_pontius/30_pontius_metricas.csv (gerado por 30_pontius_mad.py) e
grava 03_saidas/29_deck_v4/pontius_deck.png. Não refaz nenhuma conta.
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

R = Path(__file__).resolve().parents[1]
CSV = R / "03_saidas" / "30_pontius" / "30_pontius_metricas.csv"
OUT = R / "03_saidas" / "29_deck_v4" / "pontius_deck.png"

NOMES = {
    "Eliana original": "Bagé",
    "Eliana corrigida (3b)": "CD·Bagé",
    "NDVI + estrato": "CD·NDVI",
    "Mediana do estrato": "CD·mediana",
}
ORDEM = ["Bagé", "CD·Bagé", "CD·mediana"]  # CD·NDVI fora do slide (pedido de 10/12)
COR = {"Bagé": "#e04a4a", "CD·Bagé": "#ef7d2d", "CD·NDVI": "#2f7fd6", "CD·mediana": "#8c8c8c"}
CLARO = {"Bagé": "#f5bcbc", "CD·Bagé": "#f9d2b4", "CD·NDVI": "#bcd6f3", "CD·mediana": "#d6d6d6"}

d = pd.read_csv(CSV, encoding="utf-8")
d["m"] = d["modelo"].map(NOMES)
assert d["m"].notna().all(), d.loc[d["m"].isna(), "modelo"].unique()

ESTR = ["Cerrado", "Pampa", "Caatinga", "Amazônia", "Pantanal", "Mata Atlântica", "Úmido"]

fig = plt.figure(figsize=(13.5, 5.6), dpi=150)
gs = fig.add_gridspec(2, 5, width_ratios=[1.6, 0.25, 1, 1, 1], hspace=0.75, wspace=0.62,
                      left=0.095, right=0.955, top=0.86, bottom=0.12)


def painel(ax, sub, titulo, grande=False):
    y = list(range(len(ORDEM)))[::-1]
    for yi, m in zip(y, ORDEM):
        r = sub[sub["m"] == m].iloc[0]
        ax.barh(yi, r["quantidade"], color=COR[m], height=0.62)
        ax.barh(yi, r["alocacao"], left=r["quantidade"], color=CLARO[m], height=0.62)
        if grande:
            ax.plot([r["MAD_ic_lo"], r["MAD_ic_hi"]], [yi, yi], color="#555", lw=1.1)
            ax.text(r["MAD_ic_hi"] + 0.05, yi,
                    f"{r['MAD']:.2f}".replace(".", ",")
                    + "  (nível " + f"{r['quantidade']:.2f}".replace(".", ",") + " + padrão " + f"{r['alocacao']:.2f}".replace(".", ",") + ")",
                    va="center", fontsize=10.5)
        else:
            ax.text(r["MAD"] * 1.03 + 0.02, yi, f"{r['MAD']:.1f}".replace(".", ","), va="center", fontsize=8.5)
    ax.set_yticks(y)
    ax.set_yticklabels(ORDEM, fontsize=12 if grande else 8.5)
    if not grande:
        ax.tick_params(axis="y", length=0)
    ax.set_title(titulo, fontsize=13 if grande else 9, loc="left", fontweight="bold" if grande else None)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="x", labelsize=10 if grande else 7.5)
    ax.grid(axis="x", color="#e5e5e5", lw=0.6)
    ax.set_axisbelow(True)


bra = d[d["estrato"].str.startswith("Brasil")]
r0 = bra.iloc[0]
axb = fig.add_subplot(gs[:, 0])
painel(axb, bra, f"Brasil sem Úmido · {r0['n']} medições, {r0['grupos']} grupos", grande=True)
axb.set_xlim(0, 4.0)
axb.set_xlabel("Erro absoluto médio, MAD (t C/ha)", fontsize=11)

for k, e in enumerate(ESTR):
    sub = d[d["estrato"] == e]
    r = sub.iloc[0]
    ax = fig.add_subplot(gs[k // 3, 2 + k % 3]) if k < 6 else None
    if ax is None:
        continue
    painel(ax, sub, f"{e} · {r['n']} med., {r['grupos']} gr.")
    xm = sub["MAD"].max()
    ax.set_xlim(0, xm * 1.35)

# Úmido não cabe na grade 2×3: vai no texto do slide.
leg = [Patch(color=COR[m]) for m in ORDEM] + [Patch(color="#555"), Patch(color="#cfcfcf")]
fig.legend(leg, ORDEM + ["escuro = erro de nível (quantidade)", "claro = erro de padrão (alocação)"],
           loc="upper left", bbox_to_anchor=(0.095, 0.995), ncol=5, frameon=False, fontsize=11)
fig.text(0.095, 0.015, "Barra escura = quantidade, clara = alocação; soma = MAD. Linha = IC 95% (bootstrap por grupos). "
         "Validação cruzada LOGO 150 km, base Carbon Data.", fontsize=8.5, color="#666")
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=150, facecolor="white")
print(OUT)
