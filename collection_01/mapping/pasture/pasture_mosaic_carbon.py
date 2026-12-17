"""Aboveground biomass carbon of pasture (class 15) and mosaic of uses (class 21), t C/ha, 2013 to 2025, 30 m.

  class 15   LAPIG v5, band c_stock_aboveground * 0.01. Pixels that LAPIG v5 leaves empty take the converted uGPP.
  class 21   uGPP of Global Pasture Watch v1-1, converted with the LAPIG v5 formula. LAPIG v5 has no value in this class.

Classes: MapBiomas Collection 11, year by year. Pixels with no LAPIG v5 and no uGPP stay empty here; the gap filters of
the national map fill them later (../integration/collection1_export/step3_filters.py).

In the published national map, these values apply outside the Pantanal biome only. Inside it, classes 15 and 21 come from the maps of
the Pantanal team (../integration/collection1_export/step6_pantanal.py).

This file works on its own. Set PROJECT, and OUTPUT if you want to export.

  python pasture_mosaic_carbon.py --check     compares with the published national map; exports nothing
  python pasture_mosaic_carbon.py --export    starts one export to OUTPUT (float32, bands b2013 ... b2025)
"""
import sys
import ee

PROJECT = 'mapbiomas-brazil'                                             # Earth Engine project used to run the code
OUTPUT = 'projects/YOUR-PROJECT/assets/pasture_mosaic_carbon_tha'        # used only by --export
ee.Initialize(project=PROJECT)

YEARS = list(range(2013, 2026))
PASTURE, MOSAIC = 15, 21

COVERAGE = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
LAPIG_V5 = 'projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock/{}-5'
UGPP = 'projects/global-pasture-watch/assets/ggpp-30m/v1-1/ugpp_m/{}'    # gC/m2/year
FINAL_ASSETS = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/'
BIOMES = ee.FeatureCollection(FINAL_ASSETS + 'auxiliares/biomas_ibge_2026')
NATIONAL_MAP = FINAL_ASSETS + 'mapbiomas_brazil_collection1_aboveground_biomass_carbon'

# uGPP to aboveground carbon stock, with the parameters of LAPIG v5
G_M2_TO_T_HA = 0.01
LIGHT_USE_EFFICIENCY = 0.50
CARBON_TO_DRY_MATTER = 2.30
DRY_MATTER_TO_CARBON = 0.43
TAU_ABOVEGROUND = 0.25                                                   # years that the aboveground part stays standing under grazing
UGPP_TO_CARBON = G_M2_TO_T_HA * LIGHT_USE_EFFICIENCY * CARBON_TO_DRY_MATTER * DRY_MATTER_TO_CARBON * TAU_ABOVEGROUND   # 0.00123625


def carbon(year):
    """(t C/ha, source code) of one year. Source: 31 = LAPIG v5, 30 = converted uGPP."""
    cover = COVERAGE.select(f'classification_{year}')
    domain = cover.eq(PASTURE).Or(cover.eq(MOSAIC)).And(ee.Image(0).paint(BIOMES, 1).eq(1))
    lapig = ee.Image(LAPIG_V5.format(year)).select('c_stock_aboveground').toFloat().multiply(0.01)
    ugpp = ee.Image(UGPP.format(year)).toFloat().multiply(UGPP_TO_CARBON)
    value = lapig.unmask(ugpp, False).updateMask(domain).toFloat()
    source = ee.Image(30).where(lapig.mask(), 31).updateMask(value.mask()).toInt16()
    return value.rename(f'b{year}'), source.rename(f'source_{year}')


def export():
    grid = COVERAGE.projection().getInfo()
    image = ee.Image.cat([carbon(y)[0] for y in YEARS]).set({'unit': 't C/ha', 'years': '2013-2025', 'classes': '15, 21'})
    ee.batch.Export.image.toAsset(
        image=image, description='pasture_mosaic_carbon_tha', assetId=OUTPUT, region=COVERAGE.geometry(),
        crs=grid['crs'], crsTransform=grid['transform'], maxPixels=1e13, pyramidingPolicy={'.default': 'mean'}).start()
    print('started', OUTPUT)


WINDOWS = {   # center of windows of 0.1 degree, outside the Pantanal biome
    'Cerrado': (-50, -15), 'Caatinga': (-39, -9), 'Mata Atlântica': (-47, -22), 'Pampa': (-54, -30), 'Amazônia': (-48.35, -6.15)}


def check():
    """Every 30 m pixel of the windows that the national map takes from LAPIG v5 (31) or from the converted uGPP (30)."""
    grid = COVERAGE.projection().getInfo()
    published = ee.Image(NATIONAL_MAP + '_v1')
    codes = ee.Image(NATIONAL_MAP + '_source_v1')
    for name, (x, y0) in WINDOWS.items():
        region = ee.Geometry.Rectangle([x - .05, y0 - .05, x + .05, y0 + .05], None, False)
        for year in (2013, 2020, 2025):
            value, source = carbon(year)
            cover = COVERAGE.select(f'classification_{year}')
            original = codes.select(f'aboveground_biomass_carbon_source_{year}').unmask(0)
            direct = original.eq(30).Or(original.eq(31))
            error = value.unmask(-1).subtract(published.select(f'aboveground_biomass_carbon_{year}').unmask(-1)).abs()
            r = ee.Image.cat(
                direct.And(cover.eq(PASTURE)).rename('pasture'), direct.And(cover.eq(MOSAIC)).rename('mosaic'),
                direct.And(error.gt(0.002)).rename('carbon_differs'), direct.And(source.unmask(0).neq(original)).rename('source_differs'),
            ).reduceRegion(ee.Reducer.sum().unweighted(), region, crs=grid['crs'], crsTransform=grid['transform'], maxPixels=1e9, tileScale=4).getInfo()
            print(f'{name:15s} {year}', {k: int(r[k]) for k in ('pasture', 'mosaic', 'carbon_differs', 'source_differs')}, flush=True)


if __name__ == '__main__':
    if '--export' in sys.argv:
        export()
    elif '--check' in sys.argv:
        check()
    else:
        print(__doc__)
