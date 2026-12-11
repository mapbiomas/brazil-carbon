"""Mapas coropléticos por município e por UF, 2013, 2025 e diferença (pedido do usuário 11/12 ~07h50, para os factsheets).

Fonte: tabelas prelim_nac_mun_{versao}_{ano} (integ_12; 30 m; ETAPA BASE: sem _ft01/_ft02; nacionais v5).
Métricas por unidade: carbono total (município: t C; UF: Gt C) e média ponderada pela área mapeada (t C/ha = Σ t C / Σ ha com valor, fonte ≠ 0).
Desenho: GEE pinta a malha (getThumbURL, limites ee-ipam/ORIGINAIS/IBGE) e o matplotlib põe título, legenda e marca.
  py integ_14_mapas_municipio_uf.py [--versao principal|alt_jongcd]
Saída: integracao_v1/figuras/preliminar_2013_2025/coropletico_{munic|uf}_{metrica}_{ano|dif}_{versao}.png + tabela CSV.
"""
import argparse, csv, io, os, sys, urllib.request
import ee
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_12_preliminar_2013_2025 as M
import numpy as np

MUN_FC = ee.FeatureCollection(M.MUN_ASSET)
UF_FC = ee.FeatureCollection(M.UF_ASSET)
BIO_FC = ee.FeatureCollection(M.BIO_ASSET)
REG = BIO_FC.geometry().bounds()
PAL = M.PAL_CORES                 # 13 faixas, a 1ª (cinza) = 0
DIF = M.PAL_DIF                   # 9 faixas, a do meio = zero
LIM_MEDIA = M.PAL_LIM            # t C/ha, faixas oficiais
ETAPA = 'base (sem filtros _ft01/_ft02)'


def _existe(a):
    try:
        ee.data.getAsset(a); return True
    except ee.EEException:
        return False


def fonte_mun(var, y):
    """A tabela nacional, ou a junção das 27 por UF (integ_12c) quando a nacional não existe. None se faltar algo."""
    nac = f'{M.DEST}/prelim_nac_mun_{var}_{y}'
    if _existe(nac):
        return ee.FeatureCollection(nac)
    partes = [f'{M.DEST}/prelim_nac_mun_{var}_{y}_uf{uf}' for uf in sorted(M.SIGLA)]
    if all(_existe(p) for p in partes):
        return ee.FeatureCollection([ee.FeatureCollection(p) for p in partes]).flatten()
    return None


def pronto(var):
    return all(fonte_mun(var, y) is not None for y in M.ANOS)


def agregados(var, y):
    """{municipio: (tC, ha_total, ha_com_valor)} a partir da tabela exportada (agregação no servidor)."""
    t = fonte_mun(var, y)
    def red(fc):
        return fc.reduceColumns(ee.Reducer.sum().repeat(2).group(0, 'm'), ['municipio', 'carbono_tC', 'area_ha']).get('groups')
    tot = red(t).getInfo()
    com = red(t.filter(ee.Filter.neq('fonte_cod', 0))).getInfo()
    d = {int(g['m']): [g['sum'][0], g['sum'][1], 0.0] for g in tot}
    for g in com:
        d.setdefault(int(g['m']), [0, 0, 0])[2] = g['sum'][1]
    d.pop(0, None)                 # fora da malha municipal
    return d


def por_uf(d):
    u = {}
    for m, (tc, ha, hv) in d.items():
        x = u.setdefault(m // 100000, [0, 0, 0]); x[0] += tc; x[1] += ha; x[2] += hv
    return u


def limites_total(v):
    """12 limites (13 faixas) por quantis dos valores > 0, arredondados para 2 algarismos."""
    pos = np.array([x for x in v if x > 0])
    q = np.quantile(pos, np.linspace(0, 1, 13)[1:-1])
    r = [float(f'{x:.2g}') for x in q]
    return [0] + sorted(set(r))


def limites_dif(v):
    a = float(np.quantile(np.abs([x for x in v if x]), 0.95)) or 1
    a = float(f'{a:.2g}')
    return [-a, -a / 2, -a / 4, -a / 20, a / 20, a / 4, a / 2, a]     # 8 limites → 9 faixas, meio = ±a/20 ≈ 0


def classe(x, lim, dif=False):
    if dif:
        return int(np.searchsorted(lim, x, side='right'))
    if x <= 0:
        return 0
    return min(int(np.searchsorted(lim[1:], x, side='left')) + 1, len(PAL) - 1)


def fmt(x):
    """Número da legenda em pt-BR: milhares com espaço (t C cheias), decimais com vírgula."""
    if abs(x) >= 1000:
        return f'{x:,.0f}'.replace(',', ' ')
    return f'{x:g}'.replace('.', ',')


def desenhar(fc, chave, valores, lim, dif, titulo, nota, arq, unidade):
    cls = {str(k): classe(v, lim, dif) for k, v in valores.items()}
    dic = ee.Dictionary(cls)
    pint = fc.map(lambda f: f.set('c', ee.Number(dic.get(ee.String(f.get(chave)), -1))))
    pal = DIF if dif else PAL
    img = pint.filter(ee.Filter.gte('c', 0)).reduceToImage(['c'], ee.Reducer.first())
    fundo = ee.Image().byte().paint(BIO_FC, 1).visualize(palette=['f0f0f0'])
    linha_uf = ee.Image().byte().paint(UF_FC, 1, 1).visualize(palette=['9a9a9a'])
    linha_bio = ee.Image().byte().paint(BIO_FC, 1, 1.5).visualize(palette=['222222'])
    vis = fundo.blend(img.visualize(min=0, max=len(pal) - 1, palette=pal)).blend(linha_uf).blend(linha_bio)
    png = urllib.request.urlopen(vis.getThumbURL({'region': REG, 'dimensions': 1600, 'format': 'png'})).read()
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    im = plt.imread(io.BytesIO(png), format='png')
    fig, ax = plt.subplots(figsize=(9, 8.2)); ax.imshow(im); ax.axis('off')
    if dif:
        rot = [f'< {fmt(lim[0])}'] + [f'{fmt(lim[i])} a {fmt(lim[i + 1])}' for i in range(len(lim) - 1)] + [f'> {fmt(lim[-1])}']
    else:
        rot = ['0'] + [f'{fmt(lim[i])} a {fmt(lim[i + 1])}' for i in range(1, len(lim) - 1)] + [f'> {fmt(lim[-1])}']
        rot = rot[:len(pal)]
    ax.legend(handles=[Patch(color='#' + c, label=r) for c, r in zip(pal, rot)], title=unidade, loc='lower left',
              fontsize=7.5, title_fontsize=8.5, frameon=False)
    ax.set_title(titulo, loc='left', fontsize=12)
    fig.text(0.01, 0.01, nota, fontsize=7.5, color='#555')
    fig.savefig(arq, dpi=170, bbox_inches='tight'); plt.close(fig)


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument('--versao', default='principal', choices=list(M.VERS))
    a = ap.parse_args()
    v = a.versao
    d = {y: agregados(v, y) for y in M.ANOS}
    nota = (f'Preliminar: etapa {ETAPA}, montado com os nacionais v5; 30 m. Média = Σ t C / área com valor. '
            f'Limites: IBGE (municípios e UFs 2025, biomas 2026). Versão {M.NOME_VER[v] if hasattr(M, "NOME_VER") else v}.')
    linhas = []
    for nivel, fc, chave, dd in [('munic', MUN_FC, 'CD_MUN', d), ('uf', UF_FC, 'CD_UF', {y: por_uf(d[y]) for y in M.ANOS})]:
        a13, a25 = dd[2013], dd[2025]
        cods = sorted(set(a13) | set(a25))
        esc, un = (1, 't C') if nivel == 'munic' else (1e9, 'Gt C')     # município em t C, UF em Gt C (sem Tg, pedido do usuário)
        tot = {y: {c: dd[y].get(c, [0, 0, 0])[0] / esc for c in cods} for y in M.ANOS}
        med = {y: {c: (dd[y][c][0] / dd[y][c][2] if dd[y].get(c, [0, 0, 0])[2] else 0) for c in cods} for y in M.ANOS}
        for c in cods:
            linhas.append(dict(nivel=nivel, codigo=c, versao=v, total_2013_tC=round(dd[2013].get(c, [0, 0, 0])[0]), total_2025_tC=round(dd[2025].get(c, [0, 0, 0])[0]),
                               media_2013_tCha=round(med[2013][c], 3), media_2025_tCha=round(med[2025][c], 3),
                               area_com_valor_2013_ha=round(dd[2013].get(c, [0, 0, 0])[2]), area_com_valor_2025_ha=round(dd[2025].get(c, [0, 0, 0])[2])))
        nome_n = 'município' if nivel == 'munic' else 'UF'
        lt = limites_total(list(tot[2013].values()) + list(tot[2025].values()))
        for y in M.ANOS:
            desenhar(fc, chave, tot[y], lt, False, f'Carbono acima do solo por {nome_n}, {y} ({un})', nota,
                     os.path.join(M.OUT, f'coropletico_{nivel}_total_{y}_{v}.png'), un)
            desenhar(fc, chave, med[y], LIM_MEDIA, False, f'Carbono médio por {nome_n}, {y} (t C/ha)', nota,
                     os.path.join(M.OUT, f'coropletico_{nivel}_media_{y}_{v}.png'), 't C/ha')
            print(M.agora(), nivel, y, 'ok', flush=True)
        dt = {c: tot[2025][c] - tot[2013][c] for c in cods}
        dm = {c: med[2025][c] - med[2013][c] for c in cods}
        desenhar(fc, chave, dt, limites_dif(list(dt.values())), True, f'Diferença 2025 − 2013 por {nome_n} ({un})', nota,
                 os.path.join(M.OUT, f'coropletico_{nivel}_total_dif_{v}.png'), 'Δ ' + un)
        desenhar(fc, chave, dm, limites_dif(list(dm.values())), True, f'Diferença 2025 − 2013 por {nome_n} (t C/ha)', nota,
                 os.path.join(M.OUT, f'coropletico_{nivel}_media_dif_{v}.png'), 'Δ t C/ha')
        print(M.agora(), nivel, 'diferenças ok', flush=True)
    M.gravar_csv(linhas, os.path.join(M.OUT, f'coropletico_valores_{v}.csv'))
    print('pronto')


if __name__ == '__main__':
    principal()
