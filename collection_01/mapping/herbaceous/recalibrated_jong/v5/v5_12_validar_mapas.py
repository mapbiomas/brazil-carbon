"""Validação por bioma das versões nacionais (para escolher entre o Jong original e o recalibrado na Mata Atlântica e no Pampa).
Duas tabelas em 03_saidas/33_v5/:
  validacao_cv_logo_por_bioma.csv  validação cruzada LOGO 150 km (do 35_erros_v5.py): fator típico, razão vs mediana (N0),
                                   MD, MAD de Pontius = quantidade + alocação, IC por bootstrap de grupos. É a que vale para decidir.
  validacao_mapas_por_bioma.csv    amostra os MAPAS nacionais nas unidades de 2013 em diante (81 de 198) e calcula as mesmas
                                   métricas. Atenção: o Jong recalibrado e a mediana foram calibrados nessas unidades (dentro da
                                   amostra); o Jong original não. Serve para checar que o mapa reproduz o modelo, não para ranquear.
Banda: v5 = estação que contém (ano, mês) da unidade (fora da estação: a mais próxima); v4 = ano civil.
"""
import os, sys
import numpy as np
import pandas as pd
import ee
import v5_00_e0_comum as C

R = os.path.normpath(os.path.join(C.S, '..'))
OUT = os.path.join(C.S, '33_v5'); os.makedirs(OUT, exist_ok=True)
H = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS'
VERS = {'Mediana por estrato (v4)': (f'{H}/BRASIL_v4/mediana_brasil', 'civil'),
        'Jong recalibrado v4': (f'{H}/BRASIL_v4/eq_3b_brasil', 'civil'),
        'Jong original v5': (f'{H}/BRASIL_v5/jong_bage_brasil', 'estacao'),
        'Jong recalibrado v5': (f'{H}/BRASIL_v5/jong_cd_brasil', 'estacao')}
MED = 'Mediana por estrato (v4)'

# ---- 1. CV LOGO (já calculada no 35)
M = pd.read_csv(os.path.join(C.S, '35_erros_v5', '35_metricas.csv'))
ren = {'Mediana do estrato (sem satélite)': MED, 'Jong original': 'Jong original v5 (fator 0,5; pixel-mês)',
       'Jong recalibrado · bioma + Úmido (atual)': 'Jong recalibrado v5 (bioma + Úmido)', 'BAP herbáceo (GT Pantanal)': 'BAP (GT Pantanal)'}
cv = M[M.modelo.isin(ren)].assign(modelo=lambda d: d.modelo.map(ren))
cv.round(3).to_csv(os.path.join(OUT, 'validacao_cv_logo_por_bioma.csv'), index=False, encoding='utf-8')

# ---- 2. mapas nas unidades 2013+
P = pd.read_csv(os.path.join(C.S, '35_erros_v5', '35_previsoes.csv'))[['chave', 'bioma', 'umido', 'g150', 'obs_tC']]
U = pd.read_csv(os.path.join(R, '01_dados', 'restrito', '28_base_canonica_unidades.csv'))[['chave', 'ano', 'mes', 'lat', 'lon']]
D = P.merge(U.drop_duplicates('chave'), on='chave', how='left')
D = D[(D.ano >= 2013) & D.lat.notna()].reset_index(drop=True)


def ano_estacao(r):
    mi, mf = C.GRUPOS[C.ESTACAO.get(r.bioma, 'out-abr')]
    m, y = int(r.mes), int(r.ano)
    if m >= mi:
        return y
    if m <= mf:
        return y - 1
    return y - 1 if (m - mf) <= (mi - m) else y   # fora da estação: a mais próxima


D['ano_est'] = D.apply(ano_estacao, axis=1)
fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {'i': int(i)}) for i, r in D.iterrows()])
bandas = []
for k, (v, (aid, _)) in enumerate(VERS.items()):
    col = aid.replace('_brasil', '')
    im = ee.Image(aid) if C.existe(aid) else ee.ImageCollection(col).mosaic()   # sem o nacional: mosaico das cartas
    nomes = [f'v{k}_b{y}' for y in range(2013, 2026)]
    bandas.append(im.select([f'b{y}' for y in range(2013, 2026)], nomes))
amo = ee.Image.cat(bandas).reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']
S_ = {f['properties']['i']: f['properties'] for f in amo}
for k, (v, (_, tipo)) in enumerate(VERS.items()):
    def pega(r):
        y = r.ano if tipo == 'civil' else r.ano_est
        return S_.get(r.name, {}).get(f'v{k}_b{int(y)}') if 2013 <= y <= 2025 else None
    D[v] = D.apply(pega, axis=1).astype(float)
D.drop(columns=['lat', 'lon']).to_csv(os.path.join(OUT, 'validacao_mapas_amostras.csv'), index=False, encoding='utf-8')


def met(q, v):
    q = q[q[v].notna() & q[MED].notna()]
    if len(q) == 0:
        return None
    o, p, m = q.obs_tC.clip(lower=0.01), q[v].clip(lower=0.01), q[MED].clip(lower=0.01)
    ft = lambda x: float(np.exp(np.sqrt(np.mean((np.log(x) - np.log(o)) ** 2))))
    md, mad = float((p - o).mean()), float((p - o).abs().mean())
    return dict(n=len(q), grupos=q.g150.nunique(), obs_media_tC=float(o.mean()), fator_tipico=ft(p),
                razao_vs_mediana=ft(p) / ft(m), MD=md, MAD=mad, quantidade=abs(md), alocacao=mad - abs(md))


linhas = []
paineis = [('Brasil', D)] + [(b, D[D.bioma == b]) for b in sorted(D.bioma.unique())] + [('Úmido (7/11)', D[D.umido])]
for pn, q in paineis:
    for v in VERS:
        r = met(q, v)
        if r:
            linhas.append(dict(painel=pn, modelo=v, **r))
T = pd.DataFrame(linhas)
T.round(3).to_csv(os.path.join(OUT, 'validacao_mapas_por_bioma.csv'), index=False, encoding='utf-8')
print(T.round(2).to_string())
