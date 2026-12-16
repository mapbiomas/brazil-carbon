"""Degrau 2 da escada: tipos de campo do GrassSyn (Overbeck et al. 2022).
N0 mediana do bioma | N1 mediana bioma×tipo | E2 Eliana + intercepto bioma×tipo (+Duan) | H1 nível N1 × razão sazonal da Eliana.
Validação deixando um grupo de 150 km de fora. Saídas: 03_saidas/degrau2_grassyn.csv e degrau2_ponto_a_ponto.csv
"""
import os, numpy as np, pandas as pd
from scipy import stats

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
U = pd.read_csv(os.path.join(R, '03_saidas', 'unidades.csv')); U['uid'] = ['U%03d' % i for i in range(len(U))]
X = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_mensal_86.csv'))
P86 = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'pontos_gee_86.csv'))[['uid', 'lat', 'lon']]
G = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'gsyn_pontos_599.csv'))
M12 = pd.read_csv(os.path.join(R, '01_dados', 'restrito', 'extracao_12meses_86.csv'))

tipo = G.groupby('sitio_id').grasssyn.agg(lambda s: s.mode().iloc[0]).rename('tipo')
d0 = (U.merge(X[['uid', 'bio_eliana', 'n_cenas', 'janela', 'pureza', 'pureza_c4']], on='uid')
      .merge(P86, on='uid').merge(tipo, left_on='sitio_id', right_index=True, how='left'))
d0['tipo'] = d0.tipo.fillna('fora_do_mapa')
for c in ['lat', 'lon']: d0[c + 'r'] = d0[c].round(4); M12[c + 'r'] = M12[c].round(4)
media_ano = M12.groupby(['latr', 'lonr', 'ano']).bio_eliana.mean().rename('bio_media_ano')
d0 = d0.merge(media_ano, left_on=['latr', 'lonr', 'ano'], right_index=True, how='left')
d0['razao_saz'] = d0.bio_eliana / d0.bio_media_ano
d0['ln_campo'] = d0.ln + np.log(1000)


def roda(d, rot):
    d = d.reset_index(drop=True); n = len(d)
    P = {k: np.full(n, np.nan) for k in ['N0 mediana bioma', 'N1 mediana bioma×tipo', 'E2 Eliana + intercepto bioma×tipo', 'H1 nível bioma×tipo × sazonalidade Eliana']}
    for g in d.g.unique():
        te = (d.g == g).values; tr = d[~te]; t = d[te]
        mb = tr.groupby('bioma').ln_campo.median(); glob = tr.ln_campo.median()
        mbt = tr.groupby(['bioma', 'tipo']).ln_campo.median()
        n0 = np.array([mb.get(b, glob) for b in t.bioma])
        n1 = np.array([mbt.get((b, k), mb.get(b, glob)) for b, k in zip(t.bioma, t.tipo)])
        res = tr.ln_campo - np.log(tr.bio_eliana); rb = res.groupby(tr.bioma).mean(); rbt = res.groupby([tr.bioma, tr.tipo]).mean()
        duan = np.log(np.mean(np.exp(res - res.groupby([tr.bioma, tr.tipo]).transform('mean'))))
        e2 = np.log(t.bio_eliana.values) + np.array([rbt.get((b, k), rb.get(b, res.mean())) for b, k in zip(t.bioma, t.tipo)]) + duan
        P['N0 mediana bioma'][te] = n0; P['N1 mediana bioma×tipo'][te] = n1; P['E2 Eliana + intercepto bioma×tipo'][te] = e2
        P['H1 nível bioma×tipo × sazonalidade Eliana'][te] = n1 + np.log(t.razao_saz.values)
    out = []
    for k, p in P.items():
        for bm in ['todos'] + sorted(d.bioma.unique()):
            m = np.isfinite(p) & ((d.bioma == bm).values if bm != 'todos' else True)
            if m.sum() < 3: continue
            e = d.ln_campo.values[m] - p[m]
            out.append(dict(filtro=rot, modelo=k, bioma=bm, n=int(m.sum()), grupos=d.g[m].nunique(),
                            vies_ln=round(e.mean(), 2), fator_tipico=round(np.exp(np.sqrt((e ** 2).mean())), 2),
                            spearman=round(stats.spearmanr(d.ln_campo.values[m], p[m]).correlation, 2) if np.ptp(p[m]) > 0 else np.nan))
    pp = d[['uid', 'sitio_id', 'bioma', 'tipo', 'ano', 'mes', 'g']].assign(campo_t_ha=np.exp(d.ln).round(2), razao_saz=d.razao_saz.round(2),
                                                                         **{k.split()[0] + '_t_ha': (np.exp(v) / 1000).round(2) for k, v in P.items()})
    return pd.DataFrame(out), pp.assign(filtro=rot)


base = d0[(d0.janela == 0) & (d0.n_cenas >= 1)]
A1, p1 = roda(base[base.pureza >= 8 / 9 - 1e-9], 'principal: mês exato, pureza>=8/9')
A2, p2 = roda(base[base.pureza_c4 >= 8 / 9 - 1e-9], 'sens.: pureza incluindo savana')
A = pd.concat([A1, A2]); A.to_csv(os.path.join(R, '03_saidas', 'degrau2_grassyn.csv'), index=False)
pd.concat([p1, p2]).to_csv(os.path.join(R, '03_saidas', 'degrau2_ponto_a_ponto.csv'), index=False)
pd.set_option('display.width', 220); print(A.to_string(index=False))
print('\ntipos nas unidades:', d0.groupby(['bioma', 'tipo']).size().to_dict())
