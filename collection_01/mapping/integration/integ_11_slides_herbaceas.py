"""Dois slides NOVOS sobre os campos nativos (pedido do usuário, 10/12/2026). Não altera os slides de herbáceas existentes.

1. slide_herb_pontos.png: mapa das medições de campo (base canônica v4, só as que entram), com os grupos de 150 km,
   os ecossistemas campestres (GrassSyn) e o limite dos biomas IBGE 2026; ao lado, em 4 passos, como a equação da
   Jong (Bagé) virou Jong (Carbon Data). Nomes combinados: nunca "equação da Eliana" no slide. Sem detalhes que são só a nossa proposta de calibração (coeficientes, estratos, etc.).
2. slide_herb_metodo_regiao.png: o mapa no meio com três cores (BAP; Mata Atlântica + Pampa; demais biomas) e
   setas dizendo qual método vale onde.
Lê só arquivos locais. Saídas em ../figuras/.
"""
import os, json
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import shape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyBboxPatch, Circle, ConnectionPatch, Patch
from matplotlib.lines import Line2D

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, '..', 'figuras')
H = os.path.normpath(os.path.join(AQUI, '..', '..', 'herbacias_recalibracao', 'herbaceas_eliana_recal'))
CRS = 'EPSG:5880'
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
COR_B = {'Amazônia': '#257de0', 'Cerrado': '#f47230', 'Mata Atlântica': '#00b894', 'Pampa': '#f2a600',
         'Pantanal': '#ee7fac', 'Caatinga': '#8e5cc4'}
plt.rcParams.update({'font.family': 'DejaVu Sans'})


def biomas():
    b = gpd.read_file(os.path.join(H, 'dados_externos', 'biomas_ibge2026_simpl.geojson'))
    b['nome'] = b.get('Bioma', b.get('NM_BIOMA'))
    b = b[~b.nome.str.contains('Costeiro', na=False)].to_crs(CRS)
    b = b.explode(index_parts=False)
    return b[b.area > 2e9].dissolve('nome').reset_index()


def bap():
    v = json.load(open(os.path.join(FIG, '_dados', 'brasil_vetores.json'), encoding='utf-8'))
    geoms = [shape(f['geometry']) for f in v['bap']['features']]
    return gpd.GeoDataFrame(geometry=geoms, crs='EPSG:4326').to_crs(CRS).dissolve()


def titulo(fig, t, s):
    fig.text(0.02, 0.955, t, fontsize=26, fontweight='bold', color='#212529', va='center')
    fig.text(0.02, 0.91, s, fontsize=14, color='#495057', va='center')


# ------------------------------------------------------------------ slide 1

def slide_pontos():
    u = pd.read_csv(os.path.join(H, '01_dados', 'restrito', '28_base_canonica_unidades.csv'))
    u = u[u.entra]
    # medições = linhas da base de pontos (sítio × data de coleta); unidades = sítio × ano × mês (só para o grupo)
    med = pd.read_csv(os.path.join(H, '01_dados', 'restrito', '28_base_canonica_pontos.csv'))
    med = med[med.entra == True]
    sit = u.groupby(['g150', 'sitio_id']).agg(lat=('lat', 'first'), lon=('lon', 'first'),
                                              bioma=('bioma', 'first')).reset_index()
    sit['n'] = sit.sitio_id.map(med.groupby('sitio_id').size()).fillna(0).astype(int)
    assert sit.n.sum() == len(med), (sit.n.sum(), len(med))
    pts = gpd.GeoDataFrame(sit, geometry=gpd.points_from_xy(sit.lon, sit.lat), crs='EPSG:4326').to_crs(CRS)
    manchas = pts.assign(geometry=pts.buffer(150_000)).dissolve('g150').reset_index()
    bio = biomas()
    gs = gpd.read_file(os.path.join(H, 'dados_externos', 'gsyn_simplificado_002.gpkg')).to_crs(CRS)

    fig = plt.figure(figsize=(20, 11.25), facecolor='white')
    titulo(fig, 'Medições de campo e o ajuste da equação dos campos nativos',
           f'{len(med)} medições de biomassa de {med.fonte.nunique()} trabalhos, em {med.sitio_id.nunique()} sítios, '
           f'para testar e ajustar a equação.')
    ax = fig.add_axes([0.0, 0.12, 0.58, 0.76])
    bio.plot(ax=ax, color='#f8f9fa', edgecolor='none')
    gs.plot(ax=ax, color='#8fae7a', edgecolor='none', alpha=0.5, zorder=1)
    bio.boundary.plot(ax=ax, color='#495057', linewidth=0.9, zorder=2)
    manchas.plot(ax=ax, facecolor='#adb5bd', alpha=0.18, edgecolor='none', zorder=3)
    manchas.boundary.plot(ax=ax, color='#868e96', linewidth=1.0, ls=(0, (3, 2)), zorder=3)
    for b in BIOMAS:
        p = pts[pts.bioma == b]
        if len(p):
            p.plot(ax=ax, color=COR_B[b], markersize=(25 + 60 * np.sqrt(p.n)).values, edgecolor='white', linewidth=0.9,
                   zorder=5)
    desl = {'Pampa': (-650_000, -120_000), 'Pantanal': (-200_000, -150_000), 'Amazônia': (0, 250_000)}
    for _, r in bio.iterrows():
        p = r.geometry.representative_point()
        dx, dy = desl.get(r.nome, (0, 0))
        ax.text(p.x + dx, p.y + dy, r.nome, color='#343a40', fontsize=12, ha='center', va='center', style='italic',
                zorder=6, path_effects=[pe.withStroke(linewidth=3, foreground='white')])
    ax.set_axis_off()
    h = [Line2D([], [], marker='o', ls='', color='#495057', markeredgecolor='white', markersize=9,
                label='sítio com medição (tamanho = nº de medições)'),
         Patch(facecolor='#adb5bd', alpha=0.4, edgecolor='#868e96', ls='--',
               label='grupo: sítios a menos de 150 km uns dos outros'),
         Patch(facecolor='#8fae7a', alpha=0.5, label='ecossistemas campestres (GrassSyn)'),
         Line2D([], [], color='#495057', lw=0.9, label='limite dos biomas (IBGE 2026)')]
    fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.03, 0.015), ncol=2, frameon=False, fontsize=11.5,
               columnspacing=2.5)

    # versão só com o mapa + legenda (o deck monta título e passos como texto editável)
    fm = plt.figure(figsize=(10, 10.5), facecolor='white')
    am = fm.add_axes([0.0, 0.06, 1.0, 0.94])
    bio.plot(ax=am, color='#f8f9fa', edgecolor='none')
    gs.plot(ax=am, color='#8fae7a', edgecolor='none', alpha=0.5, zorder=1)
    bio.boundary.plot(ax=am, color='#495057', linewidth=0.9, zorder=2)
    manchas.plot(ax=am, facecolor='#adb5bd', alpha=0.18, edgecolor='none', zorder=3)
    manchas.boundary.plot(ax=am, color='#868e96', linewidth=1.0, ls=(0, (3, 2)), zorder=3)
    for b in BIOMAS:
        p = pts[pts.bioma == b]
        if len(p):
            p.plot(ax=am, color=COR_B[b], markersize=(25 + 60 * np.sqrt(p.n)).values, edgecolor='white', linewidth=0.9,
                   zorder=5)
    for _, r in bio.iterrows():
        p = r.geometry.representative_point()
        dx, dy = desl.get(r.nome, (0, 0))
        am.text(p.x + dx, p.y + dy, r.nome, color='#343a40', fontsize=12, ha='center', va='center', style='italic',
                zorder=6, path_effects=[pe.withStroke(linewidth=3, foreground='white')])
    am.set_axis_off()
    fm.legend(handles=h, loc='lower left', bbox_to_anchor=(0.01, 0.0), ncol=2, frameon=False, fontsize=10.5,
              columnspacing=1.5)
    arq_m = os.path.join(FIG, 'slide_herb_pontos_mapa.png')
    fm.savefig(arq_m, dpi=200, facecolor='white', bbox_inches='tight', pad_inches=0.1)
    print('salvo', arq_m)

    # 4 passos
    ax2 = fig.add_axes([0.6, 0.06, 0.38, 0.8])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis('off')
    ax2.text(0.0, 0.975, 'Como ajustamos a equação', fontsize=19, fontweight='bold', color='#212529', va='top')
    passos = [
        ('Imagens de satélite', 'Landsat e Sentinel-2, só na estação\nde crescimento de cada bioma', '#1c7ed6'),
        ('Jong (Bagé)', 'biomassa a partir do vermelho e do\ninfravermelho, calibrada em Bagé (RS)', '#e8590c'),
        ('Comparação com o campo', 'as medições mostram onde a equação\nerra para cima ou para baixo', '#495057'),
        ('Jong (Carbon Data)', 'o nível é corrigido em cada bioma;\ncarbono = 47% da biomassa', '#2b8a3e'),
    ]
    for i, (a, b, c) in enumerate(passos):
        y = 0.8 - i * 0.205
        ax2.add_patch(FancyBboxPatch((0.0, y - 0.075), 1.0, 0.15, boxstyle='round,pad=0,rounding_size=0.02',
                                     facecolor='#f8f9fa', edgecolor='#dee2e6'))
        ax2.add_patch(Circle((0.075, y), 0.045, color=c))
        ax2.text(0.075, y, str(i + 1), color='white', fontsize=17, fontweight='bold', ha='center', va='center')
        ax2.text(0.16, y + 0.03, a, fontsize=15, fontweight='bold', color=c, va='center')
        ax2.text(0.16, y - 0.025, b, fontsize=11.5, color='#495057', va='center', linespacing=1.3)
        if i < len(passos) - 1:
            ax2.annotate('', xy=(0.075, y - 0.13), xytext=(0.075, y - 0.08),
                         arrowprops=dict(arrowstyle='-|>', color='#adb5bd', lw=2))
    ax2.text(0.0, 0.0, 'O teste de cada versão separa os grupos: a equação é sempre avaliada\n'
             'em sítios que ela não viu no ajuste.', fontsize=11, color='#868e96', va='bottom', linespacing=1.3)
    fig.text(0.985, 0.018, 'MapBiomas Carbono · campos nativos', fontsize=8.5, color='#adb5bd', ha='right')
    arq = os.path.join(FIG, 'slide_herb_pontos.png')
    fig.savefig(arq, dpi=150, facecolor='white')
    print('salvo', arq)


# ------------------------------------------------------------------ slide 2

REG = {
    'recal': ('#2b8a3e', 'Amazônia, Cerrado e Caatinga', 'Jong (Carbon Data)'),
    'bage': ('#e8590c', 'Mata Atlântica e Pampa', 'Jong (Bagé)'),
    'bap': ('#1c7ed6', 'Pantanal e seu planalto\n(Bacia do Alto Paraguai)', 'Mapa feito pelo grupo\ndo Pantanal'),
}


CLASSES_NATIVAS = [(12, 'Formação campestre'), (11, 'Campo alagado e área pantanosa'),
                   (77, 'Formação herbáceo-arbustiva'), (29, 'Afloramento rochoso'), (50, 'Restinga herbácea'),
                   (7, 'Savana alagada'), (84, 'Marisma')]
GRADE_N = (-74.1, 5.4, 0.01, 3920, 3940)    # x0, y1, passo (°), linhas, colunas


def regioes_4326():
    bio = biomas().to_crs('EPSG:4326')
    bp = bap().to_crs('EPSG:4326').geometry.iloc[0].buffer(0)
    from shapely.geometry import Polygon, MultiPolygon

    def limpar(g, area_min=0.3):
        """Fecha as costuras entre biomas vizinhos e tira buracos e ilhas pequenos (área em graus²)."""
        g = g.buffer(0.03).buffer(-0.03)
        partes = g.geoms if hasattr(g, 'geoms') else [g]
        out = [Polygon(p.exterior, [i for i in p.interiors if Polygon(i).area >= area_min])
               for p in partes if p.area >= area_min]
        return MultiPolygon(out) if len(out) > 1 else out[0]

    u = lambda nomes: bio[bio.nome.isin(nomes)].geometry.buffer(0).unary_union
    brasil = limpar(bio.geometry.buffer(0).unary_union)
    return bio, {'recal': limpar(u(['Amazônia', 'Cerrado', 'Caatinga', 'Pantanal']).difference(bp)),
                 'bage': limpar(u(['Mata Atlântica', 'Pampa']).difference(bp)),
                 'bap': limpar(bp.intersection(brasil))}


def raster_nativas(refazer=False):
    """Código da região (1 recal, 2 bage, 3 BAP) nos pixels das classes nativas (união 2013–2025, Col. 11),
    grade de 0,01°. Só leitura (computePixels); nada é salvo no GEE."""
    arq = os.path.join(FIG, '_dados', 'nativas_regiao_001.npy')
    if os.path.exists(arq) and not refazer:
        return np.load(arq)
    import ee
    ee.Initialize(project='mapbiomas-brazil')
    import integ_01_beta_v1_0 as I1
    cls = [c for c, _ in CLASSES_NATIVAS]
    nat = ee.ImageCollection([I1.COL11.select(f'classification_{y}').remap(cls, [1] * len(cls), 0)
                              for y in range(2013, 2026)]).max().eq(1)
    biom = ee.FeatureCollection(I1.AUX + 'biomas_ibge_2026')
    bap_i = ee.Image(0).paint(ee.FeatureCollection(I1.AUX + 'bap_pantanal_planalto')
                              .filter(ee.Filter.eq('FEATURE_ID', 3)), 1).eq(1)
    dentro = ee.Image(0).paint(biom, 1).eq(1)
    mapsul = ee.Image(0).paint(biom.filter(ee.Filter.inList('NM_BIOMA', ['Mata Atlântica', 'Pampa'])), 1).eq(1)
    reg = ee.Image(1).where(mapsul, 2).where(bap_i, 3).updateMask(nat.And(dentro)).unmask(0).toByte().rename('r')
    x0, y1, s, h, w = GRADE_N
    partes, n = [], 4
    for i in range(n):
        a = ee.data.computePixels({'expression': reg, 'fileFormat': 'NUMPY_NDARRAY',
                                   'grid': {'dimensions': {'width': w, 'height': h // n}, 'crsCode': 'EPSG:4326',
                                            'affineTransform': {'scaleX': s, 'shearX': 0, 'translateX': x0, 'shearY': 0,
                                                                'scaleY': -s, 'translateY': y1 - i * (h // n) * s}}})
        partes.append(a['r'].astype('uint8'))
        print('faixa', i + 1, 'de', n)
    a = np.concatenate(partes, axis=0)
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    np.save(arq, a)
    return a


def mapa_metodo(ax, rotulos=True):
    """Desenha o mapa (EPSG:4326): tom claro por região, pixels nativos na cor forte, contorno das 3 regiões."""
    bio, reg = regioes_4326()
    r = raster_nativas()
    x0, y1, s, h, w = GRADE_N
    ext = [x0, x0 + w * s, y1 - h * s, y1]
    for k, g in reg.items():
        gpd.GeoSeries([g], crs='EPSG:4326').plot(ax=ax, color=REG[k][0], alpha=0.10, edgecolor='none', zorder=1)
    rgba = np.zeros(r.shape + (4,))
    for cod, k in ((1, 'recal'), (2, 'bage'), (3, 'bap')):
        rgba[r == cod] = matplotlib.colors.to_rgba(REG[k][0])
    ax.imshow(rgba, extent=ext, interpolation='nearest', zorder=2)
    bio.boundary.plot(ax=ax, color='#adb5bd', linewidth=0.5, zorder=3)
    for k, g in reg.items():
        gpd.GeoSeries([g], crs='EPSG:4326').boundary.plot(ax=ax, color='#212529', linewidth=2.0, zorder=4)
    if rotulos:
        pos = {'Amazônia': (-63, -5), 'Cerrado': (-47.5, -13), 'Caatinga': (-40.5, -8), 'Mata Atlântica': (-44, -20.5),
               'Pampa': (-54, -30.5)}
        for nome, (x, y) in pos.items():
            ax.text(x, y, nome, color='#212529', fontsize=12, ha='center', va='center', style='italic', zorder=6,
                    path_effects=[pe.withStroke(linewidth=3, foreground='white')])
    ax.set_xlim(-74.2, -34.5)
    ax.set_ylim(-34.0, 5.5)
    ax.set_aspect(1 / np.cos(np.radians(14)))
    ax.set_axis_off()


def slide_metodo():
    # 1) só o mapa, sem texto (no deck, rótulos, caixas e setas são editáveis)
    fm = plt.figure(figsize=(10, 10), facecolor='white')
    mapa_metodo(fm.add_axes([0, 0, 1, 1]), rotulos=False)
    arq_m = os.path.join(FIG, 'slide_herb_metodo_regiao_mapa.png')
    fm.savefig(arq_m, dpi=200, facecolor='white', bbox_inches='tight', pad_inches=0.05)
    print('salvo', arq_m)

    # 2) prévia do slide inteiro (referência de layout para o deck)
    fig = plt.figure(figsize=(20, 11.25), facecolor='white')
    titulo(fig, 'Qual método de campos nativos vale em cada região',
           'Cada cor é um método; o mapa mostra onde estão as classes de campos nativos.')
    ax = fig.add_axes([0.28, 0.03, 0.44, 0.85])
    mapa_metodo(ax)
    alvo = {'recal': (-60.0, -8.5), 'bage': (-50.5, -25.5), 'bap': (-56.5, -18.0)}
    pos = {'recal': (0.02, 0.6), 'bap': (0.02, 0.22), 'bage': (0.735, 0.22)}
    for k, (x, y) in pos.items():
        cor, onde, como = REG[k]
        axb = fig.add_axes([x, y, 0.245, 0.18])
        axb.set_xlim(0, 1)
        axb.set_ylim(0, 1)
        axb.axis('off')
        axb.add_patch(FancyBboxPatch((0.0, 0.0), 1, 1, boxstyle='round,pad=0,rounding_size=0.06', facecolor='white',
                                     edgecolor=cor, lw=3))
        axb.add_patch(FancyBboxPatch((0.0, 0.0), 0.05, 1, boxstyle='round,pad=0,rounding_size=0.02', facecolor=cor,
                                     edgecolor='none'))
        axb.text(0.1, 0.72, onde, fontsize=13, color='#495057', va='center', linespacing=1.2)
        axb.text(0.1, 0.3, como, fontsize=16, fontweight='bold', color=cor, va='center', linespacing=1.2)
        lado = (1.0, 0.5) if x < 0.3 else (0.0, 0.5)
        fig.add_artist(ConnectionPatch(xyA=lado, coordsA=axb.transAxes, xyB=alvo[k], coordsB=ax.transData,
                                       arrowstyle='-|>', mutation_scale=24, color=cor, lw=2.5, zorder=50,
                                       connectionstyle='arc3,rad=0.15' if x < 0.3 else 'arc3,rad=-0.15'))
    # classes que o mapa preenche (canto superior direito, antes vazio)
    axc = fig.add_axes([0.735, 0.47, 0.245, 0.4])
    axc.set_xlim(0, 1)
    axc.set_ylim(0, 1)
    axc.axis('off')
    axc.text(0.0, 0.97, 'Classes que este mapa preenche', fontsize=15, fontweight='bold', color='#212529', va='top')
    axc.text(0.0, 0.86, 'MapBiomas Coleção 11', fontsize=11, color='#868e96', va='top')
    for i, (c, nome) in enumerate(CLASSES_NATIVAS):
        yy = 0.74 - i * 0.1
        axc.add_patch(FancyBboxPatch((0.0, yy - 0.035), 0.1, 0.07, boxstyle='round,pad=0,rounding_size=0.015',
                                     facecolor='#e9ecef', edgecolor='none'))
        axc.text(0.05, yy, str(c), fontsize=12, fontweight='bold', color='#343a40', ha='center', va='center')
        axc.text(0.14, yy, nome, fontsize=12.5, color='#343a40', va='center')
    fig.text(0.5, 0.02, 'linhas pretas: as três regiões · linhas cinza: limite dos biomas (IBGE 2026)', fontsize=10,
             color='#868e96', ha='center')
    arq = os.path.join(FIG, 'slide_herb_metodo_regiao.png')
    fig.savefig(arq, dpi=150, facecolor='white')
    print('salvo', arq)


if __name__ == '__main__':
    slide_pontos()
    slide_metodo()
