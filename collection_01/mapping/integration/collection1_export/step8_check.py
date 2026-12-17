"""Step 8. Run steps 6 and 7 in memory, in small windows, and compare with the published maps, every 30 m pixel.

It needs no export and no WORK folder. Inside the changed area, the result also has to differ from step 4; otherwise the check would not prove that the rule was applied.

Run: python step8_check.py                         2013, 2020 and 2025
     python step8_check.py 2016 2022               other years
"""
from concurrent.futures import ThreadPoolExecutor
import sys
import time
import ee
from config import *
from step6_pantanal import CHANGED, INSIDE, in_classes, pantanal, before_pantanal_year
from step7_final_maps import PRODUCTS, band, final_year, product

HALF = 0.05   # degrees
WINDOWS = {   # center: longitude, latitude
    'Pantanal, south': (-57, -18), 'Pantanal, north': (-56.6, -16.6), 'Pantanal, east': (-55.6, -19.2), 'Pantanal, north-west': (-57.8, -16.4),
    'Pantanal, plateau limit': (-55, -18.3), 'BAP plateau, outside the biome': (-54.6, -17.2),
    'Pantanal, gaps 1': (-58.35, -16.15), 'Pantanal, gaps 2': (-57.65, -16.15), 'Pantanal, gaps 3': (-58.55, -16.35),
    'Pantanal, gaps 4': (-57.95, -22.15), 'Pantanal, gaps 5': (-57.85, -21.45), 'Pantanal, gaps 6': (-57.65, -17.95),
    'Amazônia': (-55, -5), 'Cerrado': (-50, -15), 'Caatinga': (-39, -9), 'Mata Atlântica': (-47, -22), 'Pampa': (-54, -30)}


def check(job):
    name, year = job
    x, y = WINDOWS[name]
    window = ee.Geometry.Rectangle([x - HALF, y - HALF, x + HALF, y + HALF], None, False)
    before = before_pantanal_year(year)
    mine = final_year(year, pantanal(year, *before), before)
    area = INSIDE.And(in_classes(year, CHANGED))
    source = mine[1].unmask(0, False)
    bands = [ee.Image(1).rename('pixels'), area.rename('area'), area.And(source.eq(SRC_PARAGUAY)).rename('team'),
             area.And(source.eq(SRC_ZERO)).rename('zero'),
             area.And(source.gte(200)).And(source.lt(400)).rename('ft01'), area.And(source.gte(400)).And(source.lt(500)).rename('ft02'),
             area.And(source.gte(500)).rename('ft03'),
             area.And(mine[0].unmask(-1, False).subtract(before[0].unmask(-1, False)).abs().gt(0.002)).rename('changed')]
    for suffix in PRODUCTS:
        a = product(suffix, *mine, year).unmask(-1, False).toDouble()
        b = FINISHED[suffix].select(band(suffix, year)).unmask(-1, False).toDouble()
        differ = a.subtract(b).abs().gt(0.002 if suffix == '' else 0)
        bands += [differ.And(area).rename(f'in{suffix}'), differ.And(area.Not()).rename(f'out{suffix}')]
    image = ee.Image.cat(bands).unmask(0, False)
    for attempt in range(6):
        try:
            return name, year, image.reduceRegion(ee.Reducer.sum().unweighted(), window, crs=CRS, crsTransform=TRANSFORM,
                                                  maxPixels=1e9, tileScale=4).getInfo()
        except ee.EEException:
            if attempt == 5:
                raise
            time.sleep(10)


if __name__ == '__main__':
    FINISHED = {s: find_map(3, s) for s in PRODUCTS}
    years = [int(a) for a in sys.argv[1:]] or [2013, 2020, 2025]
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(check, [(n, y) for n in WINDOWS for y in years]))
    def total(key, name=None): return int(sum(r[key] for n, _, r in rows if name in (None, n)))
    print('window | pixels | changed area | team | zero | FT01 | FT02 | FT03 | value differs from step 4 | '
          'main map differs from the finished one, inside and outside the area')
    for n in WINDOWS:
        print(n, '|', ' | '.join(str(total(k, n)) for k in ('pixels', 'area', 'team', 'zero', 'ft01', 'ft02', 'ft03', 'changed', 'in', 'out')))
    print('\nproduct | differs inside the changed area | outside')
    for s in PRODUCTS:
        print(s or '(main map)', '|', total(f'in{s}'), '|', total(f'out{s}'))
