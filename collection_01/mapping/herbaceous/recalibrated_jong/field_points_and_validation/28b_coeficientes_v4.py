"""Coeficientes do export v4, ajustados na base canônica (28a), com estrato = bioma ou 'Úmido'.
Duan (retransformação) calculado POR ESTRATO. Modelos exportados: 3b (a+β·lnE0 por estrato, pooling parcial) e NDVI+estrato.
Também a mediana por estrato (N0) para a imagem da mediana. O Jong original não muda (coeficientes fixos).
Saídas: 03_saidas/28_coeficientes_v4.csv (só o 3b, usado no mapa); 01_dados/restrito/28_coeficientes_v4_todos.csv; 03_saidas/28_metricas_v4.csv (LOGO 150 km, só registro)
"""
import os, importlib.util, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = U[U.entra].copy(); d['bioma_orig'] = d.bioma; d['bioma'] = d.estrato
d = m.prep(d)
print('unidades', len(d), 'grupos', d.g150.nunique(), d.bioma.value_counts().to_dict())
Mm = m.degraus(d, 'g150')
CO = []
for k in ['N0', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma']:
    f, t, ex = Mm[k]
    r = np.exp(d.y.values - f(d))
    duan = pd.Series(r).groupby(d.bioma.values).mean()
    for row in t:
        e = row.get('bioma')
        CO.append(dict(base='v4 canônica', degrau=k, escolha=ex, fator_C=m.FC, duan=float(duan.get(e, r.mean())), **row))
CO = pd.DataFrame(CO)
CO.to_csv(os.path.join(R, '01_dados', 'restrito', '28_coeficientes_v4_todos.csv'), index=False, encoding='utf-8')  # todos os degraus
CO[CO.degrau == '3b bioma: a+β·E0 (pp)'].to_csv(os.path.join(S, '28_coeficientes_v4.csv'), index=False, encoding='utf-8')  # só o modelo do mapa
pd.set_option('display.width', 250)
print(CO.drop(columns=['base', 'fator_C']).round(3).to_string(index=False))
# nível esperado (t MS/ha) por estrato com a mediana de lnE0 / NDVI das unidades
for k in ['3b bioma: a+β·E0 (pp)', '4 ndvi+bioma']:
    f = Mm[k][0]; p = np.exp(f(d)) * CO[CO.degrau == k].set_index('bioma').duan.reindex(d.bioma).fillna(1).values / 1000
    print(k, pd.DataFrame({'obs': np.exp(d.y) / 1000, 'prev': p, 'e': d.bioma}).groupby('e').median().round(2).to_dict())
# validação (registro)
P, PT, inf = m.logo(d)
MT = pd.DataFrame(m.metricas(d, P, 'v4 canônica', nboot=1000))
MT.to_csv(os.path.join(S, '28_metricas_v4.csv'), index=False)
print(MT[MT.degrau.isin(['N0', '1 E0 fiel', '3b bioma: a+β·E0 (pp)', '4 ndvi+bioma', '4 ridge tudo+bioma (aninhado)'])][
    ['degrau', 'n', 'grupos', 'fator_unid', 'razao_N0', 'ic_lo', 'ic_hi', 'grupos_melhor_N0']].round(3).to_string(index=False))
