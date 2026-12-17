"""Gera a guia Florestas do explorador a partir das métricas de integ_23b (nada publicado aqui).

Uso: python integ_23c_pagina_florestas.py <docs/explorador-biomassa> [--etapa base|ft02]
Mantém o <head>/CSS e os dois mapas só de campo (mapa_ifn_cobertura, mapa_ifn_carbono); troca o resto.
"""
import os, sys, shutil
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, '..', 'figuras', 'validacao_florestas')
DOCS = sys.argv[1]
ETAPA = sys.argv[sys.argv.index('--etapa') + 1] if '--etapa' in sys.argv else 'base'
PAG = os.path.join(DOCS, 'florestas')
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
BRUTO = ETAPA == 'base'
INTEG = 'Mapa integrado'
SPAWN_ROT = 'Spawn 2020 (2010)'
MOSTRA_SPAWN = False
SPAWN_NOTA_IFN = (' O Spawn só existe para 2010: entra com o mapa de 2010 contra parcelas medidas de 2011 a 2024, '
                  'então parte da diferença é desmatamento, degradação ou crescimento depois de 2010.')
SPAWN_FONTE = '<a href="https://doi.org/10.1038/s41597-020-0444-4">Scientific Data 7:112</a>, <code>NASA/ORNL/biomass_carbon_density/v1</code>, banda agb, ~300 m'
SPAWN_NOTA = (' O Spawn só existe para 2010: entra com o mapa de 2010 contra o GEDI de 2020–2022 e contra parcelas medidas de 2011 em diante, '
              'então parte da diferença é desmatamento, degradação ou crescimento depois de 2010.')


def br(x, d=2):
    return f'{x:.{d}f}'.replace('.', ',')


def pct(x):
    if round(x) == 0:
        return '0%'
    return (f'{x:+.0f}%').replace('-', '−')


def celula(r, unid, dentro=False, melhor=False):
    if r is None:
        return '<td>–</td>'
    poucos = r.n < 30
    st = ' style="color:var(--muted)"' if (dentro or poucos) else ''
    cls = ''
    extra = f' · {int(r.n)} {unid}' if poucos else ''
    med = ''
    corr = '' if r.r != r.r else f' · r {br(r.r)}'  # sem correlação com 3 amostras
    return f'<td{cls}{st}>{br(r.fator)}×{"*" if dentro else ""}{med}<br><small>{pct(r.vies_pct)}{corr}{extra}</small></td>'


def tabela_fator(t, recorte, unid, ifn):
    t = t[t.recorte == recorte]
    bs = [b for b in BIOMAS if b in set(t.bioma)]
    nb = {b: int(t[t.bioma == b].n.max()) for b in bs}
    h = '<div style="overflow-x:auto"><table class="t"><tr><th>produto</th>' + \
        ''.join(f'<th>{b}<br><small>{nb[b]} {unid}</small></th>' for b in bs) + '</tr>'
    ordem = ['Média do bioma (régua)', 'GT/BAP', INTEG, 'ESA CCI v6', 'Ometto 2023', 'Zimbres 2021', 'Avitabile 2016', '4CN (QCN)', 'Spawn 2020 (2010)']
    for p in [p for p in ordem if p == 'GT/BAP' or p in set(t.produto) or (p == SPAWN_ROT and MOSTRA_SPAWN)]:
        nome = 'Entrega do GT do bioma (BAP no Pantanal)' if p == 'GT/BAP' else p
        h += f'<tr><td>{nome}</td>'
        for b in bs:
            s = t[t.bioma == b]
            r = s[s.tipo == 'entrega'] if p == 'GT/BAP' else s[s.produto == p]
            if r.empty:
                h += '<td>–</td>'; continue
            r = r.iloc[0]
            mapas = s[(s.tipo != 'regua') & (s.n >= 30)]
            melhor = not mapas.empty and r.tipo != 'regua' and r.fator <= mapas.fator.min() * 1.02
            dentro = bool(ifn and r.get('dentro_amostra', False))
            h += celula(r, unid, dentro, melhor)
        h += '</tr>'
    return h + '</table></div>'


def tabela_pontius(t, unid):
    t = t[(t.recorte == 'floresta + savana') & (t.tipo != 'regua')]
    bs = [b for b in BIOMAS if b in set(t.bioma)]
    h = '<div style="overflow-x:auto"><table class="t"><tr><th>produto</th>' + ''.join(f'<th>{b}</th>' for b in bs) + '</tr>'
    for p in [p for p in ['GT/BAP', INTEG, 'ESA CCI v6', 'Ometto 2023', 'Zimbres 2021', 'Avitabile 2016', '4CN (QCN)', 'Spawn 2020 (2010)'] if p == 'GT/BAP' or p in set(t.produto) or (p == SPAWN_ROT and MOSTRA_SPAWN)]:
        h += f'<tr><td>{"Entrega do GT do bioma" if p == "GT/BAP" else p}</td>'
        for b in bs:
            s = t[t.bioma == b]
            r = s[s.tipo == 'entrega'] if p == 'GT/BAP' else s[s.produto == p]
            if r.empty:
                h += '<td>–</td>'; continue
            r = r.iloc[0]
            q = 100 * r.quantidade / r.MAD if r.MAD else 0
            lado = 'acima' if r.MD >= 0 else 'abaixo'
            h += f'<td>{br(r.MAD, 1)}<br><small>{q:.0f}% qtd. ({lado}) · {abs(100 - q):.0f}% aloc.</small></td>'
        h += '</tr>'
    return h + '</table></div>'


def destaques(tg, ti):
    """Frases curtas geradas dos números (sem afirmações fixas)."""
    L = []
    g = tg[(tg.recorte == 'floresta + savana')]
    for b in BIOMAS:
        s = g[(g.bioma == b) & (g.tipo != 'regua') & (g.n >= 30)].sort_values('fator')
        if s.empty:
            continue
        i = s[s.tipo == 'integ'].iloc[0]; rg = g[(g.bioma == b) & (g.tipo == 'regua')].iloc[0]
        r = s[s.tipo == 'ref'].iloc[0]; d = i.fator / rg.fator - 1; q = 100 * i.quantidade / i.MAD
        c = 'empata com a média do bioma' if abs(d) <= .02 else 'erra menos que a média do bioma' if d < 0 else 'erra mais que a média do bioma'
        L.append(f'<li><b>{b}:</b> o integrado erra {br(i.fator)}× e {c} ({br(rg.fator)}×). Fica {abs(i.vies_pct):.0f}% '
                 f'{"acima" if i.vies_pct > 0 else "abaixo"} do GEDI. Referência mais próxima do GEDI: {r.produto}, {br(r.fator)}×. '
                 f'O erro é {q:.0f}% de quantidade e {100 - q:.0f}% de alocação.</li>')
    return '<ul>' + ''.join(L) + '</ul>'


def main():
    tg = pd.read_csv(os.path.join(FIG, f'metricas_gedi_{ETAPA}.csv'))
    ti = pd.read_csv(os.path.join(FIG, f'metricas_ifn_{ETAPA}.csv'))
    html = open(os.path.join(PAG, 'index.html'), encoding='utf-8').read()
    cab = html[:html.index('<section class="prosa">')]
    fd = os.path.join(PAG, 'figuras')
    for f in os.listdir(fd):
        if f.startswith('validacao_') or f == 'mapa_ifn_vies.png':
            os.remove(os.path.join(fd, f))
    for f in ['validacao_gedi_por_bioma.png', 'pontius_gedi_por_bioma.png', 'validacao_ifn_por_bioma.png',
              'pontius_ifn_por_bioma.png', 'mapa_ifn_vies.png']:
        shutil.copy(os.path.join(FIG, f), os.path.join(fd, f))
    for f in [f'metricas_gedi_{ETAPA}.csv', f'metricas_ifn_{ETAPA}.csv']:
        shutil.copy(os.path.join(FIG, f), os.path.join(fd, f.replace(f'_{ETAPA}', '')))
    global MOSTRA_SPAWN
    SPAWN = MOSTRA_SPAWN = SPAWN_ROT in set(ti.produto)
    SPAWN_GEDI = SPAWN_ROT in set(tg.produto)
    nota_gedi = ' O Spawn 2020 (2010) entra nesta comparação em seguida: a amostra do GEDI com ele ainda está sendo extraída.' if SPAWN and not SPAWN_GEDI else ''
    n_ref = 'seis' if SPAWN else 'cinco'
    n_ua = int(ti[ti.recorte == 'floresta + savana'].groupby('bioma').n.max().sum())
    n_px = int(tg[tg.recorte == 'floresta + savana'].groupby('bioma').n.max().sum())
    mil = lambda v: f'{v:,}'.replace(',', '.')
    corpo = f'''<section class="prosa">
  <h2>Florestas e savanas: os mapas contra o GEDI e o Inventário Florestal Nacional</h2>
  <p>Cada bioma tem um mapa de floresta e savana feito pelo seu grupo de trabalho (GT). O mapa integrado junta esses mapas num só. Aqui
  comparamos o resultado, os mapas dos GTs e {n_ref} mapas de referência com duas medidas de carbono acima do solo:</p>
  <ul><li><b>GEDI L4A</b>, laser orbital: {mil(n_px)} pixels de 100 m de vegetação nativa estável, 2020 a 2022. Nenhum GT usou no treino.</li>
  <li><b>Inventário Florestal Nacional</b> (IFN, SFB): {mil(n_ua)} conglomerados de campo. Quase todos os GTs treinaram com ele, então o erro sai otimista.</li></ul>
  <p>O <b>fator de erro</b> diz quanto o mapa erra: 2× quer dizer entre metade e o dobro. O <b>viés</b> diz para que lado. O erro se divide em
  <b>quantidade</b> (nível médio acima ou abaixo) e <b>alocação</b> (carbono no lugar errado).</p>
  <h3>O que se vê contra o GEDI</h3>
  {destaques(tg, ti)}
</section>
<section class="card"><h3>Contra o GEDI: quanto erra cada mapa</h3><p class="sub">Até 1.500 pixels de 100 m
por bioma e ano (2020–2022), com pelo menos 60% de floresta ou savana na Col. 11 no ano e em 2016. Cada mapa é agregado para o mesmo
pixel e ano. Tracejado = média do bioma
sem o bloco de ~150 km (régua).{nota_gedi}</p>
<img src="figuras/validacao_gedi_por_bioma.png" alt="Fator de erro de cada produto contra o GEDI, por bioma" style="width:100%;margin-top:8px">
{tabela_fator(tg, 'floresta + savana', 'pixels', False)}
<details style="margin-top:8px"><summary>Só floresta / só savana</summary>
<h4>Só floresta</h4>{tabela_fator(tg, 'só floresta', 'pixels', False)}
<h4>Só savana</h4>{tabela_fator(tg, 'só savana', 'pixels', False)}</details></section>
<section class="card"><h3>Contra o GEDI: erro de quantidade × alocação</h3><p class="sub">Erro absoluto médio (MAD, t C/ha) =
quantidade (|erro médio|) + alocação (o resto). Um mapa com erro quase todo de quantidade acerta o padrão e erra o nível; um com erro
quase todo de alocação acerta o total do bioma mas distribui mal.</p>
<img src="figuras/pontius_gedi_por_bioma.png" alt="Erro de quantidade e de alocação contra o GEDI" style="width:100%;margin-top:8px">
{tabela_pontius(tg, 't C/ha')}</section>
<section class="card"><h3>Contra o IFN: quanto erra cada produto, por bioma (floresta + savana)</h3><p class="sub">Unidade = UA
(média das subparcelas com pelo menos 60% de floresta ou savana na Col. 11 do ano da medição). Fator típico = exp do RMSE de
ln(produto + 1) − ln(campo + 1), em t C/ha. <b>*</b> e cinza = treinado ou ajustado com essas parcelas (otimista),
ou menos de 30 UAs.</p>
<img src="figuras/validacao_ifn_por_bioma.png" alt="Fator de erro de cada produto contra o IFN, por bioma" style="width:100%;margin-top:8px">
{tabela_fator(ti, 'floresta + savana', 'UAs', True)}
<details style="margin-top:8px"><summary>Só floresta / só savana</summary>
<h4>Só floresta</h4>{tabela_fator(ti, 'só floresta', 'UAs', True)}
<h4>Só savana</h4>{tabela_fator(ti, 'só savana', 'UAs', True)}</details></section>
<section class="card"><h3>Contra o IFN: erro de quantidade × alocação</h3>
<img src="figuras/pontius_ifn_por_bioma.png" alt="Erro de quantidade e de alocação contra o IFN" style="width:100%;margin-top:8px">
{tabela_pontius(ti, 't C/ha')}</section>
<section class="grid2">
<section class="card"><h3>Onde estão as parcelas, por cobertura</h3><p class="sub">Fisionomia que domina entre as UAs de cada célula de
~55 km, na Col. 11 do ano da medição.</p>
<img src="figuras/mapa_ifn_cobertura.png" alt="Mapa da cobertura das UAs do IFN agregada em células de 55 km" style="width:100%;margin-top:8px"></section>
<section class="card"><h3>Quanto carbono o campo mediu</h3><p class="sub">Mediana do carbono acima do solo medido nas UAs de floresta e
savana, por célula de ~110 km (só células com pelo menos 3 UAs).</p>
<img src="figuras/mapa_ifn_carbono.png" alt="Mapa do carbono medido no IFN agregado em células de 110 km" style="width:100%;margin-top:8px"></section>
</section>
<section class="card"><h3>Onde o mapa fica acima ou abaixo do campo</h3><p class="sub">Produto ÷ campo em cada célula de ~110 km
(média do log; mínimo de 3 UAs). Vermelho = mapa acima do IFN; azul = abaixo.</p>
<img src="figuras/mapa_ifn_vies.png" alt="Mapa do viés do mapa integrado, das entregas dos GTs e da ESA contra o IFN" style="width:100%;margin-top:8px"></section>
<section class="card"><h3>Baixar</h3><p class="sub">Métricas agregadas por bioma e produto (sem coordenadas):
<a href="figuras/metricas_gedi.csv">GEDI</a> · <a href="figuras/metricas_ifn.csv">IFN</a>.</p></section>
<section class="card method"><h3>Como foi feito e ressalvas</h3>
<ul>
<li><b>Produtos:</b> mapa integrado (asset público <code>carbono_agb_integrado_beta_v1_0</code>), lido antes dos filtros, que só preenchem falhas e não mudam os valores que já existiam, a entrega
de floresta de cada GT como entrou na integração (Amazônia EBA v1 interpolado, Cerrado IFN v1, Caatinga v1, Mata Atlântica e Pampa IFN v3,
BAP florestal no Pantanal) e as referências ESA CCI v6, Ometto 2023, Zimbres 2021, Avitabile 2016{', 4CN (QCN, versão original) e Spawn et al. 2020 (' + SPAWN_FONTE + ')' if SPAWN else ' e 4CN (QCN, versão original)'}.
Cada um é lido no ano mais próximo que ele tem.{(SPAWN_NOTA if SPAWN_GEDI else SPAWN_NOTA_IFN) if SPAWN else ''}</li>
<li><b>IFN:</b> polígonos das subparcelas, carbono = 0,47 × biomassa acima do solo, lidos a 10 m (média ponderada pela área do pixel
nativo). Dado restrito do SFB: aqui só aparecem agregados por bioma e células de 55 a 110 km.</li>
<li><b>GEDI:</b> L4A mensal (agbd) com qualidade boa e sem degradação, média anual agregada para 100 m; carbono = 0,47 × biomassa.
O GEDI tem erro próprio (alometria por tipo de vegetação e poucos footprints por pixel).</li>
<li><b>Independência:</b> as entregas do Cerrado, da Mata Atlântica, do Pampa e da Caatinga usaram o IFN no treino ou no ajuste; o
integrado herda isso. A da Amazônia usa o LiDAR do EBA. Os modelos com altura de dossel e a ESA (lidar orbital) podem ter informação em
comum com o GEDI.</li>
<li><b>Quantidade e alocação</b> (Pontius & Millones 2011): MD = média(produto − referência); quantidade = |MD|;
alocação = MAD − |MD|, em t C/ha.</li>
<li><b>+1 t C/ha no log</b> do fator, para aguentar a Caatinga rala e as parcelas com zero.</li>
</ul></section>
</main>
</body>
</html>
'''
    open(os.path.join(PAG, 'index.html'), 'w', encoding='utf-8').write(cab + corpo)
    print('ok', n_ua, n_px)


if __name__ == '__main__':
    main()
