# Bacia do Alto Paraguai (BAP): estrato herbáceo

Equipe Pantanal: Eduardo Rosa, Julya Paes, Mariana Dias.
Origem: [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), commit `997529c` (04/12/2026), pasta `bap-carbono-agb/04_herbaceo/`.

Campo alagado, formação campestre, pastagem e água sazonal: GPP do Global Pasture Watch com τ recalibrado por classe e regime de cheia.

| Passo | Arquivo | O que faz |
| --- | --- | --- |
| 4a | `04_herbaceo/BAP_unidade_inundacao.js` | alternância 11/12/33 com a cheia e unidade de inundação (diagnóstico) |
| 4b | `04_herbaceo/BAP_herbaceo_anual.js` | calibra o τ por classe × regime e gera o herbáceo anual (`BAP_AGB_HERB_V1`) |
| 4c | `04_herbaceo/BAP_herbaceo_comparacao.js` | compara GPP original, GPP calibrado e o modelo espectral de Fonseca |

A entrega final (`BAP_carbono_herbaceo_v1`) é feita pelo passo 5, em `../../floresta/pantanal_bap/05_entrega/`. Na integração do MapBiomas Carbono, dentro da BAP vale o dado desta equipe nas classes nativas.
