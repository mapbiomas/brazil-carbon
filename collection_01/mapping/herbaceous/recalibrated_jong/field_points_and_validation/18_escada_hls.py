"""Exploratório: escada de modelos com HLS. Não substitui o teste principal.

Base do Brasil = modelo Jong com os coeficientes originais + HLS (espaço ETM+ via Roy 2016) + carbono = 0,47 × MS (IPCC).
Escada (todas comparadas ao N0 = mediana do ln por bioma, e ao degrau anterior):
  1   E0 Jong original
  2a  Brasil: só nível (1 parâmetro)       2b  Brasil: a + β·lnE0       2c  Brasil: 4 coeficientes (red, swir1, swir2)
  3a  bioma: intercepto por bioma          3b  bioma: a + β·lnE0 por bioma, pooling parcial (λ aninhado)
  3c  bioma: 4 coeficientes por bioma, pooling parcial (λ aninhado)
  4   outros: cada índice + bioma; melhor combinação de 1–2 índices (escolha aninhada); ridge com tudo (λ aninhado);
      nível por bioma com pooling parcial (NH)
Bases: (A) só HLS (ano >= 2013) ; (B) HLS >= 2013 + Landsat-Roy < 2013 (sem cena HLS no mês -> Landsat-Roy, marcado).
       (C, sensibilidade) "pixel verdadeiro": base 599 reagrupada por coordenada de medição.
Unidades e filtros = v2 (janela 0, n_cenas >= 1, pureza >= 8/9, sem úmidos, só BR). LOGO 150 km. IC por bootstrap de grupos.
Saídas: 03_saidas/18_*.csv, 18_*.png, 18_coeficientes.csv.
"""
import os, re, json, itertools, warnings, numpy as np, pandas as pd
import selecao_fontes as SF
warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
rng = np.random.default_rng(20261209)
FC = 0.47
IDX = ['ndvi', 'evi', 'savi', 'msavi', 'ndmi', 'nbr', 'ndti', 'sti']
BANDS = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
VARS = BANDS + ['bio_eliana'] + IDX

# ------------------------------------------------------------------ dados
U = pd.read_csv(os.path.join(DR, '14_base_auditoria.csv'))      # unidades v2 (14a reproduz 10_validacao_v2)
GA = pd.read_csv(os.path.join(S, 'conferencia_unidades_medicoes.csv'))
ordem = {'completa': 0, 'parcial': 1, 'compartimento': 2}
GA['conf'] = GA.conferencia.str.split(':').str[0].str.strip()
U['conf'] = U.uid.map(GA.groupby('uid').conf.agg(lambda s: max(s, key=lambda c: ordem.get(c, 1))))
U['maior_fonte'] = U.uid.map(GA.groupby('uid').fonte_codigo.agg(lambda s: s.astype(str).str.startswith(tuple(SF.codigos('maior_fonte'))).any())).fillna(False).astype(bool)
U['bage'] = U.sitio_id.str.startswith('FONSECA_2004')
U = U[U.f_principal_BR].copy()
U = U.drop(columns=[c for c in ['bio_eliana', 'red', 'swir1', 'swir2', 'n_cenas', 'janela', 'ln_eli', 'ndti'] if c in U])

def le_ext(src):
    x = pd.concat([pd.read_csv(os.path.join(DR, f'extracao_idx_{src}_599.csv')), pd.read_csv(os.path.join(DR, f'extracao_idx_{src}_cand.csv'))], ignore_index=True)
    x['latr'] = x.lat.round(4); x['lonr'] = x.lon.round(4); return x

def anexa(u, x):
    """espectro por unidade: candidatos por uid; base por coordenada exata; se a unidade junta medições de várias
    coordenadas (sítios FF), média dos pixels das medições do mesmo sítio×ano×mês (marcado multi_pixel)."""
    c = u[u.origem == 'nova'].merge(x[['uid'] + VARS + ['n_cenas', 'janela']], on='uid', how='left')
    b = u[u.origem == 'base']
    xb = x[x.janela == 0]
    e1 = b.merge(xb.groupby(['latr', 'lonr', 'ano', 'mes'])[VARS + ['n_cenas', 'janela']].mean().reset_index(), on=['latr', 'lonr', 'ano', 'mes'], how='left')
    e1['multi_pixel'] = False
    falta = e1.bio_eliana.isna()
    if falta.any():
        e2 = b[falta.values].merge(xb.groupby(['sitio_id', 'ano', 'mes'])[VARS + ['n_cenas', 'janela']].mean().reset_index(), on=['sitio_id', 'ano', 'mes'], how='left')
        e2['multi_pixel'] = True
        e1 = pd.concat([e1[~falta], e2], ignore_index=True)
    c['multi_pixel'] = False
    o = pd.concat([c, e1], ignore_index=True)
    o['ok'] = (o.janela == 0) & (o.n_cenas >= 1) & o.bio_eliana.notna()
    return o

HLS, LS = le_ext('hls'), le_ext('landsat')
uh, ul = anexa(U, HLS), anexa(U, LS)
uh = uh.set_index('uid'); ul = ul.set_index('uid')
A = uh[(uh.ano >= 2013) & uh.ok].reset_index(); A['sensor'] = 'HLS'
Bl = []
for uid, r in ul.iterrows():
    if r.ano >= 2013 and uid in uh.index and uh.loc[uid, 'ok']:
        q = uh.loc[uid].copy(); q['sensor'] = 'HLS'
    elif r.ok:
        q = r.copy(); q['sensor'] = 'Landsat-Roy' if r.ano < 2013 else 'Landsat-Roy (sem HLS no mês)'
    else: continue
    q['uid'] = uid; Bl.append(q)
Bb = pd.DataFrame(Bl).reset_index(drop=True)

def prep(d):
    d = d.copy()
    for c in VARS + ['y', 'ano', 'g150']: d[c] = pd.to_numeric(d[c], errors='coerce')
    d['lnE0'] = np.log(d.bio_eliana)
    return d.dropna(subset=['y', 'lnE0', 'red', 'swir1', 'swir2']).reset_index(drop=True)
A, Bb = prep(A), prep(Bb)

# (C) pixel verdadeiro: base 599 reagrupada por coordenada da medição (só medições dos sítio×ano×mês das unidades base do principal)
s = open(os.path.join(DR, 'dados.js'), encoding='utf-8').read()
js = json.loads(re.search(r'window\.PC\s*=\s*(\{.*\})\s*;?\s*$', s, re.S).group(1))
M = pd.DataFrame(js['pontos'], columns=js['campos']); M = M[pd.to_numeric(M.bio, errors='coerce') > 0].copy()
M['bio'] = M.bio.astype(float)
M = M.dropna(subset=['ano', 'mes']); M['ano'] = M.ano.astype(int); M['mes'] = M.mes.astype(int)
pur = pd.read_csv(os.path.join(DR, 'extracao_mensal_599.csv'))[['uid', 'pureza']].rename(columns={'uid': 'id'})
M = M.merge(pur, on='id', how='left')
ub = U[U.origem == 'base'][['sitio_id', 'ano', 'mes', 'g150', 'bioma', 'conf', 'maior_fonte', 'bage', 'tipo']]
M = M.merge(ub, on=['sitio_id', 'ano', 'mes'], suffixes=('_m', ''))
M['latr'] = M.lat.astype(float).round(4); M['lonr'] = M.lon.astype(float).round(4)
M = M[M.pureza >= 8 / 9 - 1e-9]
PX = (M.groupby(['sitio_id', 'latr', 'lonr', 'ano', 'mes'])
        .agg(y=('bio', lambda v: np.log(np.median(v) * 1000)), n=('bio', 'size'), g150=('g150', 'first'), bioma=('bioma', 'first'),
             conf=('conf', 'first'), maior_fonte=('maior_fonte', 'first'), bage=('bage', 'first'), tipo=('tipo', 'first')).reset_index())
def px_espectro(d):
    out = []
    for _, r in d.iterrows():
        src = HLS if r.ano >= 2013 else LS
        q = src[(src.latr == r.latr) & (src.lonr == r.lonr) & (src.ano == r.ano) & (src.mes == r.mes) & (src.janela == 0) & (src.n_cenas >= 1)]
        if len(q) == 0 and r.ano >= 2013:
            q = LS[(LS.latr == r.latr) & (LS.lonr == r.lonr) & (LS.ano == r.ano) & (LS.mes == r.mes) & (LS.janela == 0) & (LS.n_cenas >= 1)]
        if len(q): out.append(dict(r) | q[VARS].iloc[0].to_dict())
    return pd.DataFrame(out)
PXs = px_espectro(PX)
Cn = Bb[Bb.origem == 'nova']
C = prep(pd.concat([PXs, Cn[[c for c in Cn.columns if c in PXs.columns or c in VARS]]], ignore_index=True))
C['uid'] = ['P%03d' % i for i in range(len(C))]

# ------------------------------------------------------------------ modelos
LAMS = [0.3, 1, 3, 10, 30, 100, 1e9]

def pen_fit(tr, feats, lam, dev_slopes=True, dev_int=True, offset=None, bios_pen=None):
    """y = (a + α_b) + Σ (β_k + δ_bk)·x_k  [+ offset], penalidade λ em α_b, δ_bk (pooling parcial para o global)."""
    mu = tr[feats].mean().values if feats else np.array([]); sd = tr[feats].std().replace(0, 1).values if feats else np.array([])
    Xc = (tr[feats].values - mu) / sd if feats else np.zeros((len(tr), 0))
    bios = sorted(tr.bioma.unique())
    cols = [np.ones(len(tr))] + [Xc[:, k] for k in range(Xc.shape[1])]; pen = [0] + [0] * Xc.shape[1]
    for b in bios:
        I = (tr.bioma == b).values.astype(float)
        if dev_int: cols.append(I); pen.append(lam)
        if dev_slopes:
            for k in range(Xc.shape[1]): cols.append(I * Xc[:, k]); pen.append(lam)
    X = np.column_stack(cols); yy = tr.y.values - (offset(tr) if offset else 0)
    coef = np.linalg.solve(X.T @ X + np.diag(pen) + 1e-9 * np.eye(X.shape[1]), X.T @ yy)
    def pred(te):
        Xt = (te[feats].values - mu) / sd if feats else np.zeros((len(te), 0))
        p = coef[0] + Xt @ coef[1:1 + Xt.shape[1]]
        j = 1 + Xt.shape[1]
        for b in bios:
            I = (te.bioma == b).values.astype(float)
            if dev_int: p = p + I * coef[j]; j += 1
            if dev_slopes:
                for k in range(Xt.shape[1]): p = p + I * Xt[:, k] * coef[j]; j += 1
        return p + (offset(te) if offset else 0)
    # coeficientes em escala original, por bioma
    nf = len(feats); tab = []
    j = 1 + nf; dev = {}
    for b in bios:
        a_ = coef[j] if dev_int else 0.0; j += dev_int
        d_ = coef[j:j + nf] if dev_slopes else np.zeros(nf); j += nf if dev_slopes else 0
        dev[b] = (a_, d_)
    for b in ['(global)'] + bios:
        a_, d_ = (0.0, np.zeros(nf)) if b == '(global)' else dev[b]
        beta = (coef[1:1 + nf] + d_) / sd if nf else np.array([])
        icp = coef[0] + a_ - (beta * mu).sum() if nf else coef[0] + a_
        tab.append(dict(bioma=b, intercepto=icp, **{f'b_{f}': v for f, v in zip(feats, beta)}))
    return pred, tab

def nested_lam(tr, gcol, mk):
    """escolhe λ por LOGO interno (só treino)"""
    gs = tr[gcol].unique()
    if len(gs) < 3: return LAMS[-1]
    best, bl = np.inf, LAMS[-1]
    for l in LAMS:
        se = 0.0
        for g in gs:
            t = (tr[gcol] == g).values
            f, _ = mk(tr[~t], l); se += np.sum((tr.y.values[t] - f(tr[t])) ** 2)
        if se < best: best, bl = se, l
    return bl

COMBOS = [[i] for i in ['lnE0'] + IDX] + [list(c) for c in itertools.combinations(['lnE0'] + IDX, 2)]

def degraus(tr, gcol, inner=True):
    """devolve {nome: (pred_fn, tabela_coef, extra)} ajustado em tr"""
    M_ = {}
    mb = tr.groupby('bioma').y.median(); gl = tr.y.median()
    M_['N0'] = (lambda te, mb=mb, gl=gl: np.array([mb.get(b, gl) for b in te.bioma]), [dict(bioma=b, intercepto=v) for b, v in mb.items()], '')
    M_['1 E0 fiel'] = (lambda te: te.lnE0.values, [dict(bioma='(global)', intercepto=5.8195, b_red=26.1616, b_swir1=21.6240, b_swir2=-48.9521)], 'coef. originais')
    a = (tr.y - tr.lnE0).mean()
    M_['2a Brasil: nível'] = (lambda te, a=a: te.lnE0.values + a, [dict(bioma='(global)', intercepto=5.8195 + a, b_red=26.1616, b_swir1=21.6240, b_swir2=-48.9521)], f'a={a:.3f}')
    f, t = pen_fit(tr, ['lnE0'], 1e9, dev_slopes=False, dev_int=False); M_['2b Brasil: a+β·E0'] = (f, t[:1], '')
    f, t = pen_fit(tr, ['red', 'swir1', 'swir2'], 1e9, dev_slopes=False, dev_int=False); M_['2c Brasil: 4 coef'] = (f, t[:1], '')
    rb = (tr.y - tr.lnE0).groupby(tr.bioma).mean()
    M_['3a bioma: intercepto'] = (lambda te, rb=rb, a=a: te.lnE0.values + np.array([rb.get(b, a) for b in te.bioma]),
                                  [dict(bioma=b, intercepto=5.8195 + v, b_red=26.1616, b_swir1=21.6240, b_swir2=-48.9521) for b, v in rb.items()], '')
    for nm, feats in [('3b bioma: a+β·E0 (pp)', ['lnE0']), ('3c bioma: 4 coef (pp)', ['red', 'swir1', 'swir2'])]:
        mk = lambda d, l, feats=feats: pen_fit(d, feats, l)
        l = nested_lam(tr, gcol, mk) if inner else 10
        f, t = mk(tr, l); M_[nm] = (f, t, f'λ={l:g}')
    # 4: índices + bioma (inclinação comum, intercepto por bioma quase livre)
    for ix in ['lnE0'] + IDX:
        f, t = pen_fit(tr, [ix], 1e-3, dev_slopes=False); M_[f'4 {ix}+bioma'] = (f, t, '')
    if inner:
        gs = tr[gcol].unique(); best, bc = np.inf, COMBOS[0]
        for cb in COMBOS:
            se = sum(np.sum((tr.y.values[(tr[gcol] == g).values] - pen_fit(tr[(tr[gcol] != g).values], cb, 1e-3, dev_slopes=False)[0](tr[(tr[gcol] == g).values])) ** 2) for g in gs)
            if se < best: best, bc = se, cb
    else: bc = ['lnE0', 'ndti']
    f, t = pen_fit(tr, bc, 1e-3, dev_slopes=False); M_['4 melhor 1-2 índices (aninhado)'] = (f, t, '+'.join(bc))
    allf = BANDS + IDX + ['lnE0']
    def mk_r(d, l):  # ridge: interceptos por bioma quase livres, inclinações comuns penalizadas
        fn, tb = pen_fit(d, [], 1e-3, dev_slopes=False)
        res = d.assign(y=d.y - fn(d))
        mu, sd = d[allf].mean().values, d[allf].std().replace(0, 1).values
        Z = (d[allf].values - mu) / sd; b = np.linalg.solve(Z.T @ Z + l * np.eye(len(allf)), Z.T @ (res.y.values - res.y.mean()))
        return (lambda te: fn(te) + res.y.mean() + ((te[allf].values - mu) / sd) @ b), tb + [dict(bioma='(inclinações)', **{f'b_{k}': v for k, v in zip(allf, b / sd)})]
    LR = [1, 3, 10, 30, 100, 300, 1000, 1e4]
    if inner and tr[gcol].nunique() >= 3:
        best, lr = np.inf, LR[-1]
        for l in LR:
            se = sum(np.sum((tr.y.values[(tr[gcol] == g).values] - mk_r(tr[(tr[gcol] != g).values], l)[0](tr[(tr[gcol] == g).values])) ** 2) for g in tr[gcol].unique())
            if se < best: best, lr = se, l
    else: lr = 100
    f, t = mk_r(tr, lr); M_['4 ridge tudo+bioma (aninhado)'] = (f, t, f'λ={lr:g}')
    f, t = pen_fit(tr, [], 3.0, dev_slopes=False)   # NH: nível do bioma com pooling parcial (λ fixo, equivale a ~3 unidades de prior)
    M_['4 NH nível bioma pooling'] = (f, t, '')
    return M_

ORDEM = None
ANT = {'1 E0 fiel': 'N0', '2a Brasil: nível': '1 E0 fiel', '2b Brasil: a+β·E0': '1 E0 fiel', '2c Brasil: 4 coef': '1 E0 fiel',
       '3a bioma: intercepto': '2a Brasil: nível', '3b bioma: a+β·E0 (pp)': '2b Brasil: a+β·E0', '3c bioma: 4 coef (pp)': '2c Brasil: 4 coef'}

def logo(d, gcol='g150'):
    global ORDEM
    P, PT, info = {}, {}, []
    for g in d[gcol].unique():
        te = (d[gcol] == g).values; tr, ts = d[~te], d[te]
        Mm = degraus(tr, gcol)
        if ORDEM is None: ORDEM = list(Mm.keys())
        for k, (f, t, ex) in Mm.items():
            P.setdefault(k, np.full(len(d), np.nan))[te] = f(ts)
            sm = 1.0 if k == '1 E0 fiel' else np.mean(np.exp(tr.y.values - f(tr)))   # Duan no treino
            PT.setdefault(k, np.full(len(d), np.nan))[te] = np.exp(f(ts)) * sm / 1000
            info.append(dict(grupo=g, modelo=k, extra=ex))
        ari = (np.exp(tr.y) / 1000).groupby(tr.bioma).mean(); gm = (np.exp(tr.y) / 1000).mean()
        PT.setdefault('N0 média aritmética', np.full(len(d), np.nan))[te] = [ari.get(b, gm) for b in ts.bioma]
    return P, PT, pd.DataFrame(info)

def ftf(e): return float(np.exp(np.sqrt(np.mean(np.square(e)))))
def perm(dg):
    nz = dg[dg != 0]
    if len(nz) == 0 or len(nz) > 16: return np.nan
    sig = np.array(list(itertools.product([1, -1], repeat=len(nz)))); return float(np.mean(np.abs(sig @ nz) >= abs(nz.sum()) - 1e-12))

def metricas(d, P, rot, gcol='g150', nboot=2000):
    y, gg = d.y.values, d[gcol].values; ug = np.unique(gg); idx = {u: np.where(gg == u)[0] for u in ug}
    msg = lambda p: np.array([np.mean((y[idx[u]] - p[idx[u]]) ** 2) for u in ug])
    bsi = [np.concatenate([idx[u] for u in rng.choice(ug, len(ug))]) for _ in range(nboot)]
    out = []
    for k in ORDEM:
        p = P[k]; e = y - p; e0 = y - P['N0']; m, m0 = msg(p), msg(P['N0'])
        r = dict(base=rot, degrau=k, n=len(y), grupos=len(ug), fator_unid=ftf(e), fator_grupo=float(np.exp(np.sqrt(m.mean()))),
                 vies_prev_menos_obs=float(-e.mean()), razao_N0=ftf(e) / ftf(e0))
        if k != 'N0':
            bs = [ftf(e[s]) / ftf(e0[s]) for s in bsi]; r['ic_lo'], r['ic_hi'] = np.percentile(bs, [2.5, 97.5])
            r['grupos_melhor_N0'] = f'{int(((m - m0) < 0).sum())}/{len(ug)}'; r['p_perm_N0'] = perm(m - m0)
        a = ANT.get(k) or ('3a bioma: intercepto' if k.startswith('4') else None)
        if a:
            pa = P[a]; ea = y - pa; ma = msg(pa)
            r['vs'] = a; r['razao_anterior'] = ftf(e) / ftf(ea)
            bs = [ftf(e[s]) / ftf(ea[s]) for s in bsi[:500]]; r['ic_ant_lo'], r['ic_ant_hi'] = np.percentile(bs, [2.5, 97.5])
            r['grupos_melhor_ant'] = f'{int(((m - ma) < 0).sum())}/{len(ug)}'; r['p_perm_ant'] = perm(m - ma)
        out.append(r)
    return out

def por_bioma(d, P, rot):
    out = []
    for b, q in d.groupby('bioma'):
        i = q.index.values; e0 = d.y.values[i] - P['N0'][i]
        for k in ORDEM:
            e = d.y.values[i] - P[k][i]
            out.append(dict(base=rot, bioma=b, n=len(i), grupos=q.g150.nunique(), degrau=k, fator=ftf(e), razao_N0=ftf(e) / ftf(e0), vies_prev_menos_obs=float(-e.mean())))
    return out

def estoque(d, PT, rot):
    y = np.exp(d.y.values) / 1000; out = []
    for k in ['N0 média aritmética'] + ORDEM:
        p = PT[k]
        out.append(dict(base=rot, previsao=k + (' (exp, sem Duan)' if k == '1 E0 fiel' else '' if k == 'N0 média aritmética' else ' (×Duan)'),
                        obs_media_tMS=y.mean(), prev_media_tMS=p.mean(), obs_media_tC=FC * y.mean(), prev_media_tC=FC * p.mean(),
                        vies_total_pct=100 * (p.sum() / y.sum() - 1), rmse_tMS=np.sqrt(np.mean((p - y) ** 2)), mae_tMS=np.mean(np.abs(p - y))))
    return out

if __name__ == '__main__':
    pd.set_option('display.width', 260); pd.set_option('display.max_columns', 30); pd.set_option('display.float_format', lambda v: f'{v:.3f}')
    print('Base A (só HLS):', len(A), 'unid.,', A.g150.nunique(), 'grupos | multi_pixel', int(A.multi_pixel.sum()))
    print('Base B (HLS+Landsat-Roy):', len(Bb), 'unid.,', Bb.g150.nunique(), 'grupos |', Bb.sensor.value_counts().to_dict(), '| multi_pixel', int(Bb.multi_pixel.sum()))
    print('Base C (pixel verdadeiro):', len(C), 'unid.,', C.g150.nunique(), 'grupos')
    # o teste sem os dados de calibração do Jong existe porque eles não são independentes para o E0
    BASES = [('A só HLS', A), ('B HLS+Landsat-Roy', Bb),
             ('B sem a maior fonte', Bb[~Bb.maior_fonte.astype(bool)]), ('B só conferência completa', Bb[Bb.conf == 'completa']), ('B sem os dados de calibração do Jong', Bb[~Bb.bage.astype(bool)]),
             ('A só conferência completa', A[A.conf == 'completa']), ('C pixel verdadeiro', C)]
    MET, BIO, EST, INF, PRED = [], [], [], [], {}
    for rot, d in BASES:
        d = d.reset_index(drop=True)
        if d.g150.nunique() < 4: print('pula', rot); continue
        P, PT, inf = logo(d)
        MET += metricas(d, P, rot, nboot=2000 if rot in ('A só HLS', 'B HLS+Landsat-Roy') else 500)
        BIO += por_bioma(d, P, rot); EST += estoque(d, PT, rot); inf['base'] = rot; INF.append(inf)
        PRED[rot] = (d, P, PT)
        print('ok', rot)
    MT = pd.DataFrame(MET); MT.to_csv(os.path.join(S, '18_escada_metricas.csv'), index=False)
    BT = pd.DataFrame(BIO); BT.to_csv(os.path.join(S, '18_escada_por_bioma.csv'), index=False)
    ET = pd.DataFrame(EST); ET.to_csv(os.path.join(S, '18_estoque.csv'), index=False)
    IT = pd.concat(INF); IT.to_csv(os.path.join(S, '18_escolhas_por_dobra.csv'), index=False)
    for rot in ['A só HLS', 'B HLS+Landsat-Roy']:
        d, P, PT = PRED[rot]
        out = d[['uid', 'sitio_id', 'bioma', 'ano', 'mes', 'g150', 'y']].copy()
        for k in ORDEM: out[k] = P[k]
        out.to_csv(os.path.join(DR, f'18_previsoes_{rot[0]}.csv'), index=False)
    print(MT.to_string(index=False)); print(ET[ET.base.isin(['A só HLS', 'B HLS+Landsat-Roy'])].to_string(index=False))
    print(IT[IT.modelo.str.contains('aninhado|pp')].groupby(['base', 'modelo']).extra.agg(lambda s: s.value_counts().to_dict()).to_string())

    # ---------------- coeficientes ajustados em TODOS os dados (o que seria exportado)
    CO = []
    for rot, d in [('A só HLS', A), ('B HLS+Landsat-Roy', Bb)]:
        Mm = degraus(d.reset_index(drop=True), 'g150')
        for k, (f, t, ex) in Mm.items():
            sm = 1.0 if k == '1 E0 fiel' else float(np.mean(np.exp(d.y.values - f(d))))
            for row in t: CO.append(dict(base=rot, degrau=k, escolha=ex, duan=sm, fator_C=FC, **row))
    CO = pd.DataFrame(CO); CO.to_csv(os.path.join(S, '18_coeficientes.csv'), index=False)

    # ---------------- gráficos
    cores = {'Amazônia': '#1b9e77', 'Cerrado': '#d95f02', 'Mata Atlântica': '#7570b3', 'Pampa': '#e7298a', 'Pantanal': '#66a61e', 'Caatinga': '#e6ab02'}
    MAIN = ['N0', '1 E0 fiel', '2a Brasil: nível', '2b Brasil: a+β·E0', '2c Brasil: 4 coef', '3a bioma: intercepto', '3b bioma: a+β·E0 (pp)', '3c bioma: 4 coef (pp)',
            '4 melhor 1-2 índices (aninhado)', '4 ridge tudo+bioma (aninhado)', '4 ndvi+bioma', '4 NH nível bioma pooling']
    for rot in ['A só HLS', 'B HLS+Landsat-Roy']:
        d, P, PT = PRED[rot]; y = np.exp(d.y.values) / 1000
        fig, ax = plt.subplots(3, 4, figsize=(16, 12)); ax = ax.ravel()
        lim = max(y.max(), 1) * 1.1
        for i, k in enumerate(MAIN):
            p = PT[k]; a_ = ax[i]
            for b in d.bioma.unique():
                q = (d.bioma == b).values; a_.scatter(y[q], np.clip(p[q], 0, lim * 1.5), s=22, c=cores.get(b, 'grey'), label=b, alpha=.8, edgecolor='k', lw=.3)
            a_.plot([0, lim], [0, lim], 'k--', lw=.8); a_.set_xlim(0, lim); a_.set_ylim(0, lim)
            r = MT[(MT.base == rot) & (MT.degrau == k)].iloc[0]
            a_.set_title(f'{k}\nfator ×{r.fator_unid:.2f} | razão vs N0 {r.razao_N0:.2f}', fontsize=9)
            a_.set_xlabel('observado (t MS/ha)', fontsize=8); a_.set_ylabel('previsto LOGO (t MS/ha)', fontsize=8)
            n_fora = int((p > lim).sum())
            if n_fora: a_.text(.02, .92, f'{n_fora} ponto(s) acima do eixo', transform=a_.transAxes, fontsize=7)
        ax[0].legend(fontsize=7, loc='lower right')
        fig.suptitle(f'Observado × previsto (validação deixando um grupo de 150 km de fora) — base {rot}. Eixos lineares, t MS/ha (C = 0,47 × MS)', fontsize=11)
        fig.tight_layout(); fig.savefig(os.path.join(S, f'18_obs_prev_{rot[0]}.png'), dpi=130); plt.close(fig)
        # barras
        q = MT[(MT.base == rot)].set_index('degrau').loc[ORDEM]
        fig, a_ = plt.subplots(figsize=(11, 7))
        yy = np.arange(len(q))[::-1]
        XM = 3.0
        rz = q.razao_N0.clip(upper=XM)
        a_.barh(yy, rz, color=['grey' if k == 'N0' else '#3182bd' if k[0] in '123' else '#9ecae1' for k in q.index])
        lo, hi = q.ic_lo.fillna(q.razao_N0).clip(upper=XM), q.ic_hi.fillna(q.razao_N0).clip(upper=XM)
        a_.errorbar(rz, yy, xerr=[(rz - lo).clip(lower=0), (hi - rz).clip(lower=0)], fmt='none', ecolor='k', capsize=3)
        a_.axvline(1, color='r', ls='--'); a_.set_yticks(yy); a_.set_yticklabels(q.index, fontsize=8)
        a_.set_xlim(0, XM + 0.6)
        for i_, (k, r) in enumerate(q.iterrows()):
            tx = f'×{r.fator_unid:.2f}' + (f'  (razão {r.razao_N0:.2f}, barra cortada)' if r.razao_N0 > XM else '')
            a_.text(min(max(hi.iloc[i_], rz.iloc[i_]), XM) + 0.03, yy[i_], tx, va='center', fontsize=7)
        a_.set_xlabel('razão do fator típico de erro vs N0 (mediana do bioma); <1 = melhor. Barras = IC 95% bootstrap de grupos. Rótulo = fator típico')
        a_.set_title(f'Escada — base {rot} ({int(q.n.iloc[0])} unidades, {int(q.grupos.iloc[0])} grupos de 150 km). Linha vermelha = N0')
        fig.tight_layout(); fig.savefig(os.path.join(S, f'18_barras_{rot[0]}.png'), dpi=130); plt.close(fig)
        # mapa de calor
        h = BT[BT.base == rot].pivot_table(index='degrau', columns='bioma', values='razao_N0').loc[ORDEM]
        ng = BT[BT.base == rot].groupby('bioma').grupos.first()
        fig, a_ = plt.subplots(figsize=(9, 9))
        im = a_.imshow(np.log(h.values), cmap='RdBu_r', vmin=-np.log(4), vmax=np.log(4), aspect='auto')
        a_.set_xticks(range(h.shape[1])); a_.set_xticklabels([f'{c}\n({ng[c]} grupo{"s" if ng[c] > 1 else ""})' for c in h.columns], fontsize=8)
        a_.set_yticks(range(h.shape[0])); a_.set_yticklabels(h.index, fontsize=8)
        for i_ in range(h.shape[0]):
            for j_ in range(h.shape[1]):
                v = h.values[i_, j_]
                if v == v: a_.text(j_, i_, f'{v:.2f}', ha='center', va='center', fontsize=7)
        cb = fig.colorbar(im, ticks=np.log([0.25, 0.5, 1, 2, 4])); cb.ax.set_yticklabels(['0,25', '0,5', '1', '2', '4'])
        a_.set_title(f'Razão do fator de erro vs N0 por bioma (azul = melhor que a mediana do bioma) — base {rot}', fontsize=9)
        fig.tight_layout(); fig.savefig(os.path.join(S, f'18_calor_{rot[0]}.png'), dpi=130); plt.close(fig)
    print('gráficos ok')
