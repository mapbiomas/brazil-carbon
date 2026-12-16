"""Everything in ../v2/config.py, plus what the current release adds. Set PROJECT and WORK in ../v2/config.py."""
import importlib.util
import os
import sys

_V2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2')
_spec = importlib.util.spec_from_file_location('config_v2', os.path.join(_V2, 'config.py'))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
globals().update({k: v for k, v in vars(_module).items() if not k.startswith('_')})
sys.path.append(_V2)      # the steps of ../v2 are imported from their own folder; they read this config

GROUP_PASTURE, GROUP_ZERO = GROUPS[3], GROUPS[5]          # [15, 21] and the classes without vegetation (water included)
CHANGED = GROUP_PASTURE + GROUP_ZERO                      # classes whose source changes inside the Pantanal biome

# ---- finished maps. The official addresses never change name, so the property `version` tells what is in them
OFFICIAL = MAPPING + 'public_final_assets/'
PLACES = {   # version: addresses where it may be, {} = suffix
    2: [OFFICIAL + NAME + '{}_v1', OFFICIAL + 'v2_ate_20261214/' + NAME + '{}_v1'],
    3: [OFFICIAL + NAME + '{}_v1', OFFICIAL + 'v3_pantanal/' + NAME + '{}_v3'],
}


def find_map(version, suffix=''):
    """The finished map of that version, wherever it is stored now."""
    for place in PLACES[version]:
        info = ee.data.getInfo(place.format(suffix))
        if info and int(info.get('properties', {}).get('version', 0)) == version:
            return ee.Image(place.format(suffix))
    raise RuntimeError(f'version {version} of "{suffix}" not found, or this account cannot read it')


# ---- products of these steps
PANTANAL = WORK + 'pantanal_biome_v3'                     # step 1, one image per year: agb_{year}, source_{year}
FINAL_V3 = WORK + NAME                                    # step 2, + suffix + '_v3'

# ---- mean of the Pantanal team's map (woody + herbaceous) in the Pantanal biome, by year and class, t C/ha.
# Used only in the few pixels that FT01 and FT02 leave empty. `python step1_pantanal.py means` computes it again.
PANTANAL_MEAN = {   # year: (pasture, mosaic of uses)
    2013: (2.096275, 10.821405),
    2014: (2.559996, 13.224943),
    2015: (2.839731, 14.282589),
    2016: (2.469593, 13.123519),
    2017: (2.394743, 12.025521),
    2018: (3.598580, 15.162655),
    2019: (2.296014, 14.356634),
    2020: (2.062298, 13.102289),
    2021: (1.826046, 14.062159),
    2022: (2.062463, 15.482778),
    2023: (2.508388, 17.983198),
    2024: (2.148243, 16.192858),
    2025: (2.649440, 16.122289),
}
