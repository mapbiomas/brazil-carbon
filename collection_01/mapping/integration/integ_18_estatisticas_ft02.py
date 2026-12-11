"""Estatísticas completas do _ft02 salvo (pedido do usuário 11/12 ~13h45). NÃO envia nada sem --enviar.

Duas tabelas por ano (2013–2025 → 26 tasks), cada recorte numa coluna própria:
  A  WS_IPAM_CARBONO_estat_ft02_uf_{ano}   UF × bioma × BAP × classe Col. 11
  B  WS_IPAM_CARBONO_estat_ft02_mun_{ano}  município × UF × bioma × BAP × classe Col. 11

Colunas: ano, uf_cod, uf_sigla, [municipio (cod IBGE 7 díg.)], bioma_cod (IBGE 2026: 1 Amazônia, 2 Caatinga, 3 Cerrado,
4 Mata Atlântica, 5 Pampa, 6 Pantanal), bioma, bap (0/1), classe_c11, area_ha (área total do grupo),
area_sem_valor_ha (pixels sem carbono no _ft02), carbono_tC (Σ t C/ha × ha), tC_ha (carbono_tC / área com valor).

Limites: UF, bioma e município de projects/ee-ipam/assets/ORIGINAIS/IBGE/; BAP = auxiliares/bap_pantanal_planalto
(FEATURE_ID 3), a mesma de antes (tudo importado do integ_12). Grade e escala: 30 m na projeção da Col. 11.
Cálculo: dentro de cada task, um reduceRegion por UF (map sobre as 27 UFs, cada uma mascarada pela própria UF), o que
reparte o trabalho e evita o "Computation timed out" da tabela municipal nacional de antes.
Saída: assets de tabela em public_final_assets/_trabalho/estatisticas_ft02/ (não Drive: o asset fica junto dos outros,
a mbsa só exporta para asset, e o CSV sai com --baixar).
Envio: mbsa, lote WS_IPAM_CARBONO_estatisticas_ft02, prioridade 100, sem _rm.

Uso:
  python integ_18_estatisticas_ft02.py --teste                 # DF, 2025, sobre a BASE salva (não exporta nada)
  python integ_18_estatisticas_ft02.py --enviar                # as 26 tasks a partir do _ft02 salvo
  python integ_18_estatisticas_ft02.py --enviar --anos 2013 2025 --tabelas uf
  python integ_18_estatisticas_ft02.py --baixar                # CSVs das que já exportaram
"""
import csv
import datetime as dt
import os
import sys

import ee

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_12_preliminar_2013_2025 as M  # noqa: E402  (inicializa o ee; limites IBGE e BAP)

I1 = M.I1
COL11 = I1.COL11
PROJ = COL11.projection().getInfo()
INTEG = I1.R + 'public_final_assets/integrado/'
FT02 = INTEG + 'carbono_agb_integrado_beta_v1_0_ft02'
BASE = INTEG + 'carbono_agb_integrado_beta_v1_0'
DEST = I1.R + 'public_final_assets/_trabalho/estatisticas_ft02/'
LOTE = 'WS_IPAM_CARBONO_estatisticas_ft02'
PRIORIDADE = 100
ANOS = [2025, 2013] + list(range(2014, 2025))   # ordem de envio: 2025 e 2013 primeiro (usuário 11/12 ~13h50)
OUT = os.path.join(AQUI, '..', 'figuras', 'estatisticas_ft02')
LOG = os.path.join(OUT, 'export_log.csv')
UF_FC = M.UF_FC.map(lambda f: f.set('cd', ee.Number.parse(f.get('CD_UF'))))
BIOMAS = ee.Dictionary({str(k): v for k, v in M.BIOMAS.items()})


def tabela(origem, y, nivel, ufs=None):
    """FeatureCollection de uma tabela (nivel 'uf' ou 'mun') de um ano. ufs: lista de CD_UF para recortar (teste)."""
    img = ee.Image(origem)
    agb = img.select(f'agb_{y}')
    classe = COL11.select(f'classification_{y}')
    ha = ee.Image.pixelArea().divide(1e4)
    valida = agb.mask().gt(0)
    chave = M.BIO.multiply(1000).add(M.BAP.multiply(100)).add(classe.unmask(0).toLong())
    if nivel == 'mun':
        chave = M.MUN.multiply(10000).add(chave)
    pilha = ee.Image.cat(ha.rename('ha'), ha.updateMask(valida).unmask(0).rename('ha_valor'),
                         agb.multiply(ha).unmask(0).rename('tc'), chave.rename('chave'))
    fc = UF_FC if ufs is None else UF_FC.filter(ee.Filter.inList('cd', ufs))

    def por_uf(f):
        cd = ee.Number(f.get('cd'))
        # na B, a UF sai do próprio código do município (2 primeiros dígitos): sem linha de município vizinho por
        # diferença de borda entre as malhas de UF e de município
        uf_img = M.MUN.divide(100000).floor() if nivel == 'mun' else M.UF
        p = pilha.updateMask(uf_img.eq(cd).And(classe.gt(0)))
        g = p.reduceRegion(ee.Reducer.sum().repeat(3).group(3, 'chave'), f.geometry(), crs=PROJ['crs'],
                           crsTransform=PROJ['transform'], maxPixels=1e13, tileScale=16)

        def linha(d):
            d = ee.Dictionary(d); s = ee.List(d.get('sum')); k = ee.Number(d.get('chave')).toInt64()
            area, area_v, tc = ee.Number(s.get(0)), ee.Number(s.get(1)), ee.Number(s.get(2))
            bio = k.divide(1000).floor().mod(10).toInt()
            props = {'ano': y, 'uf_cod': cd.toInt(), 'uf_sigla': f.get('SIGLA_UF'),
                     'bioma_cod': bio, 'bioma': BIOMAS.get(bio.format(), 'fora'),
                     'bap': k.divide(100).floor().mod(10).toInt(), 'classe_c11': k.mod(100).toInt(),
                     'area_ha': area.multiply(100).round().divide(100),
                     'area_sem_valor_ha': area.subtract(area_v).multiply(100).round().divide(100),
                     'carbono_tC': tc.multiply(100).round().divide(100),
                     'tC_ha': ee.Algorithms.If(area_v.gt(0), tc.divide(area_v).multiply(1000).round().divide(1000), None)}
            if nivel == 'mun':
                props['municipio'] = k.divide(10000).floor().toInt()
            return ee.Feature(None, props)
        return ee.FeatureCollection(ee.List(g.get('groups')).map(linha))
    return fc.map(por_uf).flatten()


def nome(nivel, y, mem=False):
    return f'estat_ft02_{nivel}_{y}' + ('_mem' if mem else '')


def ft02_memoria():
    """_ft01 + _ft02 em memória a partir da base pública (mesmo grafo das versões kg). Só agb."""
    import integ_02_ft01_gapfill as I2
    import integ_08_ft02_espacial as I8
    return I8.preencher(I2.preencher(ee.Image(BASE))).select('agb_.*').toFloat()


def agora():
    return dt.datetime.now().isoformat(timespec='seconds')


def enviar(anos, niveis, mem=False):
    import mbsa
    from mbsa.errors import NotFound
    assert mem or I1.existe(FT02), f'{FT02} ainda não existe'
    origem = ft02_memoria() if mem else FT02
    sa = mbsa.Client()
    try:
        lote = sa.get_batch(name=LOTE)
    except NotFound:
        lote = sa.batch(LOTE, tags=['ipam', 'carbono', 'estatisticas_ft02'])
    if not I1.existe(DEST.rstrip('/')):
        ee.data.createAsset({'type': 'FOLDER'}, DEST.rstrip('/'))
    os.makedirs(OUT, exist_ok=True)
    novo = not os.path.exists(LOG)
    with open(LOG, 'a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if novo:
            w.writerow(['item', 'task_id', 'lote', 'asset', 'enviado_em'])
        for y in anos:
            for n in niveis:
                item = nome(n, y, mem)
                if I1.existe(DEST + item):
                    print('já existe', item); continue
                cols = ['ano', 'uf_cod', 'uf_sigla'] + (['municipio'] if n == 'mun' else []) + \
                       ['bioma_cod', 'bioma', 'bap', 'classe_c11', 'area_ha', 'area_sem_valor_ha', 'carbono_tC', 'tC_ha']
                fc = tabela(origem, y, n).select(cols).set('origem', 'ft02_memoria (base + ft01 + ft02 em memória)' if mem else FT02)
                task = ee.batch.Export.table.toAsset(collection=fc,
                                                     description=f'WS_IPAM_CARBONO_{item}', assetId=DEST + item)
                tid = sa.submit(task, batch=lote, priority=PRIORIDADE).id
                w.writerow([item, tid, lote.id, DEST + item, agora()]); fh.flush()
                print('ENVIADO', item, tid)


def baixar():
    os.makedirs(OUT, exist_ok=True)
    for n in ('uf', 'mun'):
        for y in ANOS:
            a = DEST + nome(n, y)
            arq = os.path.join(OUT, nome(n, y) + '.csv')
            if os.path.exists(arq) or not I1.existe(a):
                continue
            import urllib.request
            url = ee.FeatureCollection(a).getDownloadURL('csv')
            urllib.request.urlretrieve(url, arq)
            print('baixado', arq)


def teste():
    """DF (53), 2025, sobre a BASE salva: valida colunas e confere a soma contra um reduceRegion direto."""
    y, uf = 2025, 53
    for n in ('uf', 'mun'):
        fs = [f['properties'] for f in tabela(BASE, y, n, [uf]).getInfo()['features']]
        print(f'\n== tabela {n}: {len(fs)} linhas; colunas: {sorted(fs[0])}')
        for p in sorted(fs, key=lambda p: -p['carbono_tC'])[:5]:
            print('  ', {k: p[k] for k in sorted(p)})
        print('   soma: area_ha', round(sum(p['area_ha'] for p in fs)), '| sem valor', round(sum(p['area_sem_valor_ha'] for p in fs)),
              '| tC', round(sum(p['carbono_tC'] for p in fs)))
    g = ee.FeatureCollection(M.UF_ASSET).filter(ee.Filter.eq('CD_UF', str(uf))).geometry()
    ha = ee.Image.pixelArea().divide(1e4)
    c = ee.Image(BASE).select(f'agb_{y}')
    d = ee.Image.cat(ha.rename('ha'), c.multiply(ha).rename('tc')).updateMask(
        M.UF.eq(uf).And(COL11.select(f'classification_{y}').gt(0))).reduceRegion(
        ee.Reducer.sum(), g, crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13).getInfo()
    print('\nconferência direta (DF): tC', round(d['tc']), '| área com valor', round(d['ha']))


if __name__ == '__main__':
    a = sys.argv
    if '--teste' in a:
        teste()
    elif '--enviar' in a:
        anos = [int(x) for x in a[a.index('--anos') + 1:] if x.isdigit()] if '--anos' in a else ANOS
        niv = [a[a.index('--tabelas') + 1]] if '--tabelas' in a else ['uf', 'mun']
        enviar(anos, niv, '--memoria' in a)
    elif '--baixar' in a:
        baixar()
    else:
        print(__doc__)
