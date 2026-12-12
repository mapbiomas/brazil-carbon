"""37: monta (SÓ LOCAL) a seção da 4ª Comunicação Nacional para a página atual do explorador de biomassa (herbáceas).

Escopo do OK do usuário (11/12, ~01h): só a 4CN (original e retificada) no explorador já existente. Sem a seção v4,
sem herbáceas v5, sem agricultura v2 e sem a página da integração.

Entradas: 03_saidas/35_explorador/estatisticas_4cn_bandas.csv (12 tabelas GEE: bioma IBGE 2026 × classe Col. 11 2010)
          03_saidas/para_subir/explorador_1012/.../herbaceas/r1012/mapa_4cn_{original,retificada}_AGB.png (36 --mapas)
          03_saidas/para_subir/explorador_4cn/_index_main_atual.html (cópia do main no ar)
ATENÇÃO (12/12/2026): no site, a seção 4CN e a pasta r4cn passaram de herbaceas/ para comparacao/; ajuste PH antes de rodar de novo.
Saída:    03_saidas/para_subir/explorador_4cn/docs/explorador-biomassa/herbaceas/{index.html, r4cn/*}
"""
import datetime as dt, os, shutil
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(os.path.dirname(D), '03_saidas')
OUT = os.path.join(S, 'para_subir', 'explorador_4cn'); PH = os.path.join(OUT, 'docs', 'explorador-biomassa', 'herbaceas')
PR = os.path.join(PH, 'r4cn'); os.makedirs(PR, exist_ok=True)
MAPAS = os.path.join(S, 'para_subir', 'explorador_1012', 'docs', 'explorador-biomassa', 'herbaceas', 'r1012')
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
GRUPOS = ['floresta', 'herbácea', 'pastagem', 'agricultura', 'sem vegetação']
BANDAS = [('agb', 'AGB (acima do solo)'), ('bgb', 'BGB (raízes)'), ('cdw', 'CDW (madeira morta)'), ('litter', 'serapilheira'), ('total', 'TOTAL')]
PAL = ['#D9D9D4', '#FFF5B8', '#F3DF7E', '#D6D27A', '#B2C47F', '#98B98D', '#7FA99B', '#5F9590', '#40807F', '#2C6A70', '#2C5A63', '#2F444A', '#3B332E']
ROT = ['0', '≤0,25', '≤0,5', '≤0,75', '≤1', '≤2', '≤5', '≤10', '≤25', '≤50', '≤100', '≤150', '>150']
COR = {'original': '#7FA99B', 'retificada': '#2C5A63'}


def n(x, k=1):
    return '—' if pd.isna(x) else f'{x:,.{k}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


B = pd.read_csv(os.path.join(S, '35_explorador', 'estatisticas_4cn_bandas.csv'))
B = B[B.produto == '4cn']
assert set(B.variante) == {'original', 'retificada'}, set(B.variante)
assert set(B.bioma) == set(BIOMAS), set(B.bioma)
V = ['original', 'retificada']
cols = [f'{b}_tC' for b, _ in BANDAS]
por_b = B.groupby(['variante', 'bioma'])[['area_ha'] + cols].sum()
br = B.groupby('variante')[['area_ha'] + cols].sum()

# ---- figura: AGB por bioma, original × retificada (barras lado a lado)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np
fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
y = np.arange(len(BIOMAS)); h = .38
for k, v in enumerate(V):
    mt = [por_b.loc[(v, b), 'agb_tC'] / 1e9 for b in BIOMAS]
    tha = [por_b.loc[(v, b), 'agb_tC'] / por_b.loc[(v, b), 'area_ha'] for b in BIOMAS]
    axs[0].barh(y + (k - .5) * h, mt, h, color=COR[v], label=f'4CN {v}')
    axs[1].barh(y + (k - .5) * h, tha, h, color=COR[v], label=f'4CN {v}')
for ax, t in zip(axs, ['Estoque de carbono acima do solo (Gt C)', 'Média por hectare (t C/ha)']):
    ax.set_yticks(y); ax.set_yticklabels(BIOMAS); ax.invert_yaxis(); ax.grid(axis='x', alpha=.3); ax.set_title(t, loc='left', fontsize=10.5)
axs[1].set_yticklabels([]); axs[0].legend(frameon=False, fontsize=8, loc='lower right')
fig.suptitle('4ª Comunicação Nacional, banda AGB, por bioma (limite IBGE 2026)', x=.01, ha='left', fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(PR, 'barras_4cn_bioma.png'), dpi=180, bbox_inches='tight'); plt.close(fig)
for v in V:
    shutil.copy(os.path.join(MAPAS, f'mapa_4cn_{v}_AGB.png'), os.path.join(PR, f'mapa_4cn_{v}_AGB.png'))
B.drop(columns=['unidade']).to_csv(os.path.join(PR, 'estatisticas_4cn.csv'), index=False, encoding='utf-8-sig')

# ---- tabelas
t1 = ['<table class="tb"><thead><tr><th>Bioma</th><th>Área<br><small>Mha</small></th>'
      + ''.join(f'<th>AGB {v}<br><small>Gt C · t C/ha</small></th>' for v in V) + '<th>Retificada − original<br><small>t C/ha</small></th></tr></thead><tbody>']
for b in BIOMAS + ['Brasil']:
    r = {v: (br.loc[v] if b == 'Brasil' else por_b.loc[(v, b)]) for v in V}
    m = {v: r[v].agb_tC / r[v].area_ha for v in V}
    t1.append(f'<tr{" class=tot" if b == "Brasil" else ""}><td>{b}</td><td>{n(r["original"].area_ha / 1e6)}</td>'
              + ''.join(f'<td>{n(r[v].agb_tC / 1e9, 3)} · {n(m[v], 2)}</td>' for v in V) + f'<td>{m["retificada"] - m["original"]:+.2f}'.replace('.', ',') + '</td></tr>')
t1.append('</tbody></table>')

t2 = ['<table class="tb"><thead><tr><th>Bioma</th>' + ''.join(f'<th>{nm}<br><small>orig. · retif.</small></th>' for _, nm in BANDAS) + '</tr></thead><tbody>']
for b in BIOMAS + ['Brasil']:
    r = {v: (br.loc[v] if b == 'Brasil' else por_b.loc[(v, b)]) for v in V}
    t2.append(f'<tr{" class=tot" if b == "Brasil" else ""}><td>{b}</td>'
              + ''.join(f'<td>{n(r["original"][c] / r["original"].area_ha)} · {n(r["retificada"][c] / r["retificada"].area_ha)}</td>' for c in cols) + '</tr>')
t2.append('</tbody></table>')

g = B.groupby(['variante', 'bioma', 'grupo'])[['area_ha', 'agb_tC']].sum()
t3 = ['<table class="tb"><thead><tr><th>Bioma</th>' + ''.join(f'<th>{gr}<br><small>orig. · retif.</small></th>' for gr in GRUPOS) + '</tr></thead><tbody>']
for b in BIOMAS:
    cel = []
    for gr in GRUPOS:
        try:
            cel.append('<td>' + ' · '.join(n(g.loc[(v, b, gr)].agb_tC / g.loc[(v, b, gr)].area_ha) for v in V) + '</td>')
        except KeyError:
            cel.append('<td>—</td>')
    t3.append(f'<tr><td>{b}</td>{"".join(cel)}</tr>')
t3.append('</tbody></table>')

LEG = '<div class="leg">' + ''.join(f'<span><i style="background:{c}"></i>{r}</span>' for c, r in zip(PAL, ROT)) + ' t C/ha</div>'
CSS = ('<style>#rodada-4cn .tb{border-collapse:collapse;font-size:.9em;margin:.4em 0 1.2em}#rodada-4cn .tb th,#rodada-4cn .tb td{border-bottom:1px solid var(--grid);'
       'padding:.25em .55em;text-align:right}#rodada-4cn .tb th:first-child,#rodada-4cn .tb td:first-child{text-align:left}#rodada-4cn .tb tr.tot td{font-weight:600}'
       '#rodada-4cn .figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:1em}#rodada-4cn .figs img{width:100%}'
       '#rodada-4cn .leg{display:flex;flex-wrap:wrap;gap:.35em;font-size:.78em;margin:.3em 0}#rodada-4cn .leg i{display:inline-block;width:14px;height:10px;margin-right:3px}'
       '#rodada-4cn .tabw{overflow-x:auto}</style>')
hoje = dt.datetime.now().strftime('%d/%m/%Y')
sec = '\n'.join([
    '<!-- r4cn:inicio (gerado por 02_codigo/37_publica_4cn.py) -->', '<section class="prosa" id="rodada-4cn">',
    '<h2>Referência: mapa de carbono da 4ª Comunicação Nacional (original e retificada)</h2>',
    '<p>O mapa de biomassa da 4ª Comunicação Nacional do Brasil à UNFCCC entra no explorador como <b>referência de comparação</b>, '
    'em duas versões: a <b>original</b> e a <b>retificada</b>. É um mapa de vegetação de referência histórica (sem o uso atual da terra): '
    'áreas hoje ocupadas por pastagem ou agricultura aparecem com o carbono da vegetação nativa que havia ali. Por isso, a comparação com '
    'os nossos mapas só faz sentido nas classes naturais.</p>',
    '<p>Valores em <b>t C/ha</b> (toneladas de carbono por hectare), resolução de 30 m. As somas são por bioma (limite IBGE 2026); '
    'os grupos de classe vêm da Coleção 11 do MapBiomas em 2010 e servem só para separar os totais.</p>',
    '<h3>Carbono acima do solo (AGB) por bioma</h3><div class="tabw">', *t1, '</div>',
    '<h3>Média por hectare em cada compartimento</h3><p>t C/ha; em cada célula, original · retificada.</p><div class="tabw">', *t2, '</div>',
    '<h3>AGB por grupo de classe (Coleção 11, 2010)</h3><p>t C/ha; em cada célula, original · retificada. Pastagem e agricultura '
    'mostram o carbono da vegetação de referência, não o do uso atual.</p><div class="tabw">', *t3, '</div>',
    '<div class="figs">',
    '<figure><img src="r4cn/mapa_4cn_original_AGB.png" alt="Mapa da 4CN original, banda AGB" loading="lazy">'
    f'<figcaption>4CN original · AGB · limite dos biomas IBGE 2026</figcaption>{LEG}</figure>',
    '<figure><img src="r4cn/mapa_4cn_retificada_AGB.png" alt="Mapa da 4CN retificada, banda AGB" loading="lazy">'
    f'<figcaption>4CN retificada · AGB · limite dos biomas IBGE 2026</figcaption>{LEG}</figure>',
    '</div>',
    '<figure><img src="r4cn/barras_4cn_bioma.png" alt="AGB por bioma, original e retificada" loading="lazy" style="width:100%"></figure>',
    f'<p><small>Estatísticas agregadas por bioma × classe em 30 m no Google Earth Engine. Tabela: '
    f'<a href="r4cn/estatisticas_4cn.csv">estatisticas_4cn.csv</a> (somas em ha e t C). Atualizado em {hoje}.</small></p>',
    '</section>', CSS, '<!-- r4cn:fim -->'])

pag = open(os.path.join(OUT, '_index_main_atual.html'), encoding='utf-8').read()
if '<!-- r4cn:inicio' in pag:
    i, j = pag.index('<!-- r4cn:inicio'), pag.index('<!-- r4cn:fim -->') + len('<!-- r4cn:fim -->'); pag = pag[:i] + sec + pag[j:]
else:
    k = pag.index('<div class="kpis" id="kpis">'); pag = pag[:k] + sec + '\n' + pag[k:]
open(os.path.join(PH, 'index.html'), 'w', encoding='utf-8', newline='\n').write(pag)
print('ok', PH, sorted(os.listdir(PR)))
