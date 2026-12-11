"""
EXPERIMENTO IFN v3 (base v3_1, covariáveis no ANO DE COLETA, com as variáveis novas da v2 do script 01).

Lê, por ano de coleta, duas partes e junta por id_amostra:
    base : IFN_030m_v2_AAAA / IFN_100m_v2_AAAA        (variáveis da v1; o cache da v2 é reaproveitado)
    extra: IFN_030m_v2_extra_AAAA / IFN_100m_v2_extra_AAAA (variáveis novas: 01 v2 com soNovas = true)
Se exportou tudo junto (01 v2 com soNovas = false), ponha PARTES = {"base": ASSET_V3} e PARTE_EXTRA = None.
Compara conjuntos de preditores com as MESMAS dobras por UA.

Grupos de preditores (pelo nome da coluna):
    hls_orig  HLS L30+S30 do ano: bandas, índices, _seca e texturas (*_spatial_*)
    hls_L30   o mesmo, só Landsat (*_L30)
    pal_orig / pal_prox / pal_fix   PALSAR do ano / ano mais próximo / mediana fixa
    s1_orig  / s1_prox              Sentinel-1 do ano / ano mais próximo
    cci_orig / cci_prox             ESA CCI Biomass do ano / ano mais próximo
    eth                             altura ETH 2020 (estática; só entra com USAR_ETH = True)
    demais   existem em todos os anos de coleta: altura GPW do ano, terreno (SRTM, MERIT, GLO-30),
             HAND, ERA5, solo, mosaico Landsat

Testes (TESTES; quais rodam: RODAR_TESTES):
    T1_orig    tudo do ano de coleta (HLS L30+S30, PALSAR, S1, CCI + demais).
               Treina e prediz só nas UAs onde TODOS existem (2015–2022) = grupo G1
    T2_semPAL  só o que existe em todos os anos (HLS L30 + demais): sem PALSAR, S1 e CCI. Todas as UAs
    T2_prox    HLS L30 + PALSAR/S1/CCI do ano mais próximo + demais (desligado por padrão)

Avaliação:
    G1 = UAs que o T1 consegue predizer (todos os testes nas mesmas UAs: a comparação justa)
    G2 = todas as UAs (só os T2)
    por fração de vegetação, bioma, ano de coleta e UF

Colinearidade (opcional, USAR_COLIN; padrão = desligada, todas as variáveis entram).
Como no notebook do Celso, v1_21a: Spearman entre preditores, cluster hierárquico
(average, distância 1 − |rho|), corte em |rho| >= COLIN_LIMIAR; de cada grupo fica a variável com
maior |Spearman| com a AGB. Com COLIN_NA_DOBRA = True a seleção é refeita no treino de cada dobra
(a validação não vê o alvo das UAs de teste).

Hiperparâmetros (como no notebook): grade de max_features x min_samples_leaf x max_depth na mesma
validação por UA; escolhe o modelo mais simples com RMSE até TOL_REL acima do melhor. O 'rodar' usa
os escolhidos se existir hiper_escolhidos.json (USAR_HIPER = True).
Atenção: escolher e avaliar nas mesmas UAs deixa as métricas um pouco otimistas.

Uso:
    python 06_rf_IFN_v3_testes.py baixar        # baixa os assets do EE p/ cache local (1x)
    python 06_rf_IFN_v3_testes.py contar        # UAs / amostras por ano, bioma, G1 e grupos de preditores
    python 06_rf_IFN_v3_testes.py colin         # tabelas de colinearidade (todas as linhas) por config
    python 06_rf_IFN_v3_testes.py hiper         # grade de hiperparâmetros (demora; ver HIPER_GRADE)
    python 06_rf_IFN_v3_testes.py rodar         # validação cruzada de todas as configs (retoma)
    python 06_rf_IFN_v3_testes.py rodar 100 T2_semPAL   # só uma config
    python 06_rf_IFN_v3_testes.py transf        # treina só no G1 e prevê 2013–2014 e 2023–2024 (ver transferencia())
    python 06_rf_IFN_v3_testes.py regional      # um modelo por UF (+ vizinhança REG_BUFFERS_KM), comparar com o global
    python 06_rf_IFN_v3_testes.py bandas_mapa   # bandas + hiperparâmetros do modelo final -> exp_ifn_v3/bandas_mapa.js
Saídas em PASTA_SAIDA:
    cache/*.csv, preditores.csv, contagem.csv, metricas.csv, importancia.csv, oof/<config>.csv.gz,
    colinearidade_<config>.csv, selecao_dobras.csv, hiperparametros.csv, hiper_escolhidos.json
"""
import sys
import re
import time
import json
import itertools
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from scipy.stats import spearmanr
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from sklearn.ensemble import RandomForestRegressor

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

# ----------------------------------------------------------------------------
# CONFIGURAÇÃO
# ----------------------------------------------------------------------------
EE_PROJECT = "mapbiomas-brazil"
ASSET_ROOT = ("projects/mapbiomas-brazil/assets/CARBON/MAPPING/COLLECTION_00/"
              "MATAATLANTICA_FOREST/SAMPLES/points_ifn")
ANOS = list(range(2010, 2026))     # tenta todos; ano sem asset é pulado

PASTA_SAIDA = Path("exp_ifn_v3")
# parte -> (assets por resolução, pasta do cache)
PARTES = {
    "base": ({30: ASSET_ROOT + "/IFN_030m_v2_{ano}", 100: ASSET_ROOT + "/IFN_100m_v2_{ano}"},
             Path("exp_ifn_v2") / "cache"),                 # já baixado no experimento v2
    "extra": ({30: ASSET_ROOT + "/IFN_030m_v2_extra_{ano}", 100: ASSET_ROOT + "/IFN_100m_v2_extra_{ano}"},
              PASTA_SAIDA / "cache"),
}
PARTE_EXTRA = "extra"               # None se tudo estiver numa parte só
# ASSET_V3 = ({30: ASSET_ROOT + "/IFN_030m_v3_{ano}", 100: ASSET_ROOT + "/IFN_100m_v3_{ano}"}, PASTA_SAIDA / "cache")

TARGET = "agb_Mg_ha"
COL_UA = "ua"
COL_ID = "id_amostra"
COL_FRAC = {30: "frac_veg_sub", 100: "frac_veg_parcela"}
NODATA = -999

# ---- Grupos de preditores (ordem importa: o primeiro que casar vence) ----
HLS_V = r"(Blue|Green|Red|NIR|SWIR1|SWIR2|NDVI|EVI|NDMI|BAI|SAVI|BSI|NBR2|NBR|MSI|GCVI|NDWI)"
HLS_E = r"(p10|p50|p90|amp|seca|spatial_sd|spatial_cv|spatial_range)"
PAL_B = r"(HH_db|HV_db|HV_HH_ratio|RVI)"
REGRAS_GRUPO = [
    ("hls_L30", rf"^{HLS_V}_{HLS_E}_L30$"),
    ("hls_orig", rf"^{HLS_V}_{HLS_E}$"),
    ("pal_prox", rf"^{PAL_B}_prox$"),
    ("pal_fix", rf"^{PAL_B}_fix$"),
    ("pal_orig", rf"^{PAL_B}$"),
    ("s1_prox", r"^S1_.*_prox$"),
    ("s1_orig", r"^S1_"),
    ("cci_prox", r"^cci_agb(_sd)?_prox$"),
    ("cci_orig", r"^cci_agb(_sd)?$"),
    ("eth", r"^height_eth_"),
]
REGRAS_GRUPO = [(g, re.compile(p)) for g, p in REGRAS_GRUPO]

# grupo "do ano" -> coluna de controle que diz se ele existe naquela UA
FLAG_GRUPO = {"hls_orig": "cov_orig_ok", "pal_orig": "cov_orig_ok", "s1_orig": "s1_orig", "cci_orig": "cci_orig"}

# Colunas que NUNCA são preditores (metadados do IFN, alvo, controle, vegetação)
BLOQUEIO_REGEX = [
    r"^agb", r"^AGB", r"^C_Mg", r"^CO2e", r"^G_m2", r"^n_ind", r"^n_palm", r"^n_sub", r"^dap",
    r"^area_ha", r"^frac_veg", r"^lon", r"^lat", r"^mb_", r"^id_", r"^fid$", r"^ua$", r"^UA$",
    r"^ano$", r"^escala", r"^metodologia$", r"^bioma", r"^uf$", r"^mun$", r"^orient",
    r"^subunid", r"^Subunidade$", r"^az_", r"^declin", r"^coord_prec$", r"^registrada$",
    r"^situacao$", r"^tem_arv$", r"^hls_s30$", r"^palsar_", r"^cov_orig_ok$",
    r"^s1_orig$", r"^s1_ano_prox$", r"^cci_orig$", r"^cci_ano_prox$",
    r"^system:index$", r"^\.geo$", r"^rnd$", r"^_",
]

# ---- Testes ----
TESTES = {
    "T1_orig": ("hls_orig", "pal_orig", "s1_orig", "cci_orig"),
    "T2_semPAL": ("hls_L30",),
    "T2_prox": ("hls_L30", "pal_prox", "s1_prox", "cci_prox"),
}
RODAR_TESTES = ["T2_semPAL"]          # acrescente "T2_prox" se quiser
TESTE_G1 = "T1_orig"                             # define o G1 (UAs com todas as covariáveis do ano)
USAR_ETH = False                                 # True = altura ETH 2020 (estática) entra em todos os testes

RESOLUCOES = [100, 30]
FILTRO_TREINO = None               # None = treina em todas; ou ex. 0.75 (frac_veg > 0.75)
AVAL_VEG = [None, 0.75, 0.90]

# ---- Validação ----
K_DOBRAS = 5
REPETICOES = 3
SEMENTE = 42
MIN_UA_TREINO = 25
MIN_UA_AVAL = 10
BOOT = 500

RF = dict(n_estimators=300, min_samples_leaf=2, max_samples=0.7, max_features=1 / 3,
          bootstrap=True, n_jobs=-1)

FAIXAS_OBS = [(0, 50), (50, 100), (100, 150), (150, np.inf)]

# ---- Modelos regionais (por UF) ----
REG_COL = "_uf"                    # coluna da região (UF); troque se tiver outra regionalização
REG_BUFFERS_KM = [0, 50]           # vizinhança: UAs de outras UFs a até X km de alguma UA da UF entram no treino
REG_MIN_UA = 25                    # região com menos UAs no treino (já com vizinhança) usa o modelo global

# ---- Colinearidade ----
USAR_COLIN = True                 # False = TODAS as variáveis entram (padrão); True = tira as redundantes
COLIN_LIMIAR = 0.90                # |Spearman| >= limiar -> mesmo grupo
COLIN_NA_DOBRA = True              # refaz a seleção no treino de cada dobra

# ---- Hiperparâmetros ----
USAR_HIPER = True                  # 'rodar' usa hiper_escolhidos.json se existir
HIPER_GRADE = dict(max_features=["sqrt", 0.2, 0.33, 0.5],
                   min_samples_leaf=[3, 5, 10, 20],
                   max_depth=[None, 15, 25])
HIPER_ARVORES = 300
TOL_REL = 0.01                     # empate: RMSE até 1% acima do melhor -> fica o mais simples


# ----------------------------------------------------------------------------
# DADOS
# ----------------------------------------------------------------------------
def _ee_init():
    import ee
    try:
        ee.Initialize(project=EE_PROJECT)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=EE_PROJECT)
    return ee


def _baixar_fc(ee, fc, cols, tentativa=0):
    """Baixa como CSV; se o pedido for grande demais, divide ao meio."""
    import io
    import requests

    def pedir(f):
        url = f.getDownloadURL(filetype="CSV", selectors=cols)
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        return pd.read_csv(io.BytesIO(r.content))

    try:
        return pedir(fc)
    except Exception as e:
        if tentativa >= 6:
            raise
        print(f"      pedido grande/erro ({str(e)[:80]}...) -> dividindo")
        fc2 = fc.randomColumn("rnd", 7)
        a = _baixar_fc(ee, fc2.filter(ee.Filter.lt("rnd", 0.5)), cols, tentativa + 1)
        b = _baixar_fc(ee, fc2.filter(ee.Filter.gte("rnd", 0.5)), cols, tentativa + 1)
        return pd.concat([a, b], ignore_index=True)


def baixar():
    ee = _ee_init()
    for parte, (assets, pasta) in PARTES.items():
        pasta.mkdir(parents=True, exist_ok=True)
        for res in RESOLUCOES:
            for ano in ANOS:
                asset = assets[res].format(ano=ano)
                nome = asset.split("/")[-1]
                dest = pasta / f"{nome}.csv"
                if dest.exists():
                    continue
                try:
                    fc = ee.FeatureCollection(asset)
                    n = fc.size().getInfo()
                except Exception:
                    continue                               # asset não existe (ano sem coleta)
                if n == 0:
                    print(f"[{nome}] vazio")
                    continue
                cols = (fc.limit(200).map(lambda f: ee.Feature(None, {"k": f.propertyNames()}))
                        .aggregate_array("k").flatten().distinct().getInfo())
                cols = [c for c in cols if c != "system:index"]
                print(f"[{parte}] {nome}: {n} feições, {len(cols)} colunas")
                _baixar_fc(ee, fc, cols).to_csv(dest, index=False)


def _ler_parte(parte, res, ano):
    assets, pasta = PARTES[parte]
    f = pasta / (assets[res].format(ano=ano).split("/")[-1] + ".csv")
    return pd.read_csv(f, low_memory=False) if f.exists() else None


def carregar():
    out = {}
    for res in RESOLUCOES:
        partes = []
        for ano in ANOS:
            b = _ler_parte("base", res, ano)
            if b is None:
                continue
            b = b.drop_duplicates(COL_ID)
            if PARTE_EXTRA:
                e = _ler_parte(PARTE_EXTRA, res, ano)
                if e is None:
                    print(f"  [{res} m] {ano}: sem a parte '{PARTE_EXTRA}' (variáveis novas ficam vazias)")
                else:
                    e = e.drop_duplicates(COL_ID)
                    novas = [c for c in e.columns if c not in b.columns or c == COL_ID]
                    sem_par = (~b[COL_ID].isin(e[COL_ID])).sum()
                    if sem_par:
                        print(f"  [{res} m] {ano}: {sem_par} amostras da base sem par na parte extra")
                    b = b.merge(e[novas], on=COL_ID, how="left")
            partes.append(b)
        if not partes:
            raise SystemExit(f"Sem dados de {res} m. Rode 'baixar'.")
        df = pd.concat(partes, ignore_index=True)
        n0 = len(df)
        df = df.drop_duplicates(COL_ID).copy()
        if n0 - len(df):
            print(f"  [{res} m] {n0 - len(df)} linhas duplicadas removidas")
        df["_y"] = pd.to_numeric(df[TARGET], errors="coerce")
        df["_ua"] = df[COL_UA].astype(str)
        df["_ano"] = pd.to_numeric(df["ano"], errors="coerce").astype("Int64")
        df["_bioma"] = df["bioma"].astype(str)
        df["_uf"] = df["uf"].astype(str) if "uf" in df.columns else df["_ua"].str.split("_").str[0]
        df["_frac"] = pd.to_numeric(df[COL_FRAC[res]], errors="coerce")
        if df["_frac"].max() > 1.5:
            df["_frac"] = df["_frac"] / 100.0
        # G1: UAs com todas as covariáveis do ano usadas pelo TESTE_G1
        g1 = np.ones(len(df), bool)
        for gr in TESTES[TESTE_G1]:
            col = FLAG_GRUPO.get(gr)
            if col and col in df.columns:
                g1 &= pd.to_numeric(df[col], errors="coerce").fillna(0).to_numpy() == 1
        df["_g1"] = g1.astype(int)
        df = df[df["_y"].notna()].reset_index(drop=True).copy()
        out[res] = df
    return out


def grupo_da_coluna(c):
    for g, rx in REGRAS_GRUPO:
        if rx.match(c):
            return g
    return "demais"


def grupos_preditores(dados):
    """Classifica as colunas numéricas comuns a 30 e 100 m em grupos de preditores."""
    comuns = [c for c in dados[RESOLUCOES[0]].columns
              if all(c in dados[r].columns for r in dados) and not c.startswith("_")]
    g = {}
    for c in comuns:
        if any(re.search(p, c) for p in BLOQUEIO_REGEX):
            continue
        if not all(pd.api.types.is_numeric_dtype(dados[r][c]) for r in dados):
            continue
        g[c] = grupo_da_coluna(c)
    for res, df in dados.items():
        df[list(g)] = df[list(g)].replace(NODATA, np.nan)
    vazios = [c for c in g if not all(dados[r][c].notna().any() for r in dados)]
    for c in vazios:
        g.pop(c)
    if vazios:
        print(f"  preditores sem nenhum dado removidos: {vazios}")
    pd.DataFrame({"coluna": list(g), "grupo": list(g.values())}).to_csv(
        PASTA_SAIDA / "preditores.csv", index=False)
    return g


def preditores_teste(g, teste):
    usar = TESTES[teste] + ("demais",) + (("eth",) if USAR_ETH else ())
    return [c for c, gr in g.items() if gr in usar]


def universo_e_dobras(dados):
    """UAs com 30 m e 100 m; dobras por UA estratificadas por bioma (iguais p/ todos os testes)."""
    r0 = 100 if 100 in dados else RESOLUCOES[0]
    ua0 = dados[r0].drop_duplicates("_ua").set_index("_ua")["_bioma"]
    comuns = sorted(set.intersection(*[set(d["_ua"]) for d in dados.values()]))
    print(f"UAs em todas as resoluções: {len(comuns)}")
    for r in dados:
        dados[r] = dados[r][dados[r]["_ua"].isin(comuns)].reset_index(drop=True)
    estrato = ua0.loc[comuns]
    dobras = {}
    for rep in range(REPETICOES):
        rng = np.random.default_rng(SEMENTE + rep)
        mapa = {}
        for _, uas in estrato.groupby(estrato):
            uas = np.array(sorted(uas.index))
            rng.shuffle(uas)
            for i, u in enumerate(uas):
                mapa[u] = i % K_DOBRAS
        dobras[rep] = mapa
    return dados, dobras


# ----------------------------------------------------------------------------
# COLINEARIDADE
# ----------------------------------------------------------------------------
def colinearidade(X, y, limiar=COLIN_LIMIAR):
    """X: DataFrame de preditores, y: alvo. Devolve (preditores mantidos, tabela)."""
    X = X.loc[:, X.notna().sum() > 2]
    X = X.loc[:, X.std(skipna=True) > 0]
    cols = list(X.columns)
    if len(cols) <= 2:
        return cols, pd.DataFrame({"variavel": cols, "mantida": 1})
    rk = X.rank()                                       # Spearman = Pearson nos postos
    rho = np.nan_to_num(rk.corr().to_numpy())
    D = 1 - np.abs(rho)
    np.fill_diagonal(D, 0)
    D = np.clip((D + D.T) / 2, 0, None)
    cl = fcluster(linkage(squareform(D, checks=False), "average"), t=1 - limiar, criterion="distance")
    yr = pd.Series(y, index=X.index).rank()
    assoc = rk.corrwith(yr).abs().fillna(0)
    reps = {}
    for k in np.unique(cl):
        mem = [cols[i] for i in range(len(cols)) if cl[i] == k]
        reps[k] = max(mem, key=lambda c: assoc[c])
    mant = set(reps.values())
    idx = {c: i for i, c in enumerate(cols)}
    tab = pd.DataFrame([dict(variavel=c, grupo_colin=int(cl[i]), n_no_grupo=int((cl == cl[i]).sum()),
                             representante=reps[cl[i]],
                             rho_com_representante=round(float(abs(rho[i, idx[reps[cl[i]]]])), 3),
                             assoc_AGB_spearman=round(float(assoc[c]), 3), mantida=int(c in mant))
                        for i, c in enumerate(cols)])
    return [c for c in cols if c in mant], tab


# ----------------------------------------------------------------------------
# MÉTRICAS
# ----------------------------------------------------------------------------
def _soma_por_ua(d):
    e = d["p"] - d["y"]
    g = pd.DataFrame({"ua": d["ua"], "n": 1.0, "sy": d["y"], "sy2": d["y"] ** 2,
                      "se": e, "se2": e ** 2}).groupby("ua").sum()
    return g.to_numpy()


def _r2_vies(S):
    n, sy, sy2, se, se2 = S.sum(axis=0)
    sst = sy2 - sy ** 2 / n
    return (1 - se2 / sst if sst > 0 else np.nan), se / n


def metricas(d, rng):
    out = {"n_amostras": len(d), "n_UA": d["ua"].nunique()}
    if len(d) < 3:
        return out
    por_rep = []
    for _, dr in d.groupby("rep"):
        y, p = dr["y"].to_numpy(), dr["p"].to_numpy()
        e = p - y
        sst = ((y - y.mean()) ** 2).sum()
        ok = y.std() > 0 and p.std() > 0
        row = dict(R2=1 - (e ** 2).sum() / sst if sst > 0 else np.nan,
                   Spearman=spearmanr(y, p)[0] if ok else np.nan,
                   r=np.corrcoef(y, p)[0, 1] if ok else np.nan,
                   RMSE=np.sqrt((e ** 2).mean()), vies=e.mean(),
                   inclinacao=np.polyfit(y, p, 1)[0] if y.std() > 0 else np.nan)
        for lo, hi in FAIXAS_OBS:
            m = (y >= lo) & (y < hi)
            row[f"vies_{lo}_{'inf' if np.isinf(hi) else int(hi)}"] = e[m].mean() if m.sum() >= 3 else np.nan
        por_rep.append(row)
    pr = pd.DataFrame(por_rep)
    out.update(pr.mean().to_dict())
    if len(pr) > 1:
        out["R2_sd_rep"] = pr["R2"].std()
    S = _soma_por_ua(d)
    nU = len(S)
    if nU >= 5 and BOOT:
        r2s, vs = [], []
        for _ in range(BOOT):
            a, b = _r2_vies(S[rng.integers(0, nU, nU)])
            r2s.append(a)
            vs.append(b)
        out["R2_ic_lo"], out["R2_ic_hi"] = np.nanpercentile(r2s, [2.5, 97.5])
        out["vies_ic_lo"], out["vies_ic_hi"] = np.nanpercentile(vs, [2.5, 97.5])
    return out


# ----------------------------------------------------------------------------
# CONTAGEM
# ----------------------------------------------------------------------------
def contagem(dados, g):
    linhas = []
    for res, df in dados.items():
        for (ano, bioma, g1), s in df.groupby(["_ano", "_bioma", "_g1"]):
            linhas.append(dict(resolucao=res, ano=int(ano), bioma=bioma, G1=g1,
                               n_UA=s["_ua"].nunique(), n_amostras=len(s), AGB_media=s["_y"].mean()))
    c = pd.DataFrame(linhas)
    c.to_csv(PASTA_SAIDA / "contagem.csv", index=False)
    r0 = 100 if 100 in dados else RESOLUCOES[0]
    print(f"\nUAs ({r0} m) por ano x G1:")
    print(c[c.resolucao == r0].pivot_table(index="ano", columns="G1", values="n_UA",
                                           aggfunc="sum", fill_value=0).to_string())
    print("\nPreditores por grupo:")
    print(pd.Series(g).value_counts().to_string())
    for t in RODAR_TESTES:
        print(f"  {t}: {len(preditores_teste(g, t))} preditores")
    return c


# ----------------------------------------------------------------------------
# EXPERIMENTO
# ----------------------------------------------------------------------------
def nome_config(res, teste):
    f = "todas" if FILTRO_TREINO is None else f"gt{int(round(FILTRO_TREINO * 100))}"
    return f"{res}m_{teste}_{f}" + ("_colin" if USAR_COLIN else "")


def mascaras(df, teste):
    """T1 treina e prediz só no G1; T2 em todas."""
    m = (df["_g1"] == 1).to_numpy() if teste == TESTE_G1 else np.ones(len(df), bool)
    m_treino = m.copy()
    if FILTRO_TREINO is not None:
        m_treino &= (df["_frac"] > FILTRO_TREINO).to_numpy()
    return m_treino, m


def params_rf(res, teste):
    p = dict(RF)
    arq = PASTA_SAIDA / "hiper_escolhidos.json"
    if USAR_HIPER and arq.exists():
        esc = json.loads(arq.read_text()).get(nome_config(res, teste))
        if esc:
            p.update(esc)
    return p


def selecionar(df, preds, linhas):
    if not USAR_COLIN:
        return preds
    sel, _ = colinearidade(df.loc[linhas, preds], df.loc[linhas, "_y"].to_numpy())
    return sel


def rodar_config(df, preds, dobras, teste, seed0, rf, so_g1=False):
    m_treino, m_pred = mascaras(df, TESTE_G1 if so_g1 else teste)
    y = df["_y"].to_numpy()
    oof, sel_log = [], []
    sel_fixa = None if COLIN_NA_DOBRA else selecionar(df, preds, m_treino)
    for rep, mapa in dobras.items():
        fold = df["_ua"].map(mapa).to_numpy()
        pred = np.full(len(df), np.nan)
        for k in range(K_DOBRAS):
            te = (fold == k) & m_pred
            tr = (fold != k) & m_treino
            if df.loc[tr, "_ua"].nunique() < MIN_UA_TREINO or te.sum() == 0:
                continue
            sel = sel_fixa if sel_fixa is not None else selecionar(df, preds, tr)
            sel_log.append(dict(rep=rep, dobra=k, n_pred=len(sel), preditores="|".join(sel)))
            m = RandomForestRegressor(random_state=seed0 + rep * 100 + k, **rf)
            m.fit(df.loc[tr, sel].to_numpy(np.float32), y[tr])
            pred[te] = m.predict(df.loc[te, sel].to_numpy(np.float32))
        o = df[["_ua", "_ano", "_bioma", "_uf", "_g1", "_y", "_frac"]].copy()
        o["p"], o["rep"], o["fold"] = pred, rep, fold
        oof.append(o[np.isfinite(pred)])
    return pd.concat(oof, ignore_index=True), pd.DataFrame(sel_log)


def importancia(df, preds, teste, res, rf):
    m_treino, _ = mascaras(df, teste)
    sel = selecionar(df, preds, m_treino)
    m = RandomForestRegressor(random_state=SEMENTE, **rf)
    m.fit(df.loc[m_treino, sel].to_numpy(np.float32), df.loc[m_treino, "_y"].to_numpy())
    return pd.DataFrame({"config": nome_config(res, teste), "resolucao": res, "teste": teste,
                         "preditor": sel, "grupo": [grupo_da_coluna(c) for c in sel],
                         "importancia": m.feature_importances_}).sort_values("importancia", ascending=False)


def avaliar(oof, res, teste, tempo):
    rng = np.random.default_rng(SEMENTE)
    linhas = []
    grupos = ([("ALL", None)]
              + [(f"bioma={b}", ("_bioma", b)) for b in sorted(oof["_bioma"].unique())]
              + [(f"ano={a}", ("_ano", a)) for a in sorted(oof["_ano"].dropna().unique())]
              + [(f"uf={u}", ("_uf", u)) for u in sorted(oof["_uf"].unique())])
    for al in ("G1", "G2"):
        if al == "G2" and teste == TESTE_G1:
            continue
        m_al = (oof["_g1"] == 1).to_numpy() if al == "G1" else np.ones(len(oof), bool)
        for av in AVAL_VEG:
            m_av = np.ones(len(oof), bool) if av is None else (oof["_frac"] > av).to_numpy()
            for gnome, gfil in grupos:
                m_g = np.ones(len(oof), bool) if gfil is None else (oof[gfil[0]] == gfil[1]).to_numpy()
                s = oof[m_al & m_av & m_g]
                if s.empty:
                    continue
                mt = metricas(pd.DataFrame({"ua": s["_ua"], "y": s["_y"], "p": s["p"], "rep": s["rep"]}), rng)
                mt.update(config=nome_config(res, teste), resolucao=res, teste=teste,
                          aval_linhas=al, aval_veg="todas" if av is None else f">{av:.2f}",
                          grupo_aval=gnome, status="ok" if mt["n_UA"] >= MIN_UA_AVAL else "poucas_UA",
                          K=K_DOBRAS, repeticoes=REPETICOES, segundos=round(tempo, 1))
                linhas.append(mt)
    cols = ["config", "resolucao", "teste", "aval_linhas", "aval_veg", "grupo_aval", "status",
            "n_UA", "n_amostras", "R2", "R2_ic_lo", "R2_ic_hi", "vies", "vies_ic_lo", "vies_ic_hi",
            "RMSE", "Spearman", "r", "inclinacao"]
    t = pd.DataFrame(linhas)
    return t[[c for c in cols if c in t.columns] + [c for c in t.columns if c not in cols]]


def preparar():
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    dados = carregar()
    g = grupos_preditores(dados)
    dados, dobras = universo_e_dobras(dados)
    return dados, g, dobras


def colin_tabelas():
    # só relatório: mostra quais variáveis seriam redundantes, não muda o 'rodar'
    dados, g, _ = preparar()
    for res in RESOLUCOES:
        for teste in RODAR_TESTES:
            df = dados[res]
            preds = preditores_teste(g, teste)
            m_treino, _ = mascaras(df, teste)
            sel, tab = colinearidade(df.loc[m_treino, preds], df.loc[m_treino, "_y"].to_numpy())
            nome = f"{res}m_{teste}"
            tab["grupo"] = tab["variavel"].map(grupo_da_coluna)
            tab.sort_values(["grupo_colin", "mantida"], ascending=[True, False]).to_csv(
                PASTA_SAIDA / f"colinearidade_{nome}.csv", index=False)
            print(f"{nome}: {len(preds)} -> {len(sel)} preditores (|rho| >= {COLIN_LIMIAR})")
            print("   mantidos por grupo:", tab[tab.mantida == 1]["grupo"].value_counts().to_dict())


def bandas_mapa(teste="T2_semPAL"):
    """Gera exp_ifn_v3/bandas_mapa.js: bandas do modelo final (todas as linhas do teste; com USAR_COLIN,
    só as representantes da colinearidade) e hiperparâmetros, prontos para colar no 07_mapa_IFN_v3_cartas.js."""
    dados, g, _ = preparar()
    arq_j = PASTA_SAIDA / "hiper_escolhidos.json"
    esc = json.loads(arq_j.read_text()) if arq_j.exists() else {}
    bandas, rfjs = {}, {}
    for res in RESOLUCOES:
        df = dados[res]
        preds = preditores_teste(g, teste)
        m_treino, _ = mascaras(df, teste)
        sel = selecionar(df, preds, m_treino)
        bandas[res] = sel
        nome = nome_config(res, teste)
        h = esc.get(nome) or esc.get(nome.replace("_colin", "")) or {}
        mf = h.get("max_features", RF["max_features"])
        vps = int(round(np.sqrt(len(sel)))) if mf == "sqrt" else max(1, int(round(float(mf) * len(sel))))
        rfjs[res] = dict(trees=RF["n_estimators"], minLeaf=int(h.get("min_samples_leaf", RF["min_samples_leaf"])),
                         bag=RF["max_samples"], variablesPerSplit=vps, seed=SEMENTE)
        print(f"{res} m · {teste}{' (colinearidade)' if USAR_COLIN else ''}: {len(sel)} bandas | RF {rfjs[res]}")
    linhas = ["// Gerado por 06_rf_IFN_v3_testes.py bandas_mapa — cole no PARAM do 07_mapa_IFN_v3_cartas.js",
              f"// teste: {teste} | colinearidade: {'sim, |rho| >= ' + str(COLIN_LIMIAR) if USAR_COLIN else 'não (todas)'}",
              "  bandas: {"]
    for res in RESOLUCOES:
        lista = ", ".join(f"'{b}'" for b in bandas[res])
        linhas.append(f"    {res}: [{lista}],")
    linhas.append("  },")
    linhas.append("  rf: {")
    for res in RESOLUCOES:
        r = rfjs[res]
        linhas.append(f"    {res}: {{trees: {r['trees']}, minLeaf: {r['minLeaf']}, bag: {r['bag']}, "
                      f"variablesPerSplit: {r['variablesPerSplit']}, seed: {r['seed']}}},")
    linhas.append("  },")
    out = PASTA_SAIDA / "bandas_mapa.js"
    out.write_text("\n".join(linhas), encoding="utf-8")
    print(f"\nArquivo: {out}  (copie o conteúdo para o PARAM do script de mapa)")


def hiper():
    dados, g, dobras = preparar()
    arq = PASTA_SAIDA / "hiperparametros.csv"
    arq_j = PASTA_SAIDA / "hiper_escolhidos.json"
    escolhidos = json.loads(arq_j.read_text()) if arq_j.exists() else {}
    combos = list(itertools.product(HIPER_GRADE["max_features"], HIPER_GRADE["min_samples_leaf"],
                                    HIPER_GRADE["max_depth"]))
    mapa = dobras[0]                                     # uma repetição só (custo)
    for res in RESOLUCOES:
        for teste in RODAR_TESTES:
            nome = nome_config(res, teste)
            if nome in escolhidos:
                print(f"{nome}: já escolhido {escolhidos[nome]}")
                continue
            df = dados[res]
            m_treino, m_pred = mascaras(df, teste)
            sel = selecionar(df, preditores_teste(g, teste), m_treino)
            X = df[sel].to_numpy(np.float32)
            y = df["_y"].to_numpy()
            fold = df["_ua"].map(mapa).to_numpy()
            print(f"\n{nome}: {len(sel)} preditores, {len(combos)} combinações ...")
            t0 = time.time()
            linhas = []
            for mf, ml, md in combos:
                rmse, r2, vies = [], [], []
                for k in range(K_DOBRAS):
                    te = (fold == k) & m_pred
                    tr = (fold != k) & m_treino
                    m = RandomForestRegressor(n_estimators=HIPER_ARVORES, max_features=mf, min_samples_leaf=ml,
                                              max_depth=md, max_samples=RF["max_samples"], bootstrap=True,
                                              n_jobs=-1, random_state=SEMENTE + k)
                    m.fit(X[tr], y[tr])
                    e = m.predict(X[te]) - y[te]
                    rmse.append(np.sqrt((e ** 2).mean()))
                    r2.append(1 - (e ** 2).sum() / ((y[te] - y[te].mean()) ** 2).sum())
                    vies.append(e.mean())
                linhas.append(dict(config=nome, resolucao=res, teste=teste, max_features=str(mf),
                                   min_samples_leaf=ml, max_depth=-1 if md is None else md,
                                   RMSE=np.mean(rmse), RMSE_ep=np.std(rmse, ddof=1) / np.sqrt(K_DOBRAS),
                                   R2=np.mean(r2), vies=np.mean(vies)))
            t = pd.DataFrame(linhas).sort_values("RMSE").reset_index(drop=True)
            t.to_csv(arq, mode="a", header=not arq.exists(), index=False)
            melhor = t.iloc[0]
            cand = t[t.RMSE <= melhor.RMSE * (1 + TOL_REL)].copy()
            cand["prof"] = cand["max_depth"].replace(-1, 9999)
            cand["mfn"] = cand["max_features"].map(lambda v: np.sqrt(len(sel)) / len(sel) if v == "sqrt" else float(v))
            e = cand.sort_values(["min_samples_leaf", "prof", "mfn"], ascending=[False, True, True]).iloc[0]
            esc = dict(max_features=(e.max_features if e.max_features == "sqrt" else float(e.max_features)),
                       min_samples_leaf=int(e.min_samples_leaf),
                       max_depth=None if e.max_depth < 0 else int(e.max_depth))
            escolhidos[nome] = esc
            arq_j.write_text(json.dumps(escolhidos, indent=2))
            print(f"   melhor RMSE {melhor.RMSE:.2f} (R² {melhor.R2:.3f}) | escolhido (até {TOL_REL:.0%} do melhor): "
                  f"{esc} -> RMSE {e.RMSE:.2f}, R² {e.R2:.3f} | {time.time() - t0:.0f}s")


# ----------------------------------------------------------------------------
# TRANSFERÊNCIA: treina só no G1 e prevê as UAs fora dele (2013–2014, 2023–2024)
# ----------------------------------------------------------------------------
def _troca_prox(df, preds):
    """Matriz de previsão em que PALSAR/S1/CCI do ano são trocados pelo *_prox (só na PREVISÃO)."""
    X = df[preds].copy()
    trocadas = []
    for c in preds:
        if grupo_da_coluna(c) in ("pal_orig", "s1_orig", "cci_orig") and f"{c}_prox" in df.columns:
            X[c] = df[f"{c}_prox"]
            trocadas.append(c)
    return X, trocadas


def transferencia():
    """Treina com as UAs do G1 (covariáveis do ano certo) e prevê as UAs fora do G1.
    T1_orig: na previsão, o radar do ano (que não existe) é trocado pelo do ano mais próximo (*_prox).
    T2_semPAL: usa as próprias covariáveis do ano. Mesmo treino e mesmo teste para os dois.
    Para os T2, também roda a validação cruzada do G1 treinando só com o G1 (oof/cvG1_*)."""
    dados, g, dobras = preparar()
    (PASTA_SAIDA / "oof").mkdir(parents=True, exist_ok=True)
    arq = PASTA_SAIDA / "metricas_transferencia.csv"
    linhas = []
    for res in RESOLUCOES:
        df = dados[res]
        tr = (df["_g1"] == 1).to_numpy()
        te = ~tr
        if FILTRO_TREINO is not None:
            tr &= (df["_frac"] > FILTRO_TREINO).to_numpy()
        for teste in RODAR_TESTES:
            preds = preditores_teste(g, teste)
            rf = params_rf(res, teste)
            Xte, trocadas = _troca_prox(df.loc[te], preds) if teste == TESTE_G1 else (df.loc[te, preds], [])
            if trocadas:
                print(f"  {res} m {teste}: {len(trocadas)} covariáveis do ano trocadas por *_prox na previsão")
            oof = []
            for rep in range(REPETICOES):
                mdl = RandomForestRegressor(random_state=SEMENTE + rep, **rf)
                mdl.fit(df.loc[tr, preds].to_numpy(np.float32), df.loc[tr, "_y"].to_numpy())
                o = df.loc[te, ["_ua", "_ano", "_bioma", "_uf", "_g1", "_y", "_frac"]].copy()
                o["p"], o["rep"], o["fold"] = mdl.predict(Xte.to_numpy(np.float32)), rep, -1
                oof.append(o)
            oof = pd.concat(oof, ignore_index=True)
            nome = f"transf_{nome_config(res, teste)}"
            # validação cruzada nas UAs do G1 treinando SÓ com o G1 (o T1 já é assim no 'rodar'),
            # para o mapa juntar G1 e fora do G1 nas mesmas condições de treino
            if teste != TESTE_G1:
                arq_cv = PASTA_SAIDA / "oof" / f"cvG1_{nome_config(res, teste)}.csv.gz"
                if not arq_cv.exists():
                    cv, _ = rodar_config(df, preds, dobras, teste, SEMENTE, rf, so_g1=True)
                    cv.to_csv(arq_cv, index=False)
                    e = cv.groupby("_ua").apply(lambda d: (d.p - d._y).mean())
                    print(f"  cvG1_{nome_config(res, teste)}: validação cruzada só G1, viés {e.mean():+.1f}")
            oof.to_csv(PASTA_SAIDA / "oof" / f"{nome}.csv.gz", index=False)
            rng = np.random.default_rng(SEMENTE)
            grupos = ([("ALL", None)] + [(f"ano={a}", ("_ano", a)) for a in sorted(oof["_ano"].dropna().unique())]
                      + [(f"uf={u}", ("_uf", u)) for u in sorted(oof["_uf"].unique())])
            for gnome, gfil in grupos:
                s_ = oof if gfil is None else oof[oof[gfil[0]] == gfil[1]]
                mt = metricas(pd.DataFrame({"ua": s_["_ua"], "y": s_["_y"], "p": s_["p"], "rep": s_["rep"]}), rng)
                mt.update(config=nome, resolucao=res, teste=teste, grupo_aval=gnome,
                          status="ok" if mt["n_UA"] >= MIN_UA_AVAL else "poucas_UA")
                linhas.append(mt)
            k = [l for l in linhas if l["config"] == nome and l["grupo_aval"] == "ALL"][0]
            print(f"  {nome}: n_UA={k['n_UA']} RMSE={k.get('RMSE', np.nan):.1f} viés={k.get('vies', np.nan):+.1f} "
                  f"R²={k.get('R2', np.nan):.3f}")
    t = pd.DataFrame(linhas)
    cols = ["config", "resolucao", "teste", "grupo_aval", "status", "n_UA", "n_amostras", "RMSE", "vies",
            "vies_ic_lo", "vies_ic_hi", "R2", "R2_ic_lo", "R2_ic_hi"]
    t = t[[c for c in cols if c in t.columns] + [c for c in t.columns if c not in cols]]
    t.to_csv(arq, index=False)
    print(f"\nTabela: {arq}")


# ----------------------------------------------------------------------------
# REGIONAL: um modelo por UF (UAs da UF + vizinhas a até X km), mesmas dobras do global
# ----------------------------------------------------------------------------
def _coord_ua(df):
    c = df.groupby("_ua")[["lon", "lat"]].mean()
    return c


def _pool_regiao(df, reg, buffer_km, coord):
    """UAs da região + UAs de outras regiões a até buffer_km de alguma UA da região."""
    uas_reg = df.loc[df[REG_COL] == reg, "_ua"].unique()
    if buffer_km <= 0:
        return set(uas_reg)
    from sklearn.neighbors import BallTree
    cr = coord.loc[uas_reg]
    bt = BallTree(np.deg2rad(cr[["lat", "lon"]].to_numpy()), metric="haversine")
    outras = coord.drop(index=uas_reg)
    d, _ = bt.query(np.deg2rad(outras[["lat", "lon"]].to_numpy()), k=1)
    viz = outras.index[d[:, 0] * 6371.0 <= buffer_km]
    return set(uas_reg) | set(viz)


def regional():
    """Para cada UF: treina só com as UAs dela (+ vizinhas até X km) e prevê as UAs da UF.
    T1_orig: validação cruzada no G1 (treino só G1) + UAs fora do G1 por transferência (radar *_prox na previsão).
    T2: validação cruzada em todas as UAs. Mesmas dobras e mesmos hiperparâmetros do modelo global."""
    dados, g, dobras = preparar()
    (PASTA_SAIDA / "oof").mkdir(parents=True, exist_ok=True)
    for res in RESOLUCOES:
        df = dados[res]
        coord = _coord_ua(df)
        y = df["_y"].to_numpy()
        regs = sorted(df[REG_COL].dropna().unique())
        for teste in RODAR_TESTES:
            preds = preditores_teste(g, teste)
            rf = params_rf(res, teste)
            for bkm in REG_BUFFERS_KM:
                nome = f"reg_{nome_config(res, teste)}_b{int(bkm)}"
                arq = PASTA_SAIDA / "oof" / f"{nome}.csv.gz"
                if arq.exists():
                    print(f"  {nome}: já feito")
                    continue
                t0 = time.time()
                m_treino_g, m_pred_g = mascaras(df, teste)          # T1: só G1; T2: todas
                saida, resumo = [], []
                for reg in regs:
                    pool = _pool_regiao(df, reg, bkm, coord)
                    em_pool = df["_ua"].isin(pool).to_numpy()
                    da_reg = (df[REG_COL] == reg).to_numpy()
                    n_pool = df.loc[em_pool & m_treino_g, "_ua"].nunique()
                    if n_pool < REG_MIN_UA:
                        resumo.append(f"{reg}:{n_pool}(global)")
                        continue                                    # fica com o global (preenchido depois)
                    resumo.append(f"{reg}:{n_pool}")
                    for rep, mapa in dobras.items():
                        fold = df["_ua"].map(mapa).to_numpy()
                        pred = np.full(len(df), np.nan)
                        for k in range(K_DOBRAS):
                            te = (fold == k) & da_reg & m_pred_g
                            tr = (fold != k) & em_pool & m_treino_g
                            if te.sum() == 0 or df.loc[tr, "_ua"].nunique() < 10:
                                continue
                            mdl = RandomForestRegressor(random_state=SEMENTE + rep * 100 + k, **rf)
                            mdl.fit(df.loc[tr, preds].to_numpy(np.float32), y[tr])
                            pred[te] = mdl.predict(df.loc[te, preds].to_numpy(np.float32))
                        # T1: UAs da região fora do G1 -> modelo com todo o G1 do pool, radar *_prox na previsão
                        if teste == TESTE_G1:
                            fora = da_reg & (df["_g1"] == 0).to_numpy()
                            if fora.any():
                                tr = em_pool & m_treino_g
                                mdl = RandomForestRegressor(random_state=SEMENTE + rep, **rf)
                                mdl.fit(df.loc[tr, preds].to_numpy(np.float32), y[tr])
                                Xf, _ = _troca_prox(df.loc[fora], preds)
                                pred[fora] = mdl.predict(Xf.to_numpy(np.float32))
                        o = df[["_ua", "_ano", "_bioma", "_uf", "_g1", "_y", "_frac"]].copy()
                        o["p"], o["rep"], o["fold"], o["regiao_modelo"] = pred, rep, fold, reg
                        saida.append(o[np.isfinite(pred)])
                out = pd.concat(saida, ignore_index=True) if saida else pd.DataFrame()
                out.to_csv(arq, index=False)
                e = (out.p - out._y) if len(out) else pd.Series(dtype=float)
                print(f"  {nome}: {out['_ua'].nunique() if len(out) else 0} UAs previstas | viés {e.mean():+.1f} | "
                      f"RMSE {np.sqrt((e ** 2).mean()):.1f} | {time.time() - t0:.0f}s\n     UAs no treino: {' '.join(resumo)}")


def rodar(so=None):
    dados, g, dobras = preparar()
    (PASTA_SAIDA / "oof").mkdir(parents=True, exist_ok=True)
    contagem(dados, g)

    configs = [(res, t) for res in RESOLUCOES for t in RODAR_TESTES]
    if so:
        configs = [so]
    arq = PASTA_SAIDA / "metricas.csv"
    arq_imp = PASTA_SAIDA / "importancia.csv"
    arq_sel = PASTA_SAIDA / "selecao_dobras.csv"
    feitos = set(pd.read_csv(arq)["config"]) if arq.exists() else set()

    for i, (res, teste) in enumerate(configs, 1):
        nome = nome_config(res, teste)
        if nome in feitos:
            print(f"[{i}/{len(configs)}] {nome}: já feito")
            continue
        preds = preditores_teste(g, teste)
        rf = params_rf(res, teste)
        print(f"\n[{i}/{len(configs)}] {nome}: {len(preds)} preditores | RF {rf} ...")
        t0 = time.time()
        df = dados[res]
        oof, sel_log = rodar_config(df, preds, dobras, teste, SEMENTE, rf)
        if oof.empty:
            print("   sem predições")
            continue
        if USAR_COLIN and len(sel_log):
            sel_log.insert(0, "config", nome)
            sel_log.to_csv(arq_sel, mode="a", header=not arq_sel.exists(), index=False)
            print(f"   colinearidade: {len(preds)} -> {sel_log.n_pred.min()}–{sel_log.n_pred.max()} preditores por dobra")
        oof.to_csv(PASTA_SAIDA / "oof" / f"{nome}.csv.gz", index=False)
        tab = avaliar(oof, res, teste, time.time() - t0)
        tab.to_csv(arq, mode="a", header=not arq.exists(), index=False)
        importancia(df, preds, teste, res, rf).to_csv(arq_imp, mode="a", header=not arq_imp.exists(), index=False)
        for al in ("G1", "G2"):
            k = tab[(tab.aval_linhas == al) & (tab.aval_veg == "todas") & (tab.grupo_aval == "ALL")]
            if len(k):
                k = k.iloc[0]
                print(f"   aval {al}: n_UA={int(k.n_UA)} R²={k.R2:.3f} viés={k.vies:+.1f} RMSE={k.RMSE:.1f}")
        print(f"   ({time.time() - t0:.0f}s)")

    if arq.exists():
        t = pd.read_csv(arq)
        r = t[(t.aval_veg == "todas") & (t.grupo_aval == "ALL")]
        print("\nResumo (R² | viés), aval_veg = todas, ALL:")
        print(r.pivot_table(index=["resolucao", "config"], columns="aval_linhas",
                            values=["R2", "RMSE", "vies", "n_UA"]).round(3).to_string())
    print(f"\nTabelas: {arq} | {arq_imp}")


# ----------------------------------------------------------------------------
if __name__ == "__main__":
    if tuple(int(v) for v in sklearn.__version__.split(".")[:2]) < (1, 4):
        raise SystemExit("Precisa do scikit-learn >= 1.4 (Random Forest com valores faltantes). "
                         "Atualize: pip install -U scikit-learn")
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    modo = sys.argv[1] if len(sys.argv) > 1 else "rodar"
    if modo == "baixar":
        baixar()
    elif modo == "contar":
        d, g, _ = preparar()
        contagem(d, g)
    elif modo == "colin":
        colin_tabelas()
    elif modo == "bandas_mapa":
        bandas_mapa(sys.argv[2] if len(sys.argv) > 2 else "T2_semPAL")
    elif modo == "regional":
        regional()
    elif modo == "transf":
        transferencia()
    elif modo == "hiper":
        hiper()
    elif modo == "rodar":
        so = (int(sys.argv[2]), sys.argv[3]) if len(sys.argv) == 4 else None
        rodar(so)
    else:
        raise SystemExit(__doc__)