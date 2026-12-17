"""Step 2. Integration of the sources, without filling anything.

In each pixel and year, the Collection 11 class and the IBGE biome choose one single source:
  forest            forest map of the biome
  herbaceous        Jong recalibrado in Amazônia, Cerrado and Caatinga; Jong original in Mata Atlântica and Pampa
  native classes inside the Bacia do Alto Paraguai   forest + herbaceous maps of the Pantanal team, summed
  pasture, mosaic   converted uGPP (step 1; LAPIG v5 enters in step 4)
  agriculture       Embrapa
  no vegetation     0
Where the chosen source has no value the pixel stays empty, with source code 0.

Run: python step2_integration.py     exports BASE: agb_{year} float32 t C/ha, source_{year} int16
"""
import ee
from config import *


def biome(name):
    return ee.Image(0).paint(BIOMES.filter(ee.Filter.eq('NM_BIOMA', name)), 1).eq(1)


def herbaceous_map(collection):
    """Mosaic with one image per map sheet; the sheet redone with the scene filter (_f) replaces the original one."""
    first = ee.ImageCollection(ee.ImageCollection(collection).distinct('carta'))
    redone = ee.ImageCollection(ee.ImageCollection(collection + '_f').distinct('carta'))
    kept = first.filter(ee.Filter.inList('carta', redone.aggregate_array('carta')).Not())
    return ee.ImageCollection(kept.merge(redone)).mosaic()


def integrate(year, ugpp):
    """(agb, source) of one year. ugpp: converted uGPP of that year."""
    paraguay = ee.Image(0).paint(UPPER_PARAGUAY, 1).eq(1)
    forest, herbaceous = is_class(year, GROUPS[1]), is_class(year, GROUPS[2])
    layers = []   # (where, value, source code); the areas never overlap
    for name, (asset, band, code) in FOREST.items():
        layers.append((forest.And(biome(name)).And(paraguay.Not()), ee.Image(asset).select(band.format(year)), code))
    for code, (collection, names) in HERBACEOUS.items():
        value = herbaceous_map(collection).select(f'b{year}')
        for name in names:
            layers.append((herbaceous.And(biome(name)).And(paraguay.Not()), value, code))
    a, b = (ee.Image(p).select(f'agb_carbon_{year}') for p in (PARAGUAY_FOREST, PARAGUAY_HERBACEOUS))
    layers.append((forest.Or(herbaceous).And(paraguay), a.unmask(0).add(b.unmask(0)).updateMask(a.mask().Or(b.mask())), SRC_PARAGUAY))
    layers.append((is_class(year, GROUPS[3]), ugpp, SRC_UGPP))
    layers.append((is_class(year, GROUPS[4]), ee.Image(AGRICULTURE).select(f'b{year}'), SRC_AGRICULTURE))
    layers.append((is_class(year, GROUPS[5]), ee.Image(0), SRC_ZERO))

    agb, source = ee.Image(0).toFloat(), ee.Image(0).toInt16()
    for where, value, code in layers:
        ok = where.And(value.mask().gt(0))
        agb, source = agb.where(ok, value.toFloat()), source.where(ok, code)
    return agb.updateMask(source.gt(0)).toFloat().rename(f'agb_{year}'), source.rename(f'source_{year}')


def stack(pairs):
    """agb bands of all years, then source bands of all years."""
    return ee.Image.cat([p[0] for p in pairs] + [p[1] for p in pairs])


PYRAMID = {**{f'agb_{y}': 'mean' for y in YEARS}, **{f'source_{y}': 'mode' for y in YEARS}}

if __name__ == '__main__':
    export(stack([integrate(y, ee.Image(UGPP_CARBON).select(f'b{y}')) for y in YEARS]).set({'unit': 't C/ha'}), BASE, PYRAMID)
