"""Prepara (NÃO publica) a atualização da página de pontos de campo e a planilha de avaliação.

Entradas
- 01_dados/restrito/dados.js            -> página atual (599 pontos, 38 fontes); nada dele é alterado
- 01_dados/candidatos/_CONSOLIDADO.csv  -> medições individuais das novas fontes (levantamento bibliográfico)
- 01_dados/restrito/14_base_auditoria.csv -> base de unidades pixel-mês (só para conferir cobertura e v0_2)
- 03_saidas/TABELA_FONTES.csv           -> textos das fontes (referencia, titulo_curto, link, resumo, destaque)

Por que _CONSOLIDADO e não só a 14_base_auditoria: a 14_base_auditoria guarda UNIDADES (mediana de ln(t/ha) por
sítio × ano × mês, já filtradas por cena Landsat e pureza), não medições; o dados.js é por medição. As medições novas
são as linhas do _CONSOLIDADO que passam pelas mesmas regras do 12a_preparar_ampliada.py (usável, mês 1-12,
1985-2025, fora das ressalvas), só Brasil (fontes VIZ_* de países vizinhos ficam fora: não têm bioma brasileiro).

Regra de correspondência com o dados.js: fonte + lat/lon (3 casas) + ano + mês + (dia igual OU bio igual a 2 casas).

Saídas (só local, nada é enviado): 03_saidas/para_subir/{dados_novo.js, planilha_avaliacao_nova.xlsx}
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1]
OUT = R / '03_saidas' / 'para_subir'
OUT.mkdir(parents=True, exist_ok=True)

# ---------------- dados.js atual ----------------
s = (R / '01_dados/restrito/dados.js').read_text(encoding='utf-8')
PC = json.loads(s[s.index('{'):s.rindex('}') + 1])
campos = PC['campos']
P = pd.DataFrame(PC['pontos'], columns=campos)
PREF = {}
for i, b in zip(P.id, P.bioma):
    PREF.setdefault(b, i.split('-')[0])
ultimo = P.id.str.split('-').str[0].to_frame('p').assign(n=P.id.str.split('-').str[1].astype(int)).groupby('p').n.max().to_dict()
largura = P.id.str.split('-').str[1].str.len().max()

# ---------------- medições novas (mesmas regras do 12a) ----------------
A = pd.read_csv(R / '01_dados/candidatos/_CONSOLIDADO.csv')
A['bioma_l'] = A.bioma.astype(str).str.replace(r'\s*\(.*\)', '', regex=True).str.strip()
trat = A.tratamento.fillna('').astype(str)
ressalva = ((A.fonte_codigo == 'CAA_SILVA2024_SANTATERESINHA') & trat.str.match(r'^(R2|R17)\b')) | \
    A.fonte_codigo.isin(['PAMPA_FEDRIGO2013_LIVRAMENTO', 'R2C_PINHEIROJR2017_CAMPOMAIOR', 'MA_PRONER2020_AGUADOCE', 'LBA_LC19_HUETE2014']) | \
    ((A.fonte_codigo == 'RR_ARAUJONETO1994_AGUABOA') & ~trat.str.startswith('Exclusão'))
viz = A.fonte_codigo.str.startswith('VIZ_')
sem_mes = ~A.mes.between(1, 12)
fora_ano = ~A.ano.between(1985, 2025)

motivo = pd.Series('', index=A.index)
regras = [  # em ordem: o primeiro motivo que se aplica fica registrado
    (viz, 'país vizinho (VIZ_*), fora do Brasil'),
    (A.lat.isna() | A.lon.isna(), 'sem coordenada'),
    (A.ano.isna(), 'sem ano'),
    (A.bio_t_ha.isna() | (A.bio_t_ha <= 0), 'sem biomassa válida'),
    (A.excluida, 'fonte excluída (_EXCLUIR_FONTES)'),
    (A.dup_entre_levantamentos, 'duplicata entre levantamentos'),
    (A.dup_base_atual, 'já na base atual (coord 0,01° + ano + mês)'),
    (sem_mes, 'sem mês'),
    (fora_ano, 'ano fora de 1985-2025'),
    (ressalva, 'ressalva do 12a (tratamento/valor derivado)'),
    (~A.bioma_l.isin(PREF), 'bioma fora dos 6 biomas'),
]
for m, txt in regras:
    motivo[(motivo == '') & m.fillna(False).astype(bool)] = txt
A['motivo_fora'] = motivo
N = A[motivo == ''].copy()

# correspondência com dados.js (fonte + lat/lon 3 casas + ano + mês + dia|bio)
k_dia = set(zip(P.fonte, P.lat.round(3), P.lon.round(3), P.ano, P.mes, P.dia))
k_bio = set(zip(P.fonte, P.lat.round(3), P.lon.round(3), P.ano, P.mes, P.bio.round(2)))
dia_n = N.dia.fillna(-1).astype(int)
ja = [(f, round(la, 3), round(lo, 3), int(a), int(m), int(d)) in k_dia or (f, round(la, 3), round(lo, 3), int(a), int(m), round(b, 2)) in k_bio
      for f, la, lo, a, m, d, b in zip(N.fonte_codigo, N.lat, N.lon, N.ano, N.mes, dia_n, N.bio_t_ha)]
N['ja_no_js'] = ja
n_match = int(N.ja_no_js.sum())
N = N[~N.ja_no_js].copy()

# v0_2: só se existir na base de unidades (para unidades novas não existe -> null)
B = pd.read_csv(R / '01_dados/restrito/14_base_auditoria.csv')
N['sitio_id'] = N.fonte_codigo + ':' + N.lat.round(4).astype(str) + ':' + N.lon.round(4).astype(str)
N['ano'] = N.ano.astype(int); N['mes'] = N.mes.astype(int)
Bk = B.set_index(['sitio_id', 'ano', 'mes'])
N['na_14'] = [k in Bk.index for k in zip(N.sitio_id, N.ano, N.mes)]
v02 = B.dropna(subset=['v02']).groupby(['sitio_id', 'ano', 'mes']).v02.first()
N['v0_2'] = [v02.get(k, np.nan) for k in zip(N.sitio_id, N.ano, N.mes)]

def txt(v):
    return '' if pd.isna(v) else str(v).strip()

def num(v, nd=3):
    return None if pd.isna(v) else round(float(v), nd)

ordem_b = list(PREF)  # ordem dos biomas como aparecem no dados.js
N['_ob'] = N.bioma_l.map({b: i for i, b in enumerate(ordem_b)})
N = N.sort_values(['_ob', 'fonte_codigo', 'ano', 'mes', 'lat', 'lon'], kind='stable')
novos = []
for r in N.itertuples():
    p = PREF[r.bioma_l]; ultimo[p] += 1
    obs = '; '.join(x for x in [txt(r.tratamento) and f'tratamento: {txt(r.tratamento)}', txt(r.obs),
                                'dia não informado (15 = convenção do dados.js)' if pd.isna(r.dia) else '',
                                'campo úmido/hidrófilo (flag umido do 12a)' if str(r.fonte_codigo).startswith(('MA_SOUSA_TESE', 'LBA_LC07')) else '',
                                'novo: sem v0_x/lapig/bapm/classe/tsf extraídos ainda'] if x)
    rec = {'id': f'{p}-{ultimo[p]:0{largura}d}', 'bioma': r.bioma_l, 'sitio_id': r.sitio_id, 'fonte': r.fonte_codigo,
           'sitio': txt(r.sitio), 'lat': num(r.lat, 5), 'lon': num(r.lon, 5), 'ano': int(r.ano), 'mes': int(r.mes),
           'dia': 15 if pd.isna(r.dia) else int(r.dia), 'bio': num(r.bio_t_ha), 'viva': num(r.viva_t_ha), 'morta': num(r.morta_t_ha),
           'classe': None, 'tsf': None, 'v0_0': None, 'v0_1': None, 'v0_2': num(r.v0_2), 'v0_3': None, 'lapig': None,
           'bapm': None, 'bap': '', 'fisionomia': txt(r.fisionomia), 'metodo': txt(r.metodo), 'onde': txt(r.onde_no_texto),
           'confianca': txt(r.confianca_coord), 'pastejo': txt(r.pastejo), 'obs': obs}
    novos.append([rec[c] for c in campos])

# ---------------- fontes ----------------
T = pd.read_csv(R / '03_saidas/TABELA_FONTES.csv').set_index('fonte_codigo')
link_cons = A.dropna(subset=['doi_ou_link']).groupby('fonte_codigo').doi_ou_link.first()
ref_cons = A.dropna(subset=['referencia']).groupby('fonte_codigo').referencia.first()
fontes = {k: dict(v) for k, v in PC['fontes'].items()}
preenchidos = 0
for k, v in fontes.items():  # existentes: só preenche resumo/por_que vazios
    if k in T.index:
        for campo, col in [('resumo', 'resumo'), ('por_que', 'destaque')]:
            if not v.get(campo) and txt(T.at[k, col]):
                v[campo] = txt(T.at[k, col]); preenchidos += 1
novas_f = []
for k in dict.fromkeys(N.fonte_codigo):
    if k in fontes:
        continue
    t = T.loc[k] if k in T.index else pd.Series(dtype=object)
    fontes[k] = {'ref': txt(t.get('referencia')) or txt(ref_cons.get(k)), 'titulo': txt(t.get('titulo_curto')),
                 'link': txt(t.get('link')) or txt(link_cons.get(k)), 'familia': 'Novas fontes (busca 2026, rascunho)',
                 'pub': '', 'autor': '', 'resumo': txt(t.get('resumo')), 'por_que': txt(t.get('destaque')), 'por_que_inf': False}
    novas_f.append(k)

PC2 = {'campos': campos, 'pontos': PC['pontos'] + novos, 'fontes': fontes}
for k in PC:
    if k not in PC2:
        PC2[k] = PC[k]  # 'erros' (métricas por bioma das versões) mantido como está: calculado só com os 599 antigos
cab = '// gerado por 02_codigo/17_prepara_atualizacoes.py — rascunho local, não publicado'
js = cab + '\nwindow.PC = ' + json.dumps(PC2, ensure_ascii=False, separators=(',', ':')) + ';\n'
(OUT / 'dados_novo.js').write_text(js, encoding='utf-8')

# verificação: parse e pontos antigos intactos
t2 = (OUT / 'dados_novo.js').read_text(encoding='utf-8')
chk = json.loads(t2.split('window.PC = ', 1)[1].rstrip().rstrip(';'))
assert chk['campos'] == campos and chk['pontos'][:len(PC['pontos'])] == PC['pontos']
assert all(len(p) == len(campos) for p in chk['pontos'])
assert len({p[0] for p in chk['pontos']}) == len(chk['pontos'])
assert set(p[3] for p in chk['pontos']) <= set(chk['fontes'])
for k, v in PC['fontes'].items():
    assert all(chk['fontes'][k][c] == v[c] for c in v if v[c] not in ('', None))

# ---------------- planilha de avaliação ----------------
Q = pd.DataFrame(chk['pontos'], columns=campos)
Q['novo'] = np.where(np.arange(len(Q)) >= len(PC['pontos']), 'sim', 'não')
# v0_2 está em t/ha no dados.js (mesma ordem de grandeza de bio: medianas 4,99 vs 4,27 t/ha) -> ×1000 = kg/ha
X = pd.DataFrame({'id': Q.id, 'bioma': Q.bioma, 'sitio': Q.sitio, 'fonte': Q.fonte, 'ano': Q.ano, 'mes': Q.mes,
                  'campo_kg_ha': (Q.bio * 1000).round(0), 'v0_2_kg_ha': (Q.v0_2.astype(float) * 1000).round(0),
                  'avaliacao': '', 'motivo': '', 'comentario': '', 'avaliador': '', 'novo': Q.novo})
xp = OUT / 'planilha_avaliacao_nova.xlsx'
with pd.ExcelWriter(xp, engine='xlsxwriter') as w:
    X.to_excel(w, sheet_name='avaliacao', index=False)
    ws = w.sheets['avaliacao']; neg = w.book.add_format({'bold': True})
    for j, c in enumerate(X.columns):
        ws.write(0, j, c, neg)
        ws.set_column(j, j, [10, 15, 45, 34, 7, 6, 13, 12, 12, 20, 30, 14, 7][j])
    ws.freeze_panes(1, 0)
    ws.autofilter(0, 0, len(X), len(X.columns) - 1)

# ---------------- resumo no console ----------------
pd.set_option('display.width', 200)
cont = Q.groupby(['bioma', 'novo']).size().unstack(fill_value=0)
print(cont.to_string())
print('pontos: antigos', len(PC['pontos']), '| novos', len(novos), '| total', len(Q))
print('fontes: antigas', len(PC['fontes']), '| novas', len(novas_f), '| resumo/por_que preenchidos em antigas:', preenchidos)
print('novas sem resumo:', [k for k in novas_f if not fontes[k]['resumo']], '| sem link:', [k for k in novas_f if not fontes[k]['link']])
print('novos já presentes no dados.js pela regra:', n_match)
print('novos com unidade na 14_base_auditoria:', int(N.na_14.sum()), '| com v0_2:', int(N.v0_2.notna().sum()))
print('\nmedições do _CONSOLIDADO fora (motivo):'); print(A[A.motivo_fora != ''].motivo_fora.value_counts().to_string())
print('fontes afetadas por "sem coordenada"/"sem mês":')
for m in ['sem coordenada', 'sem mês', 'sem ano']:
    print(' ', m, A[A.motivo_fora == m].fonte_codigo.nunique(), 'fontes')
print('\nnovos por bioma (fontes):'); print(N.groupby('bioma_l').agg(med=('fonte_codigo', 'size'), fontes=('fonte_codigo', 'nunique')).to_string())
print('mediana bio antigos %.2f t/ha, v0_2 antigos %.2f' % (P.bio.median(), P.v0_2.median()))
