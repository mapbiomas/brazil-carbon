"""36: gera (SÓ LOCAL) as páginas do explorador de biomassa da rodada 10/12 a partir do CSV longo do 35. Não publica nada.

Entradas: 03_saidas/35_explorador/estatisticas_longas.csv (pode não existir: as páginas saem com "aguardando"),
          03_saidas/35_explorador/config.json (asset da 4CN), página atual das herbáceas
          (03_saidas/para_subir/painel_v4/.../index.html se existir; senão a cópia do main de 09/12).
Saídas em 03_saidas/para_subir/explorador_1012/:
  docs/explorador-biomassa/integracao/index.html + dados_integracao.js + figuras/   (PÁGINA NOVA)
  docs/explorador-biomassa/herbaceas/index.html (+ seção "Rodada 10/12" entre <!-- r1012:inicio --> e <!-- r1012:fim -->)
  docs/explorador-biomassa/herbaceas/r1012/                                         (dados e figuras da seção)
  MUDANCAS.md
Uso: py 36_explorador_paginas.py [--mapas]   (--mapas: miniaturas interativas do GEE, getThumbURL, sem task)
Mapas: paleta oficial do MapBiomas Carbono (13 faixas, cinza = 0) e linha dos biomas IBGE 2026.
"""
import argparse, datetime as dt, json, os, re, shutil, urllib.request
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
S = os.path.join(R, '03_saidas')
EST = os.path.join(S, '35_explorador')
LONGO = os.environ.get('HERB_LONGO', os.path.join(EST, 'estatisticas_longas.csv'))   # variável só para teste
OUT = os.environ.get('HERB_EXPL_OUT', os.path.join(S, 'para_subir', 'explorador_1012'))
EB = os.path.join(OUT, 'docs', 'explorador-biomassa')
PI, PH = os.path.join(EB, 'integracao'), os.path.join(EB, 'herbaceas')
SNAP = os.path.join(S, 'para_subir', 'painel_v4', '_index_main_09-12.html')
V4 = os.path.join(S, 'para_subir', 'painel_v4', 'docs', 'explorador-biomassa', 'herbaceas', 'index.html')

PAL_CORES = ['#D9D9D4', '#FFF5B8', '#F3DF7E', '#D6D27A', '#B2C47F', '#98B98D', '#7FA99B', '#5F9590',
             '#40807F', '#2C6A70', '#2C5A63', '#2F444A', '#3B332E']        # integ_06_slide_sintese.py (paleta oficial)
PAL_LIM = [0, 0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]
FONTES = {0: 'sem valor', 1: 'GT Amazônia', 2: 'GT Cerrado', 3: 'GT Caatinga', 4: 'GT Mata Atlântica', 5: 'GT Pampa',
          10: 'BAP (equipe Pantanal)', 20: 'Jong (CD)', 21: 'Jong (Bagé)', 30: 'LAPIG uGPP', 40: 'Embrapa', 50: '4CN', 90: 'zero'}
PREENCH = {0: 'valor da base', 2: '_ft01: herdado do passado', 3: '_ft01: herdado do futuro',
           4: '_ft02: vizinhança da mesma classe', 5: '_ft02: mediana do estrato'}
BASES_INTEG = {'carbono_agb_integrado_beta_v1_0': 'jong_bage', 'carbono_agb_integrado_beta_v1_0_alt_jongcd': 'jong_cd'}
ETAPAS = ['base', 'ft01', 'ft02']
NOME_ETAPA = {'base': 'base (beta_v1_0)', 'ft01': '_ft01 · gapfill temporal', 'ft02': '_ft02 · filtro espacial'}
NOME_VAR = {'jong_bage': 'Jong (Bagé)', 'jong_cd': 'Jong (CD)', 'original': '4CN original', 'retificada': '4CN retificada', '-': ''}
Q4 = 'projects/mapbiomas-brazil/assets/CARBON/REFERENCE_DATA/ORIGINAIS/QCN_4A_COMUNICACAO/'
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
GRUPOS = ['floresta', 'herbácea', 'pastagem', 'agricultura', 'sem vegetação']
COR_G = {'floresta': '#1f7a3a', 'herbácea': '#c58b2b', 'pastagem': '#e9d66b', 'agricultura': '#d6457a', 'sem vegetação': '#9aa0a6'}
COR_V = {'jong_bage': '#ec4647', 'jong_cd': '#f47230'}
ANO_MAPA = 2024
M = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'


def ler():
    if not os.path.exists(LONGO):
        return None
    T = pd.read_csv(LONGO)
    return T if len(T) else None


def estilo():
    """CSS da página atual (mesma identidade visual)."""
    base = V4 if os.path.exists(V4) else SNAP
    h = open(base, encoding='utf-8').read()
    m = re.search(r'<style>.*?</style>', h, re.S)
    return m.group(0) if m else ''


def fnum(x, n=1):
    return '—' if pd.isna(x) else f'{x:,.{n}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


# ------------------------------------------------------------------ figuras (matplotlib)

def figs_integracao(T, pasta):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.makedirs(pasta, exist_ok=True)
    I = T[T.produto == 'integracao_v1']
    feitas = []
    if I.empty:
        return feitas
    # 1. Mt C por grupo, por etapa × variante, no ano do mapa
    q = I[I.ano == ANO_MAPA].groupby(['variante', 'etapa', 'grupo']).carbono_tC.sum().div(1e6).unstack('grupo').reindex(columns=GRUPOS).fillna(0)
    if len(q):
        fig, ax = plt.subplots(figsize=(9, 4))
        q.plot.barh(stacked=True, ax=ax, color=[COR_G[g] for g in q.columns], width=.7)
        ax.set_yticklabels([f'{NOME_VAR[v]} · {NOME_ETAPA.get(e, e)}' for v, e in q.index])
        ax.set_xlabel('Mt C'); ax.set_ylabel(''); ax.legend(frameon=False, fontsize=8, ncol=5, loc='upper center', bbox_to_anchor=(.5, -.18))
        ax.set_title(f'Brasil, {ANO_MAPA}: carbono acima do solo por grupo e etapa', loc='left', fontsize=11)
        fig.savefig(os.path.join(pasta, 'barras_grupo_etapa.png'), dpi=180, bbox_inches='tight'); plt.close(fig); feitas.append('barras_grupo_etapa.png')
    # 2. série Brasil por etapa × variante
    s = I.groupby(['variante', 'etapa', 'ano']).carbono_tC.sum().div(1e6)
    fig, ax = plt.subplots(figsize=(9, 4))
    for (v, e), z in s.groupby(level=[0, 1]):
        ax.plot(z.index.get_level_values('ano'), z.values, color=COR_V.get(v, '#555'),
                ls={'base': ':', 'ft01': '-', 'ft02': '--'}.get(e, '-'), label=f'{NOME_VAR[v]} · {NOME_ETAPA.get(e, e)}')
    ax.set_ylabel('Mt C'); ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=8); ax.set_title('Brasil: série 2013–2025 por etapa', loc='left', fontsize=11)
    fig.savefig(os.path.join(pasta, 'serie_brasil_etapas.png'), dpi=180, bbox_inches='tight'); plt.close(fig); feitas.append('serie_brasil_etapas.png')
    # 3. MA e Pampa: herbácea Jong Bagé × Jong CD
    h = I[(I.grupo == 'herbácea') & I.bioma.isin(['Mata Atlântica', 'Pampa'])].groupby(['bioma', 'variante', 'etapa', 'ano']).carbono_tC.sum().div(1e6)
    if len(h):
        fig, axs = plt.subplots(1, 2, figsize=(11, 3.8), sharey=False)
        for ax, b in zip(axs, ['Mata Atlântica', 'Pampa']):
            if b in h.index.get_level_values(0):
                for (v, e), z in h.loc[b].groupby(level=[0, 1]):
                    ax.plot(z.index.get_level_values('ano'), z.values, color=COR_V.get(v, '#555'),
                            ls={'base': ':', 'ft01': '-', 'ft02': '--'}.get(e, '-'), label=f'{NOME_VAR[v]} · {e}')
            ax.set_title(f'{b}: campos nativos (Mt C)', loc='left', fontsize=10.5); ax.grid(alpha=.3); ax.set_ylim(bottom=0)
        axs[0].legend(frameon=False, fontsize=8)
        fig.savefig(os.path.join(pasta, 'ma_pampa_bage_x_cd.png'), dpi=180, bbox_inches='tight'); plt.close(fig); feitas.append('ma_pampa_bage_x_cd.png')
    return feitas


def figs_r1012(T, pasta):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.makedirs(pasta, exist_ok=True)
    feitas = []
    for prod, nome, arq in [('herbaceas_v5', 'Herbáceas v5: Jong (Bagé) × Jong (CD)', 'serie_herbaceas_v5.png'),
                            ('agricultura_v2', 'Agricultura v2 (Embrapa, só AGB)', 'serie_agricultura_v2.png')]:
        q = T[(T.produto == prod) & (T.fonte_cod > 0)]
        if q.empty:
            continue
        fig, axs = plt.subplots(2, 3, figsize=(12, 5.5))
        for ax, b in zip(axs.flat, BIOMAS):
            for v, z in q[q.bioma == b].groupby('variante'):
                s = z.groupby('ano').carbono_tC.sum().div(1e6)
                ax.plot(s.index, s.values, color=COR_V.get(v, '#1a7f37'), label=NOME_VAR.get(v) or prod)
            ax.set_title(b, loc='left', fontsize=10); ax.grid(alpha=.3); ax.set_ylim(bottom=0); ax.tick_params(labelsize=7)
        axs.flat[0].legend(frameon=False, fontsize=8); fig.suptitle(f'{nome}: Mt C por bioma (IBGE 2026)', x=.01, ha='left')
        fig.tight_layout(); fig.savefig(os.path.join(pasta, arq), dpi=180, bbox_inches='tight'); plt.close(fig); feitas.append(arq)
    q = T[(T.produto == '4cn') & (T.fonte_cod > 0)]
    if len(q):
        s = q.groupby('bioma').carbono_tC.sum().div(1e6).reindex(BIOMAS)
        fig, ax = plt.subplots(figsize=(7, 3.4)); ax.barh(s.index, s.values, color='#5f9590'); ax.invert_yaxis()
        ax.set_xlabel('Mt C (AGB)'); ax.set_title('4ª Comunicação Nacional: carbono acima do solo por bioma', loc='left', fontsize=10.5)
        fig.savefig(os.path.join(pasta, 'barras_4cn_bioma.png'), dpi=180, bbox_inches='tight'); plt.close(fig); feitas.append('barras_4cn_bioma.png')
    return feitas


# ------------------------------------------------------------------ mapas (GEE interativo, sem task)

def mapas(pasta_i, pasta_h):
    import ee
    ee.Initialize(project='mapbiomas-brazil')
    fc = ee.FeatureCollection(M + 'public_final_assets/auxiliares/biomas_ibge_2026')
    reg = fc.geometry().bounds()
    linha = ee.Image().byte().paint(fc, 1, 1).visualize(palette=['333333'])
    fundo = ee.Image().byte().paint(fc, 1).visualize(palette=['ffffff'])
    pal = [c.lstrip('#') for c in PAL_CORES]

    def classe(x):
        c = ee.Image(0).where(x.gt(0), 1)
        for k, lim in enumerate(PAL_LIM[1:], start=1):
            c = c.where(x.gt(lim), k + 1)
        return c.updateMask(x.mask())

    def salva(img, arq):
        vis = fundo.blend(classe(img).visualize(min=0, max=12, palette=pal)).blend(linha)
        urllib.request.urlretrieve(vis.getThumbURL({'region': reg, 'dimensions': 1600, 'format': 'png'}), arq)

    def existe(a):
        try:
            ee.data.getAsset(a); return True
        except ee.EEException:
            return False
    feitos = []
    try:
        integ = [a['name'] for a in ee.data.listAssets({'parent': M + 'public_final_assets/integrado'}).get('assets', []) if a['type'] == 'IMAGE']
    except ee.EEException:
        integ = []
    os.makedirs(pasta_i, exist_ok=True); os.makedirs(pasta_h, exist_ok=True)
    for a in integ:
        n = a.split('/')[-1]
        stem = re.sub(r'_ft\d\d$', '', n)
        if n.endswith(('_ft00', '_rm')) or not (stem in BASES_INTEG or re.search(r'jong_?(bage|cd)', n.lower())):
            continue
        salva(ee.Image(a).select(f'agb_{ANO_MAPA}'), os.path.join(pasta_i, f'mapa_{n}_{ANO_MAPA}.png')); feitos.append(n)
        # pixels preenchidos pelo filtro (fonte >= 200)
        if re.search(r'_ft\d\d$', n):
            f = ee.Image(a).select(f'fonte_{ANO_MAPA}')
            p = f.gte(200).selfMask().visualize(palette=['b5562f'])
            vis = fundo.blend(ee.Image(a).select(f'agb_{ANO_MAPA}').mask().selfMask().visualize(palette=['e6dccb'])).blend(p).blend(linha)
            urllib.request.urlretrieve(vis.getThumbURL({'region': reg, 'dimensions': 1600, 'format': 'png'}),
                                       os.path.join(pasta_i, f'preenchidos_{n}_{ANO_MAPA}.png'))
    for asset, arq in [(M + 'HERBACEAS/BRASIL_v5/jong_bage_brasil', 'mapa_herbaceas_v5_jong_bage'),
                       (M + 'HERBACEAS/BRASIL_v5/jong_cd_brasil', 'mapa_herbaceas_v5_jong_cd'),
                       (M + 'public_final_assets/entregas/agricultura_brasil_embrapa_v2', 'mapa_agricultura_v2')]:
        if existe(asset):
            salva(ee.Image(asset).select(f'b{ANO_MAPA}'), os.path.join(pasta_h, f'{arq}_{ANO_MAPA}.png')); feitos.append(arq)
    for v, n in [('original', 'qcn_brazil_historical_biomass_carbon_v1'), ('retificada', 'qcn_brazil_historical_biomass_carbon_qcn_rect_v1')]:
        salva(ee.Image(Q4 + n).select('AGB'), os.path.join(pasta_h, f'mapa_4cn_{v}_AGB.png')); feitos.append(f'4cn_{v}')
    return feitos


# ------------------------------------------------------------------ páginas

LEGENDA = ('<div class="leg">' + ''.join(f'<span><i style="background:{c}"></i>{r}</span>' for c, r in
           zip(PAL_CORES, ['0', '≤0,25', '≤0,5', '≤0,75', '≤1', '≤2', '≤5', '≤10', '≤25', '≤50', '≤100', '≤150', '>150'])) + ' t C/ha</div>')
CSS_EXTRA = ('<style>.tb{border-collapse:collapse;font-size:.9em;margin:.4em 0 1.2em}.tb th,.tb td{border-bottom:1px solid var(--grid);'
             'padding:.25em .55em;text-align:right}.tb th:first-child,.tb td:first-child{text-align:left}.tb tr.tot td{font-weight:600}'
             '.aguarda{background:var(--warn-bg);border-left:3px solid var(--warn-line);padding:.5em .8em}'
             '.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:1em}.figs img{width:100%}'
             '.ctl{display:flex;gap:1em;flex-wrap:wrap;margin:.6em 0}.ctl label{font-size:.9em}'
             '.leg{display:flex;flex-wrap:wrap;gap:.35em;font-size:.78em;margin:.3em 0}.leg i{display:inline-block;width:14px;height:10px;margin-right:3px}'
             '</style>')

JS_INTEG = r"""
<script>
const T = window.INTEG || [];
const BIOMAS = %BIOMAS%, GRUPOS = %GRUPOS%, FONTES = %FONTES%, PREENCH = %PREENCH%, NOME_ETAPA = %NOME_ETAPA%;
const f1 = x => x == null || isNaN(x) ? '—' : x.toLocaleString('pt-BR', {maximumFractionDigits: 1, minimumFractionDigits: 1});
const pc = x => x == null || isNaN(x) ? '—' : (100 * x).toLocaleString('pt-BR', {maximumFractionDigits: 1}) + '%';
const sel = id => document.getElementById(id).value;
function opcoes(id, vals, rot) { const s = document.getElementById(id); s.innerHTML = vals.map(v => `<option value="${v}">${rot ? rot(v) : v}</option>`).join(''); }
function soma(rows, campo) { return rows.reduce((a, r) => a + (+r[campo] || 0), 0); }
function render() {
  const e = sel('etapa'), v = sel('variante'), y = +sel('ano');
  const R = T.filter(r => r.etapa === e && r.variante === v && +r.ano === y);
  // 1. bioma × grupo: Mt C e Mha
  let h = '<table class="tb"><thead><tr><th>Bioma</th>' + GRUPOS.map(g => `<th>${g}<br><small>Mt C · Mha</small></th>`).join('') + '<th>Total Mt C</th></tr></thead><tbody>';
  for (const b of BIOMAS.concat(['Brasil'])) {
    const Rb = b === 'Brasil' ? R : R.filter(r => r.bioma === b);
    h += `<tr${b === 'Brasil' ? ' class="tot"' : ''}><td>${b}</td>` + GRUPOS.map(g => { const z = Rb.filter(r => r.grupo === g);
      return `<td>${f1(soma(z, 'carbono_tC') / 1e6)} · ${f1(soma(z, 'area_ha') / 1e6)}</td>`; }).join('') + `<td>${f1(soma(Rb, 'carbono_tC') / 1e6)}</td></tr>`;
  }
  document.getElementById('t-bioma-grupo').innerHTML = R.length ? h + '</tbody></table>' : '<p class="aguarda">Sem estatística para esta combinação ainda.</p>';
  // 2. % da área por situação de preenchimento
  const sits = [0, 2, 3, 4, 5];
  h = '<table class="tb"><thead><tr><th>Bioma · grupo</th>' + sits.map(s => `<th>${PREENCH[s]}</th>`).join('') + '<th>sem valor</th></tr></thead><tbody>';
  for (const b of BIOMAS) for (const g of GRUPOS.slice(0, 4)) {
    const z = R.filter(r => r.bioma === b && r.grupo === g), tot = soma(z, 'area_ha'); if (!tot) continue;
    h += `<tr><td>${b} · ${g}</td>` + sits.map(s => `<td>${pc(soma(z.filter(r => +r.preenchido === s && +r.fonte_cod > 0), 'area_ha') / tot)}</td>`).join('')
      + `<td>${pc(soma(z.filter(r => +r.fonte_cod === 0), 'area_ha') / tot)}</td></tr>`;
  }
  document.getElementById('t-preench').innerHTML = R.length ? h + '</tbody></table>' : '';
  // 3. fonte de cada tema
  h = '<table class="tb"><thead><tr><th>Bioma · grupo</th><th>Fontes (fração da área)</th></tr></thead><tbody>';
  for (const b of BIOMAS) for (const g of GRUPOS) {
    const z = R.filter(r => r.bioma === b && r.grupo === g), tot = soma(z, 'area_ha'); if (!tot) continue;
    const por = {}; z.forEach(r => { por[r.fonte_cod] = (por[r.fonte_cod] || 0) + (+r.area_ha); });
    h += `<tr><td>${b} · ${g}</td><td style="text-align:left">` + Object.entries(por).sort((a, b) => b[1] - a[1])
      .map(([c, a]) => `${FONTES[c] || c} ${pc(a / tot)}`).join(' · ') + '</td></tr>';
  }
  document.getElementById('t-fonte').innerHTML = R.length ? h + '</tbody></table>' : '';
  // 4. MA e Pampa: Jong Bagé × Jong CD (campos nativos), todas as etapas
  h = '<table class="tb"><thead><tr><th>Ano</th>';
  const cols = []; for (const b of ['Mata Atlântica', 'Pampa']) for (const vv of ['jong_bage', 'jong_cd']) { cols.push([b, vv]); h += `<th>${b}<br>${vv === 'jong_bage' ? 'Jong (Bagé)' : 'Jong (CD)'}<br><small>Mt C · t C/ha</small></th>`; }
  h += '</tr></thead><tbody>';
  const anos = [...new Set(T.map(r => +r.ano))].sort();
  let tem = false;
  for (const a of anos) { h += `<tr><td>${a}</td>` + cols.map(([b, vv]) => { const z = T.filter(r => r.etapa === e && r.variante === vv && +r.ano === a && r.bioma === b && r.grupo === 'herbácea' && +r.fonte_cod > 0);
      if (z.length) tem = true; const c = soma(z, 'carbono_tC'), ar = soma(z, 'area_ha'); return `<td>${z.length ? f1(c / 1e6) + ' · ' + f1(c / ar) : '—'}</td>`; }).join('') + '</tr>'; }
  document.getElementById('t-ma-pampa').innerHTML = tem ? h + '</tbody></table>' : '<p class="aguarda">Aguardando as duas variantes desta etapa.</p>';
}
const etapas = [...new Set(T.map(r => r.etapa))].sort(), vars = [...new Set(T.map(r => r.variante))].sort(), anos = [...new Set(T.map(r => +r.ano))].sort();
if (T.length) {
  opcoes('etapa', etapas, e => NOME_ETAPA[e] || e); opcoes('variante', vars, v => v === 'jong_bage' ? 'Jong (Bagé)' : 'Jong (CD)'); opcoes('ano', anos);
  document.getElementById('ano').value = anos.includes(2024) ? 2024 : anos[anos.length - 1];
  ['etapa', 'variante', 'ano'].forEach(id => document.getElementById(id).onchange = render); render();
}
</script>
"""


def pagina_integracao(T, figs, mapas_ok, css):
    I = T[T.produto == 'integracao_v1'] if T is not None else pd.DataFrame()
    os.makedirs(PI, exist_ok=True)
    js = 'window.INTEG = ' + (I.to_json(orient='records', force_ascii=False) if len(I) else '[]') + ';\n'
    open(os.path.join(PI, 'dados_integracao.js'), 'w', encoding='utf-8').write(js)
    hoje = dt.datetime.now().strftime('%d/%m/%Y %H:%M')
    mp = sorted(f for f in os.listdir(os.path.join(PI, 'figuras')) if f.endswith('.png') and f.startswith(('mapa_', 'preenchidos_'))) \
        if os.path.isdir(os.path.join(PI, 'figuras')) else []
    etapas_ok = sorted(set(I.etapa)) if len(I) else []
    h = ['<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Integração do carbono acima do solo · etapas</title>', css, CSS_EXTRA, '</head><body><main class="prosa" style="max-width:1100px;margin:auto;padding:1em">',
         '<p><a href="../herbaceas/">← explorador de biomassa (herbáceas)</a></p>',
         '<h1>Integração do carbono acima do solo: etapas</h1>',
         '<p>Cada classe da Coleção 11 recebe o carbono (t C/ha) de uma fonte: florestas do GT de cada bioma, campos nativos das herbáceas '
         '(Jong (CD) no Cerrado, na Amazônia e na Caatinga; na Mata Atlântica e no Pampa, Jong (Bagé) <em>ou</em> Jong (CD), decisão em aberto), '
         'BAP pela equipe do Pantanal, pastagem e mosaico pelo LAPIG uGPP, agricultura pela Embrapa e zero nas áreas sem vegetação. '
         'As etapas são aplicadas em sequência: <strong>base</strong> (beta_v1_0, sem filtro) → <strong>_ft01</strong> (gapfill temporal: o pixel sem '
         'valor herda o ano anterior com valor, ou o seguinte) → <strong>_ft02</strong> (filtro espacial, em proposta). '
         f'Biomas: limite IBGE 2026. Gerado em {hoje}.</p>',
         '<p>Etapas com estatística: ' + (', '.join(NOME_ETAPA.get(e, e) for e in etapas_ok) if etapas_ok else '<span class="aguarda">nenhuma ainda (aguardando os integrados)</span>') + '</p>',
         '<div class="ctl"><label>Etapa <select id="etapa"></select></label><label>Variante MA/Pampa <select id="variante"></select></label>'
         '<label>Ano <select id="ano"></select></label></div>',
         '<h2>Área e carbono por bioma × grupo</h2><div id="t-bioma-grupo"><p class="aguarda">Aguardando os integrados.</p></div>',
         '<h2>Quanto cada filtro preencheu</h2><p>Fração da área de cada grupo por situação do pixel: valor da base, herdado pelo _ft01 '
         '(do passado ou do futuro), preenchido pelo _ft02, ou ainda sem valor.</p><div id="t-preench"></div>',
         '<h2>Fonte de cada tema</h2><div id="t-fonte"></div>',
         '<h2>Mata Atlântica e Pampa: Jong (Bagé) × Jong (CD)</h2><p>Campos nativos (classes 7, 11, 12, 29, 50, 77, 84). '
         'As duas variantes são mostradas lado a lado; a escolha ainda está em aberto.</p><div id="t-ma-pampa"></div>',
         '<h2>Figuras</h2><div class="figs">']
    for f in figs:
        h.append(f'<figure><img src="figuras/{f}" alt="{f}" loading="lazy"></figure>')
    for f in mp:
        h.append(f'<figure><img src="figuras/{f}" alt="{f}" loading="lazy"><figcaption>{f[:-4].replace("_", " ")} · limite IBGE 2026</figcaption>'
                 + (LEGENDA if f.startswith('mapa_') else '') + '</figure>')
    if not figs and not mp:
        h.append('<p class="aguarda">Figuras saem quando os integrados existirem.</p>')
    h += ['</div>', '<h2>Método</h2><p><small>Estatística por redução em 30 m de cada asset × ano, agrupada por bioma IBGE 2026 × classe da Col. 11 × '
          'código da banda fonte_YYYY (código + 100 × preenchimento). Área e carbono somados em hectares e toneladas, arredondados para inteiro. '
          'Dados: <a href="dados_integracao.js">dados_integracao.js</a>.</small></p>',
          '</main><script src="dados_integracao.js"></script>',
          JS_INTEG.replace('%BIOMAS%', json.dumps(BIOMAS, ensure_ascii=False)).replace('%GRUPOS%', json.dumps(GRUPOS, ensure_ascii=False))
          .replace('%FONTES%', json.dumps(FONTES, ensure_ascii=False)).replace('%PREENCH%', json.dumps(PREENCH, ensure_ascii=False))
          .replace('%NOME_ETAPA%', json.dumps(NOME_ETAPA, ensure_ascii=False)), '</body></html>']
    open(os.path.join(PI, 'index.html'), 'w', encoding='utf-8').write('\n'.join(h))
    return etapas_ok


def secao_r1012(T, figs):
    hoje = dt.datetime.now().strftime('%d/%m/%Y %H:%M')
    s = ['<!-- r1012:inicio (gerado por 02_codigo/36_explorador_paginas.py; não editar à mão) -->',
         '<section class="prosa" id="rodada-1012">', '<h2>Rodada 10/12: 4CN, herbáceas v5, agricultura v2 e integração</h2>',
         f'<p>Estatísticas por bioma (limite IBGE 2026) dos produtos desta rodada. A integração tem página própria: '
         f'<a href="../integracao/">etapas da integração</a>. Gerado em {hoje}.</p>']
    def tabela(prod, titulo):
        q = T[(T.produto == prod) & (T.fonte_cod > 0)] if T is not None else pd.DataFrame()
        if q.empty:
            return [f'<h3>{titulo}</h3><p class="aguarda">Aguardando.</p>']
        anos = sorted(q.ano.unique()); y = 2024 if 2024 in anos else anos[-1]
        out = [f'<h3>{titulo}</h3><table class="tb"><thead><tr><th>Bioma</th>']
        vs = sorted(q.variante.unique())
        out.append(''.join(f'<th>{NOME_VAR.get(v) or "Mt C"} ({y})<br><small>Mt C · t C/ha</small></th>' for v in vs) + '</tr></thead><tbody>')
        for b in BIOMAS + ['Brasil']:
            qb = q if b == 'Brasil' else q[q.bioma == b]
            cel = []
            for v in vs:
                z = qb[(qb.variante == v) & (qb.ano == y)]
                cel.append(f'<td>{fnum(z.carbono_tC.sum() / 1e6)} · {fnum(z.carbono_tC.sum() / z.area_ha.sum(), 2) if z.area_ha.sum() else "—"}</td>')
            out.append(f'<tr{" class=tot" if b == "Brasil" else ""}><td>{b}</td>{"".join(cel)}</tr>')
        out.append('</tbody></table>')
        return out
    s += tabela('4cn', '4ª Comunicação Nacional (referência): original × retificada, banda AGB (unidade inferida t C/ha, a confirmar)')
    s += tabela('herbaceas_v5', 'Herbáceas v5: Jong (Bagé) × Jong (CD), campos nativos')
    s += tabela('agricultura_v2', 'Agricultura v2 (Embrapa, só biomassa acima do solo)')
    mp = sorted(f for f in os.listdir(os.path.join(PH, 'r1012')) if f.startswith('mapa_')) if os.path.isdir(os.path.join(PH, 'r1012')) else []
    if figs or mp:
        s.append('<div class="figs">')
        s += [f'<figure><img src="r1012/{f}" alt="{f}" loading="lazy"></figure>' for f in figs]
        s += [f'<figure><img src="r1012/{f}" alt="{f}" loading="lazy"><figcaption>{f[:-4].replace("_", " ")} · limite IBGE 2026</figcaption>{LEGENDA}</figure>' for f in mp]
        s.append('</div>')
    s += ['</section>', CSS_EXTRA, '<!-- r1012:fim -->']
    return '\n'.join(s)


def pagina_herbaceas(T, figs):
    base = V4 if os.path.exists(V4) else SNAP
    pag = open(base, encoding='utf-8').read()
    sec = secao_r1012(T, figs)
    if '<!-- r1012:inicio' in pag:
        i, j = pag.index('<!-- r1012:inicio'), pag.index('<!-- r1012:fim -->') + len('<!-- r1012:fim -->')
        pag = pag[:i] + sec + pag[j:]
    else:
        k = pag.index('<!-- v4:inicio') if '<!-- v4:inicio' in pag else pag.index('<div class="kpis" id="kpis">')
        pag = pag[:k] + sec + '\n' + pag[k:]
    os.makedirs(PH, exist_ok=True)
    open(os.path.join(PH, 'index.html'), 'w', encoding='utf-8').write(pag)
    # a v4 de 09/12 vem junto (a página base já tem a seção dela)
    v4dir = os.path.join(os.path.dirname(V4), 'v4')
    if os.path.isdir(v4dir):
        shutil.copytree(v4dir, os.path.join(PH, 'v4'), dirs_exist_ok=True)
    return base


ap = argparse.ArgumentParser()
ap.add_argument('--mapas', action='store_true')
a = ap.parse_args()
T = ler()
os.makedirs(OUT, exist_ok=True)
if a.mapas:
    print('mapas:', mapas(os.path.join(PI, 'figuras'), os.path.join(PH, 'r1012')))
fi = figs_integracao(T, os.path.join(PI, 'figuras')) if T is not None else []
fh = figs_r1012(T, os.path.join(PH, 'r1012')) if T is not None else []
css = estilo()
etapas = pagina_integracao(T, fi, a.mapas, css)
base = pagina_herbaceas(T, fh)
prods = sorted(set(T.produto)) if T is not None else []
m = ['# Explorador de biomassa, rodada 10/12 (rascunho local, NÃO publicado)', '',
     f'Gerado por `02_codigo/36_explorador_paginas.py` em {dt.datetime.now():%d/%m/%Y %H:%M}. Nada foi enviado.', '',
     '## GitHub Pages (wallyboy22/carboncal_2-0, branch main)',
     '- NOVA `docs/explorador-biomassa/integracao/index.html` + `dados_integracao.js` + `figuras/`: etapas base → _ft01 → _ft02, '
     'bioma × grupo × ano, % preenchido por filtro, fonte de cada tema, MA/Pampa Jong (Bagé) × Jong (CD).',
     f'- `docs/explorador-biomassa/herbaceas/index.html`: seção "Rodada 10/12" (4CN, herbáceas v5, agricultura v2, link para a integração), '
     f'inserida sobre `{os.path.relpath(base, S)}` (que já traz a seção v4 de 09/12, também não publicada).',
     '- `herbaceas/r1012/` (figuras e mapas da seção) e `herbaceas/v4/` (da seção v4).', '- `pontos/dados.js` não muda.', '',
     '## Estado', f'- produtos com estatística: {", ".join(prods) if prods else "nenhum ainda"}',
     f'- etapas da integração com estatística: {", ".join(etapas) if etapas else "nenhuma"}']
open(os.path.join(OUT, 'MUDANCAS.md'), 'w', encoding='utf-8').write('\n'.join(m) + '\n')
print('páginas em', OUT, '| produtos:', prods, '| etapas:', etapas, '| figuras:', len(fi) + len(fh))
