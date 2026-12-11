"""Estatísticas do explorador por FONTE (pedido do usuário 11/12/2026 ~14h50).

Uma tabela por ano sobre um integrado salvo (base agora; _ft01/_ft02 quando saírem), agrupada por
UF × bioma × BAP × classe Col. 11 × fonte. Como a banda fonte_{ano} guarda de onde veio cada pixel, a mesma tabela dá:
  - o integrado (somando as fontes);
  - cada dado de entrada como entrou na integração (filtrando o código da fonte).
Códigos (integ_01.COD): 1 Amazônia, 2 Cerrado, 3 Caatinga, 4 Mata Atlântica, 5 Pampa (GT florestal), 10 BAP,
20 Jong CD, 21 Jong Bagé, 30 LAPIG uGPP, 40 Embrapa, 90 zero por regra, 0 sem valor;
+ 100 × preenchido (2 passado, 3 futuro no _ft01; 4 vizinhança, 5 mediana no _ft02).

Colunas: ano, etapa, uf_cod, uf_sigla, bioma_cod (IBGE), bioma, bap, classe_c11, fonte, area_ha, area_valor_ha, carbono_tC.
Envio: mbsa, lote WS_IPAM_CARBONO_explorador_fontes_v1, prioridade 100, sem _rm.

Uso:
  python integ_19_explorador_fontes.py --teste                       # DF, 2025, base (não exporta)
  python integ_19_explorador_fontes.py --enviar [--etapa base|ft01|ft02] [--anos 2025 2013 ...]
  python integ_19_explorador_fontes.py --baixar [--etapa base]
"""
import csv
import datetime as dt
import os
import sys
import urllib.request

import ee

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_18_estatisticas_ft02 as E18  # noqa: E402  (inicializa o ee; UF, bioma, BAP)

M, I1, COL11, PROJ = E18.M, E18.I1, E18.COL11, E18.PROJ
INTEG = E18.INTEG
ORIGEM = {'base': E18.BASE, 'ft01': E18.BASE + '_ft01', 'ft02': E18.FT02}
DEST = I1.R + 'public_final_assets/_trabalho/estatisticas_explorador_fontes/'
LOTE = 'WS_IPAM_CARBONO_explorador_fontes_v1'
PRIORIDADE = 100   # usuário 11/12 ~15h10: nunca abaixo de 100 na mbsa (fila global)
ANOS = [2025, 2013] + list(range(2014, 2025))
OUT = os.path.join(AQUI, '..', 'figuras', 'estatisticas_explorador_fontes')
LOG = os.path.join(OUT, 'export_log.csv')
COLS = ['ano', 'etapa', 'uf_cod', 'uf_sigla', 'bioma_cod', 'bioma', 'bap', 'classe_c11', 'fonte',
        'area_ha', 'area_valor_ha', 'carbono_tC']


def tabela(origem, y, etapa, ufs=None):
    img = ee.Image(origem)
    agb = img.select(f'agb_{y}')
    fonte = img.select(f'fonte_{y}').unmask(0).toLong()
    classe = COL11.select(f'classification_{y}')
    ha = ee.Image.pixelArea().divide(1e4)
    valida = agb.mask().gt(0)
    chave = fonte.multiply(100000).add(M.BIO.multiply(1000)).add(M.BAP.multiply(100)).add(classe.unmask(0).toLong())
    pilha = ee.Image.cat(ha.rename('ha'), ha.updateMask(valida).unmask(0).rename('ha_valor'),
                         agb.multiply(ha).unmask(0).rename('tc'), chave.rename('chave'))
    fc = E18.UF_FC if ufs is None else E18.UF_FC.filter(ee.Filter.inList('cd', ufs))

    def por_uf(f):
        cd = ee.Number(f.get('cd'))
        p = pilha.updateMask(M.UF.eq(cd).And(classe.gt(0)))
        g = p.reduceRegion(ee.Reducer.sum().repeat(3).group(3, 'chave'), f.geometry(), crs=PROJ['crs'],
                           crsTransform=PROJ['transform'], maxPixels=1e13, tileScale=16)

        def linha(d):
            d = ee.Dictionary(d); s = ee.List(d.get('sum')); k = ee.Number(d.get('chave')).toInt64()
            bio = k.divide(1000).floor().mod(10).toInt()
            return ee.Feature(None, {
                'ano': y, 'etapa': etapa, 'uf_cod': cd.toInt(), 'uf_sigla': f.get('SIGLA_UF'),
                'bioma_cod': bio, 'bioma': E18.BIOMAS.get(bio.format(), 'fora'),
                'bap': k.divide(100).floor().mod(10).toInt(), 'classe_c11': k.mod(100).toInt(),
                'fonte': k.divide(100000).floor().toInt(),
                'area_ha': ee.Number(s.get(0)).multiply(100).round().divide(100),
                'area_valor_ha': ee.Number(s.get(1)).multiply(100).round().divide(100),
                'carbono_tC': ee.Number(s.get(2)).multiply(100).round().divide(100)})
        return ee.FeatureCollection(ee.List(g.get('groups')).map(linha))
    return fc.map(por_uf).flatten()


def nome(etapa, y):
    return f'explorador_fontes_{etapa}_{y}'


def enviar(etapa, anos):
    import mbsa
    from mbsa.errors import NotFound
    origem = ORIGEM[etapa]
    assert I1.existe(origem), f'{origem} ainda não existe'
    sa = mbsa.Client()
    try:
        lote = sa.get_batch(name=LOTE)
    except NotFound:
        lote = sa.batch(LOTE, tags=['ipam', 'carbono', 'explorador'])
    if not I1.existe(DEST.rstrip('/')):
        ee.data.createAsset({'type': 'FOLDER'}, DEST.rstrip('/'))
    os.makedirs(OUT, exist_ok=True)
    novo = not os.path.exists(LOG)
    with open(LOG, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if novo:
            w.writerow(['item', 'task_id', 'lote', 'asset', 'enviado_em'])
        for y in anos:
            item = nome(etapa, y)
            if I1.existe(DEST + item):
                print('já existe', item); continue
            fc = tabela(origem, y, etapa).select(COLS).set('origem', origem)
            task = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_CARBONO_{item}',
                                                 assetId=DEST + item)
            tid = sa.submit(task, batch=lote, priority=PRIORIDADE).id
            w.writerow([item, tid, lote.id, DEST + item, dt.datetime.now().isoformat(timespec='seconds')]); fh.flush()
            print('ENVIADO', item, tid, flush=True)


def baixar(etapa):
    os.makedirs(OUT, exist_ok=True)
    for y in ANOS:
        a, arq = DEST + nome(etapa, y), os.path.join(OUT, nome(etapa, y) + '.csv')
        if os.path.exists(arq) or not I1.existe(a):
            continue
        urllib.request.urlretrieve(ee.FeatureCollection(a).getDownloadURL('csv'), arq)
        print('baixado', arq)


def teste():
    y, uf = 2025, 53
    fs = [f['properties'] for f in tabela(E18.BASE, y, 'base', [uf]).getInfo()['features']]
    print(f'{len(fs)} linhas; colunas {sorted(fs[0])}')
    por = {}
    for p in fs:
        por[p['fonte']] = por.get(p['fonte'], 0) + p['carbono_tC']
    print('t C por fonte (DF 2025):', {k: round(v) for k, v in sorted(por.items())})
    print('total', round(sum(p['carbono_tC'] for p in fs)), '(integ_18 deu 3.574.950)')
    for p in sorted(fs, key=lambda p: -p['carbono_tC'])[:4]:
        print('  ', p)


if __name__ == '__main__':
    a = sys.argv
    etapa = a[a.index('--etapa') + 1] if '--etapa' in a else 'base'
    if '--teste' in a:
        teste()
    elif '--enviar' in a:
        anos = [int(x) for x in a[a.index('--anos') + 1:] if x.isdigit()] if '--anos' in a else ANOS
        enviar(etapa, anos)
    elif '--baixar' in a:
        baixar(etapa)
    else:
        print(__doc__)
