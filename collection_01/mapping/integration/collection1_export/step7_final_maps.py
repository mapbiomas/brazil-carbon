"""Step 7. The eleven published maps: the maps of step 4 with the pixels of step 6 laid over them.

Ten products are the same as in step 4. The eleventh is `_gm2`, g C/m2 in int16 (t C/ha = value / 100).
Its ceiling is 327.67 t C/ha; the largest value of the main map is 267.96 t C/ha.

Run: python step7_final_maps.py     exports FINAL + suffix + '_v1'
"""
import ee
from config import *
from step4_maps_before_pantanal import PRODUCTS as PRODUCTS_BEFORE, band
from step6_pantanal import before_pantanal_year

PRODUCTS = {**PRODUCTS_BEFORE,
            '_gm2': (lambda c, s, k: c.multiply(100).round().toInt16(), 'g C/m2, rounded to integer', 't C/ha = value / 100', 'mean')}


def final_year(year, changed, before=None):
    """(carbon in t C/ha, source). changed: (agb, source) of step 6; before: (carbon, source) of step 4."""
    carbon, source = before or before_pantanal_year(year)
    return changed[0].unmask(carbon, False).toFloat(), changed[1].unmask(source, False).toInt16()


def product(suffix, carbon, source, year):
    cover = COVERAGE.select(f'classification_{year}').toInt32()
    return PRODUCTS[suffix][0](carbon, source, cover).rename(band(suffix, year))


if __name__ == '__main__':
    maps = {}
    for y in YEARS:
        changed = ee.Image(f'{PANTANAL}/year_{y}')
        maps[y] = final_year(y, (changed.select(f'agb_{y}'), changed.select(f'source_{y}')))
    for suffix, (_, unit, decode, pyramid) in PRODUCTS.items():
        image = ee.Image.cat([product(suffix, *maps[y], y) for y in YEARS]).setDefaultProjection(CRS, TRANSFORM).set({
            'collection': 1, 'version': 3, 'unit': unit, 'decode': decode, 'years': '2013-2025', 'theme': 'aboveground biomass carbon',
            'changes': 'Pantanal biome, full delivery of the Pantanal team also in pasture, mosaic of uses, water and areas without '
                       'vegetation; agriculture and all other areas unchanged'})
        export(image, FINAL + suffix + '_v1', pyramid)
