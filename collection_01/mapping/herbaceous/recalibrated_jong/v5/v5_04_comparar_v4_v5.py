"""v5_04: comparação v4 × v5 das herbáceas por bioma (tabela + figuras), mesmo método do 03_estatisticas_v4.py.

Versões (bandas bYYYY, t C/ha):
  Mediana por estrato (v4)    BRASIL_v4/mediana_brasil         degrau 0, só referência
  Jong recalibrado v4                BRASIL_v4/eq_3b_brasil           média dos 12 meses do ano civil
  Jong original v5              BRASIL_v5/jong_bage_brasil       degrau 1; fator 0,5; estação; teto 3000 por cena
  Jong recalibrado v5                BRASIL_v5/jong_cd_brasil         degrau 2; fator 0,47; estação, mês a mês
  (se o nacional ainda não existir, usa o mosaico da coleção de cartas: mesmos pixels)
Área de campo do ano = 7/11/12/50/77/84 da Col. 11 (29 reportada à parte). Média = C dos pixels com valor ÷ área deles;
total = média × área de campo do bioma. Biomas IBGE 2026. Somas arredondadas para inteiro (nenhum float64).
Obs.: a v5 usa a estação de crescimento e a banda leva o ano de INÍCIO da estação; a v4 usa o ano civil.

Uso:
  py v5_04_comparar_v4_v5.py --enviar      26 tabelas (BRASIL_v5/estatisticas_YYYY e p99_YYYY)
  py v5_04_comparar_v4_v5.py --baixar      -> 03_saidas/33_v5/estatisticas_v4_v5.csv + resumo por bioma
  py v5_04_comparar_v4_v5.py --figuras     -> 03_saidas/33_v5/*.png (mapas com o limite IBGE 2026)
"""
import argparse, json, os, sys, urllib.request
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
OUT = os.path.join(S, '33_v5')
CSV = os.path.join(OUT, 'estatisticas_v4_v5.csv')
H = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS'
V4, V5 = f'{H}/BRASIL_v4', f'{H}/BRASIL_v5'
TAB = f'{V5}/estatisticas'
ANOS = list(range(2013, 2026))
CAMPO = [7, 11, 12, 50, 77, 84]
VERS = {'mediana': ('Mediana por estrato (v4)', f'{V4}/mediana_brasil', None),
        'cd_v4': ('Jong recalibrado v4', f'{V4}/eq_3b_brasil', None),
        'bage_v5': ('Jong original v5', f'{V5}/jong_bage_brasil', f'{V5}/jong_bage'),
        'cd_v5': ('Jong recalibrado v5', f'{V5}/jong_cd_brasil', f'{V5}/jong_cd')}
BIOMAS_N = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
# produto usado na integração v1 por bioma (Pantanal = BAP; fica o Jong recalibrado v5 só como comparação)
USO = {'Amazônia': 'Jong recalibrado v5', 'Cerrado': 'Jong recalibrado v5', 'Caatinga': 'Jong recalibrado v5',
       'Mata Atlântica': 'Jong original v5', 'Pampa': 'Jong original v5', 'Pantanal': '(BAP)'}

ap = argparse.ArgumentParser()
for f in ['enviar', 'baixar', 'figuras']:
    ap.add_argument('--' + f, action='store_true')
a = ap.parse_args()
ee.Initialize(project='mapbiomas-brazil')

COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
BIO = ee.FeatureCollection('projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026')
BIO_IMG = ee.Image(0)
for k, n in BIOMAS_N.items():
    BIO_IMG = BIO_IMG.where(ee.Image(0).paint(BIO.filter(ee.Filter.eq('Bioma', n)), 1).eq(1), k)
BIO_IMG = BIO_IMG.rename('bioma').toInt()
REGIAO = BIO.geometry().bounds()


def existe(x):
    try:
        ee.data.getAsset(x); return True
    except ee.EEException:
        return False


_F = {}
def fonte(v):
    if v not in _F:
        nome, nac, col = VERS[v]
        if existe(nac):
            _F[v] = ee.Image(nac)
        elif col and existe(col):
            _F[v] = ee.ImageCollection(col).mosaic()
        else:
            raise SystemExit(f'falta {nac}')
    return _F[v]


def img_ano(y):
    c = COL11.select(f'classification_{y}')
    campo = c.remap(CAMPO, [1] * len(CAMPO), 0)
    ha = ee.Image.pixelArea().divide(1e4)
    bandas = [ha.updateMask(campo).rename('ha_campo'), ha.updateMask(c.eq(29)).rename('ha_c29')]
    for v in VERS:
        x = fonte(v).select(f'b{y}').updateMask(campo)
        bandas += [x.multiply(ha).rename(f'tc_{v}'), ha.updateMask(x.mask().gt(0)).rename(f'ha_{v}')]
    return ee.Image.cat(bandas).addBands(BIO_IMG)


def reduz(y, escala):
    im = img_ano(y)
    nb = im.bandNames().size().subtract(1)
    r = im.reduceRegion(ee.Reducer.sum().repeat(nb).group(nb, 'bioma'), REGIAO, escala, maxPixels=1e13, tileScale=16)
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {'ano': y, 'grupos': ee.String.encodeJSON(g),
                                                      'bandas': ee.String.encodeJSON(im.bandNames().remove('bioma'))})


def pct(y, escala=120):
    """p50/p99/máx por bioma de cada versão, só nos pixels de campo do ano (para localizar valores extremos)."""
    c = COL11.select(f'classification_{y}')
    campo = c.remap(CAMPO, [1] * len(CAMPO), 0)
    vs = list(VERS)
    im = ee.Image.cat([fonte(v).select(f'b{y}').updateMask(campo).rename(v) for v in vs]).addBands(BIO_IMG)
    red = ee.Reducer.percentile([50, 99]).combine(ee.Reducer.max(), '', True).repeat(len(vs)).group(len(vs), 'bioma')
    r = im.reduceRegion(red, REGIAO, escala, maxPixels=1e13, tileScale=16)
    return ee.Feature(ee.Geometry.Point([-52, -15]), {'ano': y, 'versoes': ee.String.encodeJSON(vs),
                                                      'grupos': ee.String.encodeJSON(r.get('groups'))})


def para_df(feats):
    linhas = []
    for f in feats:
        p = f['properties']
        nomes = p['bandas'] if isinstance(p['bandas'], list) else json.loads(p['bandas'])
        g = p['grupos'] if isinstance(p['grupos'], list) else json.loads(p['grupos'])
        for grp in g:
            d = dict(zip(nomes, grp['sum'])); d['bioma'] = BIOMAS_N.get(int(grp['bioma']), 'fora'); d['ano'] = int(p['ano'])
            linhas.append(d)
    T = pd.DataFrame(linhas)
    T = T[T.bioma != 'fora']
    out = []
    for _, r in T.iterrows():
        for v, (nome, *_r) in VERS.items():
            m = r[f'tc_{v}'] / r[f'ha_{v}'] if r[f'ha_{v}'] > 0 else float('nan')
            out.append(dict(ano=int(r.ano), bioma=r.bioma, versao=nome, area_campo_Mha=r.ha_campo / 1e6,
                            frac_com_valor=r[f'ha_{v}'] / r.ha_campo if r.ha_campo else float('nan'),
                            media_tC_ha=m, total_milhoes_tC=m * r.ha_campo / 1e6, area_c29_Mha=r.ha_c29 / 1e6))
    O = pd.DataFrame(out)
    br = O.groupby(['ano', 'versao']).agg(area_campo_Mha=('area_campo_Mha', 'sum'), total_milhoes_tC=('total_milhoes_tC', 'sum'),
                                         area_c29_Mha=('area_c29_Mha', 'sum')).reset_index()
    br['bioma'] = 'Brasil'; br['media_tC_ha'] = br.total_milhoes_tC / br.area_campo_Mha; br['frac_com_valor'] = float('nan')
    return pd.concat([O, br[O.columns]], ignore_index=True)


os.makedirs(OUT, exist_ok=True)

if a.enviar:
    for y in ANOS:
        for aid, nome, fc in [(f'{TAB}_{y}', f'WS_IPAM_herbaceas_v5_estatisticas_{y}', lambda: reduz(y, 30)),
                              (f'{V5}/p99_{y}', f'WS_IPAM_herbaceas_v5_p99_{y}', lambda: pct(y))]:
            if existe(aid):
                print('já existe', aid); continue
            t = ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([fc()]), description=nome, assetId=aid)
            t.start(); print('enviada', nome, t.id, flush=True)
    sys.exit(0)

if a.baixar:
    fs = []
    for y in ANOS:
        fs += ee.FeatureCollection(f'{TAB}_{y}').getInfo()['features']
    R = para_df(fs); R.to_csv(CSV, index=False, encoding='utf-8')
    # resumo por bioma: média 2013-2025 e razões v5/v4
    M = R.groupby(['bioma', 'versao'])[['media_tC_ha', 'total_milhoes_tC']].mean().unstack('versao')
    res = pd.DataFrame({'area_campo_Mha': R[R.versao == 'Jong recalibrado v4'].groupby('bioma').area_campo_Mha.mean()})
    for v in [x[0] for x in VERS.values()]:
        res[f'media_tCha | {v}'] = M[('media_tC_ha', v)]
        res[f'total_milhoes_tC | {v}'] = M[('total_milhoes_tC', v)]
    res['razao recalibrado v5/v4'] = res['total_milhoes_tC | Jong recalibrado v5'] / res['total_milhoes_tC | Jong recalibrado v4']
    res['razao original v5/recalibrado v4'] = res['total_milhoes_tC | Jong original v5'] / res['total_milhoes_tC | Jong recalibrado v4']
    res['uso na integração v1'] = [USO.get(b, '') for b in res.index]
    res.round(3).to_csv(os.path.join(OUT, 'comparacao_v4_v5_por_bioma.csv'), encoding='utf-8')
    print(res.round(2).to_string())
    # p50/p99/máx por bioma × ano × versão
    linhas = []
    for y in ANOS:
        p = ee.FeatureCollection(f'{V5}/p99_{y}').first().getInfo()['properties']
        vs = json.loads(p['versoes']) if isinstance(p['versoes'], str) else p['versoes']
        gr = json.loads(p['grupos']) if isinstance(p['grupos'], str) else p['grupos']
        for g in gr:
            b = BIOMAS_N.get(int(g['bioma']), 'fora')
            for k, v in enumerate(vs):
                linhas.append(dict(ano=y, bioma=b, versao=VERS[v][0], p50=g.get('p50', [None] * len(vs))[k] if isinstance(g.get('p50'), list) else None,
                                   p99=g['p99'][k] if isinstance(g.get('p99'), list) else None,
                                   max=g['max'][k] if isinstance(g.get('max'), list) else None))
    P = pd.DataFrame(linhas)
    P = P[P.bioma != 'fora']
    P.to_csv(os.path.join(OUT, 'p99_bioma_ano.csv'), index=False, encoding='utf-8')
    print(P.pivot_table(index=['bioma', 'ano'], columns='versao', values='p99').round(2).to_string())
    sys.exit(0)

if a.figuras:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    R = pd.read_csv(CSV, encoding='utf-8')
    cores = {'Mediana por estrato (v4)': '#7a7a7a', 'Jong recalibrado v4': '#8fbf9a', 'Jong original v5': '#c0562f',
             'Jong recalibrado v5': '#1b7a3a'}
    estilo = {'Jong recalibrado v4': '--'}
    ordem = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
    for met, rot, nome in [('total_milhoes_tC', 'milhões de t C', 'v4_v5_total_milhoes_tC'), ('media_tC_ha', 't C/ha', 'v4_v5_media_tCha')]:
        fig = plt.figure(figsize=(13, 5.2))
        gs = fig.add_gridspec(2, 5, width_ratios=[2.2, 1, 1, 1, 0.01], wspace=0.35, hspace=0.45)
        ax = fig.add_subplot(gs[:, 0])
        for v, c in cores.items():
            q = R[(R.bioma == 'Brasil') & (R.versao == v)].sort_values('ano')
            ax.plot(q.ano, q[met], estilo.get(v, '-'), marker='o', ms=3, color=c, label=v)
        ax.set_title(f'Brasil ({rot})', loc='left', fontsize=12, fontweight='bold'); ax.grid(alpha=.3); ax.set_ylim(bottom=0)
        ax.legend(fontsize=8.5, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.07), ncol=2)
        ax.set_xticks([2013, 2016, 2019, 2022, 2025])
        for i, b in enumerate(ordem):
            axb = fig.add_subplot(gs[i // 3, 1 + i % 3])
            for v, c in cores.items():
                q = R[(R.bioma == b) & (R.versao == v)].sort_values('ano')
                axb.plot(q.ano, q[met], estilo.get(v, '-'), color=c, lw=1.8 if v == USO.get(b) else 1.0)
            axb.set_title(f'{b}  [{USO[b]}]', loc='left', fontsize=8.5); axb.grid(alpha=.3); axb.set_ylim(bottom=0)
            axb.tick_params(labelsize=7); axb.set_xticks([2013, 2019, 2025])
        fig.suptitle(f'Herbáceas v4 × v5: {"carbono total" if met == "total_milhoes_tC" else "carbono médio por hectare"}, '
                     '2013–2025 (linha grossa = produto da integração v1 no bioma)', x=0.01, ha='left', fontsize=12)
        fig.savefig(os.path.join(OUT, nome + '.png'), dpi=200, bbox_inches='tight'); plt.close(fig)
    pal = ['f7f4e8', 'd9e7a8', '9cc96b', '4f9a45', '1d5e33', '0b3320']
    linha = ee.Image().byte().paint(BIO, 1, 1).visualize(palette=['333333'])
    fundo = ee.Image().byte().paint(BIO, 1).visualize(palette=['eeeeee'])
    for v in ['cd_v4', 'bage_v5', 'cd_v5']:
        for mx in (1.5, 6):
            vis = fundo.blend(fonte(v).select('b2024').visualize(min=0, max=mx, palette=pal)).blend(linha)
            url = vis.getThumbURL({'region': REGIAO, 'dimensions': 1600, 'format': 'png'})
            urllib.request.urlretrieve(url, os.path.join(OUT, f'mapa_{v}_2024_max{mx:g}.png'))
    print('figuras em', OUT)
