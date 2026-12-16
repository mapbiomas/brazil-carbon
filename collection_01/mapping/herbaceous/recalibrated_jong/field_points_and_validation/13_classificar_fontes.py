"""Classifica TODAS as fontes (base antiga de 599 medições + candidatos do levantamento bibliográfico) em:
  PONTO          medição localizada e datada (coord + ano + MÊS + biomassa): serve para calibrar/validar contra satélite.
  PONTO SEM MÊS  coord + ano, mas só média de estação/ano: serve como referência de nível por sítio (teste anual futuro).
  REFERÊNCIA     sem coordenada, média regional/por formação, desenho experimental que o pixel não representa,
                 ou duplicata/substituída: só referência teórica (ordem de grandeza, método, contexto).
Também conta quantas medições caem em pixel de campo MapBiomas com cena no mês (o que de fato entra no teste principal).
Saídas: 01_dados/CLASSIFICACAO_FONTES.csv (uma linha por fonte) e 03_saidas/classificacao_resumo.csv
"""
import os, json, re, numpy as np, pandas as pd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); DR = os.path.join(R, '01_dados', 'restrito'); C = os.path.join(R, '01_dados', 'candidatos')
PUR = 8 / 9 - 1e-9

# ---------- base antiga ----------
s = open(os.path.join(DR, 'dados.js'), encoding='utf-8').read()
js = json.loads(re.search(r'window\.PC\s*=\s*(\{.*\})\s*;?\s*$', s, re.S).group(1))
B = pd.DataFrame(js['pontos'], columns=js['campos'])
X = pd.read_csv(os.path.join(DR, 'extracao_mensal_599.csv'))[['uid', 'janela', 'n_cenas', 'pureza']].rename(columns={'uid': 'id'})
B = B.merge(X, on='id', how='left')
B['teste'] = (B.janela == 0) & (B.n_cenas >= 1) & (B.pureza >= PUR)
B = B.rename(columns={'fonte': 'fonte_codigo', 'confianca': 'confianca_coord'})
B['origem'] = 'base atual'; B['excl'] = False; B['bio_ok'] = pd.to_numeric(B.bio, errors='coerce') > 0
ref_b = {f.get('fonte', f.get('codigo', '')): f for f in js['fontes']} if isinstance(js['fontes'], list) and js['fontes'] and isinstance(js['fontes'][0], dict) else {}

# ---------- candidatos ----------
A = pd.read_csv(os.path.join(C, '_CONSOLIDADO.csv'))
A['bioma'] = A.bioma.str.replace(r'\s*\(.*\)', '', regex=True).str.strip()
A['origem'] = 'levantamento bibliográfico'
A['excl'] = A.excluida.fillna(False).astype(bool) | A.dup_entre_levantamentos.fillna(False).astype(bool) | A.dup_base_atual.fillna(False).astype(bool)
A['bio_ok'] = A.bio_t_ha > 0
# o que entrou no teste: unidades pixel-mês candidatas
Uc = pd.read_csv(os.path.join(R, '03_saidas', 'unidades_cand.csv')); Xc = pd.read_csv(os.path.join(DR, 'extracao_mensal_cand.csv'))
uc = Uc.merge(Xc[['uid', 'janela', 'n_cenas', 'pureza']], on='uid')
uc['teste'] = (uc.janela == 0) & (uc.n_cenas >= 1) & (uc.pureza >= PUR) & (uc.umido == 0)
teste_c = uc.groupby('fonte').teste.sum()

cols = ['origem', 'fonte_codigo', 'bioma', 'lat', 'lon', 'ano', 'mes', 'confianca_coord', 'bio_ok', 'excl']
T = pd.concat([B[cols], A[cols + ['referencia']]], ignore_index=True)
T['tem_coord'] = T.lat.notna() & T.lon.notna(); T['tem_ano'] = T.ano.notna(); T['tem_mes'] = pd.to_numeric(T.mes, errors='coerce').between(1, 12)
T['cat'] = np.select([T.excl | ~T.bio_ok | ~T.tem_coord | ~T.tem_ano, ~T.tem_mes], ['REFERÊNCIA', 'PONTO SEM MÊS'], 'PONTO')

g = T.groupby(['origem', 'fonte_codigo'])
F = g.agg(bioma=('bioma', 'first'), referencia=('referencia', 'first'), medicoes=('cat', 'size'),
          ponto=('cat', lambda s: int((s == 'PONTO').sum())), ponto_sem_mes=('cat', lambda s: int((s == 'PONTO SEM MÊS').sum())),
          referencia_n=('cat', lambda s: int((s == 'REFERÊNCIA').sum())),
          coord_baixa=('confianca_coord', lambda s: int((s.astype(str).str.lower() == 'baixa').sum())),
          ano_min=('ano', 'min'), ano_max=('ano', 'max')).reset_index()
# "no teste" em UNIDADES pixel-mês (mediana por sítio×ano×mês), igual à validação v2
U0 = pd.read_csv(os.path.join(R, '03_saidas', 'unidades.csv')); U0['uid'] = ['U%03d' % i for i in range(len(U0))]
u0 = U0.merge(pd.read_csv(os.path.join(DR, 'extracao_mensal_86.csv'))[['uid', 'janela', 'n_cenas', 'pureza']], on='uid')
u0['teste'] = (u0.janela == 0) & (u0.n_cenas >= 1) & (u0.pureza >= PUR); u0['fonte'] = u0.sitio_id.map(B.drop_duplicates('sitio_id').set_index('sitio_id').fonte_codigo)
tb = u0.groupby('fonte').teste.sum()
F['no_teste_principal'] = [int(tb.get(f, 0)) if o == 'base atual' else int(teste_c.get(f, 0)) for o, f in zip(F.origem, F.fonte_codigo)]
F['classe'] = np.select([F.ponto > 0, F.ponto_sem_mes > 0], ['PONTO', 'PONTO SEM MÊS'], 'REFERÊNCIA')

# motivo para as de referência
EX = pd.read_csv(os.path.join(C, '_EXCLUIR_FONTES.csv'))
def motivo(r):
    m = EX[EX.fonte_codigo == r.fonte_codigo]
    if len(m): return '; '.join(m.motivo)
    q = T[(T.fonte_codigo == r.fonte_codigo)]
    if r.classe == 'PONTO SEM MÊS': return 'só médias de estação/ano (sem mês)'
    if r.classe == 'REFERÊNCIA':
        if (~q.tem_coord).all(): return 'sem coordenada (média regional/por formação)'
        if (~q.bio_ok).all(): return 'sem valor de biomassa convertível (t/ha)'
        if (~q.tem_ano).all(): return 'sem ano de coleta'
        if q.excl.all(): return 'duplicata de outra fonte'
    if r.classe == 'PONTO' and r.no_teste_principal == 0: return 'ponto, mas fora de pixel de campo MapBiomas, sem cena no mês ou antes de 1985'
    return ''
F['motivo'] = F.apply(motivo, axis=1)

# fontes lidas que não geraram nenhuma linha (só referência/contexto)
LIDAS = [
    ('MA_DINIZ2022_ITATIAIA', 'Mata Atlântica', 'Diniz 2022, dissertação UFRRJ', 'só solo pós-queima; sem biomassa aérea'),
    ('PAN_POTT1988_PASTAGENS', 'Pantanal', 'Pott 1988, Embrapa CPAP Documentos 7', 'revisão florística e forrageira; sem biomassa'),
    ('PAMPA_SANTO2023_9SITIOS', 'Pampa', 'Santo 2023, dissertação UFRGS', 'equações altura×massa e médias por agrupamento; sem valor por sítio'),
    ('PAMPA_SILVEIRA2026_TESE', 'Pampa', 'Silveira 2026, tese UFRGS', 'só cobertura, altura e % morto; sem massa colhida'),
    ('PAMPA_FERREIRA2020_PELD', 'Pampa', 'Ferreira et al. 2020, PLoS ONE (PELD Campos Sulinos)', 'só tamanhos de efeito; sem valor por sítio'),
    ('AMZ_PPBIO_RR_RAIZES', 'Amazônia', 'PPBio Roraima menger.428.1/429.1', 'biomassa de raízes, não aérea'),
    ('IFN_SFB_HERBACEAS', 'vários', 'Inventário Florestal Nacional (SNIF)', 'só classe de cobertura herbácea; sem biomassa'),
]
F = pd.concat([F, pd.DataFrame([dict(origem='levantamento bibliográfico', fonte_codigo=a, bioma=b, referencia=c, medicoes=0, ponto=0, ponto_sem_mes=0,
                                     referencia_n=0, coord_baixa=0, no_teste_principal=0, classe='REFERÊNCIA', motivo=d) for a, b, c, d in LIDAS])], ignore_index=True)
ordem = {'PONTO': 0, 'PONTO SEM MÊS': 1, 'REFERÊNCIA': 2}
F = F.sort_values(['classe', 'bioma', 'fonte_codigo'], key=lambda s: s.map(ordem) if s.name == 'classe' else s)
F.to_csv(os.path.join(R, '01_dados', 'CLASSIFICACAO_FONTES.csv'), index=False, encoding='utf-8-sig')

Rz = (F.groupby(['origem', 'classe']).agg(fontes=('fonte_codigo', 'size'), medicoes=('medicoes', 'sum'), ponto=('ponto', 'sum'),
                                          ponto_sem_mes=('ponto_sem_mes', 'sum'), no_teste=('no_teste_principal', 'sum')).reset_index())
Rz.to_csv(os.path.join(R, '03_saidas', 'classificacao_resumo.csv'), index=False)
pd.set_option('display.width', 250); print(Rz.to_string(index=False))
print(F.groupby(['classe', 'bioma']).agg(fontes=('fonte_codigo', 'size'), ponto=('ponto', 'sum'), no_teste=('no_teste_principal', 'sum')).to_string())
