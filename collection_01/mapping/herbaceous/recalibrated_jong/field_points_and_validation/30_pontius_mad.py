"""[09/12/2026] EXPLORATÓRIO, SEPARADO. Métricas de Pontius (MD, MAD = quantidade + alocação) na validação cruzada LOGO 150 km.
Base: canônica v4 (01_dados/restrito/28_base_canonica_unidades.csv, entra == True), estrato = bioma ou 'Úmido'.
Modelos do mapa: Eliana original (sem Duan), 3b, NDVI+estrato, e a mediana do estrato (N0). Duan por estrato no treino.
Unidade: t C/ha (C = 0,47·MS). MD = média(prev − obs); quantidade = |MD|; alocação = MAD − |MD|.
Não altera nada do projeto: saídas só em 03_saidas/30_pontius/.
"""
import os, importlib.util, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito')
O = os.path.join(R, '03_saidas', '30_pontius'); os.makedirs(O, exist_ok=True)
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = U[U.entra].copy(); d['bioma'] = d.estrato; d = m.prep(d)
print('unidades', len(d), 'grupos', d.g150.nunique(), flush=True)
MOD = {'N0': 'Mediana do estrato', '1 E0 fiel': 'Eliana original', '3b bioma: a+β·E0 (pp)': 'Eliana corrigida (3b)', '4 ndvi+bioma': 'NDVI + estrato'}
PT = {k: np.full(len(d), np.nan) for k in MOD}
for i, g in enumerate(d.g150.unique()):
    te = (d.g150 == g).values; tr, ts = d[~te], d[te]
    Mm = m.degraus(tr, 'g150')
    for k in MOD:
        f = Mm[k][0]
        if k == '1 E0 fiel':
            sm = np.ones(te.sum())
        else:
            r = pd.Series(np.exp(tr.y.values - f(tr))); dua = r.groupby(tr.bioma.values).mean()
            sm = np.array([dua.get(b, r.mean()) for b in ts.bioma])
        PT[k][te] = np.exp(f(ts)) * sm / 1000 * m.FC
    print('grupo', i + 1, flush=True)
obs = np.exp(d.y.values) / 1000 * m.FC
pr = pd.DataFrame({'uid': d.uid, 'estrato': d.bioma, 'g150': d.g150, 'obs_tC': obs, **{MOD[k]: PT[k] for k in MOD}})
pr.to_csv(os.path.join(DR, '30_pontius_previsoes.csv'), index=False)

rng = np.random.default_rng(1)
def comp(q, col):
    e = q[col].values - q.obs_tC.values
    md, mad = e.mean(), np.abs(e).mean()
    return md, mad
rows = []
ESTR = [('Brasil (sem úmido)', pr.estrato != 'Úmido')] + [(e, pr.estrato == e) for e in ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'Úmido']]
for nome, msk in ESTR:
    q = pr[msk]; gg = q.g150.unique()
    for col in MOD.values():
        md, mad = comp(q, col)
        bs = []
        for _ in range(1000):
            s = pd.concat([q[q.g150 == x] for x in rng.choice(gg, len(gg))]); bs.append(comp(s, col)[1])
        lo, hi = np.percentile(bs, [2.5, 97.5])
        rows.append(dict(estrato=nome, n=len(q), grupos=len(gg), modelo=col, obs_media_tC=q.obs_tC.mean(), MD=md, MAD=mad,
                         quantidade=abs(md), alocacao=mad - abs(md), MAD_ic_lo=lo, MAD_ic_hi=hi))
T = pd.DataFrame(rows); T.to_csv(os.path.join(O, '30_pontius_metricas.csv'), index=False, encoding='utf-8')
pd.set_option('display.width', 250); print(T.round(3).to_string(index=False))

# ---- figura: pequenos múltiplos, barra empilhada quantidade (escuro) + alocação (claro)
C_Q, C_A, TX, GR = '#2a4d8f', '#9db7e0', '#222222', '#888888'
ordem = list(MOD.values())[::-1]
fig, axs = plt.subplots(2, 4, figsize=(15, 6.8), sharey=True)
for ax, (nome, _) in zip(axs.flat, ESTR):
    q = T[T.estrato == nome].set_index('modelo').loc[ordem]
    y = np.arange(len(ordem))
    ax.barh(y, q.quantidade, color=C_Q, height=0.6, edgecolor='white', linewidth=2, label='Quantidade (erro de nível)')
    ax.barh(y, q.alocacao, left=q.quantidade, color=C_A, height=0.6, edgecolor='white', linewidth=2, label='Alocação (erro de padrão)')
    ax.errorbar(q.MAD, y, xerr=[q.MAD - q.MAD_ic_lo, q.MAD_ic_hi - q.MAD], fmt='none', ecolor=GR, elinewidth=1, capsize=2)
    for yy, (_, r) in zip(y, q.iterrows()):
        ax.text(r.MAD_ic_hi, yy, f"  {'+' if r.MD >= 0 else '−'}{abs(r.MD):.2f}", va='center', fontsize=8, color=TX)
    ax.set_title(f"{nome}\n{int(q.n.iloc[0])} unid., {int(q.grupos.iloc[0])} grupos · obs {q.obs_media_tC.iloc[0]:.2f} t C/ha", fontsize=9.5, color=TX)
    ax.set_yticks(y); ax.set_yticklabels(ordem, fontsize=9)
    ax.set_xlim(0, ax.get_xlim()[1] * 1.25)
    ax.grid(axis='x', color='#e5e5e5', linewidth=0.8); ax.set_axisbelow(True)
    for s in ['top', 'right']: ax.spines[s].set_visible(False)
    ax.tick_params(colors=TX, labelsize=8)
for ax in axs[1]: ax.set_xlabel('Desvio absoluto médio, MAD (t C/ha)', fontsize=9)
h, l = axs.flat[0].get_legend_handles_labels()
fig.legend(h, l, loc='upper center', ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 1.0))
fig.suptitle('Validação cruzada espacial (LOGO 150 km), métricas de Pontius · número à direita = desvio médio MD (prev − obs)',
             fontsize=10.5, y=0.94, color=TX)
fig.text(0.5, 0.005, 'EXPLORATÓRIO · base canônica v4 · Duan por estrato no treino · barra cinza = IC 95% do MAD (bootstrap por grupos)',
         ha='center', fontsize=8, color=GR)
fig.tight_layout(rect=(0, 0.02, 1, 0.91))
fig.savefig(os.path.join(O, '30_pontius_quantidade_alocacao.png'), dpi=160)
print('ok')
