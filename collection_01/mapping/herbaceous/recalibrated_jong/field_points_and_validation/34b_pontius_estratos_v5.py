"""[10/12/2026] Opções de estrato do Jong (CD) v5 avaliadas por Pontius (quantidade + alocação), mesma validação do 34.

Base canônica v4 (198 unidades, 27 grupos), LOGO 150 km, ln B = a′ + β·ln E0 com pooling parcial e λ aninhado
(pen_fit do 18_escada_hls.py), Duan por estrato no treino (como no mapa). Unidade t C/ha (C = 0,47·MS).
MD = média(prev − obs); quantidade = |MD| (erro de nível); alocação = MAD − |MD| (erro de padrão: acerta a média
mas erra quem é alto e quem é baixo). Painéis por bioma IBGE das unidades; 'Úmido' = unidades nas classes 7/11.
Saídas: 03_saidas/34_pontius_estratos/ (CSV de métricas, previsões e figura).
"""
import os, importlib.util, numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
DR = os.path.join(R, '01_dados', 'restrito'); O = os.path.join(R, '03_saidas', '34_pontius_estratos'); os.makedirs(O, exist_ok=True)
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = m.prep(U[U.entra].copy())
G = pd.read_csv(os.path.join(R, '03_saidas', '34_grassyn_unidades.csv'))  # rótulo grassyn do 34
d = d.merge(G[['chave', 'grassyn']], on='chave', how='left')
assert d.grassyn.notna().all() and len(d) == 198
d['bioma_ibge'] = d.bioma
um = d.estrato.eq('Úmido')
EST = {'Bioma + Úmido (atual)': d.estrato, 'Bioma': d.bioma_ibge, 'Grassyn': d.grassyn,
       'Grassyn + Úmido': d.grassyn.where(~um, 'Úmido'), 'Brasil único': pd.Series('Brasil', index=d.index)}
for k, s in EST.items():
    d['_' + k] = s.values


def ajusta(tr, col, unico):
    t = tr.assign(bioma=tr[col])
    if unico:
        f, _ = m.pen_fit(t, ['lnE0'], 1e9, dev_slopes=False, dev_int=False)
    else:
        mk = lambda dd, l: m.pen_fit(dd, ['lnE0'], l)
        f, _ = mk(t, m.nested_lam(t, 'g150', mk))
    r = pd.Series(np.exp(t.y.values - f(t))); dua = r.groupby(t.bioma.values).mean()
    return f, dua, r.mean()


MOD = ['Mediana do bioma + Úmido (sem satélite)'] + list(EST)
PT = {k: np.full(len(d), np.nan) for k in MOD}
for i, g in enumerate(d.g150.unique()):
    te = (d.g150 == g).values; tr, ts = d[~te], d[te]
    # referência: mediana do estrato (v4) × Duan do estrato
    med = tr.groupby('estrato').y.median(); gl = tr.y.median()
    pr = np.array([med.get(b, gl) for b in tr.estrato]); r = pd.Series(np.exp(tr.y.values - pr)); du = r.groupby(tr.estrato.values).mean()
    PT[MOD[0]][te] = np.exp([med.get(b, gl) for b in ts.estrato]) * np.array([du.get(b, r.mean()) for b in ts.estrato]) / 1000 * m.FC
    for k in EST:
        col = '_' + k
        f, dua, dg = ajusta(tr, col, k == 'Brasil único')
        sm = np.array([dua.get(b, dg) for b in ts[col]])
        PT[k][te] = np.exp(f(ts.assign(bioma=ts[col]))) * sm / 1000 * m.FC
    print('grupo', i + 1, '/', d.g150.nunique(), flush=True)

obs = np.exp(d.y.values) / 1000 * m.FC
P = pd.DataFrame({'chave': d.chave, 'bioma': d.bioma_ibge, 'umido': um.values, 'g150': d.g150, 'obs_tC': obs, **PT})
# BAP herbáceo do GT Pantanal amostrado nas unidades (gee/34c): é o mapa deles, não ajustado nesta base
BAPK = 'BAP herbáceo (GT Pantanal)'
BP = pd.read_csv(os.path.join(R, '03_saidas', '34c_bap_unidades.csv'))
P[BAPK] = P.chave.map(BP.set_index('chave').bap_tC).values
P.to_csv(os.path.join(DR, '34b_pontius_previsoes.csv'), index=False, encoding='utf-8')

rng = np.random.default_rng(1)
PAIN = [('Brasil (todas)', np.ones(len(P), bool))] + \
       [(b, (P.bioma == b).values & ~P.umido.values) for b in ['Amazônia', 'Cerrado', 'Caatinga', 'Pampa', 'Mata Atlântica', 'Pantanal']] + \
       [('Úmido (classes 7/11)', P.umido.values), ('Pantanal com BAP', (P.bioma == 'Pantanal').values & P[BAPK].notna().values)]
rows = []
for nome, msk in PAIN:
    q = P[msk]; gg = q.g150.unique(); ix = {x: np.where(q.g150.values == x)[0] for x in gg}
    bsi = [np.concatenate([ix[x] for x in rng.choice(gg, len(gg))]) for _ in range(1000)]
    for k in MOD + ([BAPK] if nome == 'Pantanal com BAP' else []):
        e = q[k].values - q.obs_tC.values
        md, mad = e.mean(), np.abs(e).mean()
        lo, hi = np.percentile([np.abs(e[s]).mean() for s in bsi], [2.5, 97.5])
        rows.append(dict(painel=nome, n=len(q), grupos=len(gg), modelo=k, obs_media_tC=q.obs_tC.mean(), MD=md, MAD=mad,
                         quantidade=abs(md), alocacao=mad - abs(md), MAD_ic_lo=lo, MAD_ic_hi=hi))
T = pd.DataFrame(rows); T.to_csv(os.path.join(O, '34b_pontius_metricas.csv'), index=False, encoding='utf-8')
pd.set_option('display.width', 250); print(T.round(3).to_string(index=False))

# ---------------------------------------------------------------- figura
C_Q, C_A, TX, GR = '#2a4d8f', '#9db7e0', '#222222', '#888888'
ordem = ([BAPK] + MOD)[::-1]
rot = {MOD[0]: 'Mediana bioma+Úmido\n(sem satélite)', 'Bioma + Úmido (atual)': 'Bioma + Úmido\n(atual)',
       BAPK: 'BAP herbáceo\n(GT Pantanal)'}
fig, axs = plt.subplots(3, 3, figsize=(15, 12), sharey=True)
for ax, (nome, _) in zip(axs.flat, PAIN):
    q = T[T.painel == nome].set_index('modelo').reindex(ordem)
    y = np.arange(len(ordem))
    ax.barh(y, q.quantidade, color=C_Q, height=0.62, edgecolor='white', linewidth=2, label='Quantidade (erro de nível)')
    ax.barh(y, q.alocacao, left=q.quantidade, color=C_A, height=0.62, edgecolor='white', linewidth=2, label='Alocação (erro de padrão)')
    ax.errorbar(q.MAD, y, xerr=[q.MAD - q.MAD_ic_lo, q.MAD_ic_hi - q.MAD], fmt='none', ecolor=GR, elinewidth=1, capsize=2)
    for yy, (k, r) in zip(y, q.iterrows()):
        if pd.isna(r.MAD):
            ax.text(0, yy, '  só no painel "Pantanal com BAP"', va='center', fontsize=7, color=GR); continue
        ax.text(r.MAD_ic_hi, yy, f"  {r.MAD:.2f} ({'+' if r.MD >= 0 else '−'}{abs(r.MD):.2f})", va='center', fontsize=7.5, color=TX,
                fontweight='bold' if k == 'Bioma + Úmido (atual)' else 'normal')
    ax.set_title(f"{nome}\n{int(q.n.iloc[0])} unid., {int(q.grupos.iloc[0])} grupos · obs {q.obs_media_tC.iloc[0]:.2f} t C/ha",
                 fontsize=9.5, color=TX)
    ax.set_yticks(y); ax.set_yticklabels([rot.get(k, k) for k in ordem], fontsize=8.5)
    ax.set_xlim(0, ax.get_xlim()[1] * 1.45)
    ax.grid(axis='x', color='#e5e5e5', linewidth=0.8); ax.set_axisbelow(True)
    for s_ in ['top', 'right']: ax.spines[s_].set_visible(False)
    ax.tick_params(colors=TX, labelsize=8)
for ax in axs[2]: ax.set_xlabel('Erro absoluto médio, MAD (t C/ha)', fontsize=9)
h, l = axs.flat[0].get_legend_handles_labels()
fig.legend(h, l, loc='upper center', ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 1.0))
fig.suptitle('Jong (CD) v5: opções de estrato, validação cruzada espacial (LOGO 150 km), Pontius · número = MAD (MD = prev − obs)',
             fontsize=10.5, y=0.945, color=TX)
fig.text(0.5, 0.005, 'Base canônica v4 (198 unidades, 27 grupos) · ln B = a′ + β·ln E0, pooling parcial, Duan por estrato no treino · '
         'barra cinza = IC 95% do MAD (bootstrap por grupos) · menor é melhor', ha='center', fontsize=8, color=GR)
fig.tight_layout(rect=(0, 0.02, 1, 0.92))
fig.savefig(os.path.join(O, '34b_pontius_estratos.png'), dpi=160)
print('ok')
