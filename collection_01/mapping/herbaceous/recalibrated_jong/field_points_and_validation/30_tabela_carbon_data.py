"""[09/12/2026] Tabela para o Carbon Data: trabalhos que entram na base v4 (28a) e seus pontos.
Aba 'trabalhos': 1 linha por trabalho, com referência, páginas, resumo, autores, contato (e-mail publicado), onde achar, acesso,
  e o que entrou na base (pontos, medições, biomas, anos, onde no texto estão os dados).
Aba 'pontos': lat/lon de cada ponto que entra (id, sítio, data, biomassa).
Metadados da web (autores, e-mails, acesso): 03_saidas/30_metadados_web.csv (levantado em fontes públicas; e-mail só se publicado).
Saídas: 03_saidas/30_TABELA_CARBON_DATA.xlsx e .csv
"""
import os, glob, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D); DR = os.path.join(R, '01_dados', 'restrito'); S = os.path.join(R, '03_saidas')
P = pd.read_csv(os.path.join(DR, '28_base_canonica_pontos.csv')); E = P[P.entra == True].copy()
U = pd.read_csv(os.path.join(DR, '28_base_canonica_unidades.csv')); U = U[U.entra]
T = pd.read_csv(os.path.join(S, 'TABELA_FONTES.csv')).set_index('fonte_codigo')
fs = [f for f in glob.glob(os.path.join(R, '01_dados', 'candidatos', '*.csv')) if not os.path.basename(f).startswith('_')]
C = pd.concat([pd.read_csv(f, dtype=str) for f in fs], ignore_index=True)
C = C.groupby('fonte_codigo').agg(lambda s: ' ; '.join(sorted(set(s.dropna().astype(str)))))
W = pd.read_csv(os.path.join(S, '30_metadados_web.csv'), sep=';', dtype=str).set_index('fonte')

lin = []
for f, g in E.groupby('fonte'):
    t = T.loc[f]; w = W.loc[f] if f in W.index else pd.Series(dtype=str); c = C.loc[f] if f in C.index else pd.Series(dtype=str)
    q = lambda s, k: (s.get(k) if isinstance(s.get(k), str) and s.get(k).strip() else '')
    lin.append({
        'código': f,
        'título': q(w, 'titulo') or q(t, 'titulo_curto'),
        'autores': q(w, 'autores'),
        'ano': q(w, 'ano'),
        'veículo / tipo': q(w, 'veiculo') or q(c, 'tipo_doc'),
        'páginas': q(w, 'paginas'),
        'referência': q(t, 'referencia'),
        'resumo do trabalho': q(t, 'resumo'),
        'onde achar (DOI/URL)': q(w, 'onde_achar') or q(t, 'link') or q(c, 'doi_ou_link'),
        'acesso': q(w, 'acesso'),
        'contato (autor)': q(w, 'autor_contato'),
        'e-mail publicado': q(w, 'email'),
        'onde o e-mail aparece': q(w, 'fonte_email'),
        'onde estão os dados no texto': q(c, 'onde_no_texto'),
        'pontos na base v4': len(g),
        'medições (sítio-mês)': int((U.fonte == f).sum()) if 'fonte' in U else np.nan,
        'estratos': ', '.join(sorted(g.estrato.dropna().astype(str).unique())),
        'anos de coleta': f'{int(g.ano.min())}–{int(g.ano.max())}' if g.ano.min() != g.ano.max() else f'{int(g.ano.min())}',
        'lat média': round(g.lat.mean(), 4), 'lon média': round(g.lon.mean(), 4),
        'observações': q(w, 'obs'),
    })
TB = pd.DataFrame(lin).sort_values(['estratos', 'código'])
PT = E[['id', 'fonte', 'sitio_id', 'bioma', 'estrato', 'ano', 'mes', 'lat', 'lon', 'bio', 'classe']].rename(
    columns={'fonte': 'código', 'bio': 'biomassa_kg_MS_ha', 'classe': 'classe_MapBiomas'}).sort_values(['código', 'ano', 'mes'])
out = os.path.join(S, '30_TABELA_CARBON_DATA.xlsx')
with pd.ExcelWriter(out, engine='xlsxwriter') as xw:
    wrap = xw.book.add_format({'text_wrap': True, 'valign': 'top'}); hd = xw.book.add_format({'bold': True, 'bg_color': '#DDEBF7', 'text_wrap': True, 'valign': 'top'})
    for nome, df in [('trabalhos', TB), ('pontos', PT)]:
        df.to_excel(xw, sheet_name=nome, index=False); ws = xw.sheets[nome]; ws.freeze_panes(1, 1)
        for i, c in enumerate(df.columns):
            L = max([len(str(c))] + [len(str(v)) for v in df[c].head(60)])
            ws.set_column(i, i, min(max(10, L * 0.9), 55), wrap); ws.write(0, i, c, hd)
        ws.autofilter(0, 0, len(df), len(df.columns) - 1)
TB.to_csv(os.path.join(S, '30_TABELA_CARBON_DATA.csv'), index=False, encoding='utf-8-sig')
print(len(TB), 'trabalhos;', len(PT), 'pontos ->', out)
print(TB[['código', 'acesso', 'e-mail publicado']].to_string(index=False))
