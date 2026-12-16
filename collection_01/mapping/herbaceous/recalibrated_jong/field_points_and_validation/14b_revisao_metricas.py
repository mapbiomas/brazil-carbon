"""Exploratório. Não substitui o teste principal.
Usa a base reconstruída por 14a_base_auditoria.py (idêntica à de 10_validacao_v2.py modo vizinhos).

Blocos:
 A. composição da amostra (pesos por grupo, sítio, fonte)
 B. modelos: os definidos antes dos resultados + variantes exploratórias (N0 média do ln, hierárquico, E1β, ridge, NDTI, produtividade anual)
 C. métricas: ln (RMSE, MAE, viés, skill vs N0, NSE), por unidade e por grupo; Kobayashi-Salam; Pontius; t/ha com Duan/Baskerville
 D. esquemas de validação: LOGO 50/150/300, deixa-um-sítio, deixa-uma-fonte, k-fold aleatório (para mostrar otimismo)
 E. testes por grupo: sinal-troca exato (permutação) do ΔMSE médio por grupo
 F. permutação dos espectros (qual razão um E3 sem informação obtém?)
Saídas: 03_saidas/14_*.csv
"""
import os, sys, itertools, warnings, numpy as np, pandas as pd
import selecao_fontes as SF
from scipy import stats
warnings.filterwarnings('ignore')
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
rng = np.random.default_rng(20261208)
B = SF.ler(os.path.join(DR, '14_base_auditoria.csv'))
B['fonte_'] = B.sitio_id.str.split(':').str[0]
B['ndti'] = (B.swir1 - B.swir2) / (B.swir1 + B.swir2)
M12 = pd.concat([SF.ler(os.path.join(DR, f)) for f in os.listdir(DR) if f.startswith('extracao_12meses_')], ignore_index=True)
for c in ['lat', 'lon']: M12[c + 'r'] = M12[c].round(4)
an = M12.groupby(['latr', 'lonr', 'ano']).bio_jong.agg(['mean', 'max']).rename(columns={'mean': 'jong_ano', 'max': 'jong_max'})
B = B.merge(an, left_on=['latr', 'lonr', 'ano'], right_index=True, how='left')
B['ln_jong_ano'] = np.log(B.jong_ano)

def ft(e): return float(np.exp(np.sqrt(np.mean(np.square(e)))))

# ------------------------------------------------------------------ modelos
def ridge_fit(Xtr, ytr, lam):
    mu, sd = Xtr.mean(0), Xtr.std(0); Z = (Xtr - mu) / sd
    b = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (ytr - ytr.mean()))
    return lambda Xte: ytr.mean() + ((Xte - mu) / sd) @ b

def ridge_nested(tr, cols, gcol):
    """λ escolhido por LOGO interno (só treino) -> sem vazamento"""
    lams = [0.01, 0.1, 1, 3, 10, 30, 100, 1000]
    Xtr, ytr, gtr = tr[cols].values, tr.y.values, tr[gcol].values
    # resíduo do bioma removido (intercepto por bioma fica fora da penalização)
    mb = tr.groupby('bioma').y.transform('median').values
    best, bl = np.inf, lams[-1]
    if len(np.unique(gtr)) >= 3:
        for l in lams:
            err = []
            for g in np.unique(gtr):
                t = gtr == g
                mbi = pd.Series(ytr[~t]).groupby(tr.bioma.values[~t]).median()
                off_te = np.array([mbi.get(b, np.median(ytr[~t])) for b in tr.bioma.values[t]])
                off_tr = pd.Series(ytr[~t]).groupby(tr.bioma.values[~t]).transform('median').values
                f = ridge_fit(Xtr[~t], ytr[~t] - off_tr, l)
                err.append((ytr[t] - off_te - f(Xtr[t])) ** 2)
            e = np.mean(np.concatenate(err))
            if e < best: best, bl = e, l
    return ridge_fit(Xtr, ytr - mb, bl), bl

def hier_intercepto(r, bioma, grupo):
    """intercepto por bioma com pooling parcial (Bayes empírico, método dos momentos, grupo = réplica independente).
    r = resíduo (y ou y - ln_jong). devolve dict bioma -> intercepto encolhido e a média global."""
    gm = pd.DataFrame({'r': r, 'b': bioma, 'g': grupo}).groupby(['b', 'g']).r.mean().reset_index()
    mu = gm.r.mean()
    bm = gm.groupby('b').r.agg(['mean', 'size', 'var'])
    s2w = np.nanmean(gm.groupby('b').r.var(ddof=1)) if (bm['size'] > 1).any() else gm.r.var()
    tau2 = max(np.var(bm['mean'], ddof=1) - np.mean(s2w / bm['size']), 1e-4) if len(bm) > 1 else 1e-4
    w = tau2 / (tau2 + s2w / bm['size'])
    return {b: mu + w[b] * (bm['mean'][b] - mu) for b in bm.index}, mu

def candidatos(tr, te, gcol):
    out = {}
    glob = tr.y.median()
    mb = tr.groupby('bioma').y.median()
    out['N0'] = np.array([mb.get(b, glob) for b in te.bioma])
    ma = tr.groupby('bioma').y.mean()
    out['N0m'] = np.array([ma.get(b, tr.y.mean()) for b in te.bioma])           # média do ln (coerente com RMSE)
    hb, mu = hier_intercepto(tr.y.values, tr.bioma.values, tr[gcol].values)
    out['NH'] = np.array([hb.get(b, mu) for b in te.bioma])                      # pooling parcial por bioma
    out['E0'] = te.ln_jong.values
    r = tr.y - tr.ln_jong; rb = r.groupby(tr.bioma).mean()
    out['E1'] = te.ln_jong.values + np.array([rb.get(b, r.mean()) for b in te.bioma])
    A = np.column_stack([np.ones(len(tr)), tr.red, tr.swir1, tr.swir2]); c3, *_ = np.linalg.lstsq(A, tr.y.values, rcond=None)
    out['E3'] = np.column_stack([np.ones(len(te)), te.red, te.swir1, te.swir2]) @ c3
    # E1β: intercepto por bioma + inclinação comum estimada (calibração de inclinação)
    bios = sorted(tr.bioma.unique()); Xd = np.column_stack([tr.ln_jong.values] + [(tr.bioma == b).astype(float).values for b in bios])
    cb, *_ = np.linalg.lstsq(Xd, tr.y.values, rcond=None); ib = dict(zip(bios, cb[1:]))
    out['E1b'] = cb[0] * te.ln_jong.values + np.array([ib.get(b, np.mean(cb[1:])) for b in te.bioma])
    out['_beta'] = cb[0]
    # E3 hierárquico: intercepto por bioma encolhido + 3 bandas com ridge (λ aninhado)
    f, lam = ridge_nested(tr, ['red', 'swir1', 'swir2'], gcol)
    out['E3r'] = out['N0'] + f(te[['red', 'swir1', 'swir2']].values); out['_lam'] = lam
    # NDTI (contraste SWIR1-SWIR2: material seco/celulose) + intercepto por bioma, inclinação comum
    Xn = np.column_stack([tr.ndti.values] + [(tr.bioma == b).astype(float).values for b in bios])
    cn, *_ = np.linalg.lstsq(Xn, tr.y.values, rcond=None); inn = dict(zip(bios, cn[1:]))
    out['ND'] = cn[0] * te.ndti.values + np.array([inn.get(b, np.mean(cn[1:])) for b in te.bioma])
    # produtividade anual (média dos 12 meses do Jong no ano) + bioma, inclinação comum
    q = tr[np.isfinite(tr.ln_jong_ano)]
    bq = sorted(q.bioma.unique()); Xa = np.column_stack([q.ln_jong_ano.values] + [(q.bioma == b).astype(float).values for b in bq])
    ca, *_ = np.linalg.lstsq(Xa, q.y.values, rcond=None); ia = dict(zip(bq, ca[1:]))
    out['EA'] = ca[0] * te.ln_jong_ano.values + np.array([ia.get(b, np.mean(ca[1:])) for b in te.bioma])
    return out

MODS = ['N0', 'N0m', 'NH', 'E0', 'E1', 'E3', 'E1b', 'E3r', 'ND', 'EA']
NOMES = {'N0': 'mediana do ln por bioma (nulo)', 'N0m': 'média do ln por bioma', 'NH': 'média do ln por bioma com pooling parcial',
         'E0': 'Jong original', 'E1': 'Jong + intercepto bioma (inclinação 1)', 'E3': '4 coeficientes (MQO)',
         'E1b': 'Jong com intercepto bioma + inclinação estimada', 'E3r': 'mediana bioma + ridge nas 3 bandas (λ aninhado)',
         'ND': 'NDTI (SWIR1-SWIR2)/(SWIR1+SWIR2) + bioma', 'EA': 'Jong média anual (12 meses) + bioma'}

def cv(d, gcol):
    d = d.reset_index(drop=True); P = {k: np.full(len(d), np.nan) for k in MODS}; extra = []
    for g in d[gcol].unique():
        te = (d[gcol] == g).values
        o = candidatos(d[~te], d[te], gcol)
        for k in MODS: P[k][te] = o[k]
        extra.append(dict(grupo=g, beta_E1b=o['_beta'], lam_E3r=o['_lam']))
    return d, P, pd.DataFrame(extra)

# ------------------------------------------------------------------ métricas
def ks(y, p):
    """Kobayashi & Salam 2000: MSD = SB + SDSD + LCS"""
    sb = (p.mean() - y.mean()) ** 2; sy, sp = y.std(), p.std(); r = np.corrcoef(y, p)[0, 1] if sp > 0 else 0
    return sb, (sp - sy) ** 2, 2 * sy * sp * (1 - r)

def metr(d, P, gcol, rot, mods=MODS, nboot=2000):
    out = []
    y = d.y.values; gg = d[gcol].values; ug = np.unique(gg)
    e0 = y - P['N0']
    sst = np.sum((y - y.mean()) ** 2)
    for c in mods:
        p = P[c]; m = np.isfinite(p)
        e = y[m] - p[m]; e0m = e0[m]; g_ = gg[m]; u_ = np.unique(g_)
        mse_g = np.array([np.mean(e[g_ == u] ** 2) for u in u_]); mse0_g = np.array([np.mean(e0m[g_ == u] ** 2) for u in u_])
        dg = mse_g - mse0_g
        # permutação exata (troca de sinal por grupo) da média de ΔMSE por grupo
        if c != 'N0' and np.any(dg != 0) and len(u_) <= 16:
            obs = dg.mean(); sig = np.array(list(itertools.product([1, -1], repeat=len(u_))))
            p_perm = float(np.mean(np.abs(sig @ dg / len(u_)) >= abs(obs) - 1e-12))
        else: p_perm = np.nan
        # bootstrap de grupos da razão do fator típico ponderado por GRUPO
        if c != 'N0':
            bs = [np.exp(np.sqrt(np.mean(mse_g[i]))) / np.exp(np.sqrt(np.mean(mse0_g[i]))) for i in [rng.integers(0, len(u_), len(u_)) for _ in range(nboot)]]
            lo, hi = np.percentile(bs, [2.5, 97.5])
        else: lo = hi = np.nan
        sb, sdsd, lcs = ks(y[m], p[m])
        out.append(dict(esquema=rot, modelo=c, n=int(m.sum()), k=len(u_),
                        ft_unid=round(ft(e), 3), razao_unid=round(ft(e) / ft(e0m), 3),
                        ft_grupo=round(np.exp(np.sqrt(mse_g.mean())), 3), razao_grupo=round(np.exp(np.sqrt(mse_g.mean())) / np.exp(np.sqrt(mse0_g.mean())), 3),
                        ic_grupo_lo=round(lo, 3), ic_grupo_hi=round(hi, 3),
                        skill_mse=round(1 - np.mean(e ** 2) / np.mean(e0m ** 2), 3), nse_ln=round(1 - np.sum(e ** 2) / np.sum((y[m] - y[m].mean()) ** 2), 3),
                        mae_ln=round(np.mean(np.abs(e)), 3), vies_ln=round(-e.mean(), 3), medae_ln=round(np.median(np.abs(e)), 3),
                        ks_vies2=round(sb, 3), ks_escala=round(sdsd, 3), ks_correl=round(lcs, 3),
                        pontius_quant=round(abs(e.mean()), 3), pontius_aloc=round(np.mean(np.abs(e)) - abs(e.mean()), 3),
                        grupos_melhor=f'{int((dg < 0).sum())}/{len(u_)}', p_perm_grupo=round(p_perm, 4) if p_perm == p_perm else np.nan))
    return out

def tha(d, P_ln, gcol, rot):
    """escala linear (t/ha): retransformação por dobra com Duan (média de exp(res) no treino) e Baskerville exp(s²/2)."""
    d = d.reset_index(drop=True); y = np.exp(d.y.values) / 1000
    res = {k: np.full(len(d), np.nan) for k in ['N0_med', 'N0_med_duan', 'N0m_geo', 'N0m_bask', 'N0m_duan', 'N_arit', 'E1_sem', 'E1_duan', 'E0']}
    for g in d[gcol].unique():
        te = (d[gcol] == g).values; tr = d[~te]
        yt = np.exp(tr.y) / 1000
        med = tr.groupby('bioma').y.median(); mea = tr.groupby('bioma').y.mean(); ari = yt.groupby(tr.bioma).mean()
        rmed = tr.y - tr.bioma.map(med); rmea = tr.y - tr.bioma.map(mea)
        s2 = np.sum(rmea ** 2) / (len(tr) - tr.bioma.nunique())
        f = lambda s, b, fb: np.array([s.get(x, fb) for x in b])
        bt = d.bioma[te]
        res['N0_med'][te] = np.exp(f(med, bt, tr.y.median())) / 1000
        res['N0_med_duan'][te] = res['N0_med'][te] * np.mean(np.exp(rmed))
        res['N0m_geo'][te] = np.exp(f(mea, bt, tr.y.mean())) / 1000
        res['N0m_bask'][te] = res['N0m_geo'][te] * np.exp(s2 / 2)
        res['N0m_duan'][te] = res['N0m_geo'][te] * np.mean(np.exp(rmea))
        res['N_arit'][te] = f(ari, bt, yt.mean())
        r = tr.y - tr.ln_jong; rb = r.groupby(tr.bioma).mean(); re1 = r - tr.bioma.map(rb)
        res['E1_sem'][te] = np.exp(d.ln_jong[te].values + f(rb, bt, r.mean())) / 1000
        res['E1_duan'][te] = res['E1_sem'][te] * np.mean(np.exp(re1))
        res['E0'][te] = np.exp(d.ln_jong[te].values) / 1000
    out = []
    gg = d[gcol].values
    for k, p in res.items():
        e = p - y
        gm = pd.DataFrame({'g': gg, 'o': y, 'p': p}).groupby('g').mean()
        out.append(dict(esquema=rot, previsao=k, rmse_tha=round(np.sqrt(np.mean(e ** 2)), 3), mae_tha=round(np.mean(np.abs(e)), 3),
                        vies_tha=round(e.mean(), 3), vies_total_pct=round(100 * (p.sum() / y.sum() - 1), 1),
                        vies_total_pct_grupo=round(100 * (gm.p.sum() / gm.o.sum() - 1), 1),
                        nse_tha=round(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2), 3), obs_media=round(y.mean(), 3)))
    return out

if __name__ == '__main__':
    pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40)
    d0 = B[B.f_principal_BR].reset_index(drop=True)
    # A. composição
    comp = d0.groupby(['bioma', 'g150']).agg(n=('y', 'size'), sitios=('sitio_id', 'nunique'), fontes=('fonte_', 'nunique')).reset_index()
    comp['peso_unid_pct'] = (100 * comp.n / comp.n.sum()).round(1); comp['peso_grupo_pct'] = round(100 / len(comp), 1)
    comp.to_csv(os.path.join(S, '14_composicao_principal.csv'), index=False); print(comp.to_string(index=False))

    rows, th, ex = [], [], []
    d0['site_'] = d0.sitio_id; d0['g_rand5'] = rng.permutation(np.arange(len(d0)) % 5)
    ESQ = [('LOGO 150 km (principal)', 'g150'), ('LOGO 50 km', 'g50'), ('LOGO 300 km', 'g300'),
           ('deixa-uma-fonte', 'fonte_'), ('deixa-um-sítio', 'site_'), ('k-fold aleatório (5) — otimista, só referência', 'g_rand5')]
    for rot, gcol in ESQ:
        d, P, e = cv(d0, gcol)
        rows += metr(d, P, gcol, rot, nboot=2000 if gcol == 'g150' else 500)
        e['esquema'] = rot; ex.append(e)
        th += tha(d0, P, gcol, rot)
        if gcol == 'g150':
            pred150 = pd.DataFrame({k: P[k] for k in MODS}); pred150[['sitio_id', 'g150', 'bioma', 'y', 'fonte_']] = d[['sitio_id', 'g150', 'bioma', 'y', 'fonte_']]
            pred150.to_csv(os.path.join(DR, '14_pred_logo150.csv'), index=False)
    # sensibilidades de base
    for rot, flt in [('+ vizinhos (150 km)', 'f_viz'), ('+ savana BR (150 km)', 'f_principal_BR_savana'), ('+ úmidos BR (150 km)', 'f_BR_umidos')]:
        d, P, e = cv(B[B[flt]].reset_index(drop=True), 'g150'); rows += metr(d, P, 'g150', rot, nboot=500)
    # Pampa só (onde a equação foi feita): LOGO 50 km (5 grupos) e deixa-uma-fonte
    pa = d0[d0.bioma == 'Pampa'].reset_index(drop=True)
    for rot, gcol in [('Pampa: LOGO 50 km', 'g50'), ('Pampa: deixa-uma-fonte', 'fonte_')]:
        d, P, e = cv(pa, gcol); rows += metr(d, P, gcol, rot, nboot=500)
    # sem os dados de calibração do modelo original, que não são independentes para o E0 no Pampa
    nb = d0[~d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))].reset_index(drop=True)
    d, P, e = cv(nb, 'g150'); rows += metr(d, P, 'g150', 'sem os dados de calibração do Jong, 150 km', nboot=500)
    pnb = nb[nb.bioma == 'Pampa']
    print('\nE0 no Pampa: todos ft=%.2f viés=%.2f ; só calibração do Jong ft=%.2f viés=%.2f ; sem calibração do Jong ft=%.2f viés=%.2f' % (
        ft(d0[d0.bioma == 'Pampa'].y - d0[d0.bioma == 'Pampa'].ln_jong), (d0[d0.bioma == 'Pampa'].ln_jong - d0[d0.bioma == 'Pampa'].y).mean(),
        ft(d0[d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))].y - d0[d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))].ln_jong),
        (d0[d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))].ln_jong - d0[d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))].y).mean(),
        ft(pnb.y - pnb.ln_jong), (pnb.ln_jong - pnb.y).mean()))

    M = pd.DataFrame(rows); M.to_csv(os.path.join(S, '14_metricas_revisao.csv'), index=False)
    T = pd.DataFrame(th); T.to_csv(os.path.join(S, '14_metricas_tha.csv'), index=False)
    EX = pd.concat(ex); EX.to_csv(os.path.join(S, '14_parametros_por_dobra.csv'), index=False)
    cols = ['esquema', 'modelo', 'n', 'k', 'ft_unid', 'razao_unid', 'ft_grupo', 'razao_grupo', 'ic_grupo_lo', 'ic_grupo_hi', 'skill_mse', 'nse_ln', 'mae_ln', 'vies_ln',
            'ks_vies2', 'ks_escala', 'ks_correl', 'pontius_quant', 'pontius_aloc', 'grupos_melhor', 'p_perm_grupo']
    print(M[cols].to_string(index=False)); print(); print(T.to_string(index=False)); print()
    print(EX.groupby('esquema')[['beta_E1b', 'lam_E3r']].describe().round(2).to_string())

    # F. permutação dos espectros: qual razão um modelo sem informação obtém? (E3, E1b, E3r) — 200 permutações
    perm = []
    for it in range(200):
        dp = d0.copy(); idx = rng.permutation(len(dp))
        for c in ['red', 'swir1', 'swir2', 'ln_jong', 'ndti', 'ln_jong_ano']: dp[c] = d0[c].values[idx]
        d, P, _ = cv(dp, 'g150'); e0 = d.y - P['N0']
        perm.append({k: ft(d.y - P[k]) / ft(e0) for k in ['E1', 'E3', 'E1b', 'E3r', 'ND']})
    PM = pd.DataFrame(perm)
    d, P, _ = cv(d0, 'g150'); e0 = d.y - P['N0']
    obs = {k: ft(d.y - P[k]) / ft(e0) for k in PM.columns}
    pr = pd.DataFrame({'observado': obs, 'perm_mediana': PM.median(), 'perm_p05': PM.quantile(.05), 'perm_p95': PM.quantile(.95),
                       'p_unilateral(obs<=perm)': [(PM[k] <= obs[k]).mean() for k in PM.columns]}).round(3)
    pr.to_csv(os.path.join(S, '14_permutacao_espectros.csv')); print(pr.to_string())
