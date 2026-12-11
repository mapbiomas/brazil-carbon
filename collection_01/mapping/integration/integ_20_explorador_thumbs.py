"""Miniaturas do explorador para a integração v1 e as entradas como entram nela (usuário 11/12/2026 ~14h50).
Adaptado de carboncal_2-0/explorador-biomassa-fonte/mapas_thumbs.py (mesma escala v2.3, recortes e contornos);
só leitura no GEE (getThumbURL). Saída: ../figuras/explorador_mapas/<camada>/<recorte>_<ano>.png + indice.json (só destas camadas).
Uso: py integ_20_explorador_thumbs.py tudo [camada ...] | pares [camada ...]
"""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import ee
ee.Initialize(project="mapbiomas-brazil")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import integ_01_beta_v1_0 as I1

SAIDA = Path(__file__).resolve().parent.parent / "figuras" / "explorador_mapas"
_simp = lambda f: f.setGeometry(f.geometry().simplify(2000))
UFS = ee.FeatureCollection("projects/ee-ipam/assets/IBGE/IBGE_BR_UF_2025").map(_simp)
BIOMAS = ee.FeatureCollection("projects/ee-ipam/assets/IBGE/limite_biomas_IBGE_2026").map(_simp)
NOME_BIOMA = {1: "Amazônia", 2: "Caatinga", 3: "Cerrado", 4: "Mata Atlântica", 5: "Pampa", 6: "Pantanal"}
SIGLAS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
          "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]
QUEBRAS = [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]
CORES = ["d9d9d4", "fdf0c3", "f3e684", "d5e343", "9ed037", "5bbf3d", "26b666", "059f80", "048f8b", "037987", "02617c",
         "024569", "1b2f5b"]
ANOS = list(range(2013, 2026))
_BIO26 = ee.FeatureCollection(I1.AUX + "biomas_ibge_2026")


def _herb_v5(a):
    """Herbáceas como entram na integração: Jong Bagé na Mata Atlântica e no Pampa, Jong CD no resto (cartas v5)."""
    cd, bg = I1.banda(I1.HERB_CD, a), I1.banda(I1.HERB_BAGE, a)
    mp = ee.Image(0).paint(_BIO26.filter(ee.Filter.inList("NM_BIOMA", ["Mata Atlântica", "Pampa"])), 1).eq(1)
    return cd.where(mp, bg).updateMask(cd.mask().gt(0).And(mp.Not()).Or(bg.mask().gt(0).And(mp)))


F = I1.FLORESTA
CAMADAS = {
    "integrado_beta_v1_0_base": (I1.R + "public_final_assets/integrado/carbono_agb_integrado_beta_v1_0", "agb_{ano}", ANOS, None),
    "entrada_floresta_amazonia_v1": (F["Amazônia"][0], F["Amazônia"][1].replace("{y}", "{ano}"), ANOS, "amazonia"),
    "entrada_floresta_cerrado_v1": (F["Cerrado"][0], F["Cerrado"][1].replace("{y}", "{ano}"), ANOS, "cerrado"),
    "entrada_floresta_caatinga_v1": (F["Caatinga"][0], F["Caatinga"][1].replace("{y}", "{ano}"), ANOS, "caatinga"),
    "entrada_floresta_mata_atlantica_v3": (F["Mata Atlântica"][0], F["Mata Atlântica"][1].replace("{y}", "{ano}"), ANOS, "mata_atlantica"),
    "entrada_floresta_pampa_v3": (F["Pampa"][0], F["Pampa"][1].replace("{y}", "{ano}"), ANOS, "pampa"),
    "entrada_herbaceas_v5": (_herb_v5, None, ANOS, None),
    "entrada_pastagem_lapig_ugpp_v1": (I1.PAST[0], I1.PAST[1].replace("{y}", "{ano}"), ANOS, None),
    "entrada_agricultura_embrapa_v2": (I1.AGRI[0], I1.AGRI[1].replace("{y}", "{ano}"), ANOS, None),
}


# estados com mais de um bioma (dados.json do v2, integrado v0_2_pre 2024): só esses pares ganham miniatura própria;
# num estado de um bioma só, o mapa do estado já é o recorte
PARES = {"AL": [2, 4], "BA": [2, 3, 4], "GO": [3, 4], "MA": [1, 3], "MG": [2, 3, 4], "MS": [3, 4, 6], "MT": [1, 3, 6], "PA": [1, 3],
         "PB": [2, 4], "PE": [2, 4], "PI": [2, 3], "PR": [3, 4], "RN": [2, 4], "RO": [1, 3], "RS": [4, 5], "SE": [2, 4], "SP": [3, 4], "TO": [1, 3]}


def recortes_pares(so=None):
    """(id, geometria do recorte, contornos=None, 'par'): bioma × estado; a máscara sai do paint dos dois limites."""
    cods = None if not so else {"cerrado": [3], "caatinga": [2], "pampa": [5], "amazonia": [1], "mata_atlantica": [4], "bap": [6, 3, 1]}[so]
    out = []
    for uf, bs in PARES.items():
        for c in bs:
            if cods and c not in cods: continue
            if so == "bap" and uf not in ("MS", "MT"): continue   # a BAP só cobre MS e MT
            bio = BIOMAS.filter(ee.Filter.eq("CD_BIOMA", str(c)))
            est = UFS.filter(ee.Filter.eq("SIGLA_UF", uf))
            out.append(("b%d-uf-%s" % (c, uf), (bio, est), None, "par"))
    return out


def recortes(so=None):
    out = [("BR", BIOMAS.geometry().dissolve(2000).simplify(2000), BIOMAS, "biomas")]
    for c, n in NOME_BIOMA.items():
        out.append(("b%d" % c, BIOMAS.filter(ee.Filter.eq("CD_BIOMA", str(c))).geometry(), UFS, "ufs"))
    for s in SIGLAS:
        out.append(("uf-" + s, UFS.filter(ee.Filter.eq("SIGLA_UF", s)).geometry(), BIOMAS, "biomas"))
    if so:  # só o bioma da camada e as UFs que o tocam
        cods = {"cerrado": [3], "caatinga": [2], "pampa": [5], "amazonia": [1], "mata_atlantica": [4], "bap": [6, 3, 1]}[so]   # BAP: Pantanal + planalto (Cerrado, Amazônia)
        bio = BIOMAS.filter(ee.Filter.eq("CD_BIOMA", str(cods[0]))).geometry()
        toca = set(UFS.filterBounds(bio).aggregate_array("SIGLA_UF").getInfo())
        out = [r for r in out if r[0] == "BR" or r[0] in ["b%d" % c for c in cods] or (r[0].startswith("uf-") and r[0][3:] in toca)]
    return out


def classes(img):
    c = ee.Image(0).where(img.gt(0), 1)
    for i, q in enumerate(QUEBRAS):
        c = c.where(img.gt(q), i + 2)
    return c.updateMask(img.mask()).rename("c")


def url(camada, ano, geom, contornos):
    asset, banda, _, _ = CAMADAS[camada]
    if callable(asset):
        im = asset(ano)
    else:
        im = ee.Image(asset)
        im = im.select(banda.format(ano=ano)) if isinstance(banda, str) else im.select(banda)
    vis = classes(im).visualize(min=0, max=len(CORES) - 1, palette=CORES)
    if isinstance(geom, tuple):   # bioma × estado: máscara por paint + updateMask (sem clip)
        bio, est = geom
        masc = ee.Image().byte().paint(bio, 1).And(ee.Image().byte().paint(est, 1))
        borda = (ee.Image().byte().paint(bio, 1, 2).updateMask(ee.Image().byte().paint(est, 1)).unmask(0)
                 .Or(ee.Image().byte().paint(est, 1, 2).updateMask(ee.Image().byte().paint(bio, 1)).unmask(0)))
        final = vis.updateMask(masc).blend(borda.selfMask().visualize(palette=["2a2119"]))
        regiao = bio.geometry().intersection(est.geometry(), 1000).bounds(maxError=1000)
        return final.getThumbURL({"region": regiao, "dimensions": 760, "format": "png"})
    linhas = ee.Image().byte().paint(contornos, 1, 1).visualize(palette=["4d4d4a"], opacity=0.7)
    borda = ee.Image().byte().paint(ee.FeatureCollection([ee.Feature(geom)]), 1, 2).visualize(palette=["2a2119"])
    final = vis.blend(linhas.clip(geom)).clip(geom).blend(borda)
    return final.getThumbURL({"region": geom.bounds(maxError=1000), "dimensions": 760, "format": "png"})


def _quantizar(arq):
    """64 cores com transparência: ~1/2 do tamanho, sem perda visível nas 13 classes da escala v2.3."""
    from PIL import Image
    Image.open(arq).convert("RGBA").quantize(64, method=Image.Quantize.FASTOCTREE).save(arq, optimize=True)


def um(camada, rid, geom, cont, ano):
    arq = SAIDA / camada / f"{rid}_{ano}.png"
    if arq.exists():
        return arq, "já"
    for t in range(3):
        try:
            u = url(camada, ano, geom, cont)
            with urllib.request.urlopen(u, timeout=300) as r:
                dados = r.read()
            arq.parent.mkdir(parents=True, exist_ok=True)
            arq.write_bytes(dados)
            _quantizar(arq)
            return arq, "ok"
        except Exception as e:
            err = str(e)[:140]
            if "exceeds" in err: break
            time.sleep(4 * (t + 1))
    return arq, "ERRO " + err


def tudo(camadas):
    jobs = []
    for cam in camadas:
        _, _, anos, so = CAMADAS[cam]
        if isinstance(anos, str) and anos.startswith("colecao:"):   # anos = imagens que já existem na coleção
            nomes = [a["name"] for a in ee.data.listAssets({"parent": anos.split(":", 1)[1]}).get("assets", [])]
            anos = sorted(int(n.rsplit("_", 1)[-1]) for n in nomes if n.rsplit("_", 1)[-1].isdigit())
            print(cam, "anos na coleção:", anos, flush=True)
        for rid, geom, cont, _ in recortes(so):
            for a in anos:
                jobs.append((cam, rid, geom, cont, a))
    print("mapas:", len(jobs), flush=True)
    feitos, t0 = 0, time.time()
    with ThreadPoolExecutor(8) as ex:
        for fu in as_completed([ex.submit(um, *j) for j in jobs]):
            arq, st = fu.result(); feitos += 1
            if st.startswith("ERRO") or feitos % 50 == 0:
                print(feitos, "/", len(jobs), arq.name, st, "| %.0f s" % (time.time() - t0), flush=True)
    # índice dos arquivos para a página saber o que existe
    idx = {c.name: sorted(p.stem for p in c.glob("*.png")) for c in SAIDA.iterdir() if c.is_dir()}
    (SAIDA / "indice.json").write_text(json.dumps(idx), encoding="utf-8")
    print("FIM", flush=True)


def pares(args):
    """Miniaturas bioma × estado. --contar só conta; --anos=2024,2025 limita os anos."""
    op = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in args if a.startswith("--"))
    camadas = [a for a in args if not a.startswith("--")] or list(CAMADAS)
    so_anos = [int(x) for x in op["anos"].split(",")] if "anos" in op else None
    jobs = []
    for cam in camadas:
        _, _, anos, so = CAMADAS[cam]
        if isinstance(anos, str):
            nomes = [a["name"] for a in ee.data.listAssets({"parent": anos.split(":", 1)[1]}).get("assets", [])]
            anos = sorted(int(n.rsplit("_", 1)[-1]) for n in nomes if n.rsplit("_", 1)[-1].isdigit())
        if so_anos: anos = [a for a in anos if a in so_anos]
        for rid, geom, cont, _ in recortes_pares(so):
            for a in anos:
                if not (SAIDA / cam / f"{rid}_{a}.png").exists():
                    jobs.append((cam, rid, geom, cont, a))
    print("miniaturas novas:", len(jobs), flush=True)
    if "contar" in op: return
    feitos, t0 = 0, time.time()
    with ThreadPoolExecutor(8) as ex:
        for fu in as_completed([ex.submit(um, *j) for j in jobs]):
            arq, st = fu.result(); feitos += 1
            if st.startswith("ERRO") or feitos % 50 == 0 or len(jobs) < 50:
                print(feitos, "/", len(jobs), arq.name, st, "| %.0f s" % (time.time() - t0), flush=True)
    idx = {c.name: sorted(p.stem for p in c.glob("*.png")) for c in SAIDA.iterdir() if c.is_dir()}
    (SAIDA / "indice.json").write_text(json.dumps(idx), encoding="utf-8")
    print("FIM", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["pares"]:
        pares(sys.argv[2:])
    elif sys.argv[1:2] == ["teste"]:
        r = recortes()[0]
        for cam in sys.argv[2:] or ["integrado_beta_v1_0_base"]:
            t0 = time.time(); print(um(cam, r[0], r[1], r[2], 2025), "%.1f s" % (time.time() - t0), flush=True)
    else:
        tudo(sys.argv[2:] or list(CAMADAS))
