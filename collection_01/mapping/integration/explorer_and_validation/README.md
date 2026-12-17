# Explorer statistics and forest validation

Scripts we used for statistics, thumbnails and the Forests page of the [biomass explorer](https://mapbiomas.github.io/brazil-carbon/) while the integration was being built. They read the maps of our first integration, before the pasture and Pantanal changes (`integ_01_beta_v1_0.py`, `integ_02_ft01_gapfill.py` and `integ_08_ft02_espacial.py` rebuild them), and their source codes follow that first version. Each explorer page says the date of its data; the Forests page still compares the first integration without filters. The code of the published maps is in [`../collection1_export/`](../collection1_export/).

- `integ_12_preliminar_2013_2025.py`, `integ_12b_sem_municipio.py`, `integ_12c_municipio_por_uf.py`, `integ_18_estatisticas_ft02.py`: carbon by biome, state, municipality, class and source.
- `integ_14_mapas_municipio_uf.py`: maps by municipality and state.
- `integ_19_explorador_fontes.py`, `integ_20_explorador_thumbs.py`: tables by source and map thumbnails for the explorer.
- `integ_23_validacao_florestas.py`, `integ_23b_metricas_florestas.py`, `integ_23c_pagina_florestas.py`: forest and savanna maps against GEDI L4A and the National Forest Inventory, and the Forests page. Only aggregates are published.

Some scripts read assets in the Earth Engine project `ee-ipam`, which is not open to every account; the addresses are at the top of each file. Outputs go to `../figuras/`, which is not in the repository. Names and comments are in Portuguese.
