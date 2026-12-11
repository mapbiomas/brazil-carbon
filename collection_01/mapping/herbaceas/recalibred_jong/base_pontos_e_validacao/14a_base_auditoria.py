"""[EXPLORATÓRIO — revisão do método, 08/12/2026] Reconstrói a base usada por 10_validacao_v2.py (modo vizinhos)
SEM alterar nada do script original, e salva uma tabela única com filtros e grupos para as análises 14_*.
Também reproduz os números já reportados (N0, E0, E3 no principal só BR, 150 km) para conferir que a base é a mesma.

Saída: 01_dados/restrito/14_base_auditoria.csv  (dados restritos: fica em restrito/)
"""
import os, glob, numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')

# --- cópia fiel do bloco de montagem de 10_validacao_v2.py (modo vizinhos) ---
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

def junta(base, pad):
    fs = [os.path.join(DR, base)] + sorted(glob.glob(os.path.join(DR, pad)))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
Uc = pd.read_csv(os.path.join(S, 'unidades_cand.csv'))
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
keep = list(dict.fromkeys([c for c in d0.columns if c in d1.columns] + ['n', 'fonte']))
d0 = pd.concat([d0, d1[[c for c in keep if c in d1.columns]]], ignore_index=True)
d0['tipo'] = d0.tipo.fillna('fora_do_mapa')

sit = d0.groupby('sitio_id')[['lat', 'lon']].median()
la, lo = np.radians(sit.lat.values), np.radians(sit.lon.values)
dd = []
for i in range(len(sit)):
    for j in range(i + 1, len(sit)):
        a = np.sin((la[j] - la[i]) / 2) ** 2 + np.cos(la[i]) * np.cos(la[j]) * np.sin((lo[j] - lo[i]) / 2) ** 2
        dd.append(2 * 6371 * np.arcsin(np.sqrt(a)))
Z = linkage(np.array(dd), 'single')
for km in [50, 150, 300]:
    d0 = d0.merge(pd.Series(fcluster(Z, km, 'distance'), index=sit.index, name=f'g{km}'), left_on='sitio_id', right_index=True)

base = d0[(d0.janela == 0) & (d0.n_cenas >= 1)].copy()
pur = base.pureza >= 8 / 9 - 1e-9; pur4 = base.pureza_c4 >= 8 / 9 - 1e-9
base['f_principal_BR'] = pur & (base.umido == 0) & (base.pais == 'BR')
base['f_viz'] = pur & (base.umido == 0)
base['f_viz_savana'] = pur4 & (base.umido == 0)
base['f_principal_BR_savana'] = pur4 & (base.umido == 0) & (base.pais == 'BR')
base['f_BR_umidos'] = pur & (base.pais == 'BR')
base.to_csv(os.path.join(DR, '14_base_auditoria.csv'), index=False)

# conferência com o reportado (principal só BR, 150 km): N0 1,83 ; E0 6,28 ; E3 razão 1,17
d = base[base.f_principal_BR].reset_index(drop=True)
p0, pe3 = np.full(len(d), np.nan), np.full(len(d), np.nan)
for g in d.g150.unique():
    te = (d.g150 == g).values; tr = d[~te]
    mb = tr.groupby('bioma').y.median()
    p0[te] = [mb.get(b, tr.y.median()) for b in d.bioma[te]]
    A = np.column_stack([np.ones(len(tr)), tr.red, tr.swir1, tr.swir2]); c3, *_ = np.linalg.lstsq(A, tr.y.values, rcond=None)
    pe3[te] = np.column_stack([np.ones(te.sum()), d.red[te], d.swir1[te], d.swir2[te]]) @ c3
ft = lambda e: np.exp(np.sqrt(np.mean(e ** 2)))
print('n =', len(d), 'grupos =', d.g150.nunique(), 'sítios =', d.sitio_id.nunique())
print('N0 %.2f  E0 %.2f  E3/N0 %.2f' % (ft(d.y - p0), ft(d.y - d.ln_eli), ft(d.y - pe3) / ft(d.y - p0)))
print(d.groupby(['bioma', 'g150']).agg(n=('y', 'size'), sitios=('sitio_id', 'nunique'), fontes=('sitio_id', lambda s: s.str.split(':').str[0].nunique())).to_string())
