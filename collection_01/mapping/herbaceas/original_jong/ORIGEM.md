# Herbáceas nativas: modelo Jong (Bagé), Eliana Fonseca

Autoria: Eliana Fonseca (UFRGS).
Origem: `mapbiomas/carbon_map`, commit `5d2f93a` (30/11/2026), pasta `Campestre/`. Último commit na pasta: `374f7dc` (21/11/2026).
Referência do método: https://doi.org/10.13140/RG.2.2.27192.30723

Os arquivos desta pasta são cópia sem alteração da origem. O `README.md` é o da autora.

| Arquivo | O que faz |
| --- | --- |
| `herbaceas_pampa.js` | versão original: só Pampa, estações quente e fria fixas, classes 12 e 50 |
| `herbaceas_geral.js` | generalização para qualquer bioma e janela de meses livre, classes 7, 11, 12 e 50 |
| `herbaceas_geral_timeseries.js` | mesmo cálculo de `herbaceas_geral.js` em lote para uma série de anos |

Modelo: biomassa (kg MS/ha) = exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2), em reflectância ETM+ (OLI harmonizado por Roy et al. 2016), máximo do período por pixel, fator de carbono 0,5.

É o modelo original da autora. A recalibração do IPAM, a base de pontos e a v5 com HLS ficam em [`../recalibred_jong/`](../recalibred_jong/).
