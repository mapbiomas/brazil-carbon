"""Base ampliada: candidatos do deep research -> unidades pixel-mês no mesmo formato de 03_saidas/unidades.csv.
Regras (as mesmas da base atual + limpeza das ressalvas dos agentes):
- só linhas usáveis do _CONSOLIDADO (coord, ano, bio>0, sem duplicata, fora de _EXCLUIR_FONTES) com MÊS e ano >= 1985 (Landsat);
- excluídas: campo ex-buffel (Santa Teresinha R2/R17), valor de regressão (Fedrigo), valor derivado (Pinheiro Jr), estudo de acúmulo (Proner);
- flag `umido`: campo hidrófilo/turfoso (teses Sousa) e várzea de macrófitas (LC-07) -> analisados em sensibilidade (decisão pendente do usuário).
- unidade = mediana de ln(t/ha) por sítio × ano × mês; sítio = fonte + coordenada (4 casas).
Saídas: 03_saidas/unidades_cand.csv, 01_dados/restrito/pontos_gee_cand.csv, 01_dados/restrito/gsyn_pontos_cand.csv
"""
import os, numpy as np, pandas as pd, geopandas as gpd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
A = pd.read_csv(os.path.join(R, '01_dados', 'candidatos', '_CONSOLIDADO.csv'))
A = A[A.usavel & A.mes.between(1, 12) & (A.ano >= 1985) & (A.ano <= 2025)].copy()
trat = A.tratamento.fillna('').astype(str)
fora = ((A.fonte_codigo == 'CAA_SILVA2024_SANTATERESINHA') & trat.str.match(r'^(R2|R17)\b')) | \
       A.fonte_codigo.isin(['PAMPA_FEDRIGO2013_LIVRAMENTO', 'R2C_PINHEIROJR2017_CAMPOMAIOR', 'MA_PRONER2020_AGUADOCE', 'LBA_LC19_HUETE2014'])
# experimentos em parcelas pequenas: o pixel de 30 m não representa um tratamento de manejo -> só o controle
fora |= (A.fonte_codigo == 'RR_ARAUJONETO1994_AGUABOA') & ~trat.str.startswith('Exclusão')       # fogo/roçagem em parcelas
# Taim set-out/2019 (gaiolas) mantido: o gado tinha sido retirado da área, então a gaiola representa o pixel
print('excluídas por ressalva:', int(fora.sum())); A = A[~fora]
A['umido'] = A.fonte_codigo.str.startswith(('MA_SOUSA_TESE', 'LBA_LC07')).astype(int)
A['bioma'] = A.bioma.str.replace(r'\s*\(.*\)', '', regex=True).str.strip()
A['sitio_id'] = A.fonte_codigo + ':' + A.lat.round(4).astype(str) + ':' + A.lon.round(4).astype(str)
A['lnb'] = np.log(A.bio_t_ha)
U = (A.groupby(['sitio_id', 'ano', 'mes'])
       .agg(bioma=('bioma', 'first'), lat=('lat', 'first'), lon=('lon', 'first'), ln=('lnb', 'median'), n=('lnb', 'size'),
            umido=('umido', 'max'), fonte=('fonte_codigo', 'first'))
       .reset_index())
U['ano'] = U.ano.astype(int); U['mes'] = U.mes.astype(int)
U['uid'] = ['C%03d' % i for i in range(len(U))]
# países vizinhos (PRE_REGISTRO_adendo_vizinhos.md): fonte VIZ_<ISO>_..., só sensibilidade
U['pais'] = np.where(U.fonte.str.startswith('VIZ_'), U.fonte.str.split('_').str[1], 'BR')
U.to_csv(os.path.join(R, '03_saidas', 'unidades_cand.csv'), index=False)
cp = ['uid', 'sitio_id', 'bioma', 'ano', 'mes', 'lat', 'lon']
U[U.pais == 'BR'][cp].to_csv(os.path.join(R, '01_dados', 'restrito', 'pontos_gee_cand.csv'), index=False)
for p, q in U[U.pais != 'BR'].groupby('pais'):
    q[cp].to_csv(os.path.join(R, '01_dados', 'restrito', f'pontos_gee_viz_{p}.csv'), index=False)
print(U.groupby('pais').size().to_string())

# rótulo gsyn (mesma regra do 07: dentro do polígono, senão o mais próximo até 2 km)
g = gpd.read_file(os.path.join(R, 'dados_externos', '20220601_gsyn_major_grassy_ecosystems.shp'), engine='pyogrio')[['grasssyn', 'geometry']]
pts = gpd.GeoDataFrame(U[['uid', 'sitio_id']], geometry=gpd.points_from_xy(U.lon, U.lat), crs='EPSG:4674')
j = gpd.sjoin(pts, g, how='left', predicate='within'); j = j[~j.index.duplicated()]
falta = j.grasssyn.isna()
if falta.any():
    n = gpd.sjoin_nearest(pts[falta].to_crs(5880), g.to_crs(5880), how='left', max_distance=2000); n = n[~n.index.duplicated()]
    j.loc[falta, 'grasssyn'] = n.grasssyn
j['grasssyn'] = j.grasssyn.fillna('fora_do_mapa')
j[['uid', 'sitio_id', 'grasssyn']].to_csv(os.path.join(R, '01_dados', 'restrito', 'gsyn_pontos_cand.csv'), index=False)
print(len(U), 'unidades pixel-mês;', U.sitio_id.nunique(), 'sítios'); print(U.groupby(['bioma', 'umido']).size().to_string())
