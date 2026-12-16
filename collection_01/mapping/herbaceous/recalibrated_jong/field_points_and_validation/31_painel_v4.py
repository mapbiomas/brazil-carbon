"""31: monta (SÓ LOCAL) a atualização v4 do painel GitHub Pages e a tabela para a plataforma. Não publica nada.

Lê o que existir e regenera tudo a cada execução:
  01_dados/restrito/28_base_canonica_{pontos,unidades}.csv  -> só contagens agregadas (nenhuma coordenada sai daqui)
  03_saidas/28_metricas_v4.csv, 28_coeficientes_v4.csv, 29c_por_estrato_v4.csv
  03_saidas/22_v4/estatisticas_v4.csv + mapas/gráficos (gerados por 03_estatisticas_v4.py; mapas com limite IBGE 2026)
  painel atual: --html (cópia do index.html do main baixada só para leitura)
Saídas em 03_saidas/para_subir/painel_v4/:
  docs/explorador-biomassa/herbaceas/index.html     página atual + seção v4 entre <!-- v4:inicio --> e <!-- v4:fim -->
  docs/explorador-biomassa/herbaceas/v4/*            dados_v4.js, figuras
  plataforma/herbaceas_v4_estatisticas_nacionais.csv tabela longa (ano × bioma × versão)
  MUDANCAS.md                                        o que muda em cada destino
Nomes = os do deck: Bagé, Bagé-HLS (v3), base Carbon Data, CD·mediana, CD·Bagé recalibrada, CD·NDVI.

Uso:
  py 31_painel_v4.py --html CAMINHO_index_atual.html            gera agora com o que houver
  py 31_painel_v4.py --html ... --esperar                       espera 03_saidas/22_v4_PRONTO.txt (voltas de 10 min) e gera
"""
import argparse, datetime as dt, html, json, os, shutil, time
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
S = os.path.join(R, '03_saidas')
RES = os.path.join(R, '01_dados', 'restrito')
V4DIR = os.environ.get('HERB_V4DIR', os.path.join(S, '22_v4'))          # variáveis só para teste
OUT = os.environ.get('HERB_PAINEL_OUT', os.path.join(S, 'para_subir', 'painel_v4'))
PAG = os.path.join(OUT, 'docs', 'explorador-biomassa', 'herbaceas')
LOG = os.path.join(S, '31_painel_v4.log')

NOME_EST = {'Eliana original (fiel)': 'Bagé-HLS (v3)', 'Mediana por estrato': 'CD·mediana',
            'Eliana recalibrada (3b)': 'CD·Bagé recalibrada', 'NDVI + estrato': 'CD·NDVI'}
NOME_MET = {'1 E0 fiel': 'Bagé', 'N0': 'CD·mediana', '3b bioma: a+β·E0 (pp)': 'CD·Bagé recalibrada',
            '4 ndvi+bioma': 'CD·NDVI'}
ORDEM = ['Bagé', 'Bagé-HLS (v3)', 'CD·mediana', 'CD·Bagé recalibrada', 'CD·NDVI']
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
TETO_TCHA = 20.0   # média de bioma acima disso = valor fora da faixa física (campo: até ~10 t MS/ha); não entra no gráfico
FIGS = ['linhas_total_MtC.png', 'linhas_media_tCha.png', 'mapa_mediana_2024.png', 'mapa_eq3b_2024.png',
        'mapa_ndvi_2024.png', 'mapa_eliana_2024.png']
ROT_FIG = {'mapa_mediana_2024.png': 'CD·mediana, 2024', 'mapa_eq3b_2024.png': 'CD·Bagé recalibrada, 2024',
           'mapa_ndvi_2024.png': 'CD·NDVI, 2024', 'mapa_eliana_2024.png': 'Bagé-HLS (v3), 2024',
           'linhas_total_MtC.png': 'Carbono total por versão (milhões de t C)', 'linhas_media_tCha.png': 'Carbono médio (t C/ha)'}


def log(*m):
    t = dt.datetime.now().isoformat(timespec='seconds') + ' ' + ' '.join(map(str, m))
    print(t, flush=True)
    open(LOG, 'a', encoding='utf-8').write(t + '\n')


def f(x, n=2):
    return '—' if pd.isna(x) else f'{x:,.{n}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def le_base():
    P = pd.read_csv(os.path.join(RES, '28_base_canonica_pontos.csv'))
    U = pd.read_csv(os.path.join(RES, '28_base_canonica_unidades.csv'))
    ok = lambda s: s.astype(str).isin(['True', '1', 'sim'])
    P, U = P[ok(P.entra)], U[ok(U.entra)]
    tab = pd.DataFrame({'medicoes': P.groupby('bioma').size(), 'unidades': U.groupby('bioma').size(),
                        'grupos': U.groupby('bioma').g150.nunique()}).reindex(BIOMAS).fillna(0).astype(int)
    tot = dict(medicoes=len(P), unidades=len(U), grupos=int(U.g150.nunique()))
    return tab, tot


def le_metricas():
    M = pd.read_csv(os.path.join(S, '28_metricas_v4.csv'))
    M = M[M.degrau.isin(NOME_MET)].copy()
    M['versao'] = M.degrau.map(NOME_MET)
    return M.set_index('versao').reindex([v for v in ORDEM if v in set(M.versao)])


def le_coef():
    C = pd.read_csv(os.path.join(S, '28_coeficientes_v4.csv'))
    C = C[C.degrau.isin(['3b bioma: a+β·E0 (pp)', '4 ndvi+bioma'])].copy()
    C['versao'] = C.degrau.map(NOME_MET)
    return C


def le_estrato():
    p = os.path.join(S, '29c_por_estrato_v4.csv')
    return pd.read_csv(p) if os.path.exists(p) else None


def le_nacional():
    p = os.path.join(V4DIR, 'estatisticas_v4.csv')
    if not os.path.exists(p):
        return None
    E = pd.read_csv(p)
    E['versao'] = E.versao.map(NOME_EST).fillna(E.versao)
    E['fora_da_faixa'] = E.media_tC_ha > TETO_TCHA
    return E


def secao(base, tot, M, C, Est, E):
    h = []
    a = h.append
    hoje = dt.datetime.now().strftime('%d/%m/%Y %H:%M')
    a('<!-- v4:inicio (gerado por 02_codigo/31_painel_v4.py; não editar à mão) -->')
    a('<section class="prosa v4" id="v4-carbon-data">')
    a('<h2>v4: equações calibradas na base Carbon Data (09/12)</h2>')
    a(f'<p>A v4 recalibra a equação de Bagé (Fonseca, UFRGS) na <strong>base Carbon Data</strong>: {tot["medicoes"]} medições de biomassa herbácea, '
      f'{tot["unidades"]} unidades (sítio × ano × mês) e {tot["grupos"]} grupos espaciais. O erro é medido deixando um grupo inteiro de fora '
      '(validação LOGO) e resumido como fator típico (1 = acerto; 2 = erra pela metade ou pelo dobro). Gerado em ' + hoje + '.</p>')
    # base
    a('<h3>Base Carbon Data por bioma</h3><table class="v4t"><thead><tr><th>Bioma</th><th>Medições</th><th>Unidades</th><th>Grupos</th></tr></thead><tbody>')
    for b, r in base.iterrows():
        a(f'<tr><td>{b}</td><td>{r.medicoes}</td><td>{r.unidades}</td><td>{r.grupos}</td></tr>')
    a(f'<tr class="tot"><td>Brasil</td><td>{tot["medicoes"]}</td><td>{tot["unidades"]}</td><td>{tot["grupos"]}</td></tr></tbody></table>')
    # métricas
    a('<h3>Erro na validação (LOGO, 198 unidades, 27 grupos)</h3><table class="v4t"><thead><tr><th>Versão</th><th>Fator típico por unidade</th>'
      '<th>Fator típico por grupo</th><th>Razão contra CD·mediana (IC 95%)</th><th>Grupos em que bate a CD·mediana</th></tr></thead><tbody>')
    for v, r in M.iterrows():
        ic = '' if pd.isna(r.ic_lo) else f' ({f(r.ic_lo)}–{f(r.ic_hi)})'
        a(f'<tr><td>{v}</td><td>{f(r.fator_unid)}×</td><td>{f(r.fator_grupo)}×</td><td>{f(r.razao_N0)}{ic}</td>'
          f'<td>{"" if pd.isna(r.grupos_melhor_N0) else r.grupos_melhor_N0}</td></tr>')
    a('</tbody></table>')
    if Est is not None:
        a('<h3>Erro por estrato (fator típico)</h3><table class="v4t"><thead><tr><th>Estrato</th><th>Medições</th><th>Grupos</th>'
          '<th>Campo (t MS/ha, mediana)</th><th>Bagé</th><th>CD·mediana</th><th>CD·Bagé recalibrada</th><th>CD·NDVI</th></tr></thead><tbody>')
        for _, r in Est.iterrows():
            cls = ' class="tot"' if r.estrato == 'Brasil' else ''
            a(f'<tr{cls}><td>{r.estrato}</td><td>{r.medicoes}</td><td>{r.grupos}</td><td>{f(r.obs_med, 1)}</td><td>{f(r["erro_Bagé"])}×</td>'
              f'<td>{f(r["erro_CD·mediana"])}×</td><td>{f(r["erro_CD·Bagé"])}×</td><td>{f(r["erro_CD·NDVI"])}×</td></tr>')
        a('</tbody></table>')
    # coeficientes
    a('<h3>Coeficientes por estrato (fator de carbono 0,47)</h3><table class="v4t"><thead><tr><th>Versão</th><th>Estrato</th><th>Intercepto</th>'
      '<th>β·E0</th><th>β·NDVI</th><th>Correção de Duan</th></tr></thead><tbody>')
    for _, r in C.iterrows():
        a(f'<tr><td>{r.versao}</td><td>{r.bioma}</td><td>{f(r.intercepto, 3)}</td><td>{f(r.b_lnE0, 3)}</td><td>{f(r.b_ndvi, 3)}</td><td>{f(r.duan, 3)}</td></tr>')
    a('</tbody></table>')
    # nacional
    a('<h3>Estoque nacional 2013–2025</h3>')
    if E is None:
        a('<p class="v4-aguarda">Aguardando os mapas nacionais v4 (exports em andamento). Esta tabela se preenche sozinha quando '
          '<code>03_saidas/22_v4/estatisticas_v4.csv</code> existir.</p>')
    else:
        br = E[E.bioma == 'Brasil']
        anos = sorted(br.ano.unique())
        vers = [v for v in ORDEM if v in set(br.versao)]
        a('<table class="v4t"><thead><tr><th>Ano</th>' + ''.join(f'<th>{v} (milhões de t C)</th>' for v in vers) + '</tr></thead><tbody>')
        for y in anos:
            cel = []
            for v in vers:
                q = br[(br.ano == y) & (br.versao == v)]
                ruim = E[(E.ano == y) & (E.versao == v) & E.fora_da_faixa].any().any()
                cel.append('<td class="ruim">em revisão</td>' if ruim or q.empty else f'<td>{f(q.total_MtC.iloc[0], 1)}</td>')
            a(f'<tr><td>{y}</td>{"".join(cel)}</tr>')
        a('</tbody></table>')
        if E.fora_da_faixa.any():
            a(f'<p class="v4-aguarda">"em revisão": algum bioma passa de {f(TETO_TCHA, 0)} t C/ha de média, fora da faixa física; '
              'o valor não é mostrado até o mapa ser revisto.</p>')
        a('<div class="v4figs">')
        for fg in FIGS:
            if os.path.exists(os.path.join(V4DIR, fg)):
                a(f'<figure><img src="v4/{fg}" alt="{ROT_FIG[fg]}" loading="lazy"><figcaption>{ROT_FIG[fg]}'
                  f'{" · limite de biomas IBGE 2026" if fg.startswith("mapa") else ""}</figcaption></figure>')
        a('</div>')
    a('<p><small>Área de campo = classes 7, 11, 12, 50, 77, 84 da Coleção 11 no ano; classe 29 fora da área. Biomas: limite IBGE 2026. '
      'Total = média do bioma × área de campo. Dados: <a href="v4/dados_v4.js">v4/dados_v4.js</a>.</small></p>')
    a('</section>')
    a('<style>.v4t{border-collapse:collapse;font-size:.92em;margin:.4em 0 1.2em}.v4t th,.v4t td{border-bottom:1px solid var(--grid);padding:.25em .6em;text-align:right}'
      '.v4t th:first-child,.v4t td:first-child{text-align:left}.v4t tr.tot td{font-weight:600}.v4t td.ruim{color:var(--destaque)}'
      '.v4-aguarda{background:var(--warn-bg);border-left:3px solid var(--warn-line);padding:.5em .8em}'
      '.v4figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1em}.v4figs img{width:100%}</style>')
    a('<!-- v4:fim -->')
    return '\n'.join(h)


def gera(html_atual):
    base, tot = le_base()
    M, C, Est, E = le_metricas(), le_coef(), le_estrato(), le_nacional()
    os.makedirs(os.path.join(PAG, 'v4'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'plataforma'), exist_ok=True)
    # dados_v4.js (agregados; nada de coordenadas)
    dados = {'gerado': dt.datetime.now().isoformat(timespec='seconds'), 'base_carbon_data': {'total': tot, 'por_bioma': base.reset_index(names='bioma').to_dict('records')},
             'metricas_logo': M.reset_index()[['versao', 'fator_unid', 'fator_grupo', 'razao_N0', 'ic_lo', 'ic_hi']].to_dict('records'),
             'coeficientes': C[['versao', 'bioma', 'intercepto', 'b_lnE0', 'b_ndvi', 'duan', 'fator_C']].to_dict('records'),
             'nacional': None if E is None else E.to_dict('records')}
    js = 'window.HERB_V4 = ' + json.dumps(dados, ensure_ascii=False, default=lambda x: None).replace('NaN', 'null') + ';\n'
    open(os.path.join(PAG, 'v4', 'dados_v4.js'), 'w', encoding='utf-8').write(js)
    copiadas = []
    for fg in FIGS:
        p = os.path.join(V4DIR, fg)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(PAG, 'v4', fg)); copiadas.append(fg)
    # página: insere/substitui a seção antes dos KPIs
    pag = open(html_atual, encoding='utf-8').read()
    sec = secao(base, tot, M, C, Est, E)
    if '<!-- v4:inicio' in pag:
        i, j = pag.index('<!-- v4:inicio'), pag.index('<!-- v4:fim -->') + len('<!-- v4:fim -->')
        pag = pag[:i] + sec + pag[j:]
    else:
        k = pag.index('<div class="kpis" id="kpis">')
        pag = pag[:k] + sec + '\n' + pag[k:]
    open(os.path.join(PAG, 'index.html'), 'w', encoding='utf-8').write(pag)
    # plataforma
    if E is not None:
        E[['ano', 'bioma', 'versao', 'area_campo_Mha', 'frac_com_valor', 'media_tC_ha', 'total_MtC', 'area_c29_Mha', 'fora_da_faixa']] \
            .to_csv(os.path.join(OUT, 'plataforma', 'herbaceas_v4_estatisticas_nacionais.csv'), index=False, encoding='utf-8')
    M.reset_index()[['versao', 'n', 'grupos', 'fator_unid', 'fator_grupo', 'razao_N0', 'ic_lo', 'ic_hi']] \
        .to_csv(os.path.join(OUT, 'plataforma', 'herbaceas_v4_metricas_logo.csv'), index=False, encoding='utf-8')
    C.to_csv(os.path.join(OUT, 'plataforma', 'herbaceas_v4_coeficientes.csv'), index=False, encoding='utf-8')
    # MUDANCAS.md
    m = ['# Atualização v4 preparada (rascunho local, NÃO publicado)', '',
         f'Gerado por `02_codigo/31_painel_v4.py` em {dt.datetime.now():%d/%m/%Y %H:%M}. Nada foi enviado.', '',
         '## GitHub Pages (wallyboy22/carboncal_2-0, branch main)',
         '- `docs/explorador-biomassa/herbaceas/index.html`: nova seção "v4: equações calibradas na base Carbon Data" antes dos KPIs '
         '(base por bioma, erro LOGO, erro por estrato, coeficientes, estoque nacional). Resto da página intacto.',
         '- novo `docs/explorador-biomassa/herbaceas/v4/dados_v4.js` (só agregados, sem coordenadas)',
         f'- figuras novas em `v4/`: {", ".join(copiadas) if copiadas else "nenhuma ainda (aguardando 22_v4)"}',
         '- `pontos/dados.js` NÃO muda aqui (o rascunho com 832 pontos continua separado em `para_subir/dados_novo.js`).', '',
         '## Plataforma', '- `plataforma/*.csv`: estatísticas nacionais (se prontas), métricas LOGO e coeficientes, com os nomes do deck.', '',
         '## Estado das estatísticas nacionais',
         '- v4: ' + ('prontas' if E is not None else 'aguardando `03_saidas/22_v4/estatisticas_v4.csv`'),
         ('- versões/anos com média de bioma > %.0f t C/ha marcados "em revisão": %s' % (TETO_TCHA,
          ', '.join(sorted({f"{r.versao} {r.ano}" for _, r in E[E.fora_da_faixa].iterrows()})) or 'nenhum')) if E is not None else '']
    open(os.path.join(OUT, 'MUDANCAS.md'), 'w', encoding='utf-8').write('\n'.join(m) + '\n')
    log('gerado em', OUT, '| nacional v4:', 'sim' if E is not None else 'não', '| figuras:', len(copiadas))


ap = argparse.ArgumentParser()
ap.add_argument('--html', required=True)
ap.add_argument('--esperar', action='store_true')
a = ap.parse_args()
if a.esperar:
    gera(a.html)
    while not os.path.exists(os.path.join(S, '22_v4_PRONTO.txt')):
        log('aguardando 22_v4_PRONTO.txt'); time.sleep(600)
gera(a.html)
