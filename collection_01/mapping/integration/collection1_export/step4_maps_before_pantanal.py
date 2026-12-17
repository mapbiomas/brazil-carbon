"""Step 4. The ten maps of the whole country, before the Pantanal step. One band per year, on the Collection 11 grid.

LAPIG v5 is laid over the filtered map, in classes 15 and 21, with source code 31. The converted uGPP of step 1 is laid with it at
full precision, because FT02 and FT03 store rounded kg.

Run: python step4_maps_before_pantanal.py     exports BEFORE_PANTANAL + suffix + '_before_pantanal'
"""
import ee
from config import *
from step1_pasture import lapig_v5

LIMITS = [0, 0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]   # t C/ha; the upper limit belongs to the range


def final_year(filtered, ugpp, year):
    """(carbon in t C/ha, source). filtered: result of FT03; ugpp: converted uGPP of the year."""
    lapig = lapig_v5(year)
    carbon = lapig.unmask(ugpp, False).unmask(filtered.select(f'agb_{year}').divide(1000), False).toFloat()
    source = filtered.select(f'source_{year}').where(lapig.mask(), SRC_LAPIG).updateMask(carbon.mask())   # empty where there is no carbon
    return carbon, source.toInt16()


def carbon_class(carbon):
    """1 = zero, 2 = up to 0.25, ..., 14 = more than 120 t C/ha."""
    return ee.Image.cat([carbon.gt(x) for x in LIMITS]).reduce(ee.Reducer.sum()).add(1)


def tha(c): return c.round().toInt32()
def kgha(c): return c.multiply(1000).round().toInt32()


# suffix: (function of carbon, source and cover class, unit, how to decode, pyramid)
PRODUCTS = {
    '': (lambda c, s, k: c, 't C/ha', 'value', 'mean'),
    '_tha_int': (lambda c, s, k: tha(c).toUint16(), 't C/ha, rounded to integer', 'value', 'mean'),
    '_kgha': (lambda c, s, k: kgha(c), 'kg C/ha, rounded to integer', 't C/ha = value / 1000', 'mean'),
    '_tha_coverage': (lambda c, s, k: k.multiply(10000).add(tha(c)).toInt32(), 'Collection 11 class * 10000 + round(t C/ha)',
                      'class = floor(value / 10000); t C/ha = value % 10000', 'mode'),
    '_kgha_coverage': (lambda c, s, k: k.multiply(1000000).add(kgha(c)).toInt32(), 'Collection 11 class * 1000000 + round(kg C/ha)',
                       'class = floor(value / 1000000); kg C/ha = value % 1000000', 'mode'),
    '_tha_coverage_mean': (lambda c, s, k: tha(c).multiply(100).add(k).toInt32(), 'round(t C/ha) * 100 + Collection 11 class',
                           'class = value % 100; t C/ha = floor(value / 100)', 'mean'),
    '_kgha_coverage_mean': (lambda c, s, k: kgha(c).multiply(100).add(k).toInt32(), 'round(kg C/ha) * 100 + Collection 11 class',
                            'class = value % 100; kg C/ha = floor(value / 100)', 'mean'),
    '_source': (lambda c, s, k: s, 'source code of each pixel', 'see README', 'mode'),
    '_tha_classes': (lambda c, s, k: carbon_class(c).toUint8(), 'carbon class (1-14)', 'value', 'mode'),
    '_tha_classes_coverage': (lambda c, s, k: k.multiply(100).add(carbon_class(c)).toUint16(), 'Collection 11 class * 100 + carbon class (1-14)',
                              'class = floor(value / 100); carbon class = value % 100', 'mode'),
}


def band(suffix, year):
    return f"{BAND}{suffix.replace('_int', '').replace('_mean', '')}_{year}"


def product(suffix, carbon, source, year):
    cover = COVERAGE.select(f'classification_{year}').toInt32()
    return PRODUCTS[suffix][0](carbon, source, cover).rename(band(suffix, year))


if __name__ == '__main__':
    filtered = ee.ImageCollection(FT03).mosaic().setDefaultProjection(CRS, TRANSFORM)
    maps = {y: final_year(filtered, ee.Image(UGPP_CARBON).select(f'b{y}'), y) for y in YEARS}
    for suffix, (_, unit, decode, pyramid) in PRODUCTS.items():
        image = ee.Image.cat([product(suffix, *maps[y], y) for y in YEARS]).set({
            'collection': 1, 'version': 2, 'unit': unit, 'decode': decode, 'years': '2013-2025', 'theme': 'aboveground biomass carbon',
            'changes': 'pasture updated to LAPIG v5'})
        export(image, BEFORE_PANTANAL + suffix + '_before_pantanal', pyramid)
