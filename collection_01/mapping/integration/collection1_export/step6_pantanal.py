"""Step 6. Inside the Pantanal biome (not the whole Bacia do Alto Paraguai), the Pantanal team's maps also go into pasture, mosaic of uses, water and areas without vegetation.

The team delivers two maps, woody and herbaceous, with values also outside the native classes. Up to step 4 we used them only
in native vegetation. From here on, their sum is used in every class of the biome except agriculture:

  native forest and herbaceous     Pantanal team, as before                                         unchanged
  agriculture                      Embrapa, as before                                               unchanged
  pasture (15), mosaic (21)        Pantanal team, source 10; LAPIG v5 and uGPP are no longer used   CHANGED
                                   no value from the team: gap filters FT01, FT02 and FT03
  water and areas without          Pantanal team, source 10, wherever it has a value                CHANGED
  vegetation                       no value from the team: zero, source 90, and no gap filter

Outside the biome nothing changes: pasture is still LAPIG v5 and mosaic of uses is still the converted uGPP.

Run: python step6_pantanal.py           exports PANTANAL, one image per year, with only the pixels whose rule changed
     python step6_pantanal.py means     prints the means of PANTANAL_MEAN (config.py), computed again
"""
import sys
import ee
from config import *
from step2_integration import biome
from step3_filters import HALF_WINDOWS

INSIDE = biome('Pantanal')


def team(year):
    """(carbon, has value): woody + herbaceous, with a value where at least one of the two maps has one."""
    woody, herbaceous = (ee.Image(p).select(f'agb_carbon_{year}') for p in (PARAGUAY_FOREST, PARAGUAY_HERBACEOUS))
    has = [m.mask().unmask(0, False).gt(0) for m in (woody, herbaceous)]
    return woody.unmask(0, False).add(herbaceous.unmask(0, False)).toFloat(), has[0].Or(has[1])


def in_classes(year, classes):
    return is_class(year, classes).unmask(0)


def pantanal(year, carbon_before, source_before):
    """(agb in t C/ha, source) of the changed pixels of one year. carbon_before, source_before: maps of step 4."""
    pasture, zero = in_classes(year, GROUP_PASTURE), in_classes(year, GROUP_ZERO)
    carbon, has = team(year)
    value = ee.Image(0).toFloat().where(has, carbon)
    source = ee.Image(0).toInt16().where(zero, SRC_ZERO).where(has, SRC_PARAGUAY)
    done = zero.Or(has)

    # FT01: same pixel, nearest year in pasture or mosaic with a value from the team. The last donor written wins: the nearest past
    donors = [(d, 300) for d in reversed(YEARS) if d > year] + [(d, 200) for d in YEARS if d < year]
    for d, mark in donors:
        carbon_d, has_d = team(d)
        ok = pasture.And(has.Not()).And(in_classes(d, GROUP_PASTURE)).And(has_d)
        value, source, done = value.where(ok, carbon_d), source.where(ok, SRC_PARAGUAY + mark), done.Or(ok)

    # FT02: median of the neighbors of the same class. Across the biome limit the neighbors are the pixels of step 4 not filled by FT02 or FT03
    outside = source_before.lt(400).And(INSIDE.Not())
    near = value.updateMask(done).updateMask(INSIDE).unmask(carbon_before.updateMask(outside), False)
    near_source = source.updateMask(done).updateMask(INSIDE).unmask(source_before.updateMask(outside), False)
    missing = pasture.And(done.Not())
    for c in GROUP_PASTURE:
        same = COVERAGE.select(f'classification_{year}').eq(c)
        for r in HALF_WINDOWS:
            kernel = ee.Kernel.square(r, 'pixels')
            median = near.updateMask(same).reduceNeighborhood(ee.Reducer.median(), kernel, 'mask', False, 'window')
            mode = near_source.mod(100).updateMask(same).reduceNeighborhood(ee.Reducer.mode(), kernel, 'mask', False, 'window')
            ok = missing.And(same).And(median.mask().unmask(0).gt(0))
            value, source, done = value.where(ok, median), source.where(ok, mode.add(400)), done.Or(ok)
            missing = missing.And(ok.Not())

    # FT03: mean of the same class and year in the biome
    for c, mean in zip(GROUP_PASTURE, PANTANAL_MEAN[year]):
        ok = missing.And(COVERAGE.select(f'classification_{year}').eq(c))
        value, source, done = value.where(ok, mean), source.where(ok, 510), done.Or(ok)

    where = INSIDE.And(pasture.Or(zero)).And(done)
    return value.updateMask(where).toFloat().rename(f'agb_{year}'), source.updateMask(where).toInt16().rename(f'source_{year}')


def before_pantanal_year(year):
    return find_map(2).select(f'{BAND}_{year}'), find_map(2, '_source').select(f'{BAND}_source_{year}')


def biome_sheets():
    limit = BIOMES.filter(ee.Filter.eq('NM_BIOMA', 'Pantanal'))
    return SHEETS.filterBounds(limit)


def means(year):
    """Area-weighted mean of the team's map in pasture and in mosaic, over the pixels of the biome where it has a value."""
    carbon, has = team(year)
    area = ee.Image.pixelArea()
    bands = []
    for c in GROUP_PASTURE:
        where = INSIDE.And(has).And(COVERAGE.select(f'classification_{year}').eq(c).unmask(0))
        bands += [carbon.multiply(area).updateMask(where).rename(f's{c}'), area.updateMask(where).rename(f'a{c}')]
    image, total = ee.Image.cat(bands), {}
    for name in biome_sheets().aggregate_array('grid_name').getInfo():
        region = SHEETS.filter(ee.Filter.eq('grid_name', name)).first().geometry()
        part = image.reduceRegion(ee.Reducer.sum(), region, crs=CRS, crsTransform=TRANSFORM, maxPixels=1e10, tileScale=4).getInfo()
        for k, v in part.items():
            total[k] = total.get(k, 0) + (v or 0)
    return tuple(total[f's{c}'] / total[f'a{c}'] for c in GROUP_PASTURE)


if __name__ == '__main__':
    if 'means' in sys.argv:
        for y in YEARS:
            print(y, *(f'{m:.6f}' for m in means(y)), '| config', *PANTANAL_MEAN[y], flush=True)
    else:
        create_collection(PANTANAL)
        for y in YEARS:
            export(ee.Image.cat(pantanal(y, *before_pantanal_year(y))).set({'year': y, 'unit': 't C/ha'}), f'{PANTANAL}/year_{y}',
                   {f'agb_{y}': 'mean', f'source_{y}': 'mode'}, biome_sheets().geometry().bounds())
