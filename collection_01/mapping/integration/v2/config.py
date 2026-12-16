"""Addresses, classes and source codes shared by every step."""
import ee

PROJECT = 'mapbiomas-brazil'                                  # Earth Engine project used to run the code
WORK = 'projects/YOUR-PROJECT/assets/carbon_collection1/'     # existing folder that receives everything the steps export
ee.Initialize(project=PROJECT)

YEARS = list(range(2013, 2026))
NAME = 'mapbiomas_brazil_collection1_aboveground_biomass_carbon'
BAND = 'aboveground_biomass_carbon'

# ---- inputs. Maps are (asset, band pattern), all in t C/ha unless noted
MAPPING = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
DELIVERIES = MAPPING + 'public_final_assets/entregas/'
PRE_INTEGRATION = MAPPING + 'public_final_assets/entregas_pre_integracao/'
PUBLISHED = MAPPING + 'public_final_assets/' + NAME            # + suffix + '_v1': the official maps

COVERAGE = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
BIOMES = ee.FeatureCollection(MAPPING + 'public_final_assets/auxiliares/biomas_ibge_2026')
UPPER_PARAGUAY = ee.FeatureCollection(MAPPING + 'public_final_assets/auxiliares/bap_pantanal_planalto') \
    .filter(ee.Filter.eq('FEATURE_ID', 3))                    # Pantanal + surrounding plateau
SHEETS = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/cartas')   # 558 sheets, 1:250,000

FOREST = {   # biome: (asset, band, source code)
    'Amazônia': (PRE_INTEGRATION + 'amazonia_carbono_eba_sdarv_v1_interp', 'carbono_{}', 1),
    'Cerrado': (PRE_INTEGRATION + 'cerrado_carbono_ifn_sdarv_v1', 'carbono_{}', 2),
    'Caatinga': (DELIVERIES + 'florestal_caatinga_gt_v1', 'b{}', 3),
    'Mata Atlântica': (MAPPING + 'COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono', 'agb_carbon_{}', 4),
    'Pampa': (MAPPING + 'COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono', 'agb_carbon_{}', 5),
}
HERBACEOUS = {   # source code: (collection of sheets, biomes). Sheets in <collection>_f replace the same sheet in <collection>
    20: (MAPPING + 'HERBACEAS/BRASIL_v5/jong_cd', ['Amazônia', 'Cerrado', 'Caatinga']),   # Jong recalibrado
    21: (MAPPING + 'HERBACEAS/BRASIL_v5/jong_bage', ['Mata Atlântica', 'Pampa']),         # Jong original
}
PARAGUAY_FOREST = MAPPING + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1'          # agb_carbon_{year}
PARAGUAY_HERBACEOUS = MAPPING + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1'       # agb_carbon_{year}
AGRICULTURE = DELIVERIES + 'agricultura_brasil_embrapa_v2'                                # b{year}
LAPIG_V5 = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock/{}-5'
UGPP = 'projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m/{}'                     # gC/m2/year

# ---- Collection 11 classes
GROUPS = {
    1: [3, 4, 5, 6, 49],                              # forest
    2: [7, 11, 12, 29, 50, 77, 84],                   # native herbaceous
    3: [15, 21],                                      # pasture, mosaic of uses
    4: [9, 20, 35, 39, 40, 41, 46, 47, 48, 62],       # agriculture
    5: [23, 24, 25, 30, 31, 32, 33, 75, 91],          # no vegetation: carbon = 0
}
VEGETATED = GROUPS[1] + GROUPS[2] + GROUPS[3] + GROUPS[4]

# ---- source codes not given above
SRC_PARAGUAY, SRC_UGPP, SRC_LAPIG, SRC_AGRICULTURE, SRC_ZERO = 10, 30, 31, 40, 90

# ---- official 30 m grid (Collection 11): EPSG:4326, 0.00026949458523585647 degrees
GRID = COVERAGE.projection().getInfo()
CRS, TRANSFORM = GRID['crs'], GRID['transform']

# ---- intermediate products, written by the steps
UGPP_CARBON = WORK + 'ugpp_aboveground_carbon_tha'            # step 1
BASE = WORK + 'integration_base'                              # step 2, t C/ha
FT01 = WORK + 'integration_ft01'                              # step 3, t C/ha
FT02 = WORK + 'integration_ft02'                              # step 3, kg C/ha, one image per map sheet
MEANS_1KM = WORK + 'integration_ft03_means_1km'               # step 3, t C/ha, one image per year
FILL_1KM = WORK + 'integration_ft03_fill_1km'                 # step 3, kg C/ha, one image per year
FT03 = WORK + 'integration_ft03'                              # step 3, kg C/ha, one image per map sheet
FINAL = WORK + NAME                                           # step 4, + suffix + '_v1'


def is_class(year, classes):
    """1 where the Collection 11 class of the year is in the list, 0 elsewhere."""
    return COVERAGE.select(f'classification_{year}').remap(classes, [1] * len(classes), 0).eq(1)


def export(image, asset, pyramid, region=None, transform=None):
    """Start one export to asset. pyramid: one policy, or {band: policy}."""
    policy = pyramid if isinstance(pyramid, dict) else {'.default': pyramid}
    task = ee.batch.Export.image.toAsset(
        image=image, description=asset.split('assets/')[-1].replace('/', '_')[-100:], assetId=asset,
        region=region or COVERAGE.geometry(), crs=CRS, crsTransform=transform or TRANSFORM, maxPixels=1e13, pyramidingPolicy=policy)
    task.start()
    print('started', asset)


def create_collection(asset):
    if ee.data.getInfo(asset) is None:
        ee.data.createAsset({'type': 'IMAGE_COLLECTION'}, asset)
