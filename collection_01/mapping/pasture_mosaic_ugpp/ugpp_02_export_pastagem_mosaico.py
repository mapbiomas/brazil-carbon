"""Export único: carbono aéreo (t C/ha) de pastagem (15) e mosaico de usos (21)
a partir do uGPP do Global Pasture Watch, fórmula do LAPIG v4, Brasil todo, 2013–2025.

C_aereo = K × uGPP,  K = 0,00495 (anpp_c / uGPP) × 0,35 (tau_ab) = 0,0017325
Máscara por ano: classe 15 ou 21 da Col. 11 (coverage v3) daquele ano, dentro dos biomas IBGE 2026.
Grade: crs/crsTransform da Col. 11. Saída float32, 13 bandas b2013..b2025.
Projeto mapbiomas-brazil.

Uso: python ugpp_02_export_pastagem_mosaico.py [--disparar]
Sem --disparar só monta a imagem e imprime o resumo.
"""
import ee, hashlib, os, sys, datetime

PROJETO = 'mapbiomas-brazil'
ee.Initialize(project=PROJETO)

DEST = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/entregas/pastagem_mosaico_brasil_lapigugpp_v1'
TASK = 'WS_IPAM_CARBONO_pastagem_mosaico_brasil_lapigugpp_v1'
UGPP = 'projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m/'
COL11 = 'projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3'
BIOMAS = 'projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026'
LAPIG = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock'
ANOS = list(range(2013, 2026))
K_ANPP = 0.00495
TAU_AB = 0.35
K = K_ANPP * TAU_AB  # 0.0017325

col11 = ee.Image(COL11)
proj = col11.projection().getInfo()
biomas = ee.Image(0).byte().paint(ee.FeatureCollection(BIOMAS), 1)

bandas = []
for y in ANOS:
    cls = col11.select(f'classification_{y}')
    m = cls.eq(15).Or(cls.eq(21)).And(biomas.eq(1))
    b = ee.Image(UGPP + str(y)).toFloat().multiply(K).updateMask(m).toFloat().rename(f'b{y}')
    bandas.append(b)
img = ee.Image.cat(bandas).toFloat()

with open(os.path.abspath(__file__), 'rb') as fh:
    sha1 = hashlib.sha1(fh.read()).hexdigest()

props = {
    'origem': f'{UGPP[:-1]} (banda gc_m2, gC/m2/ano); fórmula de {LAPIG} v4',
    'responsavel': 'IPAM / MapBiomas Carbono',
    'data_copia': datetime.date.today().isoformat(),
    'script': 'mapbiomas-carbono/collection_00/02_codigo/ugpp_02_export_pastagem_mosaico.py',  # origem gravada nas propriedades dos mapas já exportados
    'sha1': sha1,
    'transformacao': (f'C_aereo = {K:.7f} x uGPP (anpp_c = {K_ANPP} x uGPP; c_stock_aboveground = {TAU_AB} x anpp_c); '
                      'mascara por ano: Col.11 coverage v3 classe 15 ou 21, dentro de limite_biomas_IBGE_2026; '
                      'grade Col.11 (EPSG:4326, crsTransform da colecao), float32'),
    'unidade': 't C/ha',
    'classes': '15,21',
    'versao_ugpp': 'v1-1',
    'referencia_col11': COL11,
    'anos': '2013-2025',
}
img = img.set(props)

if __name__ == '__main__':
    print('bandas:', img.bandNames().getInfo())
    print('tipos:', {b['id']: b['data_type'].get('precision') for b in img.getInfo()['bands']})
    print('crs:', proj['crs'], proj['transform'])
    print('props:', props)
    if '--disparar' in sys.argv:
        try:
            ee.data.getAsset(DEST)
            sys.exit('DESTINO JÁ EXISTE — nada foi exportado.')
        except ee.EEException:
            pass
        task = ee.batch.Export.image.toAsset(
            image=img, description=TASK, assetId=DEST,
            region=col11.geometry(), crs=proj['crs'], crsTransform=proj['transform'],
            maxPixels=1e13, pyramidingPolicy={'.default': 'mean'})
        task.start()
        print('TASK', task.id, task.status())
