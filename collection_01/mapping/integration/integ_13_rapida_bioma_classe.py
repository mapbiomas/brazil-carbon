"""Tabelas rápidas 2013 × 2025 por bioma × classe × fonte, com os FILTROS EM MEMÓRIA (pedido do usuário 11/12 ~07h40,
para os "grandes números" da reunião). PRELIMINAR: filtros calculados em memória, montado com os nacionais v5.

6 tabelas = 2 versões (principal = beta_v1_0, alt_jongcd) × 3 etapas:
  base = integ_01.montar (nacionais v5, agricultura v2)
  ft01 = integ_02.preencher(base)        (temporal: usa a série 2013–2025 inteira no grafo)
  ft02 = integ_08.preencher(ft01)        (espacial, sobre o _ft01 em memória)
Só 2013 e 2025 entram na redução. Bioma: ee-ipam/ORIGINAIS/IBGE/limite_biomas_IBGE_2026; classe: Col. 11 (a mesma da
integração). fonte_cod = código da fonte + 100 × preenchido (0 = sem valor).
  --exportar [--conta ITENS]   envia (conta Wallace para os itens dados, o resto pela mbsa, prioridade 98)
  --baixar                     baixa e escreve rapida_bioma_classe.csv + RESUMO_rapida_bioma_classe.md
"""
import argparse, csv, os, sys, urllib.request
import ee
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_12_preliminar_2013_2025 as M     # nacionais v5, agricultura v2, BIO (ee-ipam), DEST, LOTE
import integ_02_ft01_gapfill as I2
import integ_08_ft02_espacial as I8
I1 = M.I1

MARCA = 'preliminar: filtros calculados em memória (sem esperar os assets), montado com os nacionais v5'
ETAPAS = ['base', 'ft01', 'ft02']
NOME_VER = {'principal': 'beta_v1_0', 'alt_jongcd': 'alt_jongcd'}
LOG = os.path.join(M.OUT, 'export_log_rapida.csv')
OUT_CSV = os.path.join(M.OUT, 'rapida_bioma_classe.csv')
OUT_MD = os.path.join(M.OUT, 'RESUMO_rapida_bioma_classe.md')


def nome(var, etapa):
    return f'prelim_rapida_bioma_classe_{NOME_VER[var]}_{etapa}'


def imagem(var, etapa):
    img = I1.montar(False, M.VERS[var])
    if etapa in ('ft01', 'ft02'):
        img = I2.preencher(img)
    if etapa == 'ft02':
        img = I8.preencher(img)
    return img


def tabela(var, etapa):
    img = imagem(var, etapa)
    ha = ee.Image.pixelArea().divide(1e4)
    fcs = []
    for y in M.ANOS:
        classe = I1.COL11.select(f'classification_{y}')
        agb = img.select(f'agb_{y}').toFloat()
        fon = img.select(f'fonte_{y}').unmask(0).toInt()
        chave = M.BIO.toInt().multiply(1000000).add(classe.unmask(0).multiply(1000)).add(fon) \
            .rename('chave').updateMask(classe.gt(0).And(M.BIO.gt(0)))
        r = ee.Image.cat([ha.rename('ha'), agb.unmask(0).multiply(ha).rename('tc'), chave]).reduceRegion(
            ee.Reducer.sum().repeat(2).group(2, 'chave'), M.REG, 30, maxPixels=1e13, tileScale=16)

        def f(d, y=y):
            d = ee.Dictionary(d); s = ee.List(d.get('sum')); k = ee.Number(d.get('chave')).toInt()
            return ee.Feature(ee.Geometry.Point([-52, -15]), {
                'versao': var, 'etapa': etapa, 'ano': y, 'chave': k,
                'bioma_cod': k.divide(1000000).floor().toInt(), 'classe_c11': k.divide(1000).floor().mod(1000).toInt(),
                'fonte_cod': k.mod(1000).toInt(),
                'area_ha': ee.Number(s.get(0)).round().toInt64(), 'carbono_tC': ee.Number(s.get(1)).round().toInt64(),
                'marca': MARCA, 'bioma_fonte': M.BIO_ASSET})
        fcs.append(ee.FeatureCollection(ee.List(r.get('groups')).map(f)))
    return fcs[0].merge(fcs[1])


def exportar(na_conta):
    import mbsa
    from mbsa.errors import NotFound
    sa = mbsa.Client()
    try:
        lote = sa.get_batch(name=M.LOTE)
    except NotFound:
        lote = sa.batch(M.LOTE, tags=['ipam', 'carbono', 'preliminar_2013_2025'])
    log = []
    ordem = [(v, e) for e in ('ft02', 'ft01', 'base') for v in ('principal', 'alt_jongcd')]   # números finais primeiro
    for var, etapa in ordem:
        n = nome(var, etapa)
        task = ee.batch.Export.table.toAsset(collection=tabela(var, etapa), description=f'WS_IPAM_CARBONO_{n}',
                                             assetId=f'{M.DEST}/{n}')
        if n in na_conta:
            task.start(); tid, via, lid = task.id, 'conta', ''
        else:
            h = sa.submit(task, batch=lote, priority=98); tid, via, lid = h.id, 'mbsa', lote.id
        log.append(dict(item=n, task_id=tid, via=via, lote=lid, asset=f'{M.DEST}/{n}', enviado_em=M.agora()))
        print(M.agora(), 'ENVIADA', n, tid, via, flush=True)
    M.gravar_csv(log, LOG)


def baixar():
    linhas, falta = [], []
    for var in M.VERS:
        for etapa in ETAPAS:
            a = f'{M.DEST}/{nome(var, etapa)}'
            try:
                ee.data.getAsset(a)
            except ee.EEException:
                falta.append(a); continue
            url = ee.FeatureCollection(a).getDownloadURL('csv', ['versao', 'etapa', 'ano', 'chave', 'area_ha', 'carbono_tC'])
            with urllib.request.urlopen(url) as r:
                for p in csv.DictReader(r.read().decode('utf-8').splitlines()):
                    k = int(p['chave']); b, cl, fo = k // 1000000, (k // 1000) % 1000, k % 1000
                    linhas.append(dict(versao=p['versao'], etapa=p['etapa'], ano=int(p['ano']), bioma=M.BIOMAS.get(b, '?'),
                                       classe_c11=cl, grupo=M.GRUPO.get(cl, 'outra'), fonte_cod=fo % 100, preenchido=fo // 100,
                                       fonte=M.FONTES.get(fo % 100, str(fo % 100)),
                                       area_ha=int(p['area_ha']), carbono_tC=int(p['carbono_tC'])))
    if linhas:
        M.gravar_csv(linhas, OUT_CSV)
        resumo(falta)
    print('ainda faltam:', falta) if falta else print('pronto:', OUT_CSV)
    return not falta


def resumo(falta):
    import pandas as pd
    T = pd.read_csv(OUT_CSV)
    m = ['# Integração v1: grandes números 2013 × 2025 por versão e etapa', '',
         f'**{MARCA.capitalize()}.** 30 m; bioma IBGE 2026 (ee-ipam); classe Col. 11. Gt C = bilhões de t C (valores cheios em t C no CSV).', '']
    if falta:
        m += ['Ainda faltam: ' + ', '.join(f'`{a.split("/")[-1]}`' for a in falta), '']
    for (v, e), q in T.groupby(['versao', 'etapa'], sort=False):
        p = q.pivot_table(index='bioma', columns='ano', values='carbono_tC', aggfunc='sum').div(1e9)
        a = q.pivot_table(index='bioma', columns='ano', values='area_ha', aggfunc='sum')
        sv = q[q.fonte_cod == 0].pivot_table(index='bioma', columns='ano', values='area_ha', aggfunc='sum').reindex(p.index).fillna(0).div(1e6)
        p.loc['Brasil'] = p.sum(); a.loc['Brasil'] = a.sum(); sv.loc['Brasil'] = sv.sum()
        m += [f'## {NOME_VER[v]} · {e}', '',
              '| Bioma | 2013 Gt C | 2025 Gt C | Δ Gt C | Δ % | média 2013 t C/ha | média 2025 t C/ha | sem valor 2013 Mha | sem valor 2025 Mha |',
              '|---|---|---|---|---|---|---|---|---|']
        for b in list(p.index):
            x13, x25 = p.loc[b].get(2013, 0), p.loc[b].get(2025, 0)
            m.append(f'| {"**Brasil**" if b == "Brasil" else b} | {x13:.3f} | {x25:.3f} | {x25 - x13:+.3f} | '
                     f'{(x25 / x13 - 1) * 100 if x13 else 0:+.1f}% | {x13 * 1e9 / a.loc[b][2013]:.2f} | {x25 * 1e9 / a.loc[b][2025]:.2f} | '
                     f'{sv.loc[b].get(2013, 0):.2f} | {sv.loc[b].get(2025, 0):.2f} |'.replace('.', ','))
        m.append('')
    tot = T.groupby(['versao', 'etapa', 'ano']).carbono_tC.sum().div(1e9).unstack('ano')
    m += ['## Brasil: todas as combinações', '', '| Versão | Etapa | 2013 Gt C | 2025 Gt C | Δ Gt C |', '|---|---|---|---|---|']
    for (v, e), r in tot.iterrows():
        m.append(f'| {NOME_VER[v]} | {e} | {r.get(2013, 0):.3f} | {r.get(2025, 0):.3f} | {r.get(2025, 0) - r.get(2013, 0):+.3f} |'.replace('.', ','))
    open(OUT_MD, 'w', encoding='utf-8').write('\n'.join(m) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--exportar', action='store_true')
    ap.add_argument('--conta', nargs='*', default=[])
    ap.add_argument('--baixar', action='store_true')
    ap.add_argument('--teste', action='store_true')
    a = ap.parse_args()
    if a.teste:      # só monta o grafo e confere as bandas das 3 etapas (sem redução)
        for e in ETAPAS:
            print(e, imagem('principal', e).select(['agb_2013', 'agb_2025', 'fonte_2013', 'fonte_2025']).bandNames().getInfo())
        print('tamanho do grafo ft02 (bytes):', len(ee.serializer.toJSON(tabela('principal', 'ft02'))))
    if a.exportar:
        exportar(set(a.conta))
    if a.baixar:
        baixar()
