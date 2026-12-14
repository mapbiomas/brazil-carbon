"""Step 3. Three gap filters, in sequence. They only fill empty pixels of classes that should have carbon; no value is changed.

  FT01  time: same pixel, nearest year in the same class group, first the past and then the future.      source + 200 / + 300
  FT02  local: median of the neighbours of the same class and year, 3x3, 5x5, 9x9, 17x17, 33x33 pixels.  400 + main neighbour source
  FT03  regional: mean of the same class and year within about 5, 25, 100, 250 km, on a ~1 km grid.      510, 520, 530, 540

FT02 and FT03 run sheet by sheet (neighbours across the sheet edge are used) and store integer kg C/ha.

Run, waiting for the exports of each stage to finish before starting the next one:
  python step3_filters.py ft01 | ft02 | means | fill | ft03
"""
from concurrent.futures import ThreadPoolExecutor
import sys
import ee
from config import *
from step2_integration import PYRAMID, stack

HALF_WINDOWS = [1, 2, 4, 8, 16]                          # FT02, pixels of 30 m
DISTANCES = [(5, 510), (25, 520), (100, 530), (250, 540)]   # FT03, (cells of ~1 km, source code)
COARSE = [TRANSFORM[0] * 33, 0, TRANSFORM[2], 0, TRANSFORM[4] * 33, TRANSFORM[5]]   # 33 x 33 pixels, ~1 km


def ft01(base):
    """All years. base: agb_{year}, source_{year}."""
    classes = [c for g in GROUPS.values() for c in g]
    codes = [n for n, g in GROUPS.items() for _ in g]
    group = {y: COVERAGE.select(f'classification_{y}').remap(classes, codes, 0) for y in YEARS}
    has = {y: base.select(f'agb_{y}').mask().gt(0) for y in YEARS}
    out = []
    for y in YEARS:
        value, source, found = ee.Image(0).toFloat(), ee.Image(0).toInt16(), ee.Image(0)
        # the last donor written wins: far future ... near future, far past ... near past
        donors = [(d, 300) for d in reversed(YEARS) if d > y] + [(d, 200) for d in YEARS if d < y]
        for d, mark in donors:
            ok = has[d].And(group[d].eq(group[y]))
            value = value.where(ok, base.select(f'agb_{d}').unmask(0))
            source = source.where(ok, base.select(f'source_{d}').add(mark))
            found = found.Or(ok)
        gap = has[y].Not().And(group[y].gt(0)).And(found)
        out.append((base.select(f'agb_{y}').unmask(0).where(gap, value).updateMask(has[y].Or(gap)).toFloat().rename(f'agb_{y}'),
                    base.select(f'source_{y}').where(gap, source).toInt16().rename(f'source_{y}')))
    return stack(out)


def classes_with_gaps(filled, region):
    """{year: classes that still have empty pixels in the region}, so that FT02 skips the others."""
    gaps = ee.Image.cat([COVERAGE.select(f'classification_{y}').updateMask(is_class(y, VEGETATED))
                         .updateMask(filled.select(f'agb_{y}').mask().Not()).rename(f'{y}') for y in YEARS])
    h = gaps.reduceRegion(ee.Reducer.frequencyHistogram(), region.buffer(300), crs=CRS, crsTransform=TRANSFORM, maxPixels=1e10, tileScale=4).getInfo()
    return {y: sorted(int(float(c)) for c in h[str(y)] or {}) for y in YEARS}


def ft02(filled, year, classes):
    """One year, kg C/ha. filled: result of FT01."""
    cover = COVERAGE.select(f'classification_{year}')
    agb, source = filled.select(f'agb_{year}'), filled.select(f'source_{year}')
    value, code, has = agb.unmask(0), source, agb.mask().gt(0)
    for c in classes:
        same = cover.eq(c)
        for r in HALF_WINDOWS:
            kernel = ee.Kernel.square(r, 'pixels')
            median = agb.updateMask(same).reduceNeighborhood(ee.Reducer.median(), kernel, 'mask', False, 'window')
            mode = source.mod(100).updateMask(same.And(agb.mask())).reduceNeighborhood(ee.Reducer.mode(), kernel, 'mask', False, 'window')
            ok = same.And(has.Not()).And(median.mask().gt(0))
            value, code, has = value.where(ok, median), code.where(ok, mode.add(400)), has.Or(ok)
    return value.multiply(1000).round().toInt32().updateMask(has).rename(f'agb_{year}'), code.toInt16().rename(f'source_{year}')


def means_1km(filled, year):
    """Mean of each class in cells of ~1 km, t C/ha, bands c{class}. filled: result of FT01."""
    agb, cover = filled.select(f'agb_{year}'), COVERAGE.select(f'classification_{year}')
    return ee.Image.cat([agb.updateMask(cover.eq(c)).rename(f'c{c}') for c in VEGETATED]).setDefaultProjection(CRS, TRANSFORM) \
        .reduceResolution(ee.Reducer.mean(), maxPixels=1200).toFloat()


def fill_1km(means):
    """Value (v{class}, kg C/ha) and source code (s{class}, 0 = nothing within 250 km) at the shortest distance with data.

    The sum and the count are integers and the division comes last: a decimal moving mean ('boxcar') accumulates rounding error
    and creates values where there is no neighbour."""
    bands = []
    for c in VEGETATED:
        m = means.select(f'c{c}')
        kg, n = m.multiply(1000).round().unmask(0).toDouble(), m.mask().gt(0).unmask(0).toDouble()
        value, code = ee.Image(0).toInt32(), ee.Image(0).toInt16()
        for r, mark in DISTANCES:
            total, count = (i.reduceNeighborhood(ee.Reducer.sum().unweighted(), ee.Kernel.square(r, 'pixels'), 'mask', False, 'boxcar')
                            .unmask(0).round() for i in (kg, n))
            ok = code.eq(0).And(count.gte(1))
            value, code = value.where(ok, total.divide(count.max(1)).round()), code.where(ok, mark)
        bands += [value.toInt32().rename(f'v{c}'), code.toInt16().rename(f's{c}')]
    return ee.Image.cat(bands)


def ft03(filled, fill, year):
    """One year, kg C/ha. filled: result of FT02; fill: result of fill_1km for the year."""
    cover = COVERAGE.select(f'classification_{year}')
    agb, source = filled.select(f'agb_{year}'), filled.select(f'source_{year}')
    value, code, has = agb.unmask(0), source, agb.mask().gt(0)
    for c in VEGETATED:
        mark = fill.select(f's{c}').unmask(0)
        ok = cover.eq(c).And(has.Not()).And(mark.gt(0))
        value, code, has = value.where(ok, fill.select(f'v{c}').unmask(0)), code.where(ok, mark), has.Or(ok)
    return value.toInt32().updateMask(has).rename(f'agb_{year}'), code.toInt16().rename(f'source_{year}')


def export_sheets(collection, build):
    """One export per sheet. build(asset name of the sheet, region) -> image."""
    create_collection(collection)
    def one(name):
        region = SHEETS.filter(ee.Filter.eq('grid_name', name)).geometry().bounds()
        sheet = name.replace('-', '_')
        export(build(sheet, region).set({'sheet': name, 'unit': 'kg C/ha'}), f'{collection}/{sheet}', PYRAMID, region)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, SHEETS.aggregate_array('grid_name').getInfo()))


def build_ft02(sheet, region):
    classes = classes_with_gaps(ee.Image(FT01), region)
    return stack([ft02(ee.Image(FT01), y, classes[y]) for y in YEARS])


def build_ft03(sheet, region):
    return stack([ft03(ee.Image(f'{FT02}/{sheet}'), ee.Image(f'{FILL_1KM}/{y}'), y) for y in YEARS])


if __name__ == '__main__':
    stage = sys.argv[1]
    if stage == 'ft01':
        export(ft01(ee.Image(BASE)).set({'unit': 't C/ha'}), FT01, PYRAMID)
    if stage == 'ft02':
        export_sheets(FT02, build_ft02)
    if stage == 'means':
        create_collection(MEANS_1KM)
        for y in YEARS:
            export(means_1km(ee.Image(FT01), y), f'{MEANS_1KM}/{y}', 'mean', transform=COARSE)
    if stage == 'fill':
        create_collection(FILL_1KM)
        for y in YEARS:
            export(fill_1km(ee.Image(f'{MEANS_1KM}/{y}')), f'{FILL_1KM}/{y}', 'sample', transform=COARSE)
    if stage == 'ft03':
        export_sheets(FT03, build_ft03)
