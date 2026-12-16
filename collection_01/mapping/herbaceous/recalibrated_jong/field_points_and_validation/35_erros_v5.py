"""Erros da escada v5 nas 198 unidades (base canônica v4), para as figuras de erro do ATBD.

Modelos (validação cruzada espacial LOGO 150 km; o grupo testado nunca entra no ajuste):
  0  Mediana do estrato (bioma + Úmido)       sem satélite (referência)
  1  Jong original                              E0, clamp 3000 kg MS/ha, × 0,5 (produto v5; sem ajuste: não usa a base)
  2  Jong recalibrado — bioma + Úmido (atual)        ln B = a′ + β·ln E0 por estrato, pooling parcial, λ aninhado
     alternativas de estrato do Jong recalibrado:     bioma | grassyn | grassyn + Úmido | Brasil único
  +  BAP herbáceo (GT Pantanal)               mapa da equipe do Pantanal amostrado nas unidades (../previous_versions_v3_v4/34c), só no Pantanal
Tudo em t C/ha. Observado = biomassa medida × 0,47. O Jong original usa o fator 0,5 do modelo original: +6,4% de nível embutido.
Duas métricas:
  fator típico  = exp( raiz( média( (ln prev − ln obs)² ) ) )  ; previsão em ln sem Duan (como a escada do ATBD)
  Pontius       MD = média(prev − obs); quantidade = |MD|; alocação = MAD − |MD| ; previsão com Duan (como o mapa)
Ressalvas: E0 da unidade = média das cenas do mês da coleta (pixel-mês); o clamp do Jong original é aplicado nessa média
(no mapa é por cena) e o mapa usa a média da estação. Unidade agregada = sítio × ano × mês.
Saídas: 03_saidas/35_erros_v5/{35_previsoes.csv, 35_metricas.csv}
"""
import os, importlib.util, numpy as np, pandas as pd
import selecao_fontes as SF

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
DR = os.path.join(R, '01_dados', 'restrito'); O = os.path.join(R, '03_saidas', '35_erros_v5'); os.makedirs(O, exist_ok=True)
spec = importlib.util.spec_from_file_location('m18', os.path.join(D, '18_escada_hls.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
FC, FC_BAGE, TETO_BAGE = 0.47, 0.5, 3000

U = SF.ler(os.path.join(DR, '28_base_canonica_unidades.csv'))
d = m.prep(U[U.entra].copy())
G = SF.ler(os.path.join(R, '03_saidas', '34_grassyn_unidades.csv'))
BP = SF.ler(os.path.join(R, '03_saidas', '34c_bap_unidades.csv'))
d = d.merge(G[['chave', 'grassyn']], on='chave', how='left').merge(BP[['chave', 'bap_tC']], on='chave', how='left')
assert len(d) == 198 and d.grassyn.notna().all()
um = d.estrato.eq('Úmido')
EST = {'Jong recalibrado · bioma + Úmido (atual)': d.estrato, 'Jong recalibrado · bioma': d.bioma,
       'Jong recalibrado · grassyn': d.grassyn, 'Jong recalibrado · grassyn + Úmido': d.grassyn.where(~um, 'Úmido'),
       'Jong recalibrado · Brasil único': pd.Series('Brasil', index=d.index)}
for i, (k, s) in enumerate(EST.items()):
    d[f'_e{i}'] = s.values
COL = {k: f'_e{i}' for i, k in enumerate(EST)}
MED, BAGE, BAPK = 'Mediana do estrato (sem satélite)', 'Jong original', 'BAP herbáceo (GT Pantanal)'

LN = {k: np.full(len(d), np.nan) for k in [MED] + list(EST)}   # ln(kg MS/ha), sem Duan
TC = {k: np.full(len(d), np.nan) for k in [MED] + list(EST)}   # t C/ha, com Duan
for i, g in enumerate(d.g150.unique()):
    te = (d.g150 == g).values; tr, ts = d[~te], d[te]
    med = tr.groupby('estrato').y.median(); gl = tr.y.median()
    lt = np.array([med.get(b, gl) for b in tr.estrato]); r = pd.Series(np.exp(tr.y.values - lt)); du = r.groupby(tr.estrato.values).mean()
    LN[MED][te] = [med.get(b, gl) for b in ts.estrato]
    TC[MED][te] = np.exp(LN[MED][te]) * np.array([du.get(b, r.mean()) for b in ts.estrato]) / 1000 * FC
    for k, c in COL.items():
        t = tr.assign(bioma=tr[c])
        if k.endswith('Brasil único'):
            f, _ = m.pen_fit(t, ['lnE0'], 1e9, dev_slopes=False, dev_int=False)
        else:
            mk = lambda dd, l: m.pen_fit(dd, ['lnE0'], l)
            f, _ = mk(t, m.nested_lam(t, 'g150', mk))
        rr = pd.Series(np.exp(t.y.values - f(t))); dua = rr.groupby(t.bioma.values).mean()
        LN[k][te] = f(ts.assign(bioma=ts[c]))
        TC[k][te] = np.exp(LN[k][te]) * np.array([dua.get(b, rr.mean()) for b in ts[c]]) / 1000 * FC
    print('grupo', i + 1, '/', d.g150.nunique(), flush=True)

obs = np.exp(d.y.values) / 1000 * FC
bage = np.clip(d.bio_jong.values, 0, TETO_BAGE) / 1000 * FC_BAGE
P = pd.DataFrame({'chave': d.chave, 'bioma': d.bioma, 'umido': um.values, 'g150': d.g150, 'obs_tC': obs, BAGE: bage, BAPK: d.bap_tC.values,
                  **TC})
P.to_csv(os.path.join(O, '35_previsoes.csv'), index=False, encoding='utf-8')
# para o fator típico tudo em ln(t C/ha): modelos ajustados = ln kg MS + ln(FC/1000)
LNC = {k: LN[k] + np.log(FC / 1000) for k in LN}
LNC[BAGE] = np.log(np.maximum(bage, 1e-6)); LNC[BAPK] = np.log(P[BAPK].values)
lnobs = np.log(obs)

PAIN = [('Brasil', np.ones(len(P), bool)),
        ('Amazônia', (P.bioma == 'Amazônia').values & ~P.umido.values),
        ('Cerrado', (P.bioma == 'Cerrado').values & ~P.umido.values),
        ('Caatinga', (P.bioma == 'Caatinga').values & ~P.umido.values),
        ('Pampa', (P.bioma == 'Pampa').values & ~P.umido.values),
        ('Mata Atlântica', (P.bioma == 'Mata Atlântica').values & ~P.umido.values),
        ('Pantanal', (P.bioma == 'Pantanal').values & P[BAPK].notna().values),
        ('Úmido (classes 7/11)', P.umido.values)]
MODS = [MED, BAGE] + list(EST)
rng = np.random.default_rng(1)
ft = lambda e: float(np.exp(np.sqrt(np.mean(np.square(e)))))
rows = []
for nome, msk in PAIN:
    i = np.where(msk)[0]; gg = P.g150.values[i]; ug = np.unique(gg); ix = {x: i[gg == x] for x in ug}
    bsi = [np.concatenate([ix[x] for x in rng.choice(ug, len(ug))]) for _ in range(1000)]
    ref = lnobs - LNC[MED]
    for k in MODS + ([BAPK] if nome == 'Pantanal' else []):
        el = LNC[k] - lnobs; ec = P[k].values - obs
        r = dict(painel=nome, n=len(i), grupos=len(ug), modelo=k, obs_media_tC=obs[i].mean(),
                 fator_tipico=ft(el[i]), razao_vs_mediana=ft(el[i]) / ft(ref[i]),
                 MD=ec[i].mean(), MAD=np.abs(ec[i]).mean())
        r['quantidade'], r['alocacao'] = abs(r['MD']), r['MAD'] - abs(r['MD'])
        r['ft_lo'], r['ft_hi'] = np.percentile([ft(el[s]) for s in bsi], [2.5, 97.5])
        r['MAD_lo'], r['MAD_hi'] = np.percentile([np.abs(ec[s]).mean() for s in bsi], [2.5, 97.5])
        rows.append(r)
T = pd.DataFrame(rows); T.to_csv(os.path.join(O, '35_metricas.csv'), index=False, encoding='utf-8')
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20)
print(T[['painel', 'n', 'grupos', 'modelo', 'fator_tipico', 'razao_vs_mediana', 'MD', 'MAD', 'quantidade', 'alocacao']].round(2).to_string(index=False))
