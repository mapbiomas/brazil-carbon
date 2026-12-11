"""Métricas e figuras da validação das florestas (lê os CSVs baixados por integ_23 --baixar).

Saídas agregadas (podem ir para o explorador; sem coordenadas, sem UA):
  figuras/validacao_florestas/metricas_{ifn|gedi}_{etapa}.csv
  figuras/validacao_florestas/*.png
Métricas por produto × bioma (× fisionomia no IFN):
  fator = exp(RMSE(ln(p+1) − ln(o+1)))   viés % = (média p − média o) / média o
  r = Spearman   MD = média(p − o)   MAD = média|p − o|
  quantidade = |MD|   alocação = MAD − |MD|   (Pontius & Millones 2011; Pontius & Si 2014)
Régua: média do bioma (e fisionomia, no IFN) sem o bloco de ~150 km do ponto.
Uso: python integ_23b_metricas_florestas.py [--etapa base|ft02]
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import textwrap


def rodape(fig, txt):
    fig.text(0.01, 0.01, textwrap.fill(txt, int(fig.get_figwidth() * 17)), fontsize=7, color='#555', va='bottom')

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', 'figuras', 'validacao_florestas')
RESTRITO = os.path.join(AQUI, '..', 'figuras', '_dados', 'validacao_florestas_restrito')
ETAPA = sys.argv[sys.argv.index('--etapa') + 1] if '--etapa' in sys.argv else 'base'
os.makedirs(SAIDA, exist_ok=True)

BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
BIO_COD = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
GT = {'Amazônia': 'gt_amazonia', 'Cerrado': 'gt_cerrado', 'Caatinga': 'gt_caatinga',
      'Mata Atlântica': 'gt_mata_atlantica', 'Pampa': 'gt_pampa', 'Pantanal': 'bap_florestal'}
ROTULO_GT = {'Amazônia': 'GT Amazônia (EBA v1)', 'Cerrado': 'GT Cerrado (IFN v1)', 'Caatinga': 'GT Caatinga v1',
             'Mata Atlântica': 'GT Mata Atlântica (IFN v3)', 'Pampa': 'GT Pampa (IFN v3)', 'Pantanal': 'BAP florestal v1'}
ROTULO_INTEG = 'Integrado v1 (bruto)' if ETAPA == 'base' else 'Integrado v1 (_ft02)'
REFS = [('esa_v6', 'ESA CCI v6'), ('ometto', 'Ometto 2023'), ('zimbres', 'Zimbres 2021'),
        ('avitabile', 'Avitabile 2016'), ('qcn_4cn', '4CN (QCN)')]
REGUA = 'Média do bioma (régua)'
# treinados/ajustados com o IFN → comparação "dentro da amostra" contra o IFN (marcados com *)
DENTRO_IFN = {'GT Cerrado (IFN v1)', 'GT Mata Atlântica (IFN v3)', 'GT Pampa (IFN v3)', 'GT Caatinga v1'}
CORES = {'entrega': '#1b7837', 'integ': '#2166ac', 'ref': '#9e9e9e', 'regua': '#000000'}


def metricas(p, o):
    p, o = np.asarray(p, float), np.asarray(o, float)
    ok = np.isfinite(p) & np.isfinite(o)
    p, o = p[ok], o[ok]
    n = len(p)
    if n < 3:
        return None
    d = np.log(p + 1) - np.log(o + 1)
    md = float(np.mean(p - o)); mad = float(np.mean(np.abs(p - o)))
    r = float(pd.Series(p).rank().corr(pd.Series(o).rank())) if n > 3 else np.nan
    return dict(n=n, fator=float(np.exp(np.sqrt(np.mean(d ** 2)))), vies_pct=100 * (p.mean() - o.mean()) / o.mean(),
                r=r, media_obs=float(o.mean()), media_prod=float(p.mean()), MD=md, MAD=mad,
                quantidade=abs(md), alocacao=mad - abs(md))


def regua(df, obs, grupo):
    """Média do grupo sem o próprio bloco de ~150 km."""
    tot = df.groupby(grupo)[obs].transform('sum'); cnt = df.groupby(grupo)[obs].transform('count')
    tb = df.groupby(grupo + ['bloco150'])[obs].transform('sum'); cb = df.groupby(grupo + ['bloco150'])[obs].transform('count')
    return (tot - tb) / (cnt - cb).replace(0, np.nan)


def tabela(df, obs, grupo_regua, recorte):
    df = df.copy()
    df['_regua'] = regua(df, obs, grupo_regua)
    linhas = []
    for b in BIOMAS:
        s = df[df.bioma == b]
        if s.empty:
            continue
        prods = [(REGUA, '_regua', 'regua'), (ROTULO_GT[b], GT[b], 'entrega'), (ROTULO_INTEG, 'integrado', 'integ')] + \
                [(rot, col, 'ref') for col, rot in REFS]
        for rot, col, tipo in prods:
            if col not in s:
                continue
            m = metricas(s[col], s[obs])
            if m:
                linhas.append(dict(recorte=recorte, bioma=b, produto=rot, tipo=tipo, **m))
    return pd.DataFrame(linhas)


def medalhas(t):
    t = t.copy(); t['medalha'] = ''
    for (rec, b), s in t[t.tipo != 'regua'].groupby(['recorte', 'bioma']):
        s = s[s.n >= 30].sort_values('fator')
        if s.empty:
            continue
        nomes = ['ouro', 'prata', 'bronze']; k = 0; ant = None
        for i, row in s.iterrows():
            if ant is None:
                ant = row.fator
            elif row.fator > ant * 1.02:   # fora do empate (até 2% do primeiro do nível)
                k += 1; ant = row.fator
            if k > 2:
                break
            t.loc[i, 'medalha'] = nomes[k]
    return t


# ---------- IFN ----------
def ifn():
    d = pd.read_csv(os.path.join(RESTRITO, f'ifn_{ETAPA}.csv'))
    d['obs'] = 0.47 * d.agb_Mgha
    d = d[(d.frac_fl.fillna(0) + d.frac_sav.fillna(0)) >= 0.6]
    cols = ['obs', 'integrado', 'frac_fl', 'frac_sav'] + list(GT.values()) + [c for c, _ in REFS]
    cols = [c for c in cols if c in d]
    ua = d.groupby('ua').agg({**{c: 'mean' for c in cols}, 'bioma': 'first', 'ano': 'first',
                              'bloco150': 'first', 'cel55': 'first', 'cel110': 'first'}).reset_index()
    ua['fisionomia'] = np.where(ua.frac_fl >= ua.frac_sav, 'floresta', 'savana')
    t = pd.concat([tabela(ua, 'obs', ['bioma', 'fisionomia'], 'floresta + savana'),
                   tabela(ua[ua.fisionomia == 'floresta'], 'obs', ['bioma'], 'só floresta'),
                   tabela(ua[ua.fisionomia == 'savana'], 'obs', ['bioma'], 'só savana')])
    t['dentro_amostra'] = t.produto.isin(DENTRO_IFN | ({ROTULO_INTEG} if True else set())) & t.bioma.isin(['Cerrado', 'Mata Atlântica', 'Pampa', 'Caatinga'])
    return ua, t


# ---------- GEDI ----------
def gedi():
    d = pd.read_csv(os.path.join(RESTRITO, f'gedi_{ETAPA}.csv'))
    d['bioma'] = d.bioma_cod.map(BIO_COD)
    d = d[d.gedi.notna() & d.bioma.notna()]
    d['fisionomia'] = np.where(d.frac_fl >= d.frac_sav, 'floresta', 'savana')
    t = pd.concat([tabela(d, 'gedi', ['bioma'], 'floresta + savana'),
                   tabela(d[d.fisionomia == 'floresta'], 'gedi', ['bioma'], 'só floresta'),
                   tabela(d[d.fisionomia == 'savana'], 'gedi', ['bioma'], 'só savana')])
    return d, medalhas(t)


# ---------- figuras ----------
def fig_fator(t, ref, arq, titulo):
    t = t[t.recorte == 'floresta + savana']
    bs = [b for b in BIOMAS if b in set(t.bioma)]
    fig, axs = plt.subplots(1, len(bs), figsize=(3.1 * len(bs), 4.6), sharex=False)
    for ax, b in zip(np.atleast_1d(axs), bs):
        s = t[(t.bioma == b) & (t.tipo != 'regua')].sort_values('fator', ascending=False)
        rg = t[(t.bioma == b) & (t.tipo == 'regua')]
        y = np.arange(len(s))
        ax.barh(y, s.fator, color=[CORES[x] for x in s.tipo])
        for yi, (_, r) in zip(y, s.iterrows()):
            med = {'ouro': ' 🥇', 'prata': ' 🥈', 'bronze': ' 🥉'}.get(r.get('medalha', ''), '')
            ax.text(r.fator, yi, f' {r.fator:.2f}× ({r.vies_pct:+.0f}%)'.replace('.', ',').replace('-', '−'), va='center', fontsize=7.5)
            if med:
                ax.text(0.98, yi, {'ouro': '1º', 'prata': '2º', 'bronze': '3º'}[r.medalha], va='center', ha='right',
                        fontsize=7.5, color='white', fontweight='bold', transform=ax.get_yaxis_transform())
        if not rg.empty:
            ax.axvline(rg.fator.iloc[0], ls='--', color='k', lw=1)
        ax.set_yticks(y); ax.set_yticklabels([p + ('*' if ref == 'IFN' and dentro else '') for p, dentro in
                                              zip(s.produto, s.get('dentro_amostra', pd.Series(False, index=s.index)))],
                                             fontsize=7.5)
        n = int(s.n.max()) if len(s) else 0
        ax.set_title(f'{b}\n({n} {"UAs" if ref == "IFN" else "pixels"})', fontsize=9)
        ax.set_xlim(1, max(6, s.fator.max() * 1.45) if len(s) else 6)
        ax.spines[['top', 'right']].set_visible(False); ax.tick_params(axis='x', labelsize=7)
    fig.suptitle(titulo, fontsize=10.5, x=0.01, ha='left')
    rodape(fig, 'Fator típico de erro (×): exp do RMSE de ln(produto+1) − ln(ref+1). Tracejado = média do bioma sem o bloco de ~150 km. '
             'Verde = entrega do GT; azul = integrado; cinza = referências.' + (' * = treinado/ajustado com o IFN.' if ref == 'IFN' else ''))
    fig.tight_layout(rect=(0, 0.07, 1, 0.93)); fig.savefig(os.path.join(SAIDA, arq), dpi=150); plt.close(fig)


def fig_pontius(t, arq, titulo, unidade):
    t = t[(t.recorte == 'floresta + savana') & (t.tipo != 'regua')]
    bs = [b for b in BIOMAS if b in set(t.bioma)]
    fig, axs = plt.subplots(1, len(bs), figsize=(3.1 * len(bs), 4.6))
    for ax, b in zip(np.atleast_1d(axs), bs):
        s = t[t.bioma == b].sort_values('MAD', ascending=False)
        y = np.arange(len(s))
        ax.barh(y, s.quantidade, color='#d6604d', label='quantidade (|MD|)')
        ax.barh(y, s.alocacao, left=s.quantidade, color='#92c5de', label='alocação (MAD − |MD|)')
        for yi, (_, r) in zip(y, s.iterrows()):
            ax.text(r.MAD, yi, f' {r.MAD:.0f} · {100 * r.quantidade / r.MAD:.0f}% qtd. ({"acima" if r.MD >= 0 else "abaixo"})', va='center', fontsize=7)
        ax.set_yticks(y); ax.set_yticklabels(s.produto, fontsize=7.5)
        ax.set_title(b, fontsize=9); ax.set_xlim(0, s.MAD.max() * 1.9 if len(s) else 1)
        ax.spines[['top', 'right']].set_visible(False); ax.tick_params(axis='x', labelsize=7)
    h, l = np.atleast_1d(axs)[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=8, loc='upper right', ncol=2, frameon=False)
    fig.suptitle(titulo, fontsize=10.5, x=0.01, ha='left')
    rodape(fig, f'Erro absoluto médio (MAD, {unidade}) = quantidade + alocação. Quantidade = |erro médio|: o mapa erra o nível. '
             'Alocação: acerta o nível, mas põe carbono demais num lugar e de menos noutro. + / − = mapa acima / abaixo da referência.')
    fig.tight_layout(rect=(0, 0.07, 1, 0.93)); fig.savefig(os.path.join(SAIDA, arq), dpi=150); plt.close(fig)


def contorno():
    """Limites dos biomas IBGE 2026 simplificados (cache local)."""
    import json
    arq = os.path.join(SAIDA, '_contorno_biomas.json')
    if not os.path.exists(arq):
        import ee
        ee.Initialize(project='mapbiomas-brazil')
        import integ_12_preliminar_2013_2025 as M
        fc = ee.FeatureCollection(M.BIO_ASSET).map(lambda f: f.simplify(3000))
        json.dump(fc.getInfo(), open(arq, 'w'))
    return json.load(open(arq))


def desenha_contorno(ax, gj):
    def aneis(c):
        if len(c) and isinstance(c[0], (int, float)):
            return []
        if len(c) and isinstance(c[0], list) and len(c[0]) and isinstance(c[0][0], (int, float)):
            return [c]
        return [a for x in c for a in aneis(x)]
    def coords(g):
        if g['type'] == 'GeometryCollection':
            return [a for gg in g['geometries'] for a in coords(gg)]
        return aneis(g['coordinates'])
    for f in gj['features']:
        for anel in coords(f['geometry']):
            if len(anel) > 2:
                x, y = zip(*anel); ax.plot(x, y, color='#444', lw=0.5)


def mapa_vies(ua, arq):
    """Produto ÷ campo por célula de ~110 km (média do log, mínimo 3 UAs). Só agregado."""
    from matplotlib.colors import TwoSlopeNorm
    from matplotlib.patches import Rectangle
    gj = contorno()
    ua = ua.copy()
    ua['lat0'] = (ua.cel110 % 1000) - 500
    ua['lon0'] = (ua.cel110 - (ua.cel110 % 1000)) // 1000
    ua['entrega'] = [r[GT[r.bioma]] if r.bioma in GT else np.nan for _, r in ua.iterrows()]
    paineis = [('integrado', ROTULO_INTEG), ('entrega', 'Entregas dos GTs (cada bioma)'), ('esa_v6', 'ESA CCI v6')]
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.6))
    norm = TwoSlopeNorm(0, -np.log(3), np.log(3)); cm = plt.get_cmap('RdBu_r')
    for ax, (col, tit) in zip(axs, paineis):
        s = ua[ua[col].notna() & ua.obs.notna()].copy()
        s['lr'] = np.log(s[col] + 1) - np.log(s.obs + 1)
        g = s.groupby(['lon0', 'lat0']).lr.agg(['mean', 'count']).reset_index()
        g = g[g['count'] >= 3]
        for _, r in g.iterrows():
            ax.add_patch(Rectangle((r.lon0, r.lat0), 1, 1, color=cm(norm(r['mean'])), lw=0))
        desenha_contorno(ax, gj)
        ax.set_xlim(-74.5, -34); ax.set_ylim(-34.5, 6); ax.set_aspect('equal'); ax.axis('off')
        ax.set_title(f'{tit}\n{len(g)} células', fontsize=9.5)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=axs, shrink=0.6, ticks=np.log([1/3, 1/2, 1, 2, 3]))
    cb.ax.set_yticklabels(['÷3', '÷2', '1', '×2', '×3']); cb.set_label('produto ÷ campo (média do log)', fontsize=8)
    fig.suptitle('Onde o mapa fica acima (vermelho) ou abaixo (azul) do IFN, por célula de ~110 km', fontsize=10.5, x=0.01, ha='left')
    fig.savefig(os.path.join(SAIDA, arq), dpi=140, bbox_inches='tight'); plt.close(fig)


if __name__ == '__main__':
    saidas = []
    if os.path.exists(os.path.join(RESTRITO, f'gedi_{ETAPA}.csv')):
        dg, tg = gedi()
        tg.to_csv(os.path.join(SAIDA, f'metricas_gedi_{ETAPA}.csv'), index=False)
        fig_fator(tg, 'GEDI', 'validacao_gedi_por_bioma.png', f'Contra o GEDI L4A (2020–2022): quanto erra cada produto, por bioma · {ROTULO_INTEG}')
        fig_pontius(tg, 'pontius_gedi_por_bioma.png', 'Contra o GEDI: erro de quantidade × alocação', 't C/ha')
        saidas.append(('gedi', len(dg)))
    if os.path.exists(os.path.join(RESTRITO, f'ifn_{ETAPA}.csv')):
        ua, ti = ifn()
        ti.to_csv(os.path.join(SAIDA, f'metricas_ifn_{ETAPA}.csv'), index=False)
        fig_fator(ti, 'IFN', 'validacao_ifn_por_bioma.png', f'Contra o IFN: quanto erra cada produto, por bioma · {ROTULO_INTEG}')
        fig_pontius(ti, 'pontius_ifn_por_bioma.png', 'Contra o IFN: erro de quantidade × alocação', 't C/ha')
        mapa_vies(ua, 'mapa_ifn_vies.png')
        saidas.append(('ifn', len(ua)))
    print(saidas)
