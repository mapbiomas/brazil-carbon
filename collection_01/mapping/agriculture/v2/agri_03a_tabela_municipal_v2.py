"""Tabela municipal da agricultura v2 (só AGB), base do agri_03b.

Entradas (10/12/2026, extraídas das planilhas enviadas pela Embrapa; não estão no repositório):
- cana_0.csv: planilha municipal de cana da Embrapa (Hernandes et al. 2026), col. A = código IBGE, col. C = Cveg
  (AGB+BGB+DOM, Mg C/ha), 3.640 municípios + linha "Brasil".
- silv_agb_municipio.csv: reprodução do Apêndice A de Batista et al. 2025, com a Cveg
  da planilha municipal de silvicultura da Embrapa (renan2013/2022) e a fração AGB/Cveg de cada município (frac2013/2022).
- ibge_mun_2025.csv: CD_MUN e SIGLA_UF de projects/ee-ipam/assets/IBGE/IBGE_BR_Municipios_2025.

Regras (definidas pela equipe em 10/12/2026):
- Cana AGB = Cveg × 0,676. Hernandes eq. 1 (Cveg total 13,0 Mg C/ha); parte aérea com fator C uniforme 0,47
  (igual ao resto da agricultura); 0,5 = estoque médio ao longo do ciclo (metade do pico): 0,5 × 0,47 × (colmo 25,8 + folha seca 7,7 +
  ponteiro 3,9 t MS/ha) = 8,79 → 8,79 / 13,0 = 0,676. (Com os teores medidos do artigo seria 8,50/13,0 = 0,654.)
- Silvicultura AGB = Cveg municipal × frac do município (fração sai de AGB_dm×0,47×0,5 / Cveg do Apêndice A; 0,5 = estoque médio ao longo da rotação).
- Município sem valor: média da UF; UF sem nenhum: média nacional.
Saída: 03_saidas/agricultura_v2_municipios.csv (cd_mun, uf, cana, silv2013, silv2022, origem_*).
"""
import os, sys
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
SC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'entradas')  # planilhas da Embrapa (não versionadas)
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..', '03_saidas', 'agricultura_v2_municipios.csv')
F_CANA = round(0.5 * 0.47 * (25.8 + 7.7 + 3.9) / 13.0, 4)  # 0,6761

mun = pd.read_csv(os.path.join(SC, 'ibge_mun_2025.csv'), dtype=str).rename(columns={'CD_MUN': 'cd_mun', 'SIGLA_UF': 'uf'})
mun = mun[['cd_mun', 'uf']].drop_duplicates('cd_mun').set_index('cd_mun')
print('municípios IBGE:', len(mun))

c = pd.read_csv(os.path.join(SC, 'cana_0.csv'), dtype=str)
c = c[c.iloc[:, 0].str.fullmatch(r'\d{7}', na=False)]
cana = pd.Series(c.iloc[:, 2].astype(float).values * F_CANA, index=c.iloc[:, 0].values, name='cana')

s = pd.read_csv(os.path.join(SC, 'silv_agb_municipio.csv'), dtype={'cod': str}).set_index('cod')
silv13 = (s.renan2013 * s.frac2013).rename('silv2013')
silv22 = (s.renan2022 * s.frac2022).rename('silv2022')

t = mun.join(cana).join(silv13).join(silv22)
for col in ('cana', 'silv2013', 'silv2022'):
    t['origem_' + col] = t[col].notna().map({True: 'municipio', False: None})
    uf_med = t.groupby('uf')[col].transform('mean')
    m = t[col].isna() & uf_med.notna()
    t.loc[m, col] = uf_med[m]
    t.loc[m, 'origem_' + col] = 'media_uf'
    m = t[col].isna()
    t.loc[m, col] = t[col].mean()
    t.loc[m, 'origem_' + col] = 'media_nacional'
    print(col, t['origem_' + col].value_counts().to_dict(),
          '| média', round(t[col].mean(), 3), 'min', round(t[col].min(), 3), 'max', round(t[col].max(), 3))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
t.reset_index().rename(columns={'index': 'cd_mun'}).to_csv(OUT, index=False, float_format='%.4f', encoding='utf-8')
print('gravado', os.path.abspath(OUT))
