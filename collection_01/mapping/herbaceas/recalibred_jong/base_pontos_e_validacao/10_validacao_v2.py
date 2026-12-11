"""Validação v2 (PRE_REGISTRO_validacao_v2.md). Saídas em 03_saidas/validacao_v2_*.csv
"""
import os, json, re, numpy as np, pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import linkage, fcluster

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
rng = np.random.default_rng(20261208)

# ---------------- base única ----------------
U = pd.read_csv(os.path.join(S, 'unidades.csv')); U['uid'] = ['U%03d' % i for i in range(len(U))]
X = pd.read_csv(os.path.join(DR, 'extracao_mensal_86.csv'))
P86 = pd.read_csv(os.path.join(DR, 'pontos_gee_86.csv'))[['uid', 'lat', 'lon']]
G = pd.read_csv(os.path.join(DR, 'gsyn_pontos_599.csv'))
F = pd.read_csv(os.path.join(DR, 'fogo_86.csv'))
M12 = pd.read_csv(os.path.join(DR, 'extracao_12meses_86.csv'))
tipo = G.groupby('sitio_id').grasssyn.agg(lambda s: s.mode().iloc[0]).rename('tipo')
d0 = (U.merge(X[['uid', 'bio_eliana', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'pureza', 'pureza_c4']], on='uid')
      .merge(P86, on='uid').merge(tipo, left_on='sitio_id', right_index=True, how='left')
      .merge(F[['uid', 'anos_sem_fogo']], on='uid'))
d0['tipo'] = d0.tipo.fillna('fora_do_mapa')
for c in ['lat', 'lon']: d0[c + 'r'] = d0[c].round(4); M12[c + 'r'] = M12[c].round(4)
d0 = d0.merge(M12.groupby(['latr', 'lonr', 'ano']).bio_eliana.mean().rename('bio_media_ano'), left_on=['latr', 'lonr', 'ano'], right_index=True, how='left')
d0['y'] = d0.ln + np.log(1000); d0['ln_eli'] = np.log(d0.bio_eliana); d0['x'] = np.log1p(d0.anos_sem_fogo)
d0['lsaz'] = np.log(d0.bio_eliana / d0.bio_media_ano)
d0['umido'] = 0; d0['origem'] = 'base'; d0['pais'] = 'BR'

# base ampliada (12a_preparar_ampliada.py): `py 10_validacao_v2.py ampliada`
import sys
VIZ = len(sys.argv) > 1 and sys.argv[1] == 'vizinhos'       # base ampliada + países vizinhos (PRE_REGISTRO_adendo_vizinhos.md)
AMPL = VIZ or (len(sys.argv) > 1 and sys.argv[1] == 'ampliada')
SUFX = '_vizinhos' if VIZ else '_ampliada' if AMPL else ''
if AMPL:
    import glob
    def junta(base, pad):
        fs = [os.path.join(DR, base)] + (sorted(glob.glob(os.path.join(DR, pad))) if VIZ else [])
        return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    Uc = pd.read_csv(os.path.join(S, 'unidades_cand.csv'))
    if 'pais' not in Uc: Uc['pais'] = 'BR'
    if not VIZ: Uc = Uc[Uc.pais == 'BR']
    Xc = junta('extracao_mensal_cand.csv', 'extracao_mensal_viz_*.csv')
    Gc = pd.read_csv(os.path.join(DR, 'gsyn_pontos_cand.csv'))
    Fc = junta('fogo_cand.csv', 'fogo_viz_*.csv')
    Mc = junta('extracao_12meses_cand.csv', 'extracao_12meses_viz_*.csv')
    d1 = (Uc.merge(Xc[['uid', 'bio_eliana', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'pureza', 'pureza_c4']], on='uid')
            .merge(Gc[['uid', 'grasssyn']].rename(columns={'grasssyn': 'tipo'}), on='uid', how='left')
            .merge(Fc[['uid', 'anos_sem_fogo']], on='uid'))
    for c in ['lat', 'lon']: d1[c + 'r'] = d1[c].round(4); Mc[c + 'r'] = Mc[c].round(4)
    d1 = d1.merge(Mc.groupby(['latr', 'lonr', 'ano']).bio_eliana.mean().rename('bio_media_ano'), left_on=['latr', 'lonr', 'ano'], right_index=True, how='left')
    d1['y'] = d1.ln + np.log(1000); d1['ln_eli'] = np.log(d1.bio_eliana); d1['x'] = np.log1p(d1.anos_sem_fogo)
    d1['lsaz'] = np.log(d1.bio_eliana / d1.bio_media_ano); d1['origem'] = 'nova'
    d0 = pd.concat([d0, d1[[c for c in d0.columns if c in d1.columns]]], ignore_index=True)
    d0['tipo'] = d0.tipo.fillna('fora_do_mapa')

# grupos por distância (single linkage, haversine) sobre coordenadas dos sítios
sit = d0.groupby('sitio_id')[['lat', 'lon']].median()
lat, lon = np.radians(sit.lat.values), np.radians(sit.lon.values)
dd = []
n = len(sit)
for i in range(n):
    for j in range(i + 1, n):
        a = np.sin((lat[j] - lat[i]) / 2) ** 2 + np.cos(lat[i]) * np.cos(lat[j]) * np.sin((lon[j] - lon[i]) / 2) ** 2
        dd.append(2 * 6371 * np.arcsin(np.sqrt(a)))
Z = linkage(np.array(dd), 'single')
for km in [50, 150, 300]:
    d0 = d0.merge(pd.Series(fcluster(Z, km, 'distance'), index=sit.index, name=f'g{km}'), left_on='sitio_id', right_index=True)

# ---------------- candidatos ----------------
def med(tr, keys, te, fb):
    m = tr.groupby(keys).y.median()
    k = list(zip(*[te[c] for c in keys])) if len(keys) > 1 else te[keys[0]]
    return np.array([m.get(kk, f) for kk, f in zip(k, fb)])

def candidatos(tr, te):
    glob = tr.y.median()
    n0 = med(tr, ['bioma'], te, [glob] * len(te))
    n1 = med(tr, ['bioma', 'tipo'], te, n0)
    r = tr.y - tr.ln_eli
    rb = r.groupby(tr.bioma).mean(); rbt = r.groupby([tr.bioma, tr.tipo]).mean()
    e1 = te.ln_eli.values + np.array([rb.get(b, r.mean()) for b in te.bioma])
    e2 = te.ln_eli.values + np.array([rbt.get((b, t), rb.get(b, r.mean())) for b, t in zip(te.bioma, te.tipo)])
    A = np.column_stack([np.ones(len(tr)), tr.red, tr.swir1, tr.swir2]); c3, *_ = np.linalg.lstsq(A, tr.y.values, rcond=None)
    e3 = np.column_stack([np.ones(len(te)), te.red, te.swir1, te.swir2]) @ c3
    h1 = n1 + te.lsaz.values
    # fogo: só linhas com dado de fogo (vizinhos antes do início da coleção ficam NaN -> F1/F2 NaN, fora dessas métricas)
    trf = tr[np.isfinite(tr.x)]
    mb = tr.groupby('bioma').y.median(); xb = trf.groupby('bioma').x.mean()
    rr = trf.y - trf.bioma.map(mb); xc = trf.x - trf.bioma.map(xb)
    beta = np.polyfit(xc, rr, 1)[0] if len(xc) > 2 and xc.std() > 0 else 0.0
    f1 = n0 + beta * (te.x.values - np.array([xb.get(b, trf.x.mean()) for b in te.bioma]))
    bios = sorted(trf.bioma.unique())
    B = np.column_stack([trf.x.values] + [(trf.bioma == b).astype(float).values for b in bios])
    cf, *_ = np.linalg.lstsq(B, (trf.y - trf.ln_eli).values, rcond=None); ib = dict(zip(bios, cf[1:]))
    f2 = te.ln_eli.values + cf[0] * te.x.values + np.array([ib.get(b, np.mean(cf[1:])) for b in te.bioma])
    return {'N0': n0, 'N1': n1, 'E0': te.ln_eli.values, 'E1': e1, 'E2': e2, 'E3': e3, 'H1': h1, 'F1': f1, 'F2': f2}

NOMES = {'N0': 'mediana do bioma (nulo)', 'N1': 'mediana bioma×tipo gsyn', 'E0': 'Eliana fiel', 'E1': 'Eliana + intercepto bioma',
         'E2': 'Eliana + intercepto bioma×tipo', 'E3': '4 coeficientes Brasil', 'H1': 'híbrido nível tipo × sazonalidade Eliana',
         'F1': 'mediana + fogo', 'F2': 'Eliana + bioma + fogo'}

def lgo(d, gcol):
    d = d.reset_index(drop=True); P = {k: np.full(len(d), np.nan) for k in NOMES}
    for g in d[gcol].unique():
        te = (d[gcol] == g).values
        for k, v in candidatos(d[~te], d[te]).items(): P[k][te] = v
    return d, P

# ---------------- métricas ----------------
def metricas(d, P, gcol, rot, nboot=2000):
    out, grp = [], []
    for bm in ['todos'] + sorted(d.bioma.unique()):
        m0 = (d.bioma == bm).values if bm != 'todos' else np.ones(len(d), bool)
        if d.loc[m0, gcol].nunique() < (1 if bm == 'todos' else 1): continue
        k = d.loc[m0, gcol].nunique()
        for c, p in P.items():
            m = m0 & np.isfinite(p) & np.isfinite(P['N0'])
            if m.sum() < 3: continue
            y = d.y.values[m]; e = y - p[m]; e0 = y - P['N0'][m]; gg = d[gcol].values[m]
            me, mae = e.mean(), np.abs(e).mean()
            ft, ft0 = np.exp(np.sqrt((e ** 2).mean())), np.exp(np.sqrt((e0 ** 2).mean()))
            ug = np.unique(gg)
            dg = np.array([(e[gg == u] ** 2).mean() - (e0[gg == u] ** 2).mean() for u in ug])
            melhor = int((dg < 0).sum())
            if c != 'N0' and len(ug) >= 2 and np.any(dg != 0):
                nz = dg[dg != 0]
                p_sinal = stats.binomtest(int((nz < 0).sum()), len(nz), 0.5).pvalue
                p_wil = stats.wilcoxon(nz, alternative='two-sided', method='exact').pvalue if len(nz) >= 2 else np.nan
            else:
                p_sinal = p_wil = np.nan
            # bootstrap de grupos
            if c != 'N0' and len(ug) >= 2:
                rs = []
                idx = {u: np.where(gg == u)[0] for u in ug}
                for _ in range(nboot):
                    s = np.concatenate([idx[u] for u in rng.choice(ug, len(ug), replace=True)])
                    rs.append(np.exp(np.sqrt((e[s] ** 2).mean())) / np.exp(np.sqrt((e0[s] ** 2).mean())))
                lo, hi = np.percentile(rs, [2.5, 97.5])
            else:
                lo = hi = np.nan
            ganho = p[m] - P['N0'][m]
            sp_ganho = stats.spearmanr(ganho, e0).correlation if np.ptp(ganho) > 0 else np.nan
            gm = pd.DataFrame({'g': gg, 'y': y, 'p': p[m]}).groupby('g').median()
            sp_entre = stats.spearmanr(gm.y, gm.p).correlation if len(gm) >= 3 and np.ptp(gm.p) > 0 else np.nan
            w, s_ = 0, 0.0
            for u in ug:
                q = gg == u
                if q.sum() >= 3 and np.ptp(p[m][q]) > 0 and np.ptp(y[q]) > 0:
                    s_ += q.sum() * stats.spearmanr(y[q], p[m][q]).correlation; w += q.sum()
            out.append(dict(filtro=rot, grupos_km=gcol[1:], bioma=bm, modelo=c, nome=NOMES[c], n=int(m.sum()), k_grupos=len(ug),
                            vies_ln=round(me, 2), mae_ln=round(mae, 2), pontius_quantidade=round(abs(me), 2), pontius_alocacao=round(mae - abs(me), 2),
                            fator_tipico=round(ft, 2), razao_vs_N0=round(ft / ft0, 2), ic95_lo=round(lo, 2), ic95_hi=round(hi, 2),
                            grupos_melhor=f'{melhor}/{len(ug)}', p_sinais=round(p_sinal, 3) if p_sinal == p_sinal else np.nan,
                            p_wilcoxon=round(p_wil, 3) if p_wil == p_wil else np.nan,
                            spearman_ganho=round(sp_ganho, 2) if sp_ganho == sp_ganho else np.nan,
                            spearman_entre_grupos=round(sp_entre, 2) if sp_entre == sp_entre else np.nan,
                            spearman_dentro_grupos=round(s_ / w, 2) if w else np.nan))
    return out

base = d0[(d0.janela == 0) & (d0.n_cenas >= 1)]
FILTROS = {'principal (pureza>=8/9)': base[base.pureza >= 8 / 9 - 1e-9], 'sens. incl. savana': base[base.pureza_c4 >= 8 / 9 - 1e-9]}
if AMPL:
    FILTROS = {'principal sem úmidos': base[(base.pureza >= 8 / 9 - 1e-9) & (base.umido == 0)],
               'sens. com úmidos': base[base.pureza >= 8 / 9 - 1e-9],
               'sens. incl. savana sem úmidos': base[(base.pureza_c4 >= 8 / 9 - 1e-9) & (base.umido == 0)],
               'sens. incl. savana com úmidos': base[base.pureza_c4 >= 8 / 9 - 1e-9]}
    if VIZ:  # principal continua só Brasil; vizinhos só como sensibilidade
        br = base[base.pais == 'BR']
        FILTROS = {'principal sem úmidos (só BR)': br[(br.pureza >= 8 / 9 - 1e-9) & (br.umido == 0)],
                   'sens. + vizinhos sem úmidos': base[(base.pureza >= 8 / 9 - 1e-9) & (base.umido == 0)],
                   'sens. + vizinhos incl. savana sem úmidos': base[(base.pureza_c4 >= 8 / 9 - 1e-9) & (base.umido == 0)],
                   # decisão do usuário (08/12): Calabozo cai em "mosaico agricultura/pastagem" no MapBiomas VE, provável erro de
                   # classificação da savana da Estación Biológica; entra sem o filtro de pureza, só nesta sensibilidade (fora do pré-registro)
                   'sens. + vizinhos + Calabozo sem pureza': base[((base.pureza >= 8 / 9 - 1e-9) | base.sitio_id.astype(str).str.contains('CALABOZO')) & (base.umido == 0)]}
    pd.DataFrame([dict(filtro=k, origem=o, bioma=b, n=len(g), sitios=g.sitio_id.nunique(), g150=g.g150.nunique())
                  for k, v in FILTROS.items() for (o, b), g in v.groupby([v.origem + '_' + v.pais, 'bioma'])]).to_csv(os.path.join(S, f'validacao_v2{SUFX}_n.csv'), index=False)
rows = []
for rot, sub in FILTROS.items():
    for km in [150, 50, 300]:
        d, P = lgo(sub, f'g{km}')
        rows += metricas(d, P, f'g{km}', rot, nboot=2000 if km == 150 else 500)
V = pd.DataFrame(rows); V.to_csv(os.path.join(S, f'validacao_v2{SUFX}_metricas.csv'), index=False)
if AMPL:
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    cols = ['filtro', 'bioma', 'modelo', 'n', 'k_grupos', 'vies_ln', 'pontius_quantidade', 'pontius_alocacao', 'fator_tipico', 'razao_vs_N0', 'ic95_lo', 'ic95_hi', 'grupos_melhor', 'p_wilcoxon', 'spearman_entre_grupos', 'spearman_dentro_grupos']
    print(pd.read_csv(os.path.join(S, f'validacao_v2{SUFX}_n.csv')).to_string(index=False))
    print(V[V.grupos_km == '150'][cols].to_string(index=False))
    GR = d0.groupby(['bioma', 'origem', 'pais']).agg(sitios=('sitio_id', 'nunique'), g150=('g150', 'nunique')).reset_index()
    GR.to_csv(os.path.join(S, f'validacao_v2{SUFX}_grupos.csv'), index=False); print(GR.to_string(index=False))
    sys.exit(0)

# ---------------- piso de erro (599) ----------------
s = open(os.path.join(DR, 'dados.js'), encoding='utf-8').read()
js = json.loads(re.search(r'window\.PC\s*=\s*(\{.*\})\s*;?\s*$', s, re.S).group(1))
B = pd.DataFrame(js['pontos'], columns=js['campos']); B = B[B.bio > 0].copy(); B['lb'] = np.log(B.bio)
pis = []
for rot, keys in [('réplicas: mesmo sítio, ano e mês', ['sitio_id', 'ano', 'mes']), ('entre anos: mesmo sítio e mês', ['sitio_id', 'mes'])]:
    if keys[-1] == 'mes' and len(keys) == 2:
        A = B.groupby(['sitio_id', 'ano', 'mes'], as_index=False).lb.median()
        g = A.groupby(keys); dev = A.lb - g.lb.transform('mean'); nn = g.lb.transform('size'); mk = nn >= 2
    else:
        g = B.groupby(keys); dev = B.lb - g.lb.transform('mean'); nn = g.lb.transform('size'); mk = nn >= 2
    k_ = (g.ngroups if False else int(pd.Series(list(zip(*[(B if len(keys) == 3 else A)[c] for c in keys])))[mk.values].nunique()))
    var = (dev[mk] ** 2).sum() / (mk.sum() - k_)
    for bm in [None]:
        pis.append(dict(piso=rot, n=int(mk.sum()), conjuntos=k_, sd_ln=round(np.sqrt(var), 2), fator_tipico=round(np.exp(np.sqrt(var)), 2)))
src = B if True else None
for bm, q in B.groupby('bioma'):
    g = q.groupby(['sitio_id', 'ano', 'mes']); dev = q.lb - g.lb.transform('mean'); mk = g.lb.transform('size') >= 2
    if mk.sum() > 5:
        kk = q[mk].groupby(['sitio_id', 'ano', 'mes']).ngroups
        pis.append(dict(piso=f'réplicas — {bm}', n=int(mk.sum()), conjuntos=kk, sd_ln=round(np.sqrt((dev[mk] ** 2).sum() / (mk.sum() - kk)), 2),
                        fator_tipico=round(np.exp(np.sqrt((dev[mk] ** 2).sum() / (mk.sum() - kk))), 2)))
PIS = pd.DataFrame(pis); PIS.to_csv(os.path.join(S, 'validacao_v2_piso.csv'), index=False)

# ---------------- tipos de campo (por sítio) ----------------
Gs = G.merge(B[['id', 'lb']], on='id').groupby(['bioma', 'sitio_id']).agg(lb=('lb', 'median'), tipo=('grasssyn', lambda s: s.mode().iloc[0])).reset_index()
kt = []
c = Gs[Gs.bioma == 'Cerrado']
grupos = [v.lb.values for _, v in c.groupby('tipo') if len(v) >= 3]
kt.append(dict(teste='Kruskal-Wallis: tipos gsyn no Cerrado (sítio = unidade)', grupos=len(grupos), n_sitios=int(sum(len(x) for x in grupos)),
               estatistica=round(stats.kruskal(*grupos).statistic, 2), p=round(stats.kruskal(*grupos).pvalue, 3)))
sv, cr = c[c.tipo == 'Savannas in the Cerrado'].lb, c[c.tipo == 'Campo rupestre'].lb
mw = stats.mannwhitneyu(sv, cr, alternative='two-sided')
kt.append(dict(teste='Mann-Whitney: savana × campo rupestre (Cerrado)', grupos=2, n_sitios=len(sv) + len(cr), estatistica=round(mw.statistic, 1), p=round(mw.pvalue, 3),
               razao_medianas=round(np.exp(sv.median() - cr.median()), 2)))
gb = [v.lb.values for _, v in Gs.groupby('bioma') if len(v) >= 3]
kt.append(dict(teste='Kruskal-Wallis: biomas (sítio = unidade, biomas com >=3 sítios)', grupos=len(gb), n_sitios=int(sum(len(x) for x in gb)),
               estatistica=round(stats.kruskal(*gb).statistic, 2), p=round(stats.kruskal(*gb).pvalue, 4)))
KT = pd.DataFrame(kt); KT.to_csv(os.path.join(S, 'validacao_v2_tipos.csv'), index=False)
GR = d0.groupby('bioma').agg(sitios=('sitio_id', 'nunique'), g50=('g50', 'nunique'), g150=('g150', 'nunique'), g300=('g300', 'nunique')).reset_index()
GR.to_csv(os.path.join(S, 'validacao_v2_grupos.csv'), index=False)

pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
cols = ['filtro', 'grupos_km', 'bioma', 'modelo', 'n', 'k_grupos', 'vies_ln', 'pontius_quantidade', 'pontius_alocacao', 'fator_tipico', 'razao_vs_N0', 'ic95_lo', 'ic95_hi', 'grupos_melhor', 'p_wilcoxon', 'spearman_ganho', 'spearman_entre_grupos', 'spearman_dentro_grupos']
print(V[(V.grupos_km == '150') & (V.bioma.isin(['Cerrado', 'todos']))][cols].to_string(index=False))
print(); print(V[(V.grupos_km != '150') & (V.bioma == 'Cerrado') & (V.filtro.str.startswith('principal'))][cols].to_string(index=False))
print(); print(PIS.to_string(index=False)); print(); print(KT.to_string(index=False)); print(); print(GR.to_string(index=False))

