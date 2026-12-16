"""Junta os candidatos do levantamento bibliográfico (01_dados/candidatos/*.csv), remove duplicatas e calcula os grupos novos.
- Duplicata com a base atual: mesma coordenada (0,01°) + ano + mês, ou mesma referência que uma fonte atual.
- Duplicata entre levantamentos: mesma coordenada (0,01°) + ano + mês + bio (2 casas).
- Distância ao sítio atual mais próximo; grupos de 150 km (single linkage) recalculados com sítios atuais + novos.
Saídas: 01_dados/candidatos/_CONSOLIDADO.csv e 03_saidas/candidatos_resumo.csv
"""
import os, glob, numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster

D = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(D, '..', '01_dados', 'candidatos'); S = os.path.join(D, '..', '03_saidas')
fs = [f for f in glob.glob(os.path.join(C, '*.csv')) if not os.path.basename(f).startswith('_')]
A = pd.concat([pd.read_csv(f, encoding='utf-8', on_bad_lines='warn').assign(levantamento=os.path.basename(f)[:-4]) for f in fs], ignore_index=True)
A.columns = [c.strip().lower() for c in A.columns]
for c in ['lat', 'lon', 'ano', 'mes', 'bio_t_ha', 'bio_valor']:
    A[c] = pd.to_numeric(A.get(c), errors='coerce')
conv = {'t/ha': 1, 'mg/ha': 1, 'kg/ha': 1e-3, 'g/m2': 1e-2, 'g/m²': 1e-2, 'kg/m2': 10, 'kg/m²': 10}
falta = A.bio_t_ha.isna() & A.bio_valor.notna()
A.loc[falta, 'bio_t_ha'] = A.loc[falta].apply(lambda r: r.bio_valor * conv.get(str(r.get('bio_unidade', '')).strip().lower().replace(' ', ''), np.nan), axis=1)
A['ok_basico'] = A.lat.notna() & A.lon.notna() & A.ano.notna() & A.bio_t_ha.notna() & (A.bio_t_ha > 0)

S0 = pd.read_csv(os.path.join(C, '_sitios_atuais.csv'))
P0 = pd.read_csv(os.path.join(D, '..', '01_dados', 'restrito', 'pontos_gee_599.csv'))
def hav(la1, lo1, la2, lo2):
    la1, lo1, la2, lo2 = map(np.radians, [la1, lo1, la2, lo2])
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))
A['dist_km_atual'] = [hav(r.lat, r.lon, S0.lat.values, S0.lon.values).min() if r.ok_basico else np.nan for r in A.itertuples()]
k0 = set(zip(P0.lat.round(2), P0.lon.round(2), P0.ano, P0.mes))
A['dup_base_atual'] = [(round(r.lat, 2), round(r.lon, 2), r.ano, r.mes) in k0 if r.ok_basico else False for r in A.itertuples()]
_s = lambda x: x.map(lambda v: 'NA' if pd.isna(v) else str(v))  # pandas 3: astype(str) mantém NaN
A['chave'] = _s(A.lat.round(2)) + '|' + _s(A.lon.round(2)) + '|' + _s(A.ano) + '|' + _s(A.mes) + '|' + _s(A.bio_t_ha.round(2)) + '|' + _s(A.tratamento)
A['dup_entre_levantamentos'] = A.duplicated('chave', keep='first') & A.ok_basico
fx = os.path.join(C, '_EXCLUIR_FONTES.csv')
A['excluida'] = False
if os.path.exists(fx):  # coluna `ano` opcional: vazio = fonte inteira; preenchido = só aquele ano
    for r in pd.read_csv(fx).itertuples():
        m = A.fonte_codigo == r.fonte_codigo
        if 'ano' in r._fields and pd.notna(r.ano): m &= A.ano == r.ano
        A.loc[m, 'excluida'] = True
A['usavel'] = A.ok_basico & ~A.dup_base_atual & ~A.dup_entre_levantamentos & ~A.excluida

# grupos de 150 km com sítios atuais + novos
novos = A[A.usavel].groupby(['lat', 'lon']).size().reset_index()[['lat', 'lon']]
pts = pd.concat([S0[['lat', 'lon']].assign(origem='atual'), novos.assign(origem='novo')], ignore_index=True)
n = len(pts); dd = [hav(pts.lat[i], pts.lon[i], pts.lat[j], pts.lon[j]) for i in range(n) for j in range(i + 1, n)]
pts['g150'] = fcluster(linkage(np.array(dd), 'single'), 150, 'distance')
g_atuais = set(pts[pts.origem == 'atual'].g150)
pts['grupo_novo'] = ~pts.g150.isin(g_atuais)
A = A.merge(pts[pts.origem == 'novo'][['lat', 'lon', 'g150', 'grupo_novo']], on=['lat', 'lon'], how='left')
A.to_csv(os.path.join(C, '_CONSOLIDADO.csv'), index=False, encoding='utf-8')

bioma = A.bioma.fillna('?').str.strip()
R = (A.assign(bioma=bioma).groupby('bioma').agg(
        medicoes=('fonte_codigo', 'size'), usaveis=('usavel', 'sum'),
        fontes=('fonte_codigo', 'nunique'),
        sitios_novos=('sitio', lambda s: s[A.loc[s.index, 'usavel']].nunique()),
        a_mais_150km=('dist_km_atual', lambda s: int((s[A.loc[s.index, 'usavel']] > 150).sum())),
        grupos_novos=('g150', lambda s: s[A.loc[s.index, 'grupo_novo'].fillna(False).astype(bool)].nunique()),
        coord_alta=('confianca_coord', lambda s: int((s.astype(str).str.lower() == 'alta').sum())),
        com_serapilheira=('serapilheira', lambda s: int(s.astype(str).str.lower().isin(['sim', 'incerto']).sum())))
     .reset_index())
gat = pd.read_csv(os.path.join(S, 'validacao_v2_grupos.csv'))[['bioma', 'g150']].rename(columns={'g150': 'grupos_atuais'})
R = R.merge(gat, on='bioma', how='left')
# grupos de 150 km dentro de cada bioma (atuais + novos usáveis), recalculados só com os sítios daquele bioma
def g_bioma(b):
    s0 = S0[S0.bioma.str.strip() == b][['lat', 'lon']] if 'bioma' in S0 else S0.iloc[:0][['lat', 'lon']]
    s1 = A[A.usavel & (bioma == b)].groupby(['lat', 'lon']).size().reset_index()[['lat', 'lon']]
    p = pd.concat([s0, s1], ignore_index=True).drop_duplicates()
    if len(p) < 2: return len(p), len(s0.drop_duplicates()) > 0
    dd = [hav(p.lat.iloc[i], p.lon.iloc[i], p.lat.iloc[j], p.lon.iloc[j]) for i in range(len(p)) for j in range(i + 1, len(p))]
    return len(set(fcluster(linkage(np.array(dd), 'single'), 150, 'distance'))), None
R['grupos_bioma_depois'] = [g_bioma(b)[0] for b in R.bioma]
R.to_csv(os.path.join(S, 'candidatos_resumo.csv'), index=False)
pd.set_option('display.width', 220); print(R.to_string(index=False))
print('\ntotal medições:', len(A), '| usáveis:', int(A.usavel.sum()), '| dup base:', int(A.dup_base_atual.sum()), '| dup entre levantamentos:', int(A.dup_entre_levantamentos.sum()))
