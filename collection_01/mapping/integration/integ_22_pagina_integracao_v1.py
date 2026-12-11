"""Página "Integração v1" do explorador (usuário 11/12/2026 ~15h15): publicar o integrado SEM FILTRO numa caixa própria,
informando que é a versão bruta; as versões filtradas (_ft01, _ft02) entram depois na mesma página.

Entrada: ../figuras/estatisticas_explorador_fontes/explorador_fontes_{etapa}_{ano}.csv (integ_19) e as miniaturas de
../figuras/explorador_mapas/ (integ_20). Saída, dentro do clone do carboncal_2-0 (arg 1 = pasta docs/explorador-biomassa):
  integracao-v1/index.html, integracao-v1/dados.json e mapas/<camada>/ + mapas/indice.json atualizados.
Estilo: o mesmo da página de agricultura (cabeçalho copiado dela) e o topo compartilhado (topo.js).

Uso: py integ_22_pagina_integracao_v1.py <docs/explorador-biomassa> [--etapas base]
"""
import csv, glob, json, os, re, shutil, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EST = AQUI.parent / 'figuras' / 'estatisticas_explorador_fontes'
MAPAS = AQUI.parent / 'figuras' / 'explorador_mapas'
ANOS = list(range(2013, 2026))
FONTES = {0: 'Sem valor', 1: 'Floresta · GT Amazônia (EBA v1)', 2: 'Floresta · GT Cerrado (IFN v1)',
          3: 'Floresta · GT Caatinga v1', 4: 'Floresta · GT Mata Atlântica (IFN v3)', 5: 'Floresta · GT Pampa (IFN v3)',
          10: 'GT Pantanal · BAP (floresta + herbáceo)', 20: 'Herbáceas v5 · Jong (Carbon Data)',
          21: 'Herbáceas v5 · Jong (Bagé)', 30: 'Pastagem e mosaico · LAPIG uGPP v1', 40: 'Agricultura · Embrapa v2',
          90: 'Zero por regra (sem vegetação)'}
CAMADA_FONTE = {1: 'entrada_floresta_amazonia_v1', 2: 'entrada_floresta_cerrado_v1', 3: 'entrada_floresta_caatinga_v1',
                4: 'entrada_floresta_mata_atlantica_v3', 5: 'entrada_floresta_pampa_v3', 10: 'pantanal_bap_total_v1',
                20: 'entrada_herbaceas_v5', 21: 'entrada_herbaceas_v5', 30: 'entrada_pastagem_lapig_ugpp_v1',
                40: 'entrada_agricultura_embrapa_v2'}
ETAPAS = {'base': ('integrado_beta_v1_0_base', 'Versão bruta (sem filtros)'),
          'ft01': ('integrado_beta_v1_0_ft01', 'Com o filtro temporal (_ft01)'),
          'ft02': ('integrado_beta_v1_0_ft02', 'Final: filtros temporal e espacial (_ft02)')}
C_FLOR, C_HERB, C_PAST = [3, 4, 5, 6, 49], [7, 11, 12, 29, 50, 77, 84], [15, 21]
C_AGRI = [9, 20, 35, 39, 40, 41, 46, 47, 48, 62]
GRUPO = {**{c: 'Floresta' for c in C_FLOR}, **{c: 'Herbácea' for c in C_HERB}, **{c: 'Pastagem e mosaico' for c in C_PAST},
         **{c: 'Agricultura e silvicultura' for c in C_AGRI}}


def ler(etapa):
    linhas, ufs = [], {}
    for y in ANOS:
        arq = EST / f'explorador_fontes_{etapa}_{y}.csv'
        if not arq.exists():
            continue
        for r in csv.DictReader(open(arq, encoding='utf-8')):
            ufs[r['uf_sigla']] = int(r['uf_cod'])
            linhas.append(r)
    return linhas, ufs


def montar_dados(etapas):
    ufs_all, por_etapa = {}, {}
    for e in etapas:
        L, ufs = ler(e)
        if L:
            por_etapa[e] = L; ufs_all.update(ufs)
    siglas = sorted(ufs_all)
    out = {'ufs': siglas, 'biomas': {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal', 0: 'Fora dos biomas'},
           'fontes': {str(k): v for k, v in FONTES.items()}, 'grupos': {str(k): v for k, v in GRUPO.items()},
           'camada_fonte': {str(k): v for k, v in CAMADA_FONTE.items()},
           'etapas': {}, 'linhas': {}}
    for e, L in por_etapa.items():
        out['etapas'][e] = {'camada': ETAPAS[e][0], 'nome': ETAPAS[e][1],
                            'anos': sorted({int(float(r['ano'])) for r in L})}
        # [ano, uf, bioma, bap, classe, fonte, area_ha, area_valor_ha, tC] — inteiros
        out['linhas'][e] = [[int(float(r['ano'])), siglas.index(r['uf_sigla']), int(float(r['bioma_cod'])), int(float(r['bap'])),
                             int(float(r['classe_c11'])), int(float(r['fonte'])) % 100, round(float(r['area_ha'])),
                             round(float(r['area_valor_ha'])), round(float(r['carbono_tC']))] for r in L]
    return out


def copiar_mapas(docs):
    destino = docs / 'mapas'
    for c in MAPAS.iterdir():
        if c.is_dir():
            shutil.copytree(c, destino / c.name, dirs_exist_ok=True)
    idx_arq = destino / 'indice.json'
    idx = json.loads(idx_arq.read_text(encoding='utf-8'))
    for c in MAPAS.iterdir():
        if c.is_dir():
            idx[c.name] = sorted(p.stem for p in (destino / c.name).glob('*.png'))
    idx_arq.write_text(json.dumps(idx), encoding='utf-8')


CORPO = r'''<body>
<div id="mb-topo"></div>
<script src="../topo.js" data-pagina="integracao-v1"></script>
<main class="wrap">
  <div class="eyebrow">Integração v1 · <b id="eb-etapa"></b> · 30 m · 2013–2025</div>
  <h1 class="manchete" id="manchete"></h1>
  <div class="aviso" id="aviso"></div>
  <div class="filtros">
    <span><span class="fl">Versão</span><span class="seg" id="etapas"></span></span>
    <span><span class="fl">Recorte</span><select id="recorte"></select></span>
    <span><span class="fl">Ano</span><select id="ano"></select></span>
  </div>
  <section class="kpis" id="kpis"></section>
  <div class="grid2">
    <section class="card">
      <div class="cabcard"><div><h2 id="t-mapa">Mapa</h2><p class="sub" id="s-mapa"></p></div><select id="camada"></select></div>
      <div id="mapa"></div>
      <div class="escala" id="escala"></div><div class="escala-r"><span>0</span><span>0,5</span><span>1</span><span>5</span><span>25</span><span>100</span><span>&gt;150 t C/ha</span></div>
    </section>
    <section class="card">
      <h2>Série 2013–2025</h2><p class="sub" id="s-serie">Carbono total do recorte, por ano</p>
      <div class="rolagem"><table id="serie"></table></div>
    </section>
  </div>
  <section class="card"><h2>Dados de entrada, como entraram na integração</h2>
    <p class="sub">Cada pixel guarda a fonte de onde veio (banda fonte_{ano}). Carbono em t C, milhões de t C ou Gt C, conforme a escala; média em t C/ha da área com valor.</p>
    <div class="rolagem"><table id="t-fonte"></table></div></section>
  <div class="grid2">
    <section class="card"><h2>Por grupo de cobertura (Coleção 11)</h2><p class="sub">Classes da Coleção 11 do mesmo ano</p>
      <div class="rolagem"><table id="t-grupo"></table></div></section>
    <section class="card"><h2 id="t-sub-h">Por bioma</h2><p class="sub" id="t-sub-s"></p>
      <div class="rolagem"><table id="t-sub"></table></div></section>
  </div>
  <section class="card"><h2>Notas</h2><ul class="notas" id="notas"></ul>
    <p><button class="botao" id="baixar">Baixar CSV do recorte (todas as classes e fontes)</button></p></section>
  <footer>Página do GT Carbono do MapBiomas. Números preliminares, sujeitos a revisão.</footer>
</main>
<div id="tip"></div>
<script>
const CORES = ["d9d9d4","fdf0c3","f3e684","d5e343","9ed037","5bbf3d","26b666","059f80","048f8b","037987","02617c","024569","1b2f5b"];
let D = null, IDX = {}, S = { etapa: null, recorte: "BR", ano: 2025, camada: null };
const nf = (x, d = 0) => x.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
// carbono: regra única do explorador (igual a MBI18N.partesC em i18n.js): Gt C a partir de 0,1 Gt (2 ou 3 casas),
// milhões de t C a partir de 1 milhão, abaixo t C com separador de milhar. Nunca Mt, Tg, kt, Pg nem "bilhão".
const partesC = (t) => { const a = Math.abs(t); return a >= 1e8 ? [nf(t / 1e9, a >= 1e9 ? 2 : 3), "Gt C"] : a >= 1e6 ? [nf(t / 1e6, 1), "milhões de t C"] : [nf(t), "t C"]; };
const carb = (t) => partesC(t).join(" ");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const BIO_COD = { b1: 1, b2: 2, b3: 3, b4: 4, b5: 5, b6: 6 };
function filtro(l) {
  if (l[0] !== S.ano) return false;
  if (S.recorte === "BR") return true;
  if (S.recorte.startsWith("uf-")) return D.ufs[l[1]] === S.recorte.slice(3);
  return l[2] === BIO_COD[S.recorte];
}
function soma(L, chave) {
  const m = new Map();
  for (const l of L) { const k = chave(l); const a = m.get(k) || [0, 0, 0]; a[0] += l[6]; a[1] += l[7]; a[2] += l[8]; m.set(k, a); }
  return m;
}
function tabela(id, cab, linhas) {
  document.getElementById(id).innerHTML = "<tr>" + cab.map((c) => `<th>${c}</th>`).join("") + "</tr>" +
    linhas.map((r) => "<tr>" + r.map((c) => `<td>${c}</td>`).join("") + "</tr>").join("");
}
function linhasDe(m, nome, totalC) {
  return [...m.entries()].sort((a, b) => b[1][2] - a[1][2]).map(([k, a]) => [esc(nome(k)), carb(a[2]),
    totalC ? nf(100 * a[2] / totalC, 1) + "%" : "–", nf(a[0] / 1e6, 2), a[1] > 0 ? nf(a[2] / a[1], 1) : "–"]);
}
function nomeRecorte() {
  if (S.recorte === "BR") return "Brasil";
  if (S.recorte.startsWith("uf-")) return S.recorte.slice(3);
  return D.biomas[BIO_COD[S.recorte]];
}
function desenhar() {
  const E = D.etapas[S.etapa], L = D.linhas[S.etapa].filter(filtro);
  document.getElementById("eb-etapa").textContent = E.nome;
  const t = soma(L, () => 0).get(0) || [0, 0, 0];
  const semValor = t[0] - t[1];
  document.getElementById("manchete").textContent = `${nomeRecorte()} · ${S.ano}: ${carb(t[2])} na biomassa acima do solo`;
  document.getElementById("aviso").innerHTML = S.etapa === "base"
    ? "<b>Versão bruta, sem filtros.</b> É a integração v1 antes do preenchimento temporal (_ft01) e espacial (_ft02): pixels sem observação de satélite pelos métodos e fontes que os grupos escolheram ainda aparecem sem valor. A versão final, com os dois filtros, substitui esta quando ficar pronta."
    : S.etapa === "ft01" ? "<b>Versão intermediária.</b> Já tem o filtro temporal (_ft01); falta o espacial (_ft02)."
    : "<b>Versão final da integração v1</b>, com os filtros temporal e espacial.";
  document.getElementById("kpis").innerHTML = [
    ["Carbono acima do solo", `${partesC(t[2])[0]}<small>${partesC(t[2])[1]}</small>`],["Área com valor", `${nf(t[1] / 1e6, 1)}<small>Mha</small>`],
    ["Média", `${t[1] ? nf(t[2] / t[1], 1) : "–"}<small>t C/ha</small>`],
    ["Área sem valor", `${t[0] ? nf(100 * semValor / t[0], 2) : "0"}<small>%</small>`]]
    .map(([a, b]) => `<div class="kpi"><div class="label">${a}</div><div class="value">${b}</div></div>`).join("");
  const cab = ["", "Carbono", "% do carbono", "Área com classe (Mha)", "t C/ha"];
  tabela("t-fonte", cab, linhasDe(soma(L, (l) => l[5]), (k) => D.fontes[k] || `fonte ${k}`, t[2]));
  tabela("t-grupo", cab, linhasDe(soma(L, (l) => D.grupos[l[4]] || "Sem vegetação e outras"), (k) => k, t[2]));
  const porUF = S.recorte !== "BR" && !S.recorte.startsWith("uf-");
  if (S.recorte.startsWith("uf-")) {
    document.getElementById("t-sub-h").textContent = "Por bioma no estado";
    tabela("t-sub", cab, linhasDe(soma(L, (l) => l[2]), (k) => D.biomas[k], t[2]));
  } else if (porUF) {
    document.getElementById("t-sub-h").textContent = "Por estado no bioma";
    tabela("t-sub", cab, linhasDe(soma(L, (l) => D.ufs[l[1]]), (k) => k, t[2]));
  } else {
    document.getElementById("t-sub-h").textContent = "Por bioma";
    tabela("t-sub", cab, linhasDe(soma(L, (l) => l[2]), (k) => D.biomas[k], t[2]));
  }
  // série
  const salva = S.ano, ser = [];
  for (const a of E.anos) { S.ano = a; const x = soma(D.linhas[S.etapa].filter(filtro), () => 0).get(0) || [0, 0, 0]; ser.push([a, x]); }
  S.ano = salva;
  tabela("serie", ["Ano", "Carbono", "Área com valor (Mha)", "t C/ha"], ser.map(([a, x]) =>
    [a === S.ano ? `<b>${a}</b>` : a, carb(x[2]), nf(x[1] / 1e6, 1), x[1] ? nf(x[2] / x[1], 1) : "–"]));
  mapa();
}
function mapa() {
  const cam = S.camada || D.etapas[S.etapa].camada, lista = IDX[cam] || [];
  const rec = S.recorte;
  const anos = lista.filter((n) => n.startsWith(rec + "_")).map((n) => +n.split("_").pop());
  const sel = document.getElementById("camada");
  const nomeCam = sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].text : cam;
  if (!anos.length) { document.getElementById("mapa").innerHTML = '<p class="sub">Mapa não disponível para este recorte.</p>'; document.getElementById("s-mapa").textContent = nomeCam; return; }
  const a = anos.reduce((m, x) => Math.abs(x - S.ano) < Math.abs(m - S.ano) ? x : m, anos[0]);
  document.getElementById("s-mapa").textContent = `${nomeCam} · ${nomeRecorte()} · ${a}${a !== S.ano ? " (ano mais próximo com mapa)" : ""}`;
  document.getElementById("mapa").innerHTML = `<img src="../mapas/${cam}/${rec}_${a}.png" alt="Mapa de carbono: ${esc(nomeCam)}, ${esc(nomeRecorte())}, ${a}" style="width:100%;border-radius:10px;background:var(--paper-2)">`;
}
function baixar() {
  const L = D.linhas[S.etapa].filter((l) => { const s = S.ano; return S.recorte === "BR" || (S.recorte.startsWith("uf-") ? D.ufs[l[1]] === S.recorte.slice(3) : l[2] === BIO_COD[S.recorte]); });
  const cab = "versao,ano,uf,bioma,bap,classe_c11,fonte_cod,fonte,area_ha,area_valor_ha,carbono_tC\n";
  const txt = cab + L.map((l) => [S.etapa, l[0], D.ufs[l[1]], D.biomas[l[2]], l[3], l[4], l[5], `"${D.fontes[l[5]] || ""}"`, l[6], l[7], l[8]].join(",")).join("\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["﻿" + txt], { type: "text/csv" }));
  a.download = `integracao_v1_${S.etapa}_${S.recorte}.csv`; a.click();
}
(async function () {
  D = await (await fetch("dados.json")).json();
  try { IDX = await (await fetch("../mapas/indice.json")).json(); } catch { IDX = {}; }
  const ets = Object.keys(D.etapas); S.etapa = ets.includes("ft02") ? "ft02" : ets.includes("ft01") ? "ft01" : "base";
  S.ano = Math.max(...D.etapas[S.etapa].anos);
  document.getElementById("escala").innerHTML = CORES.map((c) => `<span style="background:#${c}"></span>`).join("");
  document.getElementById("etapas").innerHTML = ets.map((e) => `<button data-e="${e}" aria-pressed="${e === S.etapa}">${esc(D.etapas[e].nome)}</button>`).join("");
  document.getElementById("etapas").onclick = (ev) => { const b = ev.target.closest("button"); if (!b) return; S.etapa = b.dataset.e; S.camada = null;
    document.querySelectorAll("#etapas button").forEach((x) => x.setAttribute("aria-pressed", x === b)); camadas(); desenhar(); };
  const rec = document.getElementById("recorte");
  rec.innerHTML = `<option value="BR">Brasil</option>` + [1, 2, 3, 4, 5, 6].map((c) => `<option value="b${c}">${D.biomas[c]}</option>`).join("") +
    D.ufs.map((u) => `<option value="uf-${u}">${u}</option>`).join("");
  rec.onchange = () => { S.recorte = rec.value; desenhar(); };
  const ano = document.getElementById("ano");
  ano.innerHTML = D.etapas[S.etapa].anos.map((a) => `<option ${a === S.ano ? "selected" : ""}>${a}</option>`).join("");
  ano.onchange = () => { S.ano = +ano.value; desenhar(); };
  function camadas() {
    const sel = document.getElementById("camada"), vistos = new Set();
    const ops = [[D.etapas[S.etapa].camada, "Integrado · " + D.etapas[S.etapa].nome]];
    for (const [f, c] of Object.entries(D.camada_fonte)) if (!vistos.has(c) && IDX[c]) { vistos.add(c); ops.push([c, f === "20" || f === "21" ? "Entrada · Herbáceas v5 (Bagé na MA e no Pampa, CD no resto)" : "Entrada · " + D.fontes[f]]); }
    sel.innerHTML = ops.map(([c, n]) => `<option value="${c}">${esc(n)}</option>`).join("");
    sel.onchange = () => { S.camada = sel.value; mapa(); };
  }
  camadas();
  document.getElementById("notas").innerHTML = [
    "Integração v1 (beta_v1_0): floresta dos GTs (Amazônia EBA v1, Cerrado IFN v1, Caatinga v1, Mata Atlântica e Pampa IFN v3), herbáceas v5 (Jong Bagé na Mata Atlântica e no Pampa, Jong CD no resto), BAP no Pantanal e planalto, pastagem LAPIG uGPP v1 e agricultura Embrapa v2 (só biomassa aérea). Classes sem vegetação valem zero.",
    "Estatística em 30 m na grade da Coleção 11, por estado × bioma IBGE 2026 × classe × fonte. Carbono = soma de t C/ha × área do pixel.",
    "Os mapas de entrada mostram cada dado como foi entregue; as tabelas mostram só a parte que entrou na integração (pela fonte de cada pixel).",
  ].map((x) => `<li>${x}</li>`).join("");
  document.getElementById("baixar").onclick = baixar;
  desenhar();
})();
</script>
</body>
</html>
'''


def pagina(docs):
    modelo = (docs / 'agricultura' / 'index.html').read_text(encoding='utf-8')
    cab = modelo[:modelo.index('</head>')]
    cab = re.sub(r'<title>.*?</title>', '<title>Integração v1 · Explorador do carbono na biomassa</title>', cab, count=1)
    return cab + '</head>\n' + CORPO


def topo(docs):
    t = (docs / 'topo.js').read_text(encoding='utf-8')
    if '"integracao-v1"' in t:
        return
    t = t.replace('    ["comparacao", "Comparação",',
                  '    ["integracao-v1", "Integração v1", "integracao-v1/", "Integração v1: versão bruta (sem filtros) e, depois, as versões filtradas"],\n    ["comparacao", "Comparação",', 1)
    (docs / 'topo.js').write_text(t, encoding='utf-8')


if __name__ == '__main__':
    docs = Path(sys.argv[1])
    etapas = sys.argv[sys.argv.index('--etapas') + 1].split(',') if '--etapas' in sys.argv else ['base', 'ft01', 'ft02']
    d = montar_dados(etapas)
    assert d['linhas'], 'nenhuma tabela baixada ainda'
    (docs / 'integracao-v1').mkdir(exist_ok=True)
    (docs / 'integracao-v1' / 'dados.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (docs / 'integracao-v1' / 'index.html').write_text(pagina(docs), encoding='utf-8')
    copiar_mapas(docs)
    topo(docs)
    print('etapas:', {e: v['anos'] for e, v in d['etapas'].items()}, '| linhas:', {e: len(v) for e, v in d['linhas'].items()})
