# Bacia do Alto Paraguai (BAP): estrato florestal

Equipe Pantanal: Eduardo Rosa, Julya Paes, Mariana Dias.
Origem: [marianadiasr/carbon_pantanal](https://github.com/marianadiasr/carbon_pantanal), commit `997529c` (04/12/2026), pasta `bap-carbono-agb/`.

Floresta e savana: fluxo C2, Random Forest treinado no IFN com a previsão de um modelo GEDI como covariável.

| Passo | Arquivo | O que faz |
| --- | --- | --- |
| 1 | `01_amostras/BAP_v3_amostras.js` | subunidades do IFN e disparos GEDI L4A com covariáveis |
| 2 | `02_modelo_c2/BAP_v3_C2_anual.ipynb` | filtragem, CV por blocos, fatores de Duan, tabelas de treino |
| 3 | `03_mapa_c2/BAP_v3_mapa_C2_anual.js` | RF B e C2 aplicados ano a ano (2013–2025) |
| 4 | ver `../../herbaceas/pantanal_bap/` | estrato herbáceo |
| 5 | `05_entrega/BAP_entrega_carbono.js` | integra os dois estratos e gera `BAP_carbono_florestal_v1` e `BAP_carbono_herbaceo_v1` (t C/ha) |
| — | `extras/` | visualizador da série e estatísticas só no bioma Pantanal |

O passo 5 junta floresta e herbáceo, por isso fica aqui, no fluxo que produz o asset florestal. O README original, com as instruções "antes de rodar", está em `README_original.md` (os caminhos dele são os do repositório de origem). A síntese metodológica está em `../../docs/pantanal_bap/`.
