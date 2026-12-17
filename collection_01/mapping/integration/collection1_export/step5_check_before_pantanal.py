"""Step 5. Compare the maps of step 4 with the ones we stored at that stage (version 2), pixel by pixel at 30 m, in small windows.

Run: python step5_check_before_pantanal.py     prints, per map: pixels compared, pixels that differ, largest difference
"""
import ee
from config import *
from step4_maps_before_pantanal import PRODUCTS, band

WINDOWS = {'Amazônia': (-55, -5), 'Cerrado': (-50, -15), 'Caatinga': (-39, -9), 'Mata Atlântica': (-47, -22), 'Pampa': (-54, -30),
           'Pantanal': (-57, -18), 'coast': (-48.5, -25.5), 'many filled pixels': (-37.75, -4.45)}   # center: longitude, latitude


def compare(mine, published, suffix, year, window):
    a, b = (i.select(band(suffix, year)).unmask(-1, False).toDouble() for i in (mine, published))
    d = a.subtract(b).abs()
    stats = ee.Image.cat(ee.Image(1).rename('pixels'), d.gt(0.002).rename('differ')).reduceRegion(
        ee.Reducer.sum().unweighted(), window, crs=CRS, crsTransform=TRANSFORM, maxPixels=1e9)
    return stats.combine(d.rename('largest').reduceRegion(ee.Reducer.max(), window, crs=CRS, crsTransform=TRANSFORM, maxPixels=1e9)).getInfo()


if __name__ == '__main__':
    for suffix in PRODUCTS:
        rows = [compare(ee.Image(BEFORE_PANTANAL + suffix + '_before_pantanal'), find_map(2, suffix), suffix, year,
                        ee.Geometry.Rectangle([x - .05, y - .05, x + .05, y + .05], None, False))
                for x, y in WINDOWS.values() for year in (2013, 2020, 2025)]
        print(f"{suffix or '(main map)':22s} pixels {sum(r['pixels'] for r in rows):.0f} | differ {sum(r['differ'] for r in rows):.0f}"
              f" | largest {max(r['largest'] for r in rows):.6f}", flush=True)
