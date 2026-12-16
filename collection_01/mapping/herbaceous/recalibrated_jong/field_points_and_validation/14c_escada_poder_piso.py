"""Exploratório. Não substitui o teste principal.
Organiza a avaliação na escada do projeto e completa a revisão:
 1. ESCADA: nulo (bioma) -> degrau 1 E0 Jong original -> degrau 2 global (um só conjunto de coeficientes p/ o Brasil)
    -> degrau 3 grassyn UFRGS (tipos de campo do GrassSyn, Overbeck et al. 2022; coluna `tipo`), com pooling parcial.
    Cada degrau é comparado ao nulo E ao degrau anterior, grupo a grupo (permutação exata de sinais).
 2. Sensibilidades: sem a maior fonte; sem os dados de calibração do Jong, que não são independentes para o E0; só unidades com conferência completa (15_conferencia_unidades.py).
 3. Permutação dos espectros (substitui o bloco F do 14b).
 4. Poder do critério principal por simulação (12 grupos reais).
 5. Piso de erro POR UNIDADE (réplicas/√n) + incerteza de compartimento (serapilheira não informada).
 6. Variograma dos resíduos (sítio) com envelope de permutação.
 7. Domínio de calibração: unidades fora da faixa espectral dos dados de calibração do Jong.
Saídas: 03_saidas/14c_*.csv e 03_saidas/14c_log.txt (via redirecionamento)
"""
import os, itertools, importlib.util, warnings, numpy as np, pandas as pd
from scipy import stats
import selecao_fontes as SF
warnings.filterwarnings('ignore')
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
spec = importlib.util.spec_from_file_location('m14b', os.path.join(D, '14b_revisao_metricas.py')); m14b = importlib.util.module_from_spec(spec); spec.loader.exec_module(m14b)
B, ft, ridge_nested, hier_intercepto = m14b.B, m14b.ft, m14b.ridge_nested, m14b.hier_intercepto
rng = np.random.default_rng(20261209)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)

# conferência de unidades (por unidade, a categoria menos completa das medições)
GA = SF.ler(os.path.join(S, 'conferencia_unidades_medicoes.csv'))
ordem = {'completa': 0, 'parcial': 1, 'compartimento': 2}
GA['conf'] = GA.conferencia.str.split(':').str[0].str.strip()
conf_u = GA.groupby('uid').conf.agg(lambda s: max(s, key=lambda c: ordem.get(c, 1)))
maior_u = GA.groupby('uid').fonte_codigo.agg(lambda s: s.astype(str).str.startswith(tuple(SF.codigos('maior_fonte'))).any())
B['conf'] = B.uid.map(conf_u); B['maior_fonte'] = B.uid.map(maior_u).fillna(False).astype(bool)

# ------------------------------------------------------------------ escada
def pp_intercepto(r, chave, grupo):
    h, mu = hier_intercepto(r, chave, grupo); return h, mu

def escada(tr, te, gcol):
    o = {}
    mb = tr.groupby('bioma').y.median(); o['N0'] = np.array([mb.get(b, tr.y.median()) for b in te.bioma])
    o['D1_E0'] = te.ln_jong.values
    # degrau 2 — GLOBAL (um único conjunto de coeficientes, sem bioma)
    r = tr.y - tr.ln_jong; o['D2a_E0+nível'] = te.ln_jong.values + r.mean()                         # 1 parâmetro
    cb = np.polyfit(tr.ln_jong, tr.y, 1); o['D2b_a+β·E0'] = np.polyval(cb, te.ln_jong)                 # 2 parâmetros
    A = np.column_stack([np.ones(len(tr)), tr.red, tr.swir1, tr.swir2]); c3, *_ = np.linalg.lstsq(A, tr.y.values, rcond=None)
    o['D2c_E3 4coef'] = np.column_stack([np.ones(len(te)), te.red, te.swir1, te.swir2]) @ c3       # 4 parâmetros (E3 atual)
    trg = tr.assign(bioma='BR'); f, lam = ridge_nested(trg, ['red', 'swir1', 'swir2'], gcol)
    o['D2d_ridge global'] = tr.y.median() + f(te[['red', 'swir1', 'swir2']].values)                 # λ aninhado
    # degrau 3 — grassyn UFRGS (tipo), pooling parcial em direção ao global
    h, mu = pp_intercepto(tr.y.values, tr.tipo.values, tr[gcol].values)
    o['D3a_nível grassyn (pp)'] = np.array([h.get(t, mu) for t in te.tipo])
    mt = tr.groupby('tipo').y.median(); o['D3b_N1 mediana grassyn'] = np.array([mt.get(t, tr.y.median()) for t in te.tipo])
    rr = tr.y.values - np.polyval(cb, tr.ln_jong.values); h2, mu2 = pp_intercepto(rr, tr.tipo.values, tr[gcol].values)
    o['D3c_a+β·E0 + grassyn (pp)'] = np.polyval(cb, te.ln_jong.values) + np.array([h2.get(t, mu2) for t in te.tipo])
    # β estimado DENTRO de grassyn (inclinação comum, intercepto por tipo, sem pooling)
    tps = sorted(tr.tipo.unique()); Xd = np.column_stack([tr.ln_jong.values] + [(tr.tipo == t).astype(float).values for t in tps])
    cd, *_ = np.linalg.lstsq(Xd, tr.y.values, rcond=None); it = dict(zip(tps, cd[1:]))
    o['D3d_β·E0 dentro grassyn'] = cd[0] * te.ln_jong.values + np.array([it.get(t, np.polyval(cb, 0) * 0 + np.median(cd[1:])) for t in te.tipo])
    o['_beta_global'] = cb[0]; o['_beta_dentro'] = cd[0]
    return o

ORD = ['N0', 'D1_E0', 'D2a_E0+nível', 'D2b_a+β·E0', 'D2c_E3 4coef', 'D2d_ridge global', 'D3a_nível grassyn (pp)', 'D3b_N1 mediana grassyn', 'D3c_a+β·E0 + grassyn (pp)', 'D3d_β·E0 dentro grassyn']
ANT = {'D1_E0': 'N0', 'D2a_E0+nível': 'D1_E0', 'D2b_a+β·E0': 'D1_E0', 'D2c_E3 4coef': 'D1_E0', 'D2d_ridge global': 'D1_E0',
       'D3a_nível grassyn (pp)': 'D2b_a+β·E0', 'D3b_N1 mediana grassyn': 'D2b_a+β·E0', 'D3c_a+β·E0 + grassyn (pp)': 'D2b_a+β·E0', 'D3d_β·E0 dentro grassyn': 'D2b_a+β·E0'}

def cv(d, gcol, fn=escada):
    d = d.reset_index(drop=True); P = {}; ex = []
    for g in d[gcol].unique():
        te = (d[gcol] == g).values; o = fn(d[~te], d[te], gcol)
        for k, v in o.items():
            if k.startswith('_'): continue
            P.setdefault(k, np.full(len(d), np.nan))[te] = v
        ex.append({k: v for k, v in o.items() if k.startswith('_')})
    return d, P, pd.DataFrame(ex)

def perm_sinais(dg):
    nz = dg[dg != 0]
    if len(nz) == 0: return np.nan
    sig = np.array(list(itertools.product([1, -1], repeat=len(nz))))
    return float(np.mean(np.abs(sig @ nz) >= abs(nz.sum()) - 1e-12))

def compara(d, P, gcol, rot, nboot=1000):
    y, gg = d.y.values, d[gcol].values; ug = np.unique(gg); out = []
    msg = lambda p: np.array([np.mean((y[gg == u] - p[gg == u]) ** 2) for u in ug])
    for k in ORD:
        p = P[k]; e = y - p; m0 = msg(P['N0']); mk = msg(p)
        row = dict(esquema=rot, degrau=k, n=len(y), k=len(ug), fator_tipico=round(ft(e), 3), vies_ln_prev_menos_obs=round(-e.mean(), 3),
                   razao_vs_N0=round(ft(e) / ft(y - P['N0']), 3), razao_grupo_vs_N0=round(np.exp(np.sqrt(mk.mean()) - np.sqrt(m0.mean())), 3))
        for ref, tag in [('N0', 'N0'), (ANT.get(k), 'anterior')]:
            if ref is None or k == 'N0': continue
            mr = msg(P[ref]); dg = mk - mr
            bs = []
            for _ in range(nboot):
                i = rng.integers(0, len(ug), len(ug)); bs.append(np.exp(np.sqrt(mk[i].mean()) - np.sqrt(mr[i].mean())))
            row[f'vs_{tag}'] = ref; row[f'melhor_{tag}'] = f'{int((dg < 0).sum())}/{len(ug)}'
            row[f'ic_grupo_{tag}'] = '[%.2f–%.2f]' % tuple(np.percentile(bs, [2.5, 97.5])); row[f'p_perm_{tag}'] = round(perm_sinais(dg), 4)
            row[f'razao_{tag}'] = round(ft(e) / ft(y - P[ref]), 3)
        out.append(row)
    return out

if __name__ == '__main__':
    d0 = B[B.f_principal_BR].reset_index(drop=True)
    print('conferência no principal:', d0.conf.value_counts(dropna=False).to_dict(), '| unidades da maior fonte:', int(d0.maior_fonte.sum()))
    print('grassyn UFRGS no principal (tipo: unidades / grupos150):')
    print(d0.groupby(['bioma', 'tipo']).agg(n=('y', 'size'), grupos=('g150', 'nunique')).to_string())
    rows, exs = [], []
    CEN = [('principal BR, LOGO 150 km', d0, 'g150'), ('principal BR, LOGO 50 km', d0, 'g50'), ('principal BR, deixa-uma-fonte', d0.assign(f_=d0.fonte_), 'f_'),
           ('sem a maior fonte (150 km)', d0[~d0.maior_fonte], 'g150'), ('só conferência completa (150 km)', d0[d0.conf == 'completa'], 'g150'),
           ('sem os dados de calibração do Jong (150 km)', d0[~d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))], 'g150'),
           ('+ savana BR (150 km)', B[B.f_principal_BR_savana], 'g150'), ('+ vizinhos (150 km)', B[B.f_viz], 'g150')]
    for rot, dd, gcol in CEN:
        d, P, ex = cv(dd, gcol); rows += compara(d, P, gcol, rot); ex['esquema'] = rot; exs.append(ex)
    E = pd.DataFrame(rows); E.to_csv(os.path.join(S, '14c_escada.csv'), index=False)
    print(E.to_string(index=False))
    X = pd.concat(exs); print(X.groupby('esquema')[['_beta_global', '_beta_dentro']].agg(['median', 'min', 'max']).round(2).to_string())

    # --------------------------------------------- 3. permutação dos espectros (substitui o bloco F do 14b)
    perm = []
    cols_sp = ['red', 'swir1', 'swir2', 'ln_jong']
    for it in range(300):
        dp = d0.copy(); idx = rng.permutation(len(dp))
        for c in cols_sp: dp[c] = d0[c].values[idx]
        d, P, _ = cv(dp, 'g150'); e0 = d.y - P['N0']
        perm.append({k: ft(d.y - P[k]) / ft(e0) for k in ['D2b_a+β·E0', 'D2c_E3 4coef', 'D2d_ridge global', 'D3c_a+β·E0 + grassyn (pp)']})
    PM = pd.DataFrame(perm); d, P, _ = cv(d0, 'g150'); e0 = d.y - P['N0']
    pr = pd.DataFrame({'observado': pd.Series({k: ft(d.y - P[k]) / ft(e0) for k in PM.columns}), 'perm_mediana': PM.median(),
                       'perm_p05': PM.quantile(.05), 'perm_p95': PM.quantile(.95)})
    pr['p_unilateral'] = [(PM[k] <= pr.observado[k]).mean() for k in PM.columns]
    pr = pr.round(3); pr.to_csv(os.path.join(S, '14c_permutacao_espectros.csv')); print('\nPERMUTAÇÃO DOS ESPECTROS (300)'); print(pr.to_string())

    # --------------------------------------------- 4. poder do critério principal (simulação)
    d = d0.reset_index(drop=True); gg = d.g150.values; ug = np.unique(gg); y = d.y.values; p0 = P['N0']
    mse0 = np.mean((y - p0) ** 2); pw = []
    for r_alvo in [0.95, 0.90, 0.85, 0.80, 0.70]:
        mse_m = (np.sqrt(mse0) + np.log(r_alvo)) ** 2; lam = 1 - np.sqrt(0.5 * mse_m / mse0); s2 = 0.5 * mse_m
        for frac_grupo in [0.0, 0.5]:
            ok = okw = 0; nsim = 300
            for _ in range(nsim):
                eg = dict(zip(ug, rng.normal(0, np.sqrt(s2 * frac_grupo), len(ug))))
                pm = p0 + lam * (y - p0) + rng.normal(0, np.sqrt(s2 * (1 - frac_grupo)), len(y)) + np.array([eg[g] for g in gg])
                e, e0_ = y - pm, y - p0
                dg = np.array([np.mean(e[gg == u] ** 2) - np.mean(e0_[gg == u] ** 2) for u in ug])
                idx = {u: np.where(gg == u)[0] for u in ug}
                bs = []
                for _b in range(300):
                    s = np.concatenate([idx[u] for u in rng.choice(ug, len(ug))]); bs.append(ft(e[s]) / ft(e0_[s]))
                gan = pm - p0; spg = stats.spearmanr(gan, e0_).correlation
                crit = (np.percentile(bs, 97.5) < 1) and ((dg < 0).sum() > len(ug) / 2) and spg > 0
                ok += crit; okw += stats.wilcoxon(dg, method='exact').pvalue < 0.05 and dg.mean() < 0
            pw.append(dict(razao_verdadeira=r_alvo, erro_correlacionado_no_grupo=frac_grupo, poder_criterio_preregistrado=round(ok / nsim, 2), poder_wilcoxon=round(okw / nsim, 2)))
    PW = pd.DataFrame(pw); PW.to_csv(os.path.join(S, '14c_poder.csv'), index=False); print('\nPODER (12 grupos reais, 52 unidades)'); print(PW.to_string(index=False))

    # --------------------------------------------- 5. piso de erro por unidade
    G2 = GA[GA.teste.astype(str).str.startswith('principal')].copy(); G2['lb'] = np.log(G2.bio_t_ha)
    gq = G2.groupby('uid'); n_i = gq.lb.size(); dev = G2.lb - gq.lb.transform('mean'); mk = gq.lb.transform('size') >= 2
    k_ = int((n_i >= 2).sum()); s2rep = float((dev[mk] ** 2).sum() / (mk.sum() - k_))
    # mediana de n réplicas: var ≈ (π/2)·σ²/n; unidades de fonte publicada (n=1 linha, média de várias parcelas) -> n declarado em 'n'
    nn = d0.set_index('uid').n.reindex(n_i.index).fillna(1).clip(lower=1)
    nn = np.maximum(nn, n_i)
    var_u = np.where(nn > 1, (np.pi / 2) * s2rep / nn, s2rep)
    piso_rep = np.sqrt(np.mean(var_u))
    # compartimento: serapilheira não informada. Fração de serapilheira onde ela veio separada (base consolidada)
    C = SF.ler(os.path.join(R, '01_dados', 'candidatos', '_CONSOLIDADO.csv'))
    sp = pd.to_numeric(C.serapilheira, errors='coerce'); ok_ = (sp > 0) & (C.bio_t_ha > 0)
    dl = np.log((C.bio_t_ha[ok_] + sp[ok_]) / C.bio_t_ha[ok_])
    nao_inf = (GA[GA.teste.astype(str).str.startswith('principal')].groupby('uid').compartimento.first().str.contains('não informada'))
    frac_ni = float(nao_inf.mean())
    # se não se sabe se entrou (prob. 0,5): variância = 0,25·Δ²
    var_comp = frac_ni * 0.25 * float(np.median(dl) ** 2) if len(dl) else 0.0
    piso = pd.DataFrame([
        dict(componente='réplicas dentro da unidade (σ por medição)', n=int(mk.sum()), sd_ln=round(np.sqrt(s2rep), 3), fator=round(np.exp(np.sqrt(s2rep)), 3)),
        dict(componente='réplicas → unidade (mediana de n)', n=len(var_u), sd_ln=round(piso_rep, 3), fator=round(np.exp(piso_rep), 3)),
        dict(componente=f'compartimento: serapilheira não informada ({frac_ni:.0%} das unid.; Δln mediano {np.median(dl):.2f}, n={len(dl)})', n=len(dl), sd_ln=round(np.sqrt(var_comp), 3), fator=round(np.exp(np.sqrt(var_comp)), 3)),
        dict(componente='piso total da unidade (réplicas + compartimento)', n=len(var_u), sd_ln=round(np.sqrt(piso_rep ** 2 + var_comp), 3), fator=round(np.exp(np.sqrt(piso_rep ** 2 + var_comp)), 3)),
        dict(componente='N0 (LOGO 150 km), para comparação', n=len(d0), sd_ln=round(np.log(ft(y - p0)), 3), fator=round(ft(y - p0), 3))])
    piso.to_csv(os.path.join(S, '14c_piso_unidade.csv'), index=False); print('\nPISO'); print(piso.to_string(index=False))

    # --------------------------------------------- 6. variograma dos resíduos com envelope
    U = SF.ler(os.path.join(S, 'unidades.csv')); U['uid'] = ['U%03d' % i for i in range(len(U))]
    U = U.merge(SF.ler(os.path.join(DR, 'pontos_gee_86.csv'))[['uid', 'lat', 'lon']], on='uid')
    Uc = SF.ler(os.path.join(S, 'unidades_cand.csv')); Uc = Uc[Uc.pais == 'BR']
    if 'umido' in Uc: Uc = Uc[Uc.umido == 0]
    A = pd.concat([U[['sitio_id', 'bioma', 'lat', 'lon', 'ln']], Uc[['sitio_id', 'bioma', 'lat', 'lon', 'ln']]])
    st = A.groupby('sitio_id').agg(bioma=('bioma', 'first'), lat=('lat', 'median'), lon=('lon', 'median'), ln=('ln', 'median')).reset_index()
    st['res'] = st.ln - st.groupby('bioma').ln.transform('median')
    la, lo = np.radians(st.lat.values), np.radians(st.lon.values)
    I, J = np.triu_indices(len(st), 1)
    a = np.sin((la[J] - la[I]) / 2) ** 2 + np.cos(la[I]) * np.cos(la[J]) * np.sin((lo[J] - lo[I]) / 2) ** 2
    dist = 2 * 6371 * np.arcsin(np.sqrt(a)); mesmo = st.bioma.values[I] == st.bioma.values[J]
    bins = [0, 10, 25, 50, 100, 150, 300, 600, 1000, 5000]
    def gam(res):
        g = 0.5 * (res[I] - res[J]) ** 2
        return np.array([g[mesmo & (dist >= bins[i]) & (dist < bins[i + 1])].mean() for i in range(len(bins) - 1)])
    obs = gam(st.res.values)
    envs = []
    for _ in range(500):
        r_ = st.res.values.copy()
        for b in st.bioma.unique():
            q = np.where(st.bioma.values == b)[0]; r_[q] = rng.permutation(r_[q])
        envs.append(gam(r_))
    envs = np.array(envs)
    VG = pd.DataFrame(dict(km=[f'{bins[i]}–{bins[i+1]}' for i in range(len(bins) - 1)],
                           pares=[int((mesmo & (dist >= bins[i]) & (dist < bins[i + 1])).sum()) for i in range(len(bins) - 1)],
                           gamma=obs.round(3), env_p025=np.nanpercentile(envs, 2.5, 0).round(3), env_p975=np.nanpercentile(envs, 97.5, 0).round(3),
                           p_menor=[round(np.mean(envs[:, i] <= obs[i]), 3) for i in range(len(obs))]))
    VG.to_csv(os.path.join(S, '14c_variograma_residuos.csv'), index=False)
    print(f'\nVARIOGRAMA (resíduo da mediana do bioma, {len(st)} sítios BR, pares do mesmo bioma; variância {st.res.var():.3f})'); print(VG.to_string(index=False))

    # --------------------------------------------- 7. domínio de calibração (faixa espectral dos dados de calibração do Jong)
    bg = d0[d0.sitio_id.str.startswith(tuple(SF.codigos('calibracao_jong')))]
    fora = np.zeros(len(d0), bool)
    for c in ['red', 'swir1', 'swir2']: fora |= (d0[c] < bg[c].min()) | (d0[c] > bg[c].max())
    dom = d0.assign(fora=fora).groupby('bioma').fora.agg(['sum', 'size'])
    print('\nUnidades fora da faixa espectral das 8 unidades de calibração do Jong (red/swir1/swir2):'); print(dom.to_string())
    dom.to_csv(os.path.join(S, '14c_dominio_bage.csv'))
