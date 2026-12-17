"""Versões da integração para a plataforma MapBiomas.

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

Uso:  --teste            monta os grafos num recorte a partir de um asset que já existe (a base) e confere a decodificação
      --enviar ORIGEM    envia as 4 imagens inteiras (kg, kg × classe, t, t × classe) e as tabelas de conferência
                         (só depois do _ft02 conferido)
      --relatorio NOME   resumo em Markdown, quando as tabelas estiverem prontas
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
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',  # origem gravada nas propriedades dos mapas já exportados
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
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',  # origem gravada nas propriedades dos mapas já exportados
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados; carbono 0 guarda só a classe'})


def t_classe(origem):
    """round(t C/ha) × 100 + classe Col. 11 do mesmo ano, int32. classe = v % 100; t = v // 100."""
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
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',  # origem gravada nas propriedades dos mapas já exportados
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
        'script': 'mapbiomas-carbono/collection_00/integracao_v1/codigo/integ_16_plataforma_kg.py',  # origem gravada nas propriedades dos mapas já exportados
        'mascara': 'pixels sem valor de carbono no _ft02 ficam mascarados; sem corte (clamp) de valores'})


def enviar(origem, tipo_t='uint16'):
    """Envia as versões inteiras e as tabelas de conferência. Pula o que já existe. Devolve [(item, task_id, asset)]."""
    nome = origem.split('/')[-1]
    out = []
    for suf, img, pir in (('_kg', kg(origem), 'mean'), ('_kg_classe', kg_classe(origem), 'sample'),
                          ('_t_int', t_int(origem, tipo_t), 'mean'), ('_t_classe', t_classe(origem), 'sample')):
        item = nome + suf
        if I1.existe(DEST + item):
            print('já existe', item); continue
        task = ee.batch.Export.image.toAsset(
            image=img, description=f'WS_IPAM_CARBONO_{item}', assetId=DEST + item, region=COL11.geometry(),
            crs=PROJ['crs'], crsTransform=PROJ['transform'], maxPixels=1e13, pyramidingPolicy={'.default': pir})
        task.start()
        out.append((item, task.id, DEST + item))
    if not I1.existe(TAB.rstrip('/')):
        ee.data.createAsset({'type': 'FOLDER'}, TAB.rstrip('/'))
    for suf, fc in (('_maximo_30m', tabela_maximo(origem)), ('_arredondamento_30m', tabela_arredondamento(origem))):
        item = nome + suf
        if I1.existe(TAB + item):
            print('já existe', item); continue
        task = ee.batch.Export.table.toAsset(collection=fc, description=f'WS_IPAM_CARBONO_{item}', assetId=TAB + item)
        task.start()
        out.append((item, task.id, TAB + item))
    return out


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
    elif '--relatorio' in sys.argv:
        print(relatorio(sys.argv[sys.argv.index('--relatorio') + 1], 'uint16'))
