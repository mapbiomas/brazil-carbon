"""Tabela-mestra de fontes: classificação + resumo + destaque + garantia de unidades.

Entradas: 01_dados/CLASSIFICACAO_FONTES.csv, 01_dados/restrito/dados.js (fontes da base),
01_dados/candidatos/_resumos_{A,B,C}.csv, 03_saidas/garantia_unidades_medicoes.csv.
Saídas: 03_saidas/TABELA_FONTES.csv e .xlsx (abas: fontes, lidas_descartadas).
Só local: nada é enviado.
"""
import json
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[1]
C = pd.read_csv(R / '01_dados/CLASSIFICACAO_FONTES.csv')

s = (R / '01_dados/restrito/dados.js').read_text(encoding='utf-8')
F = json.loads(s[s.index('{'):s.rindex('}') + 1])['fontes']
base = pd.DataFrame([{'fonte_codigo': k, 'titulo_curto': f"{v.get('autor', '')} — {v.get('titulo', '')}".strip(' —'),
                      'resumo': v.get('resumo', ''), 'destaque': v.get('por_que', ''),
                      'ref_js': v.get('ref', ''), 'link': v.get('link', ''), 'nova_referencia': 'nao'}
                     for k, v in F.items()])

res = [pd.read_csv(R / f'01_dados/candidatos/_resumos_{x}.csv', dtype=str, escapechar='\\').fillna('')
       for x in 'ABC' if (R / f'01_dados/candidatos/_resumos_{x}.csv').exists()]
res = pd.concat(res, ignore_index=True) if res else pd.DataFrame(columns=['fonte_codigo'])
com = res[res.fonte_codigo != ''].drop_duplicates('fonte_codigo')
sem = res[res.fonte_codigo == '']
com = com[~com.fonte_codigo.isin(base.fonte_codigo)]
txt = pd.concat([base, com], ignore_index=True)

G = pd.read_csv(R / '03_saidas/garantia_unidades_medicoes.csv', dtype={'fonte_codigo': str})
rank = {'verde': 0, 'amarelo': 1, 'amarelo forte': 2, 'vermelho': 3}
G['_r'] = G.garantia.str.split(':').str[0].str.strip().map(rank)
g = G.groupby('fonte_codigo').agg(
    garantia=('garantia', lambda s: s.loc[G.loc[s.index, '_r'].idxmax()]),
    unidade_origem=('bio_unidade', lambda u: '; '.join(sorted(set(map(str, u.dropna())))[:3])),
    compartimento=('compartimento', lambda u: '; '.join(sorted(set(map(str, u.dropna()))))),
    massa_seca=('massa_seca', lambda u: '; '.join(sorted(set(map(str, u.dropna()))))),
    conversao_ok=('ok_conversao', 'mean')).reset_index()

T = C.merge(txt, on='fonte_codigo', how='left').merge(g, on='fonte_codigo', how='left')
T['referencia'] = T.referencia.fillna(T.ref_js)
T = T.rename(columns={'no_teste_principal': 'unidades_teste_principal'})
cols = ['fonte_codigo', 'bioma', 'origem', 'classe', 'unidades_teste_principal', 'medicoes', 'ponto', 'ponto_sem_mes',
        'ano_min', 'ano_max', 'titulo_curto', 'referencia', 'link', 'resumo', 'destaque', 'motivo',
        'garantia', 'unidade_origem', 'compartimento', 'massa_seca']
T = T[cols].sort_values(['unidades_teste_principal', 'bioma', 'fonte_codigo'], ascending=[False, True, True])
T.to_csv(R / '03_saidas/TABELA_FONTES.csv', index=False, encoding='utf-8-sig')
with pd.ExcelWriter(R / '03_saidas/TABELA_FONTES.xlsx') as w:
    T.to_excel(w, sheet_name='fontes', index=False)
    sem.drop(columns=['fonte_codigo']).to_excel(w, sheet_name='lidas_descartadas', index=False)
print(len(T), 'fontes;', T.resumo.isna().sum(), 'sem resumo;', len(sem), 'lidas/descartadas')
print(T[T.resumo.isna()].fonte_codigo.tolist())




