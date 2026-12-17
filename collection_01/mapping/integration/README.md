# Integration: aboveground carbon of MapBiomas Carbon Collection 1

No single map covers every kind of vegetation in Brazil, so we built the national map by joining several. In each pixel and year, the Collection 11 class and the IBGE 2026 biome decide which source is used: the forest map of the biome's working group, one of the two Jong herbaceous maps, LAPIG or Global Pasture Watch in pasture, Embrapa in agriculture, and zero where there is no vegetation. Pixels left empty by a source are filled from the same pixel in the nearest year or, failing that, from neighbors of the same class. Inside the Pantanal biome, the Pantanal team's maps are used in every class except agriculture.

The result is one map of aboveground biomass carbon, t C/ha, 30 m, 2013 to 2025:

```javascript
var carbon = ee.Image('projects/mapbiomas-public/assets/brazil/carbon/collection1/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1');
var c2025 = carbon.select('aboveground_biomass_carbon_2025');  // t C/ha
Map.addLayer(c2025, {min: 0, max: 150}, 'Aboveground carbon 2025');
```

Collection 1 is a beta: it works for looking at one year, but the series should not be used to estimate emissions or to make decisions. See the [collection README](../../README.md#integrated-map).

## Folders

- [`collection1_export/`](collection1_export/): the code that makes the published maps, in eight steps, with the rule for each class, the gap filters and the checks against the published maps.
- [`explorer_and_validation/`](explorer_and_validation/): statistics, thumbnails and the comparison of the forest maps with GEDI and the National Forest Inventory used in the [biomass explorer](https://mapbiomas.github.io/brazil-carbon/). These scripts were written for our first integration and read its maps.

## Sources and credits

| Theme | Source | Code |
|---|---|---|
| Native forest and savanna | forest map of each biome, made by its MapBiomas Carbon working group (Amazônia, Caatinga, Cerrado, Mata Atlântica, Pampa) | [`../forest/`](../forest/) |
| Native herbaceous vegetation | Jong model (Fonseca, 2004): original Jong (Fonseca's coefficients, calibrated in Bagé) in Mata Atlântica and Pampa; recalibrated Jong (coefficients per biome fitted to field points) in Amazônia, Cerrado and Caatinga | [`../herbaceous/`](../herbaceous/) |
| Pantanal | woody and herbaceous maps of the Pantanal team | [`../forest/pantanal_bap/`](../forest/pantanal_bap/), [`../../docs/pantanal_bap/`](../../docs/pantanal_bap/) |
| Pasture | LAPIG pasture biomass, version 5; Global Pasture Watch uGPP, converted with the LAPIG formula, where LAPIG has no value | [`../pasture/`](../pasture/) |
| Mosaic of uses | Global Pasture Watch uGPP, converted with the LAPIG formula | [`../pasture/`](../pasture/) |
| Agriculture | Embrapa municipal data for sugarcane and forest plantation; IPCC 2019 Tier 1 values for temporary and perennial crops | [`../agriculture/`](../agriculture/) |

References for pasture and mosaic of uses (full list in [`../pasture/`](../pasture/README.md#references)):

- LAPIG pasture carbon stock, version 5 (MapBiomas Collection 11): Laboratório de Processamento de Imagens e Geoprocessamento (LAPIG), Universidade Federal de Goiás, <https://lapig.iesa.ufg.br/>.
- Isik, M. S., Parente, L., Consoli, D., Sloat, L., Mesquita, V. V., Ferreira, L. G., Sabbatini, S., Stanimirova, R., Teles, N. M., Robinson, N., Costa Junior, C., Hengl, T. (2025). Light use efficiency (LUE) based bimonthly gross primary productivity (GPP) for global grasslands at 30 m spatial resolution (2000–2022). PeerJ 13, e19774. <https://doi.org/10.7717/peerj.19774>
- Parente, L., Sloat, L., Mesquita, V., Consoli, D., Stanimirova, R., Hengl, T., et al. (2024). Annual 30-m maps of global grassland class and extent (2000–2022) based on spatiotemporal Machine Learning. Scientific Data 11, 1303. <https://doi.org/10.1038/s41597-024-04139-6>

## Note on AI use

Most of the code and text in this folder was written with an AI assistant (Claude, by Anthropic), from the rules, decisions and checks of the MapBiomas Carbon team, who reviewed the results and are responsible for the content.
