#!/usr/bin/env python
"""5A_montar_cenarios_ifn.py

Monta as BASES dos cenarios do IFN anual (coleta/IFN_ANUAL_PLANO.md) a partir
dos CSVs do split (split_IFN_anual.py -> Drive -> pasta local). Nao treina nada:
filtra, escolhe as variaveis e grava 1 base por conjunto x resolucao, que o
5B_avaliar_cenarios_ifn.py recorta em cenarios (escopo x janela de anos).

Entrada (pasta local, padrao /mnt/Almacen/mapbiomas/dados_carbon/csvs/<BIOMA>_IFN_anual):
  rois_IFN<res>_pre2017_<BIOMA>*.csv   (ano < 2017, covariaveis do proprio ano)
  rois_IFN<res>_full2017_<BIOMA>*.csv  (>= 2017 proprio ano; < 2017 com 2017)
  rois_IFN<res>_jan_<BIOMA>*.csv       (c4; outra pasta, padrao <BIOMA>_IFN_c4
                                        em csvs/ ou em dados_carbon/;
                                        sem CSV -> c4 pulado)
  (CSV do coletor com split, rois_..._<BIOMA>_<lote>.csv, ou do split_IFN_anual;
   varios lotes sao juntados e as duplicatas por id_amostra x ano_covar saem)
  coleta/IFN/covars_por_ano_<BIOMA>.json  (inventario: bandas por ano e comuns)

Conjuntos:
  c1 = pre2017 + full2017[ano_amostra >= 2017]; variaveis = 'comuns' do
       inventario (presentes em todos os anos de medicao)
  c2 = full2017 inteiro; variaveis = todas as bandas da pilha completa
  c3 = mesmas linhas do c1, mas cada ano com TODAS as bandas do seu ano
       (manifest 'vars_por_ano'; 2013/2014 sem S1/PALSAR); 'vars' = uniao.
       O 5B treina 1 modelo por ano (escopo bioma).
  c4 = asset jan do coletor (janela movel, AGB transportado para o ano Y das
       covariaveis; pasta propria <BIOMA>_IFN_c4); variaveis = as do c2
  No px100 o mapbiomas_lulc nao existe (vira floresta/savana/arbustiva/antropico_perc).
  nativo_perc_covar nao entra como preditora (e filtro).

Filtros (perguntados; ENTER = padrao):
  px30 : nativo_perc_covar == 100 e nativo_perc_amostra == 100
  px100: nativo_perc_covar >= 80  e nativo_perc_amostra >= 80
  linha com NODATA (-999) ou vazio em alguma variavel do conjunto: fora
  (c3: so as variaveis do ano da linha)
  agb_Mg_ha vazio: fora
Colunas extras: macro (dict_macro_<bioma>.json, regiao -> macro; sem dict = vazio)

Saida: regressao/saidas/cenarios_ifn/<BIOMA>/
  base_<conj>_px<res>.csv   (metadados + alvo + variaveis)
  manifest.json             (variaveis por base, filtros, contagens, descartes)

Uso (de dentro de Florestas/regressao/):
  python 5A_montar_cenarios_ifn.py      # responde as perguntas
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
_FLORESTAS = os.path.dirname(_HERE)
_DADOS = os.path.join(_FLORESTAS, 'dados', 'grids')
_IFN = os.path.join(_FLORESTAS, 'coleta', 'IFN')
SAIDA_BASE = os.path.join(_HERE, 'saidas', 'cenarios_ifn')
CSV_BASE = '/mnt/Almacen/mapbiomas/dados_carbon/csvs'
# c4 (asset jan): procura nestas pastas, na ordem; a 1a que existir e o padrao.
C4_BASES = [CSV_BASE, os.path.dirname(CSV_BASE)]

ALVO = 'agb_Mg_ha'
NODATA = -999
ANO_CORTE = 2017
RESOLUCOES = [30, 100]
PERC_100 = ['floresta_perc', 'savana_perc', 'arbustiva_perc', 'antropico_perc']
NAO_PREDITORAS = {'nativo_perc_covar'}
# Metadados mantidos na base (os que existirem).
META = ['id_amostra', 'ua', 'subunid', 'regiao', 'macro', 'is_train',
        'ano_amostra', 'ano_covar', 'escala_m', 'familias_ok',
        'nativo_perc_amostra', 'nativo_perc_covar', 'n_sub',
        'agb_Mg_ha_sd', 'agb_Mg_ha_min', 'agb_Mg_ha_max', 'lon', 'lat']
FILTRO_PADRAO = {30: 100.0, 100: 80.0}


def perg(msg, padrao):
    r = input(f'{msg} (ENTER = {padrao}): ').strip()
    return r or padrao


def ler_csv(pasta, res, asset, bioma_u):
    arqs = sorted(glob.glob(os.path.join(pasta, f'rois_IFN{res}_{asset}_{bioma_u}*.csv')))
    if not arqs:
        return None
    df = pd.concat([pd.read_csv(a, low_memory=False) for a in arqs], ignore_index=True)
    n0 = len(df)
    # lotes repetidos (ex.: 'all' + por regiao, ou CSV do split + do coletor)
    df = df.drop_duplicates(subset=['id_amostra', 'ano_covar'])
    print(f'  {asset} px{res}: {len(df)} linhas ({len(arqs)} arquivo(s);'
          f' {n0 - len(df)} duplicadas fora)')
    return df


def is_train_bool(s):
    return s.astype(str).str.strip().str.lower().isin(['true', '1', '1.0'])


def lon_lat(df):
    """Coordenadas do .geo (GeoJSON do CSV do GEE)."""
    if '.geo' not in df:
        return df
    geo = df['.geo'].map(lambda g: json.loads(g)['coordinates'] if isinstance(g, str) else [np.nan, np.nan])
    df['lon'] = geo.map(lambda c: c[0])
    df['lat'] = geo.map(lambda c: c[1])
    return df


def carregar_macro(bioma_u):
    path = os.path.join(_DADOS, f'dict_macro_{bioma_u.lower()}.json')
    if not os.path.exists(path):
        print(f'  [aviso] sem {path}: so o escopo bioma no 5B.')
        return {}
    with open(path, encoding='utf-8') as fp:
        d = json.load(fp)
    return {str(k): str(v['macro']) for k, v in d.get('regioes', {}).items()}


def variaveis(inv, conj, res, colunas, ano=None):
    if ano is not None:
        bandas = list(inv['bandas_por_ano'][str(ano)])
    elif conj == 'c1':
        bandas = list(inv['comuns'])
    else:
        anos = sorted(int(a) for a in inv['bandas_por_ano'] if int(a) >= ANO_CORTE)
        bandas = list(inv['bandas_por_ano'][str(anos[-1])])
    if res == 100:
        bandas = [b for b in bandas if b != 'mapbiomas_lulc'] + PERC_100
    bandas = [b for b in bandas if b not in NAO_PREDITORAS]
    faltam = [b for b in bandas if b not in colunas]
    if faltam:
        print(f'  [aviso] {conj} px{res}: {len(faltam)} variaveis fora do CSV: {faltam[:6]}')
    return [b for b in bandas if b in colunas]


def filtrar(df, vars_, res, limiar, log, vars_ano=None):
    n0 = len(df)
    for c in ['nativo_perc_covar', 'nativo_perc_amostra']:
        if c in df:
            df = df[pd.to_numeric(df[c], errors='coerce') >= limiar]
    log['nativo'] = n0 - len(df)
    n1 = len(df)
    df = df[pd.to_numeric(df[ALVO], errors='coerce').notna()]
    log['sem_alvo'] = n1 - len(df)
    n2 = len(df)
    X = df[vars_].apply(pd.to_numeric, errors='coerce')
    ruim = X.isna() | (X == NODATA)
    if vars_ano:                         # c3: so as variaveis do ano da linha
        usa = pd.DataFrame(False, index=df.index, columns=vars_)
        for ano, vs in vars_ano.items():
            usa.loc[df['ano_covar'] == int(ano), vs] = True
        ruim &= usa
    ok = ~ruim.any(axis=1)
    ruins = ruim.sum()
    log['nodata'] = int(n2 - ok.sum())
    log['nodata_top_vars'] = {k: int(v) for k, v in ruins[ruins > 0]
                              .sort_values(ascending=False).head(8).items()}
    return df[ok].copy()


def contagens(df):
    """{'<ano_covar>_<ano_amostra>_<train|test>': {n, ua}}."""
    tab = (df.groupby(['ano_covar', 'ano_amostra', 'is_train'])
           .agg(n=('ua', 'size'), ua=('ua', 'nunique')).reset_index())
    return {f'{int(r.ano_covar)}_{int(r.ano_amostra)}_{"train" if r.is_train else "test"}':
            {'n': int(r.n), 'ua': int(r.ua)} for r in tab.itertuples()}


def main():
    bioma_u = perg('bioma', 'CAATINGA').upper()
    pasta = perg('pasta dos CSVs do split', os.path.join(CSV_BASE, f'{bioma_u}_IFN_anual'))
    if not os.path.isdir(pasta):
        sys.exit(f'[erro] pasta nao existe: {pasta}')
    inv_path = os.path.join(_IFN, f'covars_por_ano_{bioma_u}.json')
    if not os.path.exists(inv_path):
        sys.exit(f'[erro] falta {inv_path}; rode coleta/IFN/inventario_covars_ano.py')
    with open(inv_path, encoding='utf-8') as fp:
        inv = json.load(fp)
    cand = [os.path.join(b, f'{bioma_u}_IFN_c4') for b in C4_BASES]
    pasta_c4 = perg('pasta dos CSVs do c4 (asset jan)',
                    next((c for c in cand if os.path.isdir(c)), cand[0]))
    limiar = {r: float(perg(f'nativo minimo px{r} (%)', FILTRO_PADRAO[r])) for r in RESOLUCOES}
    macro = carregar_macro(bioma_u)

    out_dir = os.path.join(SAIDA_BASE, bioma_u)
    os.makedirs(out_dir, exist_ok=True)
    manifest = {'bioma': bioma_u, 'pasta_csv': pasta, 'filtro_nativo': limiar,
                'ano_corte': ANO_CORTE, 'alvo': ALVO, 'bases': {}}

    for res in RESOLUCOES:
        pre = ler_csv(pasta, res, 'pre2017', bioma_u)
        full = ler_csv(pasta, res, 'full2017', bioma_u)
        if full is None:
            print(f'  [aviso] px{res}: sem full2017; c1 e c2 pulados.')
            continue
        bases = {'c2': full}
        if pre is not None:
            full_ge = full[pd.to_numeric(full['ano_amostra']) >= ANO_CORTE]
            bases['c1'] = pd.concat([pre, full_ge], ignore_index=True)
            bases['c3'] = bases['c1']
        else:
            print(f'  [aviso] px{res}: sem pre2017; c1 e c3 pulados.')
        jan = ler_csv(pasta_c4, res, 'jan', bioma_u) if os.path.isdir(pasta_c4) else None
        if jan is not None:
            bases['c4'] = jan
        else:
            print(f'  [aviso] px{res}: sem CSV do asset jan em {pasta_c4}; c4 pulado.')

        for conj, df in sorted(bases.items()):
            df = lon_lat(df.copy())
            df['is_train'] = is_train_bool(df['is_train'])
            df['ano_amostra'] = pd.to_numeric(df['ano_amostra']).astype(int)
            df['regiao'] = df['regiao'].astype(str).str.replace(r'\.0$', '', regex=True)
            df['macro'] = df['regiao'].map(macro).fillna('')
            df['ano_covar'] = pd.to_numeric(df['ano_covar']).astype(int)
            vars_ano = None
            if conj == 'c3':
                vars_ano = {str(a): variaveis(inv, conj, res, set(df.columns), a)
                            for a in sorted(df['ano_covar'].unique())}
                vars_ = sorted({v for vs in vars_ano.values() for v in vs})
            else:
                vars_ = variaveis(inv, conj, res, set(df.columns))
            log = {'entrada': len(df)}
            df = filtrar(df, vars_, res, limiar[res], log, vars_ano)
            log['saida'] = len(df)
            meta = [c for c in META if c in df.columns]
            nome = f'base_{conj}_px{res}'
            df[meta + [ALVO] + vars_].to_csv(os.path.join(out_dir, nome + '.csv'), index=False)
            manifest['bases'][nome] = {
                'conj': conj, 'res': res, 'vars': vars_, 'n_vars': len(vars_),
                **({'vars_por_ano': vars_ano} if vars_ano else {}),
                'descartes': log, 'anos': sorted(df['ano_amostra'].unique().tolist()),
                'contagens': contagens(df),
                'macros': sorted(m for m in df['macro'].unique() if m)}
            if vars_ano:
                print(f'    vars por ano: { {a: len(v) for a, v in vars_ano.items()} }')
            print(f'  {nome}: {log["entrada"]} -> {log["saida"]} | {len(vars_)} vars | '
                  f'fora: nativo {log["nativo"]}, sem alvo {log["sem_alvo"]}, '
                  f'nodata {log["nodata"]}')
            if log['nodata_top_vars']:
                print(f'    nodata por var: {log["nodata_top_vars"]}')

    with open(os.path.join(out_dir, 'manifest.json'), 'w', encoding='utf-8') as fp:
        json.dump(manifest, fp, indent=2, ensure_ascii=False)
    print(f'\nsalvo em {out_dir}')


if __name__ == '__main__':
    main()
