"""Levantamento das cenas HLS anômalas por carta (2013–2026), para saber quais cartas v5 já prontas sem o filtro precisam ser refeitas.
Critério igual ao filtro do v5_00 (ANOM_*): > 10% dos pixels válidos da carta com E0 bruto > 20.000 kg MS/ha.
Universo: L30 + S30, nuvem < 80 (cobre os dois fluxos), meses de set a abr (todas as estações), set/2013 a abr/2026.
Tabelas pela conta Wallace (estatística, não imagem), em 10 partes: {PASTA}/levantamento_anom/parte_K.
  --enviar   dispara as 10 tasks (WS_IPAM_herbaceas_v5_levantamento_anom_K)
  --baixar   junta as partes em 03_saidas/33_v5_cenas_anom.csv e cruza com os logs -> 33_v5_cartas_refazer.csv
"""
import os, sys
import ee
import pandas as pd
import v5_00_e0_comum as C

PARTES = 10
DEST = f'{C.PASTA}/levantamento_anom'


def anom_carta(f):
    g = f.geometry()
    carta = f.get('grid_name')

    def col(nome, bandas):
        c = (ee.ImageCollection(nome).filterBounds(g).filterDate('2013-09-01', '2026-05-01')
             .filter(ee.Filter.calendarRange(9, 4, 'month')).filter(ee.Filter.lt('CLOUD_COVERAGE', 80))
             .map(C.e0_cena(bandas, None, g)).filter(ee.Filter.gt('frac_anom', C.ANOM_FRAC)))
        return c.map(lambda i: ee.Feature(g.centroid(1000), {   # toAsset não aceita geometria nula
            'carta': carta, 'cena': i.get('system:index'), 'colecao': nome.split('/')[2],
            'data': ee.Date(i.get('system:time_start')).format('YYYY-MM-dd'), 'frac_anom': i.get('frac_anom'),
            'nuvem': i.get('CLOUD_COVERAGE')}))
    return col('NASA/HLS/HLSL30/v002', C.BANDAS_L30).merge(col('NASA/HLS/HLSS30/v002', C.BANDAS_S30))


def enviar():
    """pela mbsa, no lote WS_IPAM_herbaceas_v5_levantamento (a conta Wallace fica livre para urgências)."""
    import mbsa
    sa = mbsa.Client()
    lote_ = C.lote_mbsa(sa, 'WS_IPAM_herbaceas_v5_levantamento')
    C.cria(DEST, 'FOLDER')
    cartas = C.lista_cartas()
    for k in range(PARTES):
        lote = [c for j, c in enumerate(cartas) if j % PARTES == k]
        fc = C.CARTAS.filter(ee.Filter.inList('grid_name', lote)).map(anom_carta).flatten()
        aid = f'{DEST}/parte_{k}'
        if C.existe(aid):
            print('já existe', aid); continue
        t = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_herbaceas_v5_levantamento_anom_{k}', assetId=aid)
        h = sa.submit(t, batch=lote_); print('enviada (mbsa)', k, len(lote), 'cartas', h.id, flush=True)


def baixar():
    rows = []
    for k in range(PARTES):
        fs = ee.FeatureCollection(f'{DEST}/parte_{k}').getInfo()['features']
        rows += [f['properties'] for f in fs]
    A = pd.DataFrame(rows, columns=['carta', 'cena', 'colecao', 'data', 'frac_anom', 'nuvem'])
    A.to_csv(os.path.join(C.S, '33_v5_cenas_anom.csv'), index=False, encoding='utf-8')
    afet = set(A.carta)
    out = []
    for fl in ['jong_bage', 'jong_cd']:
        L = C.Agendador(fl, None, {}, None).le_log()
        ok = L[L.estado == 'SUCCEEDED']
        for c, g in ok.groupby('carta'):
            if c in afet:
                out.append(dict(fluxo=fl, carta=c, assets=' | '.join(sorted(set(g.asset))),
                                cenas=len(A[A.carta == c]), datas=', '.join(sorted(set(A[A.carta == c].data)))))
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(C.S, '33_v5_cartas_refazer.csv'), index=False, encoding='utf-8')
    print(len(A), 'cenas anômalas em', len(afet), 'cartas')
    print(R.groupby('fluxo').size().to_string() if len(R) else 'nenhuma carta pronta afetada')


if __name__ == '__main__':
    enviar() if '--enviar' in sys.argv else baixar() if '--baixar' in sys.argv else print(__doc__)
