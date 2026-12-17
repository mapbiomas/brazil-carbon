"""Step 1. Aboveground carbon of pasture (class 15) and mosaic of uses (class 21), t C/ha.

  LAPIG v5   c_stock_aboveground * 0.01. It covers class 15 and has priority wherever it exists.
  uGPP       Global Pasture Watch v1-1 (gC/m2/year) converted with the LAPIG v5 formula. It covers class 21, and the pixels
             of class 15 that LAPIG v5 leaves empty.

The converted uGPP has values for both classes, so it is the layer that enters the integration (step 2) and that feeds the
gap filters (step 3). LAPIG v5 is overlaid in step 4. Pixels filled by the filters therefore come from uGPP.

Run: python step1_pasture.py     exports UGPP_CARBON (float32, bands b2013 ... b2025)
"""
import ee
from config import *

# g/m2 to t/ha * carbon use efficiency (NPP/GPP) * carbon to dry matter * dry matter to carbon * fraction of a year standing above ground
UGPP_TO_CARBON = 0.01 * 0.50 * 2.30 * 0.43 * 0.25   # = 0.00123625


def lapig_v5(year):
    return ee.Image(LAPIG_V5.format(year)).select('c_stock_aboveground').toFloat().multiply(0.01).updateMask(is_class(year, GROUPS[3]))


def ugpp_carbon(year):
    inside = is_class(year, GROUPS[3]).And(ee.Image(0).paint(BIOMES, 1).eq(1))
    return ee.Image(UGPP.format(year)).toFloat().multiply(UGPP_TO_CARBON).updateMask(inside).toFloat().rename(f'b{year}')


if __name__ == '__main__':
    export(ee.Image.cat([ugpp_carbon(y) for y in YEARS]).set({'unit': 't C/ha'}), UGPP_CARBON, 'mean')
