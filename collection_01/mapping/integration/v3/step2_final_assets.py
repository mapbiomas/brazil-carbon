"""Step 2. The eleven final maps: those of the previous release with the pixels of step 1 laid on top.

Ten products are those of the previous release (../v2/step4_final_assets.py). The eleventh is new: `_gm2`, g C/m2 in int16 (t C/ha = value / 100).
Its ceiling is 327.67 t C/ha; the largest value of the main map is 267.96 t C/ha.

Run: python step2_final_assets.py     exports FINAL_V3 + suffix + '_v3'
"""
import ee
from config import *
from step4_final_assets import PRODUCTS as PRODUCTS_V2, band
from step1_pantanal import v2_year

PRODUCTS = {**PRODUCTS_V2,
            '_gm2': (lambda c, s, k: c.multiply(100).round().toInt16(), 'g C/m2, rounded to integer', 't C/ha = value / 100', 'mean')}


def final_year(year, changed, v2=None):
    """(carbon in t C/ha, source). changed: (agb, source) of step 1; v2: (carbon, source) of the previous release."""
    carbon, source = v2 or v2_year(year)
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
            'changes': 'V3: Pantanal biome, full delivery of the Pantanal team also in pasture, mosaic of uses, water and areas without '
                       'vegetation; agriculture and all other areas equal to V2'})
        export(image, FINAL_V3 + suffix + '_v3', pyramid)
