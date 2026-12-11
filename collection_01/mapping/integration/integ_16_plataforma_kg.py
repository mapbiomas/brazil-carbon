"""Versões da integração para a plataforma MapBiomas (pedido do usuário 11/12/2026 ~11h55).

A partir do asset final salvo `carbono_agb_integrado_beta_v1_0_ft02` (float32, t C/ha):

  1. `..._ft02_kg`        agb_{y} = round(t C/ha × 1000)                       int32, kg C/ha
  2. `..._ft02_kg_classe` agb_{y} = kg × 100 + classe Col. 11 do mesmo ano      int32
                           decodificar: classe = v % 100 ; kg = v // 100

- Pixel sem carbono (máscara do _ft02) continua mascarado; carbono 0 → só a classe (0·100 + classe).
- Mesma grade (projeção da Col. 11), mesma pasta `public_final_assets/integrado/`, bandas agb_2013..agb_2025.
- int16 não cabe (32 767 kg = 32,8 t C/ha; a média da Amazônia é 84,7 t C/ha). int32 cabe até 21 474 t C/ha no
  kg_classe (2^31 / 100 000); o toInt32 do GEE satura (não dá a volta) se algo passar disso.
- Pirâmide: kg → 'mean'; kg_classe → 'sample' (média de valores codificados não tem sentido).
- Conferência do máximo REAL (sem pirâmide): uma tabela exportada em 30 m com, por ano, o máximo de t C/ha do _ft02,
  o máximo da classe onde há carbono, e a contagem de pixels acima do limite do int32 (deve ser 0).
- Envio pela mbsa, lote WS_IPAM_CARBONO_integracao_v1, prioridade 99, sem _rm automática.

Uso:  --teste            monta os grafos num recorte a partir de um asset que já existe (a base) e confere a decodificação
      --enviar ORIGEM    envia os 2 exports e a tabela de máximo (o vigia chama só depois do _ft02 conferido)
"""
import os
import sys

import ee

ee.Initialize(project='mapbiomas-brazil')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_01_beta_v1_0 as I1  # noqa: E402

DEST = I1.R + 'public_final_assets/integrado/'
TAB = I1.R + 'public_final_assets/_trabalho/conferencia_integracao/'
LOTE = 'WS_IPAM_CARBONO_integracao_v1'
PRIORIDADE = 100   # usuário 11/12 ~12h25
TABELAS = False   # usuário 11/12 ~12h15: só imagens; tabelas de máximo/arredondamento só quando ele mandar
ANOS = I1.ANOS
COL11 = I1.COL11
PROJ = COL11.projection().getInfo()
LIM_KG_CLASSE = 21474  # t C/ha: acima disso kg × 100 + classe passa de 2^31


def kg(origem):
    o = ee.Image(origem)
    b = [o.select(f'agb_{y}').multiply(1000).round().toInt32().rename(f'agb_{y}') for y in ANOS]
    return ee.Image.cat(b).set({
        'unidade': 'kg C/ha (inteiro)', 'tipo': 'int32', 'formula': 'round(t C/ha × 1000)',
        'decodificar': 't C/ha = v / 1000', 'origem': origem if isinstance(origem, str) else 'ee.Image',
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados'})


def kg_classe(origem):
    o = ee.Image(origem)
    b = []
    for y in ANOS:
        c = o.select(f'agb_{y}')
        cls = COL11.select(f'classification_{y}').unmask(0).toInt32()
        v = c.multiply(1000).round().toInt32().multiply(100).add(cls).updateMask(c.mask())
        b.append(v.toInt32().rename(f'agb_{y}'))
    return ee.Image.cat(b).set({
        'unidade': 'kg C/ha × 100 + classe de cobertura (Coleção 11, mesmo ano)', 'tipo': 'int32',
        'formula': 'round(t C/ha × 1000) × 100 + classification_{ano}',
        'decodificar': 'classe = v % 100 ; kg C/ha = v // 100 ; t C/ha = (v // 100) / 1000',
        'classes': 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',
        'origem': origem if isinstance(origem, str) else 'ee.Image',
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados; carbono 0 guarda só a classe'})


def t_classe(origem):
    """round(t C/ha) × 100 + classe Col. 11 do mesmo ano, int32 (usuário 11/12 ~12h55). classe = v % 100; t = v // 100."""
    o = ee.Image(origem)
    b = []
    for y in ANOS:
        c = o.select(f'agb_{y}')
        cls = COL11.select(f'classification_{y}').unmask(0).toInt32()
        b.append(c.round().toInt32().multiply(100).add(cls).updateMask(c.mask()).toInt32().rename(f'agb_{y}'))
    return ee.Image.cat(b).set({
        'unidade': 't C/ha (inteiro) × 100 + classe de cobertura (Coleção 11, mesmo ano)', 'tipo': 'int32',
        'formula': 'round(t C/ha) × 100 + classification_{ano}',
        'decodificar': 'classe = v % 100 ; t C/ha = v // 100',
        'classes': 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3',
        'origem': origem if isinstance(origem, str) else 'ee.Image',
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados; carbono 0 guarda só a classe; sem corte'})


def tabela_maximo(origem):
    o = ee.Image(origem)
    fs = []
    for y in ANOS:
        c = o.select(f'agb_{y}')
        cls = COL11.select(f'classification_{y}').updateMask(c.mask())
        mx =ee.Image.cat(c.rename('agb_max'), cls.rename('classe_max')).reduceRegion(
            ee.Reducer.max(), COL11.geometry(), crs=PROJ['crs'], crsTransform=PROJ['transform'],
            maxPixels=1e13, tileScale=16)
        n = ee.Image.cat(c.gt(LIM_KG_CLASSE).selfMask().rename('n_acima'),
                         c.round().gt(255).selfMask().rename('n_acima_255')).reduceRegion(
            ee.Reducer.count(), COL11.geometry(), crs=PROJ['crs'], crsTransform=PROJ['transform'],
            maxPixels=1e13, tileScale=16)
        fs.append(ee.Feature(None, mx.combine(n).set('ano', y)))
    return ee.FeatureCollection(fs)


ANOS_ARRED = [2013, 2025]


def tabela_arredondamento(origem):
    """Soma por bioma (IBGE 2026, ordem do integ_12: 1 Amz, 2 Caa, 3 Cer, 4 MA, 5 Pam, 6 Pan) × grupo (integ_02):
    área, t C da versão float e t C da versão inteira em t (round(t C/ha) × ha), em 30 m na grade nativa."""
    import integ_02_ft01_gapfill as I2
    import integ_12_preliminar_2013_2025 as M
    o = ee.Image(origem)
    ha = ee.Image.pixelArea().divide(1e4)
    fs = []
    for y in ANOS_ARRED:
        c = o.select(f'agb_{y}')
        chave = M.BIO.multiply(10).add(I2.grupo(y).toLong()).rename('chave').updateMask(c.mask())
        pilha = ee.Image.cat(ha.updateMask(c.mask()), c.multiply(ha), c.round().multiply(ha), chave)
        d = pilha.reduceRegion(ee.Reducer.sum().repeat(3).group(3, 'chave'), COL11.geometry(), crs=PROJ['crs'],
                               crsTransform=PROJ['transform'], maxPixels=1e13, tileScale=16)
        gr = ee.List(d.get('groups')).map(lambda g: ee.Feature(None, {
            'ano': y, 'chave': ee.Dictionary(g).get('chave'),
            'area_ha': ee.List(ee.Dictionary(g).get('sum')).get(0),
            'tC_float': ee.List(ee.Dictionary(g).get('sum')).get(1),
            'tC_int': ee.List(ee.Dictionary(g).get('sum')).get(2)}))
        fs.append(ee.FeatureCollection(gr))
    return ee.FeatureCollection(fs).flatten()


def t_int(origem, tipo):
    """t C/ha arredondado, sem corte: tipo 'uint8' só se o máximo arredondado couber (≤ 255); senão 'uint16'."""
    o = ee.Image(origem)
    conv = {'uint8': lambda i: i.toUint8(), 'uint16': lambda i: i.toUint16()}[tipo]
    b = [conv(o.select(f'agb_{y}').round()).rename(f'agb_{y}') for y in ANOS]
    return ee.Image.cat(b).set({
        'unidade': 't C/ha (inteiro, arredondado)', 'tipo': tipo, 'formula': 'round(t C/ha)',
        'decodificar': 't C/ha = v', 'origem': origem,
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados; sem corte (clamp) de valores'})


def _lote(sa):
    from mbsa.errors import NotFound
    try:
        return sa.get_batch(name=LOTE)
    except NotFound:
        return sa.batch(LOTE, tags=['ipam', 'carbono', 'integracao_v1'])


def enviar(origem):
    """Envia os 2 exports e a tabela do máximo. Devolve [(item, task_id, lote_id, asset)]."""
    import mbsa
    sa = mbsa.Client()
    lote = _lote(sa)
    nome = origem.split('/')[-1]
    out = []
    for suf, img, pir in (('_kg', kg(origem), 'mean'), ('_kg_classe', kg_classe(origem), 'sample')):
        item = nome + suf
        if I1.existe(DEST + item):
            out.append((item, '', '', DEST + item)); continue
        task = ee.batch.Export.image.toAsset(
            image=img, description=f'WS_IPAM_CARBONO_{item}', assetId=DEST + item, region=COL11.geometry(),
            crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13, pyramidingPolicy={'.default': pir})
        out.append((item, sa.submit(task, batch=lote, priority=PRIORIDADE).id, lote.id, DEST + item))
    if not I1.existe(TAB.rstrip('/')):
        ee.data.createAsset({'type': 'FOLDER'}, TAB.rstrip('/'))     # OK do usuário (11/12 ~12h05)
    for suf, fc in (('_maximo_30m', tabela_maximo(origem)), ('_arredondamento_30m', tabela_arredondamento(origem))):
        item = nome + suf
        if not I1.existe(TAB + item):
            task = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_CARBONO_{item}',
                                                 assetId=TAB + item)
            out.append((item, sa.submit(task, batch=lote, priority=PRIORIDADE).id, lote.id, TAB + item))
    return out


def enviar_t_int(origem, tipo):
    import mbsa
    sa = mbsa.Client()
    lote = _lote(sa)
    item = origem.split('/')[-1] + '_t_int'
    task = ee.batch.Export.image.toAsset(
        image=t_int(origem, tipo), description=f'WS_IPAM_CARBONO_{item}', assetId=DEST + item,
        region=COL11.geometry(), crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13,
        pyramidingPolicy={'.default': 'mean'})
    return item, sa.submit(task, batch=lote, priority=PRIORIDADE).id, lote.id, DEST + item


def ler_maximo(nome):
    fs = ee.FeatureCollection(TAB + nome + '_maximo_30m').getInfo()['features']
    return sorted((f['properties'] for f in fs), key=lambda p: p['ano'])


def relatorio(nome, tipo_t):
    """Markdown com o máximo real, o tipo escolhido para o _t_int e a diferença do arredondamento em t."""
    import pandas as pd
    import integ_12_preliminar_2013_2025 as M
    import integ_02_ft01_gapfill as I2
    mx = ler_maximo(nome)
    ar = pd.DataFrame([f['properties'] for f in ee.FeatureCollection(TAB + nome + '_arredondamento_30m')
                       .getInfo()['features']])
    ar['bioma'] = (ar.chave // 10).map(M.BIOMAS).fillna('fora')
    gn = {1: 'floresta', 2: 'herbácea', 3: 'pastagem', 4: 'agricultura', 5: 'zero'}
    ar['grupo'] = (ar.chave % 10).map(gn).fillna('outros')
    os.makedirs(os.path.join(AQUI, '..', 'figuras', 'plataforma'), exist_ok=True)
    ar.to_csv(os.path.join(AQUI, '..', 'figuras', 'plataforma', 'arredondamento_t_int.csv'), index=False)
    m = [f'# Versões para a plataforma: conferência de {nome}', '',
         '## Máximo real (30 m, grade nativa, sem pirâmide)', '',
         '| Ano | máx t C/ha | maior classe com carbono | px > 21 474 t C/ha | px com round(t) > 255 |', '|---|---|---|---|---|']
    for p in mx:
        m.append(f"| {p['ano']} | {p.get('agb_max', 0):.2f} | {p.get('classe_max')} | {p.get('n_acima', 0)} | "
                 f"{p.get('n_acima_255', 0)} |".replace('.', ','))
    m += ['', f'Tipo do `_t_int`: **{tipo_t}**' + ('' if tipo_t == 'uint8' else ' (o máximo arredondado passa de 255; sem corte)'), '',
          '## Quanto muda arredondar para t C/ha inteiro', '',
          'Total = Σ t C/ha × ha. Versão inteira = Σ round(t C/ha) × ha. Gt C = bilhões de t C.', '']
    for nivel, cols in (('Brasil e bioma', ['bioma']), ('Grupo', ['grupo']), ('Bioma × grupo', ['bioma', 'grupo'])):
        g = ar.groupby(cols + ['ano'])[['area_ha', 'tC_float', 'tC_int']].sum().reset_index()
        if nivel == 'Brasil e bioma':
            b = ar.groupby('ano')[['area_ha', 'tC_float', 'tC_int']].sum().reset_index(); b['bioma'] = 'Brasil'
            g = pd.concat([g, b])
        m += [f'### {nivel}', '', '| ' + ' | '.join(cols) + ' | Ano | float Gt C | inteira Gt C | Δ t C | Δ % | média float t C/ha |',
              '|' + '---|' * (len(cols) + 6)]
        for _, r in g.iterrows():
            d = r.tC_int - r.tC_float
            m.append('| ' + ' | '.join(str(r[c]) for c in cols) + f' | {r.ano} | {r.tC_float / 1e9:.4f} | {r.tC_int / 1e9:.4f} | '
                     f'{d:+,.0f} | {d / r.tC_float * 100 if r.tC_float else 0:+.2f}% | {r.tC_float / r.area_ha:.2f} |'
                     .replace(',', ' ').replace('.', ','))
        m.append('')
    arq = os.path.join(AQUI, '..', 'figuras', 'plataforma', 'RESUMO_plataforma.md')
    open(arq, 'w', encoding='utf-8').write('\n'.join(m))
    return arq


def plataforma(nome, linhas, log):
    """Passo do vigia (integ_07) depois do _ft02 conferido. Usa o log do integ_03. Devolve 'andando', 'fim' ou 'falhou'."""
    import integ_03_exportar_encadeado as X
    ft2 = nome + '_ft02'
    c = X.registro(linhas, ft2 + '#conferido')
    if c is None or c['estado'] != 'OK':
        return 'falhou' if c is not None else 'andando'
    itens = [ft2 + s for s in (('_kg', '_kg_classe', '_maximo_30m', '_arredondamento_30m') if TABELAS else ('_kg', '_kg_classe'))]
    if X.registro(linhas, itens[0]) is None:
        for item, tid, lid, asset in enviar(DEST + ft2):
            linhas.append(dict(item=item, task_id=tid, via='mbsa', lote=lid, estado='QUEUED' if tid else 'SUCCEEDED',
                               asset=asset, enviado_em=X.agora(), atualizado_em=X.agora(),
                               erro='' if tid else 'asset já existia; não reenviado'))
            log('PLATAFORMA enviado', item, tid)
        X.gravar_log(linhas)
        return 'andando'
    res = acompanhar_pares(nome, linhas, log)
    regs = [X.registro(linhas, i) for i in itens] + [X.registro(linhas, ft2 + '_t_classe'), X.registro(linhas, ft2 + '_t_int')]
    for r in regs:
        if r is not None and r['item'] in res and res[r['item']] == 'SUCCEEDED':
            r['estado'] = 'SUCCEEDED'
    X.gravar_log(linhas)
    if any(res.get(i) == 'falhou' for i in itens + [ft2 + '_t_int', ft2 + '_t_classe']):
        log('PLATAFORMA parou:', [(r['item'], r['estado'], r.get('erro')) for r in regs if r is not None])
        return 'falhou'
    mx = X.registro(linhas, ft2 + '_maximo_30m')
    if TABELAS and mx['estado'] == 'SUCCEEDED' and regs[-1] is None:
        top = max(round(p.get('agb_max') or 0) for p in ler_maximo(ft2))
        n255 = sum(p.get('n_acima_255', 0) for p in ler_maximo(ft2))
        tipo = 'uint8' if top <= 255 else 'uint16'
        item, tid, lid, asset = enviar_t_int(DEST + ft2, tipo)
        linhas.append(dict(item=item, task_id=tid, via='mbsa', lote=lid, estado='QUEUED', asset=asset,
                           enviado_em=X.agora(), atualizado_em=X.agora(),
                           erro=f'tipo {tipo}; máx arredondado {top}; px > 255 (soma dos anos) {n255}'))
        X.gravar_log(linhas)
        log('PLATAFORMA enviado', item, tid, tipo, 'máx', top, 'px>255', n255)
        return 'andando'
    if not all(r is not None and r['estado'] == 'SUCCEEDED' for r in regs):
        return 'andando'
    if X.registro(linhas, ft2 + '#plataforma') is None:
        ok, erros, _ = conferir(DEST + ft2 + '_kg', DEST + ft2 + '_kg_classe', TAB + ft2 + '_maximo_30m' if TABELAS else None)
        tipo = regs[-1]['erro'].split(';')[0].replace('tipo ', '')
        bt = ee.Image(DEST + ft2 + '_t_int').getInfo()['bands']
        if len(bt) != len(ANOS):
            erros.append(f'_t_int com {len(bt)} bandas')
        arq = relatorio(ft2, tipo) if TABELAS else 'sem tabelas (só imagens)'
        linhas.append(dict(item=ft2 + '#plataforma', estado='OK' if not erros else 'FALHOU', asset=DEST + ft2,
                           atualizado_em=X.agora(), erro='; '.join(erros) + f' | relatório {arq}'))
        X.gravar_log(linhas)
        log('PLATAFORMA conferência:', 'OK' if not erros else erros, '| relatório', arq)
    return 'fim'


def conferir(asset_kg, asset_kgc, tabela):
    """Depois de exportar: tipos int32, 13 bandas, máximo real (tabela) cabe, classe < 100, decodificação bate."""
    erros = []
    for a in (asset_kg, asset_kgc):
        info = ee.Image(a).getInfo()
        bs = {b['id']: b['data_type'] for b in info['bands']}
        if sorted(bs) != sorted(f'agb_{y}' for y in ANOS):
            erros.append(f'{a}: bandas {sorted(bs)}')
        for b, t in bs.items():
            if t.get('precision') != 'int' or t.get('max', 0) > 2 ** 31 - 1 or t.get('min', 0) < -2 ** 31:
                erros.append(f'{a} {b}: tipo {t}')
    linhas = ee.FeatureCollection(tabela).getInfo()['features'] if tabela else []
    for f in linhas:
        p = f['properties']
        if (p.get('agb_max') or 0) > LIM_KG_CLASSE:
            erros.append(f"{p['ano']}: máximo {p['agb_max']:.0f} t C/ha não cabe no kg_classe")
        if (p.get('classe_max') or 0) > 99:
            erros.append(f"{p['ano']}: classe {p['classe_max']} > 99")
    # decodificação em amostra 30 m: kg_classe // 100 == kg e % 100 == classe
    pts = ee.FeatureCollection.randomPoints(COL11.geometry(), 3000, 7)
    a = ee.Image.cat(ee.Image(asset_kg).select('agb_2025').rename('kg'),
                     ee.Image(asset_kgc).select('agb_2025').rename('kc'),
                     COL11.select('classification_2025').rename('cl')).sampleRegions(pts, scale=30).getInfo()['features']
    ruins = [x['properties'] for x in a if 'kc' in x['properties'] and
             (x['properties']['kc'] // 100 != x['properties'].get('kg') or x['properties']['kc'] % 100 != x['properties']['cl'])]
    if ruins:
        erros.append(f'decodificação falhou em {len(ruins)} de {len(a)} pontos: {ruins[:3]}')
    return not erros, erros, linhas


def teste():
    """Recorte pequeno a partir da base salva: confere tipos, máscara e decodificação, sem exportar nada."""
    base = DEST + 'carbono_agb_integrado_beta_v1_0'
    reg = ee.Geometry.Rectangle([-55.2, -12.2, -54.8, -11.8])   # Cerrado/Amazônia, MT
    k, kc = kg(base), kg_classe(base)
    print('tipos kg:', {b['id']: b['data_type']['precision'] for b in k.getInfo()['bands'][:2]},
          '| kg_classe:', {b['id']: b['data_type']['precision'] for b in kc.getInfo()['bands'][:2]})
    pil = ee.Image.cat(ee.Image(base).select('agb_2025').rename('t'), k.select('agb_2025').rename('kg'),
                       kc.select('agb_2025').rename('kc'), COL11.select('classification_2025').rename('cl'))
    am = pil.sample(reg, scale=30, projection=PROJ['crs'], numPixels=4000, seed=1, dropNulls=False).getInfo()['features']
    n = ok = so_mask = zero = 0
    for f in am:
        p = f['properties']
        n += 1
        if p.get('t') is None:
            so_mask += (p.get('kg') is None and p.get('kc') is None)
            continue
        zero += p['t'] == 0
        ok += (p['kg'] == round(p['t'] * 1000) and p['kc'] // 100 == p['kg'] and p['kc'] % 100 == p['cl'])
    sem = sum(1 for f in am if f['properties'].get('t') is None)
    print(f'amostra {n}: com carbono {n - sem} (decodifica certo {ok}; carbono 0 {zero}); sem carbono {sem} '
          f'(continuam mascarados {so_mask})')
    print('exemplos:', [(f['properties'].get('t'), f['properties'].get('kg'), f['properties'].get('kc'),
                         f['properties'].get('cl')) for f in am[:6]])


if __name__ == '__main__':
    if '--teste' in sys.argv:
        teste()
    elif '--enviar' in sys.argv:
        for x in enviar(sys.argv[sys.argv.index('--enviar') + 1]):
            print('ENVIADO', *x)


# Assets públicos (pedido do usuário relayado pela orquestradora 11/12 ~12h05). Só a principal; nunca _alt_jongcd nem
# _trabalho/. Desligado até o OK do usuário nesta sessão: tornar público é publicar.
PUBLICAR = True    # OK do usuário nesta sessão, 11/12 ~12h30
PUBLICOS = ['', '_ft01', '_ft02', '_ft02_kg', '_ft02_kg_classe', '_ft02_t_int', '_ft02_t_classe']


def publicar(nome, linhas, log):
    import integ_03_exportar_encadeado as X
    if not PUBLICAR:
        return
    mudou = False
    for s in PUBLICOS:
        a = DEST + nome + s
        if 'alt_jongcd' in a or '_trabalho' in a or X.registro(linhas, nome + s + '#publico') or not X.existe(a):
            continue
        ee.data.setAssetAcl(a, {'all_users_can_read': True})
        linhas.append(dict(item=nome + s + '#publico', estado='OK', asset=a, atualizado_em=X.agora(),
                           erro='all_users_can_read = True'))
        log('PÚBLICO', a); mudou = True
    if mudou:
        X.gravar_log(linhas)


def acompanhar_pares(nome, linhas, log):
    """Todo ciclo (não só depois do _ft02 conferido): resolve os pares mbsa × conta (_rm) do _ft02 e das 3 versões,
    para cancelar cedo a via que perdeu. Regra de sempre do integ_03.acompanhar (vale a primeira; apaga a que terminou
    depois; renomeia a _rm vencedora)."""
    import integ_03_exportar_encadeado as X
    ft2 = nome + '_ft02'
    out = {}
    for item in (ft2, ft2 + '_kg', ft2 + '_kg_classe', ft2 + '_t_int', ft2 + '_t_classe'):
        if X.registro(linhas, item) is None:
            continue
        try:
            out[item] = X.acompanhar('jong_bage', 'plataforma', item, None, linhas)
        except Exception as e:  # noqa: BLE001
            log('erro ao acompanhar par', item, e)
    return out


def cancela_fila_do_par(nome, linhas, log):
    """Usuário 11/12 ~12h45: num par mbsa × conta (_rm), assim que um começar a RODAR, cancela o outro se ainda estiver
    na fila (QUEUED/READY), para não gastar CPU em dobro. Se os dois já rodam, vale a regra de sempre (o primeiro a
    terminar). Só ids registrados no log (prefixo WS_IPAM_CARBONO_)."""
    import integ_03_exportar_encadeado as X
    ft2 = nome + '_ft02'
    for item in (nome + '_ft01', ft2, ft2 + '_kg', ft2 + '_kg_classe', ft2 + '_t_int', ft2 + '_t_classe'):
        r, rr = X.registro(linhas, item), X.registro(linhas, item + '_rm')
        if r is None or rr is None or r['estado'] in X.FINAIS or rr['estado'] in X.FINAIS:
            continue
        try:
            X.atualizar_estado(r, item); X.atualizar_estado(rr, item + '_rm')
            # na mbsa, DISPATCHED = já entregue a uma conta do pool para rodar: conta como RUNNING
            roda = lambda x: x['estado'] in ('RUNNING', 'DISPATCHED')  # noqa: E731
            if (roda(r) and rr['estado'] == 'QUEUED') or (roda(rr) and r['estado'] == 'QUEUED'):
                fila = r if r['estado'] == 'QUEUED' else rr
                X.cancelar(fila)
                fila['estado'], fila['atualizado_em'] = 'CANCELLED', X.agora()
                fila['erro'] = 'cancelada na fila: a outra via começou a rodar'
                log('PAR', item, ': cancelada na fila', fila['item'], fila['via'], fila['task_id'])
        except Exception as e:  # noqa: BLE001
            log('erro ao checar par', item, e)
    X.gravar_log(linhas)
