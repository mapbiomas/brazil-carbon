"use strict";
/* Massa e volume · Explorador do carbono na biomassa (revisão de 29/11/2026).
   Parte da densidade de carbono acima do solo (t C/ha) de um lugar e de uma área, e mostra o que ela pesa e ocupa:
   biomassa seca, madeira, carbono puro (grafite) e CO₂. Os números de cada lugar vêm da estatística de 30 m do
   explorador (../dados.json); se ela não carregar, a página usa a cópia de 29/11 que está em LUGARES. */

// ---------- constantes físicas e ecológicas (fontes no rodapé da página) ----------
const K = {
  fc: 0.47,           // fração de carbono na biomassa seca (IPCC 2006, v.4, cap. 4, tab. 4.3); a mesma do explorador
  co2PorC: 44 / 12,   // massa molar CO₂ / C
  rhoMadeira: 0.60,   // densidade básica da madeira, t/m³ = g/cm³ (massa seca ÷ volume verde); média tropical
  rhoGrafite: 2.26,   // grafite, g/cm³ (carbono puro sólido)
  rhoCO2: 1.80,       // CO₂ gasoso a 25 °C e 1 atm, kg/m³ (44,01 g/mol ÷ 24,47 L/mol)
  co2PorLitro: 2.27,  // kg de CO₂ por litro de gasolina pura queimada (IPCC 2006, v.2: 69,3 t/TJ × 44,3 TJ/Gg × 0,74 kg/L)
  alturaPessoa: 1.75,
};

// áreas (m): lx = comprimento, wz = largura
const AREAS = {
  // áreas em pixels Landsat (30 m nominais; com um ponto inspecionado, as contas usam a área real dos pixels da grade)
  pixel: { nome: "1 pixel", rot: "1 pixel Landsat, 30 × 30 m", lx: 30, wz: 30, px: 1 },
  px9: { nome: "9 pixels", rot: "3 × 3 pixels Landsat, 90 × 90 m", lx: 90, wz: 90, px: 3 },
  px16: { nome: "16 pixels", rot: "4 × 4 pixels Landsat, 120 × 120 m", lx: 120, wz: 120, px: 4 },
  ha: { nome: "1 hectare", rot: "100 × 100 m", lx: 100, wz: 100 },
  campo: { nome: "Campo de futebol", rot: "105 × 68 m", lx: 105, wz: 68 },
  km2: { nome: "1 km²", rot: "1.000 × 1.000 m", lx: 1000, wz: 1000 },
};
const areaHa = (a) => (a.lx * a.wz) / 1e4;

// objetos de comparação: massa típica (kg) e pegada no chão (m)
const OBJETOS = {
  // m3d = elemento da biblioteca 3D (flora.js) que representa o objeto na paisagem
  saca: { um: "saca de soja", varios: "sacas de soja", kg: 60, icone: "🌾", pe: [0.9, 0.5], nota: "saca padrão de 60 kg" },
  capivara: { um: "capivara", varios: "capivaras", kg: 50, icone: "🦫", pe: [1.1, 0.5], nota: "capivara adulta, cerca de 50 kg", m3d: "capivara" },
  pessoa: { um: "pessoa", varios: "pessoas", kg: 70, icone: "🧍", pe: [0.5, 0.4], nota: "adulto de referência, 70 kg", m3d: "pessoa" },
  onca: { um: "onça-pintada", varios: "onças-pintadas", kg: 90, icone: "🐆", pe: [1.6, 0.5], nota: "onça-pintada macho, cerca de 90 kg", m3d: "onca" },
  moto: { um: "moto", varios: "motos", kg: 150, icone: "🏍️", pe: [2, 0.8], nota: "moto de 150 cilindradas, cerca de 150 kg", m3d: "moto" },
  vaca: { um: "vaca Nelore", varios: "vacas Nelore", kg: 450, icone: "🐄", pe: [2.2, 0.8], nota: "vaca adulta, cerca de 450 kg", m3d: "nelore" },
  carro: { um: "carro", varios: "carros", kg: 1200, icone: "🚗", pe: [4.2, 1.8], nota: "carro de passeio, cerca de 1,2 t", m3d: "carro" },
  elefante: { um: "elefante", varios: "elefantes", kg: 6000, icone: "🐘", pe: [6, 2.5], nota: "elefante-africano macho adulto, cerca de 6 t" },
  onibus: { um: "ônibus", varios: "ônibus", kg: 13000, icone: "🚌", pe: [12, 2.5], nota: "ônibus urbano vazio, cerca de 13 t", m3d: "onibus" },
  cegonha: { um: "caminhão-cegonha", varios: "caminhões-cegonha", kg: 30000, icone: "🚛", pe: [22, 2.6], nota: "caminhão-cegonha com 7 carros, cerca de 30 t", m3d: "cegonha" },
  baleia: { um: "baleia-azul", varios: "baleias-azuis", kg: 150000, icone: "🐋", pe: [25, 4], nota: "baleia-azul adulta, até cerca de 150 t" },
};

// lugares: densidade média de 2020 (ano comum a todas as fontes), estatística 30 m por carta, soma de todas as UFs.
// "fonte" é a série do dados.json usada pelo integrado alfa v0_1 naquela classe e bioma; "dens" é a cópia de 29/11.
const LUGARES = [
  { id: "amazonia", nome: "Floresta amazônica", bioma: "Amazônia", classe: 3, fonte: "esa", dens: 123.4 , pt: [-2.599875, -60.199875] },
  { id: "mata", nome: "Floresta da Mata Atlântica", bioma: "Mata Atlântica", classe: 3, fonte: "esa", dens: 70.2 , pt: [-23.379875, -45.049875] },
  { id: "silvi", nome: "Silvicultura (Mata Atlântica)", bioma: "Mata Atlântica", classe: 9, fonte: "agricultura", dens: 42.8 , pt: [-24.199875, -50.599875] },
  { id: "cerradao", nome: "Floresta no Cerrado", bioma: "Cerrado", classe: 3, fonte: "gt_cerrado", dens: 25.2 , pt: [-15.600125, -47.699875] },
  { id: "caatinga", nome: "Caatinga (savana)", bioma: "Caatinga", classe: 4, fonte: "esa", dens: 14.2 , pt: [-8.999875, -42.549875] },
  { id: "savana", nome: "Savana do Cerrado", bioma: "Cerrado", classe: 4, fonte: "gt_cerrado", dens: 8.3 , pt: [-10.499875, -46.599875] },
  { id: "soja", nome: "Soja (Cerrado)", bioma: "Cerrado", classe: 39, fonte: "agricultura", dens: 4.7 , pt: [-17.799875, -50.999875] },
  { id: "umido", nome: "Campo úmido (Cerrado)", bioma: "Cerrado", classe: 11, fonte: "campos_gpp", dens: 0.92, pt: [-15.559875, -47.598875] },
  { id: "pantanal", nome: "Campo do Pantanal", bioma: "Pantanal", classe: 12, fonte: "campos_gpp", dens: 0.8 , pt: [-18.999875, -57.299875] },
  { id: "pastagem", nome: "Pastagem (Cerrado)", bioma: "Cerrado", classe: 15, fonte: "pastagem_gpp", dens: 0.5 , pt: [-16.599875, -49.599875] },
  { id: "pampa", nome: "Campo nativo do Pampa", bioma: "Pampa", classe: 12, fonte: "pampa_campo", dens: 0.4 , pt: [-30.499875, -55.499875] },
];
const NOME_FONTE = {
  esa: "ESA CCI Biomass (entrada provisória do integrado)",
  agricultura: "GT Agricultura",
  gt_cerrado: "GT Cerrado LT v1_2",
  campos_gpp: "Campos nativos pelo LAPIG (provisório)",
  pastagem_gpp: "GT Pastagem (LAPIG)",
  pampa_campo: "GT Campos do Pampa",
};
const ehIntegrado = (f) => f === "integrado" || String(f).startsWith("integrado_");

// ---------- cálculo (funções puras, testadas em test.js) ----------
function calcular(dens, ha, p = {}) {
  const fc = p.fc ?? K.fc, rho = p.rhoMadeira ?? K.rhoMadeira;
  const C = Math.max(0, dens) * ha;            // t C
  const B = C / fc;                            // t de biomassa seca
  const Vm = B / rho;                          // m³ de madeira verde (com água e poros), se toda a biomassa fosse madeira
  const Vg = C / K.rhoGrafite;                 // m³ de grafite
  const CO2 = C * K.co2PorC;                   // t CO₂
  const m2 = ha * 1e4;
  return {
    C, B, Vm, Vg, CO2,
    ladoMadeira: Math.cbrt(Vm), ladoGrafite: Math.cbrt(Vg),
    hCO2: m2 > 0 ? (CO2 * 1000) / K.rhoCO2 / m2 : 0,     // m: CO₂ puro espalhado sobre a área
    camadaMadeira: m2 > 0 ? Vm / m2 : 0,               // m: madeira espalhada sobre a área
    litros: (CO2 * 1000) / K.co2PorLitro,              // L de gasolina com o mesmo CO₂
  };
}

function equivalencia(Bt, obj, area) {
  const n = (Bt * 1000) / obj.kg;
  const ocupacao = (n * obj.pe[0] * obj.pe[1]) / (area.lx * area.wz);
  return { n, ocupacao, camadas: Math.max(1, Math.ceil(ocupacao)) };
}

// cada ícone vale k unidades (1, 2, 5, 10, 20, 50…) para que haja no máximo `max` ícones
function passoIcone(n, max = 400) {
  if (!(n > max)) return 1;
  const alvo = n / max, e = Math.pow(10, Math.floor(Math.log10(alvo)));
  for (const m of [1, 2, 5, 10]) if (m * e >= alvo) return m * e;
  return 10 * e;
}

// densidade média (t C/ha) de uma série × bioma × classe × ano, a partir das linhas do dados.json
// linha = [fonte, ano, uf, bioma, classe, área da classe, área com pixel, soma, …]
function densidadeLugar(D, lugar, fonte, ano) {
  const fi = D.fontes.indexOf(fonte), bi = D.biomas.indexOf(lugar.bioma);
  if (fi < 0 || bi < 0) return null;
  const fator = D.unidade[fonte] === "AGB" ? (D.meta && D.meta.agb_para_carbono) || K.fc : 1;
  let a = 0, s = 0;
  for (const l of D.linhas) if (l[0] === fi && l[1] === ano && l[3] === bi && l[4] === lugar.classe) { a += l[6]; s += l[7]; }
  return a > 0 && s >= 0 ? { dens: (s * fator) / a, areaHa: a } : null;
}

// integrado mais recente (se já estiver no dados.json) ou a série de entrada daquele lugar, ano 2020
function escolherFonte(D, lugar) {
  const ints = (D.fontes || []).filter(ehIntegrado).sort();
  if (ints.length) {
    const f = ints[ints.length - 1], anos = D.anos[f] || [], ano = anos[anos.length - 1];
    const r = densidadeLugar(D, lugar, f, ano);
    if (r) return { ...r, fonte: f, ano, integrado: true };
  }
  const r = densidadeLugar(D, lugar, lugar.fonte, 2020);
  return r ? { ...r, fonte: lugar.fonte, ano: 2020, integrado: false } : null;
}

function totalBrasil(D) {
  const ints = (D.fontes || []).filter(ehIntegrado).sort();
  if (!ints.length) return null;
  const f = ints[ints.length - 1], fi = D.fontes.indexOf(f), anos = D.anos[f] || [], ano = anos[anos.length - 1];
  const fator = D.unidade[f] === "AGB" ? K.fc : 1;
  let s = 0;
  for (const l of D.linhas) if (l[0] === fi && l[1] === ano) s += l[7];
  return s > 0 ? { tC: s * fator, ano, fonte: f } : null;
}

// alternativas do desafio: a certa, ×10 e ÷10, embaralhadas
function opcoesDesafio(certo, rand = Math.random) {
  const ops = [certo, certo * 10, certo / 10].map((v) => ({ v, certo: v === certo }));
  for (let i = ops.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [ops[i], ops[j]] = [ops[j], ops[i]]; }
  return ops;
}

// ---------- formatação ----------
const NF = (d) => new Intl.NumberFormat("pt-BR", { maximumSignificantDigits: d });
const num = (n, d = 3) => (n === 0 ? "0" : NF(d).format(n));
function massa(t) {
  if (t < 1) return num(t * 1000) + " kg";
  if (t >= 1e8) return num(t / 1e9) + " Gt";   // regra única: Gt a partir de 0,1 Gt, nunca "bilhões"
  if (t >= 1e6) return num(t / 1e6) + " milhões de t";
  return num(t) + " t";
}
const volume = (m3) => (m3 < 1 ? num(m3 * 1000) + " L" : num(m3) + " m³");
const comprimento = (m) => (m < 1 ? num(m * 100, 2) + " cm" : num(m, m < 10 ? 2 : 3) + " m");
const contagem = (n) => (n >= 1 ? num(n, n < 10 ? 2 : 3) : num(n, 2));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// ---------- página ----------
function iniciar(doc, win) {
  const $ = (id) => doc.getElementById(id);
  const S = { lugar: "amazonia", dens: 123.4, area: "ha", obj: "vaca", l30: true, l10: false, fc: K.fc, rho: K.rhoMadeira, ponto: null };
  const DADOS = { D: null, por: {} }; // por[id] = {dens, fonte, ano, integrado}
  const desafio = { atual: null, acertos: 0, total: 0 };

  // estado inicial pela URL (?c=…&area=…&obj=…&lugar=…)
  try {
    const q = new URL(win.location.href).searchParams;
    win.MV_INICIO = { lat: parseFloat(q.get("lat")), lon: parseFloat(q.get("lon")), ano: parseInt(q.get("ano"), 10) || null, fonte: q.get("fonte") || null };
    if (q.get("lugar") && LUGARES.some((l) => l.id === q.get("lugar"))) S.lugar = q.get("lugar");
    const lug = LUGARES.find((l) => l.id === S.lugar); S.dens = lug.dens;
    const c = parseFloat(String(q.get("c") || "").replace(",", "."));
    if (Number.isFinite(c) && c >= 0 && c <= 1000) { S.dens = c; if (!q.get("lugar")) S.lugar = null; }
    if (AREAS[q.get("area")]) S.area = q.get("area");
    if (OBJETOS[q.get("obj")]) S.obj = q.get("obj");
  } catch (_) {}

  const lugarAtual = () => LUGARES.find((l) => l.id === S.lugar) || null;
  const densLugar = (l) => (DADOS.por[l.id] ? DADOS.por[l.id].dens : l.dens);

  // controle deslizante em escala log: 0,1 a 300 t C/ha
  const LMIN = Math.log10(0.1), LMAX = Math.log10(300);
  const paraSlider = (d) => Math.round(((Math.log10(Math.max(0.1, Math.min(300, d))) - LMIN) / (LMAX - LMIN)) * 1000);
  const doSlider = (v) => Math.pow(10, LMIN + (v / 1000) * (LMAX - LMIN));

  function chips(id, itens, atual, aoEscolher) {
    $(id).innerHTML = itens.map(([v, rot, tit]) => `<button type="button" class="chip" data-v="${v}" aria-pressed="${v === atual}"${tit ? ` title="${esc(tit)}"` : ""}>${rot}</button>`).join("");
    $(id).querySelectorAll("button").forEach((b) => (b.onclick = () => aoEscolher(b.dataset.v)));
  }

  function montarControles() {
    chips("lugares", LUGARES.map((l) => [l.id, `${esc(l.nome)} <small>${num(densLugar(l), 2)}</small>`, `${l.bioma} · ${num(densLugar(l))} t C/ha${l.pt ? " · toque para inspecionar um pixel real" : ""}`]), S.lugar || S.lugarChip,
      (v) => {
        S.lugar = v; S.ponto = null; S.dens = densLugar(lugarAtual()); render();
        const l = lugarAtual();
        if (l && l.pt && win.PT) { win.PT.ir(l.pt[0], l.pt[1]); irSecao("ponto"); }
      });
    chips("areas", Object.entries(AREAS).map(([k, a]) => [k, esc(a.nome), a.rot]), S.area, (v) => { S.area = v; render(); });
    chips("objetos", Object.entries(OBJETOS).map(([k, o]) => [k, `${o.icone} ${esc(o.um)}`, o.nota]), S.obj, (v) => { S.obj = v; render(); });
  }

  $("dens-slider").addEventListener("input", (e) => { S.dens = doSlider(+e.target.value); S.lugar = null; S.ponto = null; render("slider"); });
  $("dens-num").addEventListener("change", (e) => {
    const v = parseFloat(String(e.target.value).replace(",", "."));
    if (Number.isFinite(v) && v >= 0 && v <= 1000 && Math.abs(v - S.dens) > 1e-9) { S.dens = v; S.lugar = null; S.ponto = null; }
    render();
  });
  $("g30").addEventListener("change", (e) => { S.l30 = e.target.checked; desenharCima(calcAtual()); });
  $("g10").addEventListener("change", (e) => { S.l10 = e.target.checked; desenharCima(calcAtual()); });
  $("fc").addEventListener("input", (e) => { S.fc = +e.target.value / 100; render(); });
  $("rho").addEventListener("input", (e) => { S.rho = +e.target.value; render(); });
  $("repor").addEventListener("click", () => { S.fc = K.fc; S.rho = K.rhoMadeira; render(); });

  // área usada nas contas: a real dos pixels da grade quando há um ponto inspecionado e a área é em pixels
  const haUsada = () => { const A = AREAS[S.area], g = S.ponto && S.ponto.grade; return A.px && g && g.nx === A.px && g.nz === A.px ? g.resumo.areaHa : areaHa(A); };
  const calcAtual = () => calcular(S.dens, haUsada(), { fc: S.fc, rhoMadeira: S.rho });

  function render(origem) {
    if (!S.ponto) S.lugarChip = null;
    montarControles();
    const A = AREAS[S.area], O = OBJETOS[S.obj], lug = lugarAtual(), r = calcAtual();
    if (origem !== "slider") $("dens-slider").value = paraSlider(S.dens);
    $("dens-num").value = num(S.dens, 3).replace(/\./g, "");
    $("fc").value = Math.round(S.fc * 100); $("fc-out").textContent = Math.round(S.fc * 100) + "%";
    $("rho").value = S.rho; $("rho-out").textContent = num(S.rho, 2) + " g/cm³";
    $("g30").checked = S.l30; $("g10").checked = S.l10;

    // de onde vem o número
    const info = lug && DADOS.por[lug.id];
    const P = S.ponto;
    $("origem").innerHTML = P
      ? `<b>Ponto ${num(P.lat, 5)}, ${num(P.lon, 5)}</b>${P.local ? " · " + esc(P.local) : ""}: ${num(S.dens)} t C/ha${P.ano ? " em " + P.ano : ""}, ${P.deArea ? `média da área em volta, pixel a pixel (30 m), em ${esc(P.fonteNome || P.versao || "mapa integrado")}${P.densPixel != null ? ` (o pixel clicado tem ${num(P.densPixel)} t C/ha)` : ""}` : P.media ? "média de 30 m da classe no bioma (o pixel não respondeu)" : "pixel de 30 m de " + esc(P.fonteNome || P.versao || "mapa integrado")}.`
      : lug
      ? `<b>${esc(lug.nome)}</b>: média de ${num(S.dens)} t C/ha em ${info ? info.ano : 2020}, ${esc(info && info.integrado ? "mapa integrado " + info.fonte.replace(/^integrado_?/, "").replace(/_/g, " ") : NOME_FONTE[lug.fonte])}. Estatística de 30 m${info ? "" : " (cópia de 29/11; o dados.json não carregou)"}, todos os estados do bioma.`
      : `<b>Valor livre</b>: ${num(S.dens)} t C/ha escolhidos por você.`;

    // cartões da cadeia
    const titulo = `${A.nome} (${num(haUsada(), 3)} ha${A.px && haUsada() !== areaHa(A) ? ", área real dos pixels" : ""})`;
    $("k-area").textContent = titulo;
    $("k-c").textContent = massa(r.C);
    $("k-c-nota").textContent = `${num(S.dens)} t C/ha × ${num(haUsada(), 3)} ha`;
    $("k-b").textContent = massa(r.B);
    $("k-b-nota").textContent = `carbono ÷ ${num(S.fc, 2)}: o resto é oxigênio, hidrogênio e um pouco de minerais`;
    $("k-v").textContent = volume(r.Vm);
    $("k-v-nota").textContent = `cubo de ${comprimento(r.ladoMadeira)} de aresta, se tudo fosse madeira de ${num(S.rho, 2)} g/cm³`;
    $("k-co2").textContent = massa(r.CO2);
    $("k-co2-nota").textContent = `o mesmo CO₂ de queimar ${num(r.litros)} litros de gasolina`;

    // equivalência com o objeto
    const e = equivalencia(r.B, O, A);
    $("eq-titulo").innerHTML = e.n === 0 ? `${O.icone} Sem biomassa viva acima do solo nesta área: nada para pesar.` : `${O.icone} A biomassa seca de ${esc(A.nome.toLowerCase())} pesa o mesmo que <b>${contagem(e.n)} ${esc(e.n >= 0.995 && e.n < 1.005 ? O.um : e.n < 1 ? "de " + O.um : O.varios)}</b>`;
    $("eq-nota").textContent = e.n === 0 ? "Sem biomassa: nada a desenhar." :
      `Lado a lado, ${e.n < 1 ? "esta fração" : "elas"} ocupariam ${num(Math.min(e.ocupacao * 100, 1e6), 2)}% do chão` +
      (e.ocupacao > 1 ? `: não cabem numa camada só; seriam ${e.camadas} camadas empilhadas.` : ".") + ` (${O.nota}.)`;
    desenharCima(r, e);
    desenharLado(r);
    // a paisagem 3D (paisagem.js) escuta este evento
    const estado = { px: S.ponto && S.ponto.pxIx != null ? { ix: S.ponto.pxIx, iy: S.ponto.pxIy } : null, eco: S.ponto ? S.ponto.eco : null, grade: S.ponto ? S.ponto.grade || null : null, attrs: S.ponto ? S.ponto.attrs || null : null, bioma: S.ponto ? S.ponto.bioma : null, classePixel: S.ponto ? S.ponto.classePixel : null, lugar: lug ? lug.id : null, nome: lug ? lug.nome : null, dens: S.dens, area: S.area, A, B: r.B, obj: S.obj, objNome: O.varios, objUm: O.um, m3d: O.m3d || null, n: e.n };
    win.MV_ESTADO = estado;
    try { win.dispatchEvent(new win.CustomEvent("mv:estado", { detail: estado })); } catch (_) {}

    // URL compartilhável
    try {
      const u = new URL(win.location.href);
      u.search = new URLSearchParams(S.ponto ? { lat: S.ponto.lat.toFixed(5), lon: S.ponto.lon.toFixed(5), ...(S.ponto.ano ? { ano: S.ponto.ano } : {}), ...(S.ponto.fonteSlug ? { fonte: S.ponto.fonteSlug } : {}), area: S.area, obj: S.obj } : lug ? { lugar: lug.id, area: S.area, obj: S.obj } : { c: String(+S.dens.toFixed(3)), area: S.area, obj: S.obj }).toString();
      win.history.replaceState(null, "", u);
    } catch (_) {}
  }

  // ---------- visto de cima: a área, as grades de satélite e os objetos ----------
  function desenharCima(r, e) {
    const A = AREAS[S.area], O = OBJETOS[S.obj];
    e = e || equivalencia(r.B, O, A);
    const W = 640, H = Math.round((W * A.wz) / A.lx), px = W / A.lx;
    const p = [`<rect x="0" y="0" width="${W}" height="${H}" class="chao"/>`];
    if (S.area === "campo") { // linhas do campo (gramado de 105 × 68 m)
      const m = (x) => (x * px).toFixed(1), hw = A.wz / 2;
      p.push(`<g class="giz"><line x1="${m(52.5)}" y1="0" x2="${m(52.5)}" y2="${H}"/><circle cx="${m(52.5)}" cy="${m(hw)}" r="${m(9.15)}"/>` +
        `<rect x="0" y="${m(hw - 20.16)}" width="${m(16.5)}" height="${m(40.32)}"/><rect x="${m(105 - 16.5)}" y="${m(hw - 20.16)}" width="${m(16.5)}" height="${m(40.32)}"/></g>`);
    }
    const grade = (passo, cls) => { let s = ""; for (let x = passo; x < A.lx - 1e-6; x += passo) s += `M${(x * px).toFixed(1)} 0V${H}`; for (let y = passo; y < A.wz - 1e-6; y += passo) s += `M0 ${(y * px).toFixed(1)}H${W}`; return `<path class="${cls}" d="${s}"/>`; };
    const denso10 = 10 * px < 3, denso30 = 30 * px < 3;
    if (S.l10 && !denso10) p.push(grade(10, "g10"));
    if (S.l30 && !denso30) p.push(grade(30, "g30"));
    // ícones
    const k = passoIcone(e.n), nIc = e.n > 0 ? Math.max(1, Math.ceil(e.n / k - 1e-9)) : 0, frac = e.n / k - Math.floor(e.n / k + 1e-9);
    const real = Math.max(O.pe[0], O.pe[1]) * px;
    const cols = Math.max(1, Math.ceil(Math.sqrt((nIc * A.lx) / A.wz))), rows = Math.max(1, Math.ceil(nIc / cols));
    const cw = W / cols, ch = H / rows, tam = Math.max(10, Math.min(real, Math.min(cw, ch) * 0.92));
    let sem = 7;
    const rnd = () => { sem = (sem * 16807) % 2147483647; return sem / 2147483647; };
    const ic = [];
    for (let i = 0; i < nIc; i++) {
      const c = i % cols, rr = Math.floor(i / cols);
      const x = (c + 0.5) * cw + (rnd() - 0.5) * Math.max(0, cw - tam) * 0.8, y = (rr + 0.5) * ch + (rnd() - 0.5) * Math.max(0, ch - tam) * 0.8;
      const parcial = i === nIc - 1 && frac > 0.001 && frac < 0.999;
      if (parcial) {
        ic.push(`<clipPath id="cl-parcial"><rect x="${(x - tam / 2).toFixed(1)}" y="${(y - tam / 2).toFixed(1)}" width="${(tam * frac).toFixed(1)}" height="${tam.toFixed(1)}"/></clipPath>` +
          `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${tam.toFixed(1)}" class="ic fantasma">${O.icone}</text>` +
          `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${tam.toFixed(1)}" class="ic" clip-path="url(#cl-parcial)">${O.icone}</text>`);
      } else ic.push(`<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${tam.toFixed(1)}" class="ic">${O.icone}</text>`);
    }
    p.push(ic.join(""));
    p.push(`<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" class="borda"/>`);
    $("cima").setAttribute("viewBox", `0 0 ${W} ${H}`);
    $("cima").innerHTML = p.join("");
    $("cima").setAttribute("aria-label", `${A.nome} visto de cima com ${contagem(e.n)} ${O.varios}`);
    const notas = [`${A.nome}: ${A.rot}.`];
    if (k > 1) notas.push(`Cada ícone vale ${num(k)} ${O.varios}.`);
    if (tam > real * 1.05) notas.push("Ícones ampliados para ficarem visíveis.");
    else if (tam < real * 0.95) notas.push("Ícones reduzidos para caberem.");
    else notas.push("Ícones no tamanho real.");
    if (S.l30) notas.push(denso30 ? "Grade Landsat oculta: densa demais nesta escala." : `Grade Landsat: ${num((A.lx * A.wz) / 900, 3)} pixels de 30 m.`);
    if (S.l10) notas.push(denso10 ? "Grade Sentinel-2 oculta: densa demais nesta escala." : `Grade Sentinel-2: ${num((A.lx * A.wz) / 100, 3)} pixels de 10 m.`);
    $("cima-nota").textContent = notas.join(" ");
  }

  // ---------- visto de lado: tudo na mesma escala vertical ----------
  function desenharLado(r) {
    const W = 640, chao = 268, esq = 46, estreito = win.matchMedia && win.matchMedia("(max-width: 640px)").matches;
    const itens = [
      { id: "pessoa", larg: 0.5, alt: K.alturaPessoa, rot: "pessoa", val: "1,75 m" },
      { id: "caixa", larg: 1, alt: 1, rot: "caixa-d'água", val: "1 m³" },
      { id: "madeira", larg: r.ladoMadeira, alt: r.ladoMadeira, rot: "madeira", val: volume(r.Vm) },
      { id: "grafite", larg: r.ladoGrafite, alt: r.ladoGrafite, rot: "carbono puro", val: volume(r.Vg) },
    ];
    const hMax = Math.max(K.alturaPessoa, r.ladoMadeira * 1.3, r.ladoGrafite * 1.3, r.hCO2, 1) * 1.12;
    let s = (chao - 26) / hMax;
    const gap = 26, minW = estreito ? 92 : 62;
    // garante que tudo caiba na largura, contando a largura mínima reservada para os rótulos
    for (let i = 0; i < 20 && itens.reduce((a, it) => a + Math.max(it.larg * 1.3 * s, minW) + gap, 0) > W - esq - 10; i++) s *= 0.85;
    const p = [];
    // camada de CO₂ ao fundo
    const hc = r.hCO2 * s;
    p.push(`<rect x="${esq}" y="${(chao - hc).toFixed(1)}" width="${W - esq}" height="${hc.toFixed(1)}" class="co2"/>` +
      `<line x1="${esq}" x2="${W}" y1="${(chao - hc).toFixed(1)}" y2="${(chao - hc).toFixed(1)}" class="co2-topo"/>` +
      `<text x="${W - 6}" y="${Math.max(12, chao - hc - 5).toFixed(1)}" text-anchor="end" class="rot co2-rot">camada de CO₂: ${comprimento(r.hCO2)}</text>`);
    // régua
    const passoR = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500].find((v) => (chao - 26) / s / v <= 6) || 1000;
    for (let v = 0; v <= (chao - 20) / s; v += passoR) {
      const y = chao - v * s;
      p.push(`<line x1="${esq - 5}" x2="${esq}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" class="eixo"/><text x="${esq - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" class="tick">${num(v)} m</text>`);
    }
    p.push(`<line x1="${esq}" x2="${esq}" y1="${chao}" y2="14" class="eixo"/><line x1="${esq}" x2="${W}" y1="${chao}" y2="${chao}" class="solo"/>`);
    let x = esq + gap;
    for (const it of itens) {
      const w = it.larg * s, h = it.alt * s, cx = x + w / 2;
      if (it.id === "pessoa") {
        const hh = Math.max(h, 4), cab = hh * 0.13;
        p.push(`<g class="pessoa"><circle cx="${cx.toFixed(1)}" cy="${(chao - hh + cab).toFixed(1)}" r="${cab.toFixed(1)}"/><rect x="${(cx - Math.max(w, 2) / 2).toFixed(1)}" y="${(chao - hh + cab * 2.1).toFixed(1)}" width="${Math.max(w, 2).toFixed(1)}" height="${(hh - cab * 2.1).toFixed(1)}" rx="${(Math.max(w, 2) / 3).toFixed(1)}"/></g>`);
      } else if (h > 0) {
        const d = Math.min(w * 0.3, 40);
        p.push(`<g class="cubo ${it.id}"><path class="topo" d="M${x.toFixed(1)} ${(chao - h).toFixed(1)}l${d.toFixed(1)} ${(-d * 0.55).toFixed(1)}h${w.toFixed(1)}l${(-d).toFixed(1)} ${(d * 0.55).toFixed(1)}z"/>` +
          `<path class="lado" d="M${(x + w).toFixed(1)} ${(chao - h).toFixed(1)}l${d.toFixed(1)} ${(-d * 0.55).toFixed(1)}v${h.toFixed(1)}l${(-d).toFixed(1)} ${(d * 0.55).toFixed(1)}z"/>` +
          `<rect class="frente" x="${x.toFixed(1)}" y="${(chao - h).toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}"/></g>`);
      }
      const yTopo = chao - Math.max(it.alt * s, 4) - (it.id === "pessoa" ? 0 : Math.min(w * 0.3, 40) * 0.55);
      p.push(`<text x="${cx.toFixed(1)}" y="${(yTopo - 18).toFixed(1)}" text-anchor="middle" class="rot">${it.rot}</text><text x="${cx.toFixed(1)}" y="${(yTopo - 5).toFixed(1)}" text-anchor="middle" class="rot val">${it.val}</text>`);
      x += Math.max(w * 1.3, minW) + gap;
    }
    $("lado").innerHTML = p.join("");
    $("lado").setAttribute("aria-label", `Cubo de madeira de ${comprimento(r.ladoMadeira)}, cubo de grafite de ${comprimento(r.ladoGrafite)} e camada de CO₂ de ${comprimento(r.hCO2)}, ao lado de uma pessoa de 1,75 m`);
    $("lado-nota").innerHTML = `Madeira: cubo de <b>${comprimento(r.ladoMadeira)}</b> de aresta (espalhada sobre a área, daria uma camada de ${comprimento(r.camadaMadeira)}). ` +
      `Carbono puro, compactado como grafite: cubo de <b>${comprimento(r.ladoGrafite)}</b>. ` +
      `Se todo esse carbono virasse CO₂ e o gás ficasse parado sobre a área, sem se misturar ao ar, a camada teria <b>${comprimento(r.hCO2)}</b> de altura.`;
  }

  // ---------- desafio ----------
  function novoDesafio() {
    const ls = LUGARES.filter((l) => densLugar(l) > 0), lug = ls[Math.floor(Math.random() * ls.length)];
    const objs = ["vaca", "carro", "elefante", "pessoa"], ob = objs[Math.floor(Math.random() * objs.length)];
    const r = calcular(densLugar(lug), 1, { fc: K.fc, rhoMadeira: K.rhoMadeira }), n = equivalencia(r.B, OBJETOS[ob], AREAS.ha).n;
    desafio.atual = { lug, ob, r, n, ops: opcoesDesafio(n), resp: null };
    desenharDesafio();
  }
  function desenharDesafio() {
    const d = desafio.atual, O = OBJETOS[d.ob];
    $("des-pergunta").innerHTML = `Em <b>1 hectare de ${esc(d.lug.nome.toLowerCase())}</b>, a biomassa seca acima do solo pesa o mesmo que quantos ${O.icone} <b>${esc(O.varios)}</b>?`;
    $("des-ops").innerHTML = d.ops.map((o, i) => `<button type="button" class="chip opcao${d.resp === null ? "" : o.certo ? " certa" : d.resp === i ? " errada" : ""}" data-i="${i}"${d.resp === null ? "" : " disabled"}>≈ ${contagem(o.v)}</button>`).join("");
    $("des-ops").querySelectorAll("button").forEach((b) => (b.onclick = () => {
      d.resp = +b.dataset.i; desafio.total++; if (d.ops[d.resp].certo) desafio.acertos++; desenharDesafio();
    }));
    $("des-placar").textContent = desafio.total ? `${desafio.acertos} de ${desafio.total}` : "";
    $("des-resp").hidden = d.resp === null; $("des-ver").hidden = d.resp === null;
    if (d.resp !== null) {
      $("des-resp").innerHTML = `${d.ops[d.resp].certo ? "<b>Acertou!</b>" : "<b>Quase.</b>"} ${num(densLugar(d.lug))} t C ÷ ${num(K.fc, 2)} = ${massa(d.r.B)} de biomassa seca ÷ ${num(O.kg)} kg = <b>${contagem(d.n)} ${esc(O.varios)}</b>.`;
    }
  }
  $("des-novo").addEventListener("click", novoDesafio);
  $("des-ver").addEventListener("click", () => {
    const d = desafio.atual; S.lugar = d.lug.id; S.dens = densLugar(d.lug); S.area = "ha"; S.obj = d.ob; render();
    irSecao("ponto");
  });

  // ---------- Brasil inteiro (só com o integrado a 30 m) ----------
  function desenharBrasil() {
    const t = DADOS.D && totalBrasil(DADOS.D);
    if (!t) { $("br-corpo").innerHTML = `<p class="sub">Aparece aqui quando a estatística de 30 m do mapa integrado alfa v0_1 entrar no explorador. Até lá, esta aba não usa totais nacionais de prévias em outras escalas.</p>`; return; }
    const pg = t.tC / 1e9, co2 = (t.tC * K.co2PorC) / 1e9;
    $("br-corpo").innerHTML = `<div class="kpis"><div class="card kpi"><div class="label">Carbono acima do solo, Brasil, ${t.ano}</div><div class="value">${num(pg)}<small>Gt C</small></div><div class="tnote">${esc(t.fonte.replace(/_/g, " "))}, estatística 30 m</div></div>` +
      `<div class="card kpi"><div class="label">Se virasse CO₂</div><div class="value">${num(co2)}<small>Gt CO₂</small></div><div class="tnote">≈ ${num(co2 / 37.4, 2)} anos das emissões fósseis do mundo (37,4 Gt CO₂ em 2024)</div></div>` +
      `<div class="card kpi"><div class="label">Comparado com todas as pessoas do planeta</div><div class="value">${num(pg / 0.06)}<small>vezes</small></div><div class="tnote">o carbono de toda a humanidade é cerca de 60,0 milhões de t C</div></div></div>`;
  }

  // ---------- seções (abas do topo) e abas pequenas do ponto ----------
  // uma seção por vez: a pessoa só rola quando escolhe outra seção; a escolhida fica no endereço (#comparacoes…)
  function irSecao(id, rolar = true) {
    const ok = doc.querySelector(`[data-secao-corpo="${id}"]`) ? id : "ponto";
    doc.querySelectorAll("[data-secao]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.secao === ok)));
    doc.querySelectorAll("[data-secao-corpo]").forEach((c) => { c.hidden = c.dataset.secaoCorpo !== ok; });
    try { const u = new URL(win.location.href); u.hash = ok === "ponto" ? "" : ok; win.history.replaceState(null, "", u); } catch (_) {}
    win.dispatchEvent(new win.Event("resize")); // o mapa e a cena 3D se reajustam ao voltar a aparecer
    if (rolar) { const n = doc.querySelector(".secoes"); if (n && n.getBoundingClientRect().top < 0) n.scrollIntoView({ block: "start" }); }
  }
  doc.querySelectorAll("[data-secao]").forEach((b) => b.addEventListener("click", () => irSecao(b.dataset.secao)));
  if (win.location.hash) irSecao(win.location.hash.slice(1), false);
  doc.querySelectorAll("[data-aba]").forEach((b) => b.addEventListener("click", () => {
    const lista = b.closest("[role=tablist]"), pai = lista.parentElement;
    lista.querySelectorAll("[data-aba]").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    pai.querySelectorAll(":scope > [data-aba-corpo]").forEach((c) => { c.hidden = c.dataset.abaCorpo !== b.dataset.aba; });
  }));

  // ---------- ponte com a inspeção do ponto (ponto.js) ----------
  // classe da Col. 11 → série do dados.json que o integrado usa nela (para a média de reserva)
  const fontePorClasse = (bioma, c) => ([3, 4, 5, 6, 49].includes(c) ? (bioma === "Cerrado" && (c === 3 || c === 4) ? "gt_cerrado" : "esa")
    : c === 15 ? "pastagem_gpp" : [11, 12].includes(c) ? (bioma === "Pampa" && c === 12 ? "pampa_campo" : "campos_gpp") : "agricultura");
  win.MV = {
    aplicarPonto(p) {
      // o botão do lugar continua aceso enquanto o ponto inspecionado for o pixel daquele lugar
      const l = LUGARES.find((x) => x.pt && Math.abs(x.pt[0] - p.lat) < 2e-5 && Math.abs(x.pt[1] - p.lon) < 2e-5);
      S.lugarChip = l ? l.id : null; S.ponto = p; S.lugar = null; S.dens = p.dens; render();
    },
    mediaClasse(bioma, classe) {
      if (!DADOS.D) return null;
      const x = escolherFonte(DADOS.D, { bioma, classe, fonte: fontePorClasse(bioma, classe) });
      return x ? x.dens : null;
    },
    ponto: () => S.ponto,
  };

  // ---------- dados ----------
  render();
  novoDesafio();
  desenharBrasil();
  if (typeof win.fetch === "function") {
    win.fetch("../dados.json").then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((D) => {
      DADOS.D = D;
      for (const l of LUGARES) { const x = escolherFonte(D, l); if (x) DADOS.por[l.id] = x; }
      const lug = lugarAtual(); if (lug) S.dens = densLugar(lug);
      render(); desenharBrasil();
      if (desafio.atual && desafio.atual.resp === null) novoDesafio();
    }).catch(() => { $("origem").insertAdjacentHTML("beforeend", " <span class=\"aviso\">Os dados do explorador não carregaram; usando a cópia de 29/11.</span>"); });
  }
}

if (typeof module !== "undefined" && module.exports) module.exports = { K, AREAS, OBJETOS, LUGARES, calcular, equivalencia, passoIcone, densidadeLugar, escolherFonte, totalBrasil, opcoesDesafio, areaHa, num, massa, volume, comprimento };
if (typeof document !== "undefined" && document.getElementById("cima")) iniciar(document, window);
