"""Rodada SEM município da tabela preliminar 2013/2025 (pedido do usuário 11/12 ~07h15: "pode enviar sem municípios").
Mesmo grafo e mesmos limites de integ_12 (ee-ipam/ORIGINAIS/IBGE + BAP da equipe Pantanal), com o município zerado na
chave: colunas uf_cod, bioma_cod, bap, classe_c11, fonte_cod. As 4 tabelas com município seguem rodando (não canceladas).
  --exportar   envia 4 tabelas prelim_nac_{versao}_{ano}_sem_municipio pela mbsa, prioridade 98
  --baixar     baixa e escreve numeros_30m_sem_municipio.csv + RESUMO_30m_sem_municipio.md
"""
import argparse, csv, os, sys, urllib.request
import ee
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import importlib.util
spec = importlib.util.spec_from_file_location('i12', os.path.join(AQUI, 'integ_12_preliminar_2013_2025.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
M.MUN = ee.Image(0).toLong()          # sem município: a chave fica com 0 nessa posição
LOG = os.path.join(M.OUT, 'export_log_sem_municipio.csv')
COLS = ['versao', 'ano', 'escala_m', 'chave', 'uf_cod', 'bioma_cod', 'bap', 'classe_c11', 'fonte_cod', 'area_ha', 'carbono_tC',
        'marca', 'uf_fonte', 'bioma_fonte', 'bap_fonte']


def nome(var, y):
    return f'prelim_nac_{var}_{y}_sem_municipio'


def exportar():
    import mbsa
    from mbsa.errors import NotFound
    sa = mbsa.Client()
    try:
        lote = sa.get_batch(name=M.LOTE)
    except NotFound:
        lote = sa.batch(M.LOTE, tags=['ipam', 'carbono', 'preliminar_2013_2025'])
    log = []
    for var in M.VERS:
        for y in M.ANOS:
            n = nome(var, y)
            fc = M.tabela(var, y, 30).map(lambda f: f.set('marca', M.MARCA, 'uf_fonte', M.UF_ASSET, 'bioma_fonte', M.BIO_ASSET,
                                                          'bap_fonte', M.BAP_ASSET + ' (FEATURE_ID 3)')).select(COLS)
            task = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_CARBONO_{n}', assetId=f'{M.DEST}/{n}')
            h = sa.submit(task, batch=lote, priority=98)
            log.append(dict(item=n, task_id=h.id, via='mbsa', lote=lote.id, asset=f'{M.DEST}/{n}', enviado_em=M.agora()))
            print(M.agora(), 'ENVIADA', n, h.id, flush=True)
    M.gravar_csv(log, LOG)


def baixar():
    linhas, falta = [], []
    for var in M.VERS:
        for y in M.ANOS:
            a = f'{M.DEST}/{nome(var, y)}'
            try:
                ee.data.getAsset(a)
            except ee.EEException:
                falta.append(a); continue
            url = ee.FeatureCollection(a).getDownloadURL('csv', ['versao', 'ano', 'escala_m', 'chave', 'area_ha', 'carbono_tC'])
            with urllib.request.urlopen(url) as r:
                for p in csv.DictReader(r.read().decode('utf-8').splitlines()):
                    l = M.linha_de(p); l.pop('municipio'); linhas.append(l)
    if falta:
        print('ainda faltam:', falta)
        if not linhas:
            return False
    # parcial: escreve com o que já exportou (o resumo diz o que falta); o vigia refaz quando chegar o resto
    arq = os.path.join(M.OUT, 'numeros_30m_sem_municipio.csv')
    M.gravar_csv(linhas, arq)
    tit = 'Integração v1: números de 2013 e 2025 a 30 m (sem município)'
    if falta:
        tit += ' — PARCIAL, faltam: ' + ', '.join(a.split('/')[-1] for a in falta)
    M.resumo(arq, tit, os.path.join(M.OUT, 'RESUMO_30m_sem_municipio.md'))
    if falta:
        return False
    print('pronto:', arq); return True


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--exportar', action='store_true')
    ap.add_argument('--baixar', action='store_true')
    a = ap.parse_args()
    if a.exportar:
        exportar()
    if a.baixar:
        baixar()
