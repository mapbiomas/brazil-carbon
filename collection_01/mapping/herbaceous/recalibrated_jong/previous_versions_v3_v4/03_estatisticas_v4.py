"""03 v4: estatísticas e figuras das herbáceas v4 (4 versões), mesmo método do 03_estatisticas_v3.py, saída paralela.

Fontes (bandas bYYYY ou prefixo_bYYYY, t C/ha float32):
  Mediana por estrato       BRASIL_v4/mediana_brasil
  Eliana recalibrada (3b)   BRASIL_v4/eq_3b_brasil       (se ainda não existir: coleção BRASIL_v4/dois_testes, bandas eq3b_bYYYY)
  NDVI + estrato            BRASIL_v4/ndvi_bioma_brasil  (idem, bandas ndvi_bYYYY)
  Eliana original (fiel)    BRASIL_v3/eliana_original_brasil (se ainda não existir: coleção BRASIL_v3/tres_testes, eliana_bYYYY)
A coleção de cartas e o mosaico nacional têm os mesmos pixels; usar a coleção só adianta as estatísticas.
Área de campo do ano = classes 7, 11, 12, 50, 77, 84 da Col. 11; classe 29 zerada (fora da área, reportada à parte).
Média t C/ha = carbono dos pixels com valor ÷ área deles; total = média × área de campo do bioma. Biomas: IBGE 2026.

Uso:
  py 03_estatisticas_v4.py --rapido | --enviar | --baixar | --figuras
Saídas: 03_saidas/22_v4/estatisticas_v4.csv e 03_saidas/22_v4/*.png. Tabelas GEE: BRASIL_v4/estatisticas_YYYY.
"""
import argparse, os, sys, json, urllib.request
import ee
import pandas as pd

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.normpath(os.path.join(D, '..', '..', '03_saidas'))
OUT = os.environ.get('HERB_OUT', os.path.join(S, '22_v4'))
CSV = os.path.join(OUT, 'estatisticas_v4.csv')
H = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS'
V4, V3 = f'{H}/BRASIL_v4', f'{H}/BRASIL_v3'
TAB = f'{V4}/estatisticas'
ANOS = list(range(2013, 2026))
CAMPO = [7, 11, 12, 50, 77, 84]
# chave: (nome, asset nacional, coleção de cartas, prefixo na coleção)
VERS = {'mediana': ('Mediana por estrato', f'{V4}/mediana_brasil', None, None),
        'eq3b': ('Eliana recalibrada (3b)', f'{V4}/eq_3b_brasil', f'{V4}/dois_testes', 'eq3b'),
        'ndvi': ('NDVI + estrato', f'{V4}/ndvi_bioma_brasil', f'{V4}/dois_testes', 'ndvi'),
        'eliana': ('Eliana original (fiel)', f'{V3}/eliana_original_brasil', f'{V3}/tres_testes', 'eliana')}
BIOMAS_N = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}

ap = argparse.ArgumentParser()
for f in ['rapido', 'enviar', 'baixar', 'figuras', 'mover-mbsa']:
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


_FONTE = {}
def fonte(v):
    """imagem com bandas bYYYY da versão v (nacional se existir, senão mosaico da coleção de cartas)."""
    if v not in _FONTE:
        nome, nac, col, pref = VERS[v]
        if existe(nac):
            _FONTE[v] = (ee.Image(nac), nac)
        else:
            if col is None:
                raise SystemExit(f'falta {nac}')
            im = ee.ImageCollection(col).mosaic().select([f'{pref}_b{y}' for y in ANOS], [f'b{y}' for y in ANOS])
            _FONTE[v] = (im, col)
        print('fonte', v, '<-', _FONTE[v][1], flush=True)
    return _FONTE[v][0]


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
    # Export.table.toAsset recusa geometria nula ("Unable to export features with null geometry", falha do v3 em 09/12):
    # ponto fixo como geometria e listas como JSON (testado em 09/12 12:52)
    # somas arredondadas para inteiro (ha e t C): nenhum float64 na tabela
    g = ee.List(r.get('groups')).map(lambda d: ee.Dictionary(d).set(
        'sum', ee.List(ee.Dictionary(d).get('sum')).map(lambda v: ee.Number(v).round().toInt64())))
    return ee.Feature(ee.Geometry.Point([-52, -15]), {'ano': y, 'grupos': ee.String.encodeJSON(g),
                                                      'bandas': ee.String.encodeJSON(im.bandNames().remove('bioma'))})


def para_df(feats):
    linhas = []
    for f in feats:
        p = f['properties']; nomes = p['bandas'] if isinstance(p['bandas'], list) else json.loads(p['bandas'])
        g = p['grupos'] if isinstance(p['grupos'], list) else json.loads(p['grupos'])
        for grp in g:
            d = dict(zip(nomes, grp['sum'])); d['bioma'] = BIOMAS_N.get(int(grp['bioma']), 'fora'); d['ano'] = int(p['ano'])
            linhas.append(d)
    T = pd.DataFrame(linhas)
    T = T[T.bioma != 'fora']
    out = []
    for _, r in T.iterrows():
        for v, (nome, *_r) in VERS.items():
            media = r[f'tc_{v}'] / r[f'ha_{v}'] if r[f'ha_{v}'] > 0 else float('nan')
            out.append(dict(ano=int(r.ano), bioma=r.bioma, versao=nome, area_campo_Mha=r.ha_campo / 1e6,
                            frac_com_valor=r[f'ha_{v}'] / r.ha_campo if r.ha_campo else float('nan'),
                            media_tC_ha=media, total_MtC=media * r.ha_campo / 1e6, area_c29_Mha=r.ha_c29 / 1e6))
    O = pd.DataFrame(out)
    br = O.groupby(['ano', 'versao']).agg(area_campo_Mha=('area_campo_Mha', 'sum'), total_MtC=('total_MtC', 'sum'),
                                         area_c29_Mha=('area_c29_Mha', 'sum')).reset_index()
    br['bioma'] = 'Brasil'; br['media_tC_ha'] = br.total_MtC / br.area_campo_Mha; br['frac_com_valor'] = float('nan')
    return pd.concat([O, br[O.columns]], ignore_index=True)


os.makedirs(OUT, exist_ok=True)

if a.rapido:
    fs = ee.FeatureCollection([reduz(y, 3000) for y in [2013, 2025]]).getInfo()['features']
    R = para_df(fs); print(R[R.bioma == 'Brasil'].round(3).to_string(index=False))
    if 'HERB_OUT' in os.environ:
        R.to_csv(CSV, index=False, encoding='utf-8')
    sys.exit(0)

if a.mover_mbsa:
    # 09/12 17h: mbsa com vaga de novo. Anos ainda PARADOS (READY) na conta do usuário -> cancela lá e manda pelo mbsa.
    # Os que já estão RUNNING na conta continuam (regra: não mexer no que já roda).
    import mbsa
    sa = mbsa.Client()
    na_conta = {t['description']: t for t in ee.data.getTaskList() if t['state'] in ('READY', 'RUNNING')}
    for y in ANOS:
        aid = f'{TAB}_{y}'; nome = f'WS_IPAM_herbaceas_v4_estatisticas_{y}'
        if existe(aid):
            print('já existe', aid); continue
        t = na_conta.get(nome)
        if t and t['state'] == 'RUNNING':
            print('rodando na conta, fica', y); continue
        if t:
            ee.data.cancelTask(t['id']); print('cancelada na conta (estava parada)', y, flush=True)
        task = ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([reduz(y, 30)]), description=nome, assetId=aid)
        h = sa.submit(task); print('enviada mbsa', y, h.id, flush=True)
    sys.exit(0)

if a.enviar:
    # 09/12: fila do mbsa cheia -> regra do usuário: tabelas de estatística pela conta dele (earthengine-api direto).
    # Pula ano com asset pronto ou com task READY/RUNNING de mesmo nome na conta (não duplica).
    ativas = {t['description'] for t in ee.data.getTaskList() if t['state'] in ('READY', 'RUNNING')}
    for y in ANOS:
        aid = f'{TAB}_{y}'; nome = f'WS_IPAM_herbaceas_v4_estatisticas_{y}'
        if existe(aid):
            print('já existe', aid); continue
        if nome in ativas:
            print('já rodando na conta', nome); continue
        t = ee.batch.Export.table.toAsset(collection=ee.FeatureCollection([reduz(y, 30)]), description=nome, assetId=aid)
        t.start(); print('enviada (conta do usuário)', y, t.id, flush=True)
    sys.exit(0)

if a.baixar:
    fs = []
    for y in ANOS:
        fs += ee.FeatureCollection(f'{TAB}_{y}').getInfo()['features']
    R = para_df(fs); R.to_csv(CSV, index=False, encoding='utf-8'); print(R[R.bioma == 'Brasil'].round(3).to_string(index=False))
    sys.exit(0)

if a.figuras:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    R = pd.read_csv(CSV, encoding='utf-8')
    cores = {'Mediana por estrato': '#7a7a7a', 'Eliana recalibrada (3b)': '#1b7a3a', 'NDVI + estrato': '#5568b8',
             'Eliana original (fiel)': '#c0562f'}
    ordem = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
    for met, rot, nome in [('total_MtC', 'Mt C', 'linhas_total_MtC'), ('media_tC_ha', 't C/ha', 'linhas_media_tCha')]:
        fig = plt.figure(figsize=(13, 5.2))
        gs = fig.add_gridspec(2, 5, width_ratios=[2.2, 1, 1, 1, 0.01], wspace=0.35, hspace=0.45)
        ax = fig.add_subplot(gs[:, 0])
        for v, c in cores.items():
            q = R[(R.bioma == 'Brasil') & (R.versao == v)].sort_values('ano'); ax.plot(q.ano, q[met], '-o', ms=3, color=c, label=v)
        ax.set_title(f'Brasil ({rot})', loc='left', fontsize=12, fontweight='bold'); ax.grid(alpha=.3); ax.set_ylim(bottom=0)
        ax.legend(fontsize=8.5, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.07), ncol=2)
        ax.set_xticks([2013, 2016, 2019, 2022, 2025])
        for i, b in enumerate(ordem):
            axb = fig.add_subplot(gs[i // 3, 1 + i % 3])
            for v, c in cores.items():
                q = R[(R.bioma == b) & (R.versao == v)].sort_values('ano'); axb.plot(q.ano, q[met], '-', color=c, lw=1.6)
            axb.set_title(b, loc='left', fontsize=9.5); axb.grid(alpha=.3); axb.set_ylim(bottom=0); axb.tick_params(labelsize=7)
            axb.set_xticks([2013, 2019, 2025])
        fig.suptitle(f'Herbáceas v4: {"carbono total" if met == "total_MtC" else "carbono médio por hectare"} por versão, 2013–2025',
                     x=0.01, ha='left', fontsize=13)
        fig.savefig(os.path.join(OUT, nome + '.png'), dpi=200, bbox_inches='tight'); plt.close(fig)
    # mapas de 2024 com o limite IBGE 2026 em linha
    pal = ['f7f4e8', 'd9e7a8', '9cc96b', '4f9a45', '1d5e33', '0b3320']
    linha = ee.Image().byte().paint(BIO, 1, 1).visualize(palette=['333333'])
    fundo = ee.Image().byte().paint(BIO, 1).visualize(palette=['eeeeee'])
    for v in VERS:
        vis = fundo.blend(fonte(v).select('b2024').visualize(min=0, max=6, palette=pal)).blend(linha)
        url = vis.getThumbURL({'region': REGIAO, 'dimensions': 1600, 'format': 'png'})
        urllib.request.urlretrieve(url, os.path.join(OUT, f'mapa_{v}_2024.png'))
    print('figuras em', OUT)
