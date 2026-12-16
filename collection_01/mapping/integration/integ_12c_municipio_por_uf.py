"""Tabela por município 2013/2025 DIVIDIDA POR UF (a nacional excedeu o tempo de cálculo do Earth Engine).
Mesmo grafo e mesma chave de integ_12 (município·10⁸ + UF·10⁶ + bioma·10⁵ + BAP·10⁴ + classe·10² + fonte), mas uma task por
UF: região = limite da UF (bounds) e pixels mascarados para a UF. 27 tabelas prelim_nac_mun_{versao}_{ano}_uf{CD_UF}.
  --exportar VERSAO ANO     envia as 27 pela mbsa, prioridade 98 (pula as que já existem)
  --baixar                  junta as UFs prontas de cada versão × ano (e a nacional, se existir) em numeros_30m.csv
"""
import argparse, csv, os, sys, urllib.request
import ee
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_12_preliminar_2013_2025 as M

LOG = os.path.join(M.OUT, 'export_log_mun_por_uf.csv')
UFS = sorted(M.SIGLA)


def nome(var, y, uf):
    return f'prelim_nac_mun_{var}_{y}_uf{uf}'


def tabela_uf(var, y, uf):
    agb, fon = M.camada(var, y)
    classe = M.I1.COL11.select(f'classification_{y}')
    ha = ee.Image.pixelArea().divide(1e4)
    chave = M.MUN.multiply(M.E8).add(M.UF.multiply(M.E6)).add(M.BIO.multiply(M.E5)).add(M.BAP.multiply(M.E4)) \
        .add(classe.unmask(0).toLong().multiply(100)).add(fon.unmask(0).toLong()) \
        .rename('chave').updateMask(classe.gt(0).And(M.BIO.gt(0)).And(M.UF.eq(uf)))
    reg = M.UF_FC.filter(ee.Filter.eq('CD_UF', str(uf))).geometry().bounds()
    r = ee.Image.cat([ha.rename('ha'), agb.unmask(0).multiply(ha).rename('tc'), chave]).reduceRegion(
        ee.Reducer.sum().repeat(2).group(2, 'chave'), reg, 30, maxPixels=1e13, tileScale=16)

    def f(d):
        d = ee.Dictionary(d); s = ee.List(d.get('sum')); k = ee.Number(d.get('chave')).toInt64()
        return ee.Feature(ee.Geometry.Point([-52, -15]), {
            'versao': var, 'ano': y, 'escala_m': 30, 'chave': k, 'uf_tarefa': uf,
            'municipio': k.divide(M.E8).floor().toInt(), 'uf_cod': k.divide(M.E6).floor().mod(100).toInt(),
            'bioma_cod': k.divide(M.E5).floor().mod(10).toInt(), 'bap': k.divide(M.E4).floor().mod(10).toInt(),
            'classe_c11': k.divide(100).floor().mod(100).toInt(), 'fonte_cod': k.mod(100).toInt(),
            'area_ha': ee.Number(s.get(0)).round().toInt64(), 'carbono_tC': ee.Number(s.get(1)).round().toInt64(),
            'marca': M.MARCA})
    return ee.FeatureCollection(ee.List(r.get('groups')).map(f))


def existe(a):
    try:
        ee.data.getAsset(a); return True
    except ee.EEException:
        return False


def exportar(var, y):
    import mbsa
    sa = mbsa.Client(); lote = sa.get_batch(name=M.LOTE)
    log = list(csv.DictReader(open(LOG, encoding='utf-8'))) if os.path.exists(LOG) else []
    for uf in UFS:
        n = nome(var, y, uf)
        if existe(f'{M.DEST}/{n}'):
            continue
        task = ee.batch.Export.table.toAsset(collection=tabela_uf(var, y, uf), description=f'WS_IPAM_CARBONO_{n}',
                                             assetId=f'{M.DEST}/{n}')
        h = sa.submit(task, batch=lote, priority=98)
        log.append(dict(item=n, task_id=h.id, via='mbsa', lote=lote.id, asset=f'{M.DEST}/{n}', enviado_em=M.agora()))
        print(M.agora(), 'ENVIADA', n, h.id, flush=True)
        M.gravar_csv(log, LOG)


def ler(a):
    url = ee.FeatureCollection(a).getDownloadURL('csv', ['versao', 'ano', 'escala_m', 'chave', 'area_ha', 'carbono_tC'])
    with urllib.request.urlopen(url) as r:
        return [M.linha_de(p) for p in csv.DictReader(r.read().decode('utf-8').splitlines())]


def baixar():
    """Por versão × ano: a nacional se existir; senão as 27 UFs (só se todas estiverem prontas)."""
    linhas, falta = [], []
    for var in M.VERS:
        for y in M.ANOS:
            nac = f'{M.DEST}/prelim_nac_mun_{var}_{y}'
            if existe(nac):
                linhas += ler(nac); continue
            partes = [f'{M.DEST}/{nome(var, y, uf)}' for uf in UFS]
            ok = [p for p in partes if existe(p)]
            if ok and len(ok) == len(partes):
                for p in partes:
                    linhas += ler(p)
            else:
                falta.append(f'{var} {y}: {len(ok)}/27 UFs' if ok else f'{var} {y}: nacional rodando')
    if linhas:
        M.gravar_csv(linhas, os.path.join(M.OUT, 'numeros_30m.csv'))
    print('faltam:', falta) if falta else print('pronto')
    return not falta


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--exportar', nargs=2, metavar=('VERSAO', 'ANO'))
    ap.add_argument('--baixar', action='store_true')
    a = ap.parse_args()
    if a.exportar:
        exportar(a.exportar[0], int(a.exportar[1]))
    if a.baixar:
        baixar()
