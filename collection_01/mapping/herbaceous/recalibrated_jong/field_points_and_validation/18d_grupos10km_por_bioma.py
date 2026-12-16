"""Exploratório. Pergunta: 150 km ou 10 km? E quanto o Jong recalibrado (3b) difere do Jong original por bioma.
Base E da 18c (Col.11, +4, +15 pela regra, +33 úmido, sem filtro de úmido). Agrupamento single-linkage a 10 km vs 150 km.
Saídas: 03_saidas/18d_*.csv, 18d_log.txt
"""
import os, importlib.util, numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m18c', os.path.join(D, '18c_escada_classes_umidos.py')); mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
m = mc.m; S = m.S

def grupos_km(d, km):
    R = 6371.0; la, lo = np.radians(d.lat.values), np.radians(d.lon.values)
    X = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * R  # corda ≈ distância para < 300 km
    return fcluster(linkage(X, 'single'), km, 'distance') if len(d) > 1 else np.ones(len(d), int)

pd.set_option('display.width', 250)
E = mc.E.reset_index(drop=True).copy(); E['g10'] = grupos_km(E, 10.0)
print('E: unidades', len(E), '| grupos 150 km', E.g150.nunique(), '| grupos 10 km', E.g10.nunique())
print(E.groupby(['bioma', 'umido_any']).agg(n=('y', 'size'), g150=('g150', 'nunique'), g10=('g10', 'nunique'), sitios=('sitio_id', 'nunique')).to_string())

MET, PRED = [], []
for nome, d in [('E', E), ('E sem úmidos', E[~E.umido_any].reset_index(drop=True))]:
    for g in ['g150', 'g10']:
        P, PT, _ = m.logo(d, gcol=g)
        mt = pd.DataFrame(m.metricas(d, P, f'{nome} | {g}', gcol=g, nboot=1000)); MET.append(mt)
        if nome == 'E' and g == 'g150':
            PE = d[['uid', 'bioma', 'umido_any', 'y', 'lnE0', 'g150']].copy()
            PE['obs'] = np.exp(d.y) / 1000; PE['original'] = np.exp(d.lnE0) / 1000
            PE['recalibrado_3b'] = PT['3b bioma: a+β·E0 (pp)']; PE['media_bioma'] = PT['N0 média aritmética']  # PT já em t/ha
            PRED.append(PE)
        print('ok', nome, g, flush=True)
MT = pd.concat(MET); MT.to_csv(os.path.join(S, '18d_metricas_10_vs_150km.csv'), index=False)
MT['ic'] = MT.ic_lo.round(2).astype(str) + '–' + MT.ic_hi.round(2).astype(str)
ks = ['N0', '1 E0 fiel', '2c Brasil: 4 coef', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma', '4 ndti+bioma', '4 ridge tudo+bioma (aninhado)', '4 NH nível bioma pooling']
print(MT[MT.degrau.isin(ks)][['base', 'degrau', 'n', 'grupos', 'fator_unid', 'razao_N0', 'ic', 'grupos_melhor_N0']].round(3).to_string(index=False))

PE = PRED[0]; PE.to_csv(os.path.join(m.DR, '18d_previsoes_E.csv'), index=False)
PE['estrato'] = PE.bioma + np.where(PE.umido_any, ' (úmido)', '')
T = PE.groupby('estrato').agg(n=('obs', 'size'), grupos=('g150', 'nunique'), obs_tMS=('obs', 'mean'), original_tMS=('original', 'mean'),
                              recalibrado_tMS=('recalibrado_3b', 'mean'), media_bioma_tMS=('media_bioma', 'mean'))
T['original_vs_obs_pct'] = 100 * (T.original_tMS / T.obs_tMS - 1); T['recalibrado_vs_obs_pct'] = 100 * (T.recalibrado_tMS / T.obs_tMS - 1)
T['recalibrado_sobre_original_x'] = T.recalibrado_tMS / T.original_tMS
T.round(2).to_csv(os.path.join(S, '18d_por_estrato_tMS.csv')); print(T.round(2).to_string())

