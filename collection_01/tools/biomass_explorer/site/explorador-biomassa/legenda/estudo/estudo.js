/* Estudo de faixas e cores do mapa de carbono (legenda/estudo/). Tudo roda no navegador.
   Dados: dados/<região>.png (R*256+G = t C/ha × 100; B = 255 sem dado, 128 limite de bioma) e dados/hist.json (área por valor, grupo e bioma, mapa inteiro de 2025).
   Cores: paletas interpoladas em passos iguais no OKLab; daltonismo simulado com Machado et al. (2009), severidade 1. */
(function () {
  "use strict";
  const L = window.L3 || ((pt) => pt);
  const BASE = window.ESTUDO_BASE || "";
  const $ = (s) => document.querySelector(s);
  const NF = (x, c) => x.toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });

  // ------------------------------------------------------------ opções
  const REG = [
    ["brasil_02", L("Brasil", "Brazil", "Brasil")],
    ["amazonia_central", L("Amazônia central (AM)", "Central Amazônia (AM)", "Amazônia central (AM)")],
    ["amazonia_arco", L("Amazônia, norte de MT", "Amazônia, northern MT", "Amazônia, norte de MT")],
    ["roraima_lavrado", L("Campos de Roraima", "Roraima grasslands", "Campos de Roraima")],
    ["cerrado_chapada", L("Cerrado (GO e TO)", "Cerrado (GO and TO)", "Cerrado (GO y TO)")],
    ["caatinga_sertao", L("Caatinga, sertão de PE", "Caatinga, inland PE", "Caatinga, sertón de PE")],
    ["mata_atlantica_serra_do_mar", L("Mata Atlântica, Serra do Mar", "Mata Atlântica, Serra do Mar", "Mata Atlântica, Serra do Mar")],
    ["mata_atlantica_campos_altitude", L("Campos de altitude e araucária (SC/RS)", "Highland grasslands and araucaria (SC/RS)", "Campos de altura y araucaria (SC/RS)")],
    ["pantanal_nhecolandia", L("Pantanal, Nhecolândia", "Pantanal, Nhecolândia", "Pantanal, Nhecolândia")],
    ["pampa_campanha", L("Pampa, Campanha (RS)", "Pampa, Campanha (RS)", "Pampa, Campanha (RS)")],
  ];
  const FX = [
    ["adot", "★ " + L("Adotadas (13)", "Adopted (13)", "Adoptados (13)"), [0.25, 0.5, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]],
    ["ant", L("Anteriores (12)", "Previous (12)", "Anteriores (12)"), [0.25, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 100, 150]],
    ["c075", L("Adotadas + 0,75 (14)", "Adopted + 0.75 (14)", "Adoptados + 0,75 (14)"), [0.25, 0.5, 0.75, 1, 1.5, 2, 5, 10, 20, 30, 50, 80, 120]],
    ["jenks", L("Jenks em log, sem arredondar (13)", "Jenks on log, not rounded (13)", "Jenks en log, sin redondear (13)"), [0.3, 0.79, 1.4, 2.05, 3.39, 6.06, 10.34, 17.62, 30.05, 50.99, 83.61, 121.29]],
    ["area", L("Mesma área por faixa (13)", "Equal area per class (13)", "Misma área por rango (13)"), [1.25, 1.59, 2.01, 2.89, 4.7, 9.06, 22.73, 49.2, 87.03, 111.26, 125.58, 140.54]],
  ];
  (window.FX_EXTRA || []).forEach((x) => FX.push([x[0], L(x[1], x[2], x[3]), x[4]]));
  // faixas descartadas pelo estudo e o motivo (números da Tabela 1 do resumo científico)
  const DESC = {
    c075: L("a faixa de 0,75 a 1 t C/ha cobre só 1,7% da área com carbono, quase toda pastagem e mosaico, e a 14ª cor deixa as vizinhas mais difíceis de distinguir para quem tem daltonismo.", "the 0.75 to 1 t C/ha class covers only 1.7% of the area with carbon, almost all pasture and mosaic, and the 14th color makes neighboring colors harder to tell apart for people with color blindness.", "el rango de 0,75 a 1 t C/ha cubre solo el 1,7% del área con carbono, casi todo pastura y mosaico, y el 14.º color hace que los vecinos sean más difíciles de distinguir para personas con daltonismo."),
    area: L("junta toda a vegetação herbácea abaixo de 1 t C/ha numa faixa só.", "puts all herbaceous vegetation below 1 t C/ha in a single class.", "junta toda la vegetación herbácea por debajo de 1 t C/ha en un solo rango."),
    iguais: L("gasta quase todos os limites nas florestas e deixa 49% da área do país numa faixa só.", "spends almost all limits on forests and leaves 49% of the country’s area in a single class.", "gasta casi todos los límites en los bosques y deja el 49% del área del país en un solo rango."),
    carbono: L("gasta quase todos os limites nas florestas e deixa 58% da área do país numa faixa só.", "spends almost all limits on forests and leaves 58% of the country’s area in a single class.", "gasta casi todos los límites en los bosques y deja el 58% del área del país en un solo rango."),
    geom: L("mostra menos detalhe dentro dos grupos de cobertura que as adotadas (3,1 contra 3,6 faixas por grupo e bioma), com limites que não são números redondos.", "shows less detail within land cover groups than the adopted classes (3.1 vs 3.6 classes per group and biome), with limits that are not round numbers.", "muestra menos detalle dentro de los grupos de cobertura que los adoptados (3,1 contra 3,6 rangos por grupo y bioma), con límites que no son números redondos."),
    jenkslin: L("gasta quase todos os limites nas florestas e deixa 43% da área do país numa faixa só.", "spends almost all limits on forests and leaves 43% of the country’s area in a single class.", "gasta casi todos los límites en los bosques y deja el 43% del área del país en un solo rango."),
    cauda: L("para em 9 faixas e deixa 62% da área do país numa faixa só.", "stops at 9 classes and leaves 62% of the country’s area in a single class.", "se detiene en 9 rangos y deja el 62% del área del país en un solo rango."),
  };
  const PROPOSTA = "logo_suave";
  const PALN = {
    logo_suave: L("Creme ao marinho", "Cream to navy", "Crema a marino"), atual: L("Atual", "Current", "Actual"),
    logo_grafite: L("Creme ao grafite", "Cream to graphite", "Crema a grafito"), logo_clara: L("Clara", "Light", "Clara"),
    viridis: "Viridis", cividis: "Cividis", batlow: "Batlow", ylgnbu: L("Amarelo ao azul", "Yellow to blue", "Amarillo a azul"), equipe: L("Amarelo ao roxo", "Yellow to purple", "Amarillo a morado"), equipe2: L("Verde ao roxo", "Green to purple", "Verde a morado"), equipe3: L("Verde, azul e roxo", "Green, blue and purple", "Verde, azul y morado"),
  };
  const PALS = Object.keys(PALN).filter((k) => window.PAL_ANC && PAL_ANC[k]);
  const ZERO = [["cinza", L("Cinza claro", "Light gray", "Gris claro"), "#D9D9D4"], ["cinza2", L("Cinza médio", "Mid gray", "Gris medio"), "#9A9A96"],
    ["grafite", L("Grafite da logo", "Logo graphite", "Grafito del logo"), "#3B332E"], ["preto", L("Preto", "Black", "Negro"), "#111111"]];
  const VIS = [["normal", L("Comum", "Normal", "Común")], ["protan", L("Protanopia", "Protanopia", "Protanopía")], ["deutan", L("Deuteranopia", "Deuteranopia", "Deuteranopía")],
    ["tritan", L("Tritanopia", "Tritanopia", "Tritanopía")], ["cinza", L("Tons de cinza", "Grayscale", "Tonos de gris")]];
  const BIO = [[0, L("Brasil", "Brazil", "Brasil")], [1, "Amazônia"], [2, "Caatinga"], [3, "Cerrado"], [4, "Mata Atlântica"], [5, "Pampa"], [6, "Pantanal"]];
  const GRP = [[-1, L("Toda a área", "All area", "Toda el área")], [1, L("Floresta e savana", "Forest and savanna", "Bosque y sabana")],
    [2, L("Herbácea nativa", "Native herbaceous", "Herbácea nativa")], [3, L("Pastagem e mosaico", "Pasture and mosaic", "Pastura y mosaico")], [4, L("Agricultura", "Agriculture", "Agricultura")]];

  const st = { reg: "brasil_02", fx: "adot", pal: "logo_suave", zero: "cinza", vis: "normal", bio: 0, inv: "0", fix: "" };
  const q = new URLSearchParams(location.hash.slice(1));
  for (const k of Object.keys(st)) if (q.has(k)) st[k] = k === "bio" ? +q.get(k) : q.get(k);
  const LET = {}; PALS.forEach((k, i) => (LET[k] = "ABCDEFGHIJKL"[i]));
  const letra = (k) => (LET[k] ? '<b class="let">' + LET[k] + "</b>" : "");
  const nomeP = (k) => (PALN[k] || k) + (k === PROPOSTA ? " ★" : "");

  // ------------------------------------------------------------ cor
  const hex2 = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const delin = (c) => { c = Math.min(1, Math.max(0, c)); return c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055; };
  function oklab(rgb) {
    const [r, g, b] = rgb.map(lin);
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b),
      s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
  }
  function ok2rgb([L0, a, b]) {
    const l = (L0 + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L0 - 0.1055613458 * a - 0.0638541728 * b) ** 3, s = (L0 - 0.0894841775 * a - 1.291485548 * b) ** 3;
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s].map(delin);
  }
  function rampa(anc, n) {
    const P = anc.map((h) => oklab(hex2(h)));
    if (n === anc.length) return anc.map(hex2);
    const d = [0];
    for (let i = 1; i < P.length; i++) d.push(d[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1], P[i][2] - P[i - 1][2]));
    const out = [];
    for (let k = 0; k < n; k++) {
      const t = (d[d.length - 1] * k) / (n - 1);
      let i = 1; while (i < d.length - 1 && d[i] < t) i++;
      const u = (t - d[i - 1]) / (d[i] - d[i - 1] || 1);
      out.push(ok2rgb(P[i - 1].map((x, j) => x + (P[i][j] - x) * u)));
    }
    return out;
  }
  const CVD = {
    protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
    tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
  };
  function simula(rgb, v) {
    if (v === "normal") return rgb;
    const c = rgb.map(lin);
    if (v === "cinza") { const y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; return [y, y, y].map(delin); }
    return CVD[v].map((r) => delin(r[0] * c[0] + r[1] * c[1] + r[2] * c[2]));
  }
  const css = (c) => "rgb(" + c.map((x) => Math.round(x * 255)).join(",") + ")";
  const u32 = (c) => (255 << 24 | Math.round(c[2] * 255) << 16 | Math.round(c[1] * 255) << 8 | Math.round(c[0] * 255)) >>> 0;
  const fxDe = (k) => FX.find((f) => f[0] === k) || FX[0];
  // cores das classes (0 = zero, 1..n) para paleta, faixas e visão
  function cores(pal, fx, vis, zero) {
    const n = fxDe(fx)[2].length + 1;
    const z = hex2((ZERO.find((x) => x[0] === zero) || ZERO[0])[2]);
    const r = rampa(PAL_ANC[pal], n).slice(); if (st.inv === "1") r.reverse();
    return [z, ...r].map((c) => simula(c, vis));
  }
  function menorDist(pal, fx, vis) {
    const c = cores(pal, fx, vis, st.zero).slice(1).map(oklab);
    let m = 1e9;
    for (let i = 1; i < c.length; i++) m = Math.min(m, 100 * Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1], c[i][2] - c[i - 1][2]));
    return m;
  }

  // ------------------------------------------------------------ chips
  function chips(el, itens, chave, extra) {
    el.innerHTML = "";
    for (const it of itens) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "chip"; b.dataset.v = it[0];
      if (extra) b.appendChild(extra(it));
      b.appendChild(document.createTextNode(it[1]));
      b.setAttribute("aria-pressed", String(st[chave] == it[0]));
      b.onclick = () => { st[chave] = chave === "bio" ? +it[0] : it[0]; atualiza(chave); };
      el.appendChild(b);
    }
  }
  function marca() {
    for (const [id, k] of [["#c-reg", "reg"], ["#c-fx", "fx"], ["#c-fx2", "fx"], ["#c-pal", "pal"], ["#c-zero", "zero"], ["#c-vis", "vis"], ["#c-bio", "bio"]])
      $(id).querySelectorAll(".chip").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v == st[k])));
    document.querySelectorAll("#minis .mini").forEach((m) => m.setAttribute("aria-pressed", String(m.dataset.v === st.pal)));
  }
  function grad(pal) {
    const c = cores(pal, st.fx, st.vis, st.zero).slice(1).map(css);
    return "linear-gradient(90deg," + c.map((x, i) => x + " " + (100 * i / c.length).toFixed(1) + "% " + (100 * (i + 1) / c.length).toFixed(1) + "%").join(",") + ")";
  }
  function montaChips() {
    chips($("#c-pal"), PALS.map((k) => [k, nomeP(k)]), "pal", (it) => { const f = document.createElement("span"); f.style.display = "contents"; f.innerHTML = letra(it[0]) + '<span class="gr" style="background:' + grad(it[0]) + '"></span>'; return f; });
    chips($("#c-reg"), REG, "reg");
    chips($("#c-fx"), FX.filter((f) => !DESC[f[0]]), "fx");
    chips($("#c-fx2"), FX.filter((f) => DESC[f[0]]), "fx");
    chips($("#c-zero"), ZERO, "zero", (it) => { const s = document.createElement("span"); s.className = "bola"; s.style.background = css(simula(hex2(it[2]), st.vis)); return s; });
    chips($("#c-vis"), VIS, "vis");
    chips($("#c-bio"), BIO, "bio");
  }

  // ------------------------------------------------------------ dados dos mapas
  const DADOS = {};
  async function carrega(id) {
    if (DADOS[id]) return DADOS[id];
    const blob = await (await fetch(BASE + "dados/" + id + ".png")).blob();
    let img;
    try { img = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" }); }
    catch (e) { img = await createImageBitmap(blob); }
    const cv = document.createElement("canvas"); cv.width = img.width; cv.height = img.height;
    const cx = cv.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" }); cx.drawImage(img, 0, 0);
    const px = cx.getImageData(0, 0, img.width, img.height).data, n = img.width * img.height;
    const v = new Uint16Array(n), fl = new Uint8Array(n);
    for (let i = 0; i < n; i++) { v[i] = px[4 * i] * 256 + px[4 * i + 1]; const b = px[4 * i + 2]; fl[i] = b > 200 ? 255 : b > 60 ? 254 : 0; }
    return (DADOS[id] = { w: img.width, h: img.height, v, fl, cls: {} });
  }
  function lut(fx) {
    const b = fxDe(fx)[2].map((x) => Math.round(x * 100)), t = new Uint8Array(65536);
    for (let c = 1, k = 0; c < 65536; c++) { while (k < b.length && c > b[k]) k++; t[c] = k + 1; }
    return t;
  }
  const LUTS = {};
  function classes(d, fx) {
    if (d.cls[fx]) return d.cls[fx];
    const t = LUTS[fx] || (LUTS[fx] = lut(fx)), n = d.v.length, c = new Uint8Array(n);
    for (let i = 0; i < n; i++) c[i] = d.fl[i] || t[d.v[i]];
    return (d.cls[fx] = c);
  }

  // ------------------------------------------------------------ desenho
  const fundo = () => hex2(getComputedStyle(document.documentElement).getPropertyValue("--paper-2").trim() || "#ece4d6");
  function tabela(pal, vis) {
    vis = vis || st.vis;
    const c = cores(pal, st.fx, vis, st.zero), t = new Uint32Array(256);
    t.fill(u32(fundo()));
    c.forEach((x, i) => (t[i] = u32(x)));
    t[254] = u32(simula(hex2("#2a2119"), vis));
    return t;
  }
  const view = { cx: 0, cy: 0, s: 1, W: 1, ok: false };
  let dAtual = null;
  function desenha(canvas, t, escala) {
    const d = dAtual, W = canvas.width, H = canvas.height, cls = classes(d, st.fx);
    const cx = canvas.getContext("2d"), im = cx.createImageData(W, H), o = new Uint32Array(im.data.buffer);
    const s = view.s * escala, x0 = view.cx - W / 2 / s, y0 = view.cy - H / 2 / s, vaz = t[255];
    const col = new Int32Array(W);
    for (let x = 0; x < W; x++) { const sx = Math.floor(x0 + (x + 0.5) / s); col[x] = sx >= 0 && sx < d.w ? sx : -1; }
    for (let y = 0; y < H; y++) {
      const sy = Math.floor(y0 + (y + 0.5) / s), base = sy * d.w, lin0 = y * W;
      if (sy < 0 || sy >= d.h) { o.fill(vaz, lin0, lin0 + W); continue; }
      for (let x = 0; x < W; x++) o[lin0 + x] = col[x] < 0 ? vaz : t[cls[base + col[x]]];
    }
    cx.putImageData(im, 0, 0);
  }
  const mapa = $("#mapa");
  function dimensiona() {
    const r = Math.min(2, window.devicePixelRatio || 1), w = Math.round(mapa.clientWidth * r);
    const asp = dAtual ? dAtual.h / dAtual.w : 0.8;
    const h = Math.round(Math.min(w * asp, window.innerHeight * 0.62 * r));
    if (mapa.width !== w || mapa.height !== h) { mapa.width = w; mapa.height = h; }
    mapa.style.height = h / r + "px";
    document.querySelectorAll(".mini canvas").forEach((c) => {
      const cw = Math.round(c.clientWidth || 220); c.width = cw; c.height = Math.round(cw * h / w); c.style.height = c.height + "px";
    });
  }
  function encaixa() { const d = dAtual; view.s = Math.min(mapa.width / d.w, mapa.height / d.h); view.cx = d.w / 2; view.cy = d.h / 2; view.ok = true; }
  function limita() {
    const d = dAtual, sMin = Math.min(mapa.width / d.w, mapa.height / d.h) * 0.8;
    view.s = Math.min(Math.max(view.s, sMin), 14 * (window.devicePixelRatio || 1));
    view.cx = Math.min(Math.max(view.cx, 0), d.w); view.cy = Math.min(Math.max(view.cy, 0), d.h);
  }
  let pedido = 0;
  function redesenha() {
    if (pedido || !dAtual) return;
    pedido = requestAnimationFrame(() => {
      pedido = 0; limita();
      desenha(mapa, tabela(st.pal), 1);
      document.querySelectorAll("#minis .mini canvas").forEach((c) => desenha(c, tabela(c.parentNode.dataset.v), c.width / mapa.width));
      document.querySelectorAll("#visoes .mini canvas").forEach((c) => desenha(c, tabela(st.pal, c.parentNode.dataset.vis), c.width / mapa.width));
      document.querySelectorAll("#fixos-l .mini canvas").forEach((c) => desenha(c, tabela(c.parentNode.dataset.v), c.width / mapa.width));
    });
  }

  // legenda e notas
  const fmt = (x) => NF(x, x < 1 && Math.round(x * 100) % 10 ? 2 : x < 10 && x % 1 ? (Math.round(x * 100) % 10 ? 2 : 1) : 0);
  function legenda() {
    const b = fxDe(st.fx)[2], c = cores(st.pal, st.fx, st.vis, st.zero), n = b.length + 1;
    let h = '<div class="leg-barra">' + c.map((x, i) => '<span class="' + (i ? "" : "z") + '" style="background:' + css(x) + '" title="' + (i === 0 ? "0" : i === 1 ? "0–" + fmt(b[0]) : i === n ? "> " + fmt(b[n - 2]) : fmt(b[i - 2]) + "–" + fmt(b[i - 1])) + ' t C/ha"></span>').join("") + "</div>";
    h += '<div class="leg-rot"><span class="z" style="left:0">0</span>' + b.map((x, i) => '<span style="left:' + (100 * (i + 1) / n).toFixed(2) + '%">' + fmt(x) + "</span>").join("") + "</div>";
    h += '<div class="leg-un">t C/ha · ' + L("cada faixa vai de “maior que o limite da esquerda” até “menor ou igual ao da direita”", "each class goes from “greater than the left limit” to “less than or equal to the right one”", "cada rango va de “mayor que el límite de la izquierda” a “menor o igual que el de la derecha”") + "</div>";
    if (DESC[st.fx]) h += '<div class="aviso-desc"><b>' + L("Faixas descartadas pelo estudo:", "Classes discarded by the study:", "Rangos descartados por el estudio:") + "</b> " + fxDe(st.fx)[1] + ": " + DESC[st.fx] + "</div>";
    $("#legenda").innerHTML = h;
    const nt = VIS.map(([v, nm]) => { const m = menorDist(st.pal, st.fx, v); return '<span class="' + (m < 5 ? "ruim" : "") + '">' + (m < 5 ? "⚠ " : "✓ ") + nm + " " + NF(m, 1) + "</span>"; });
    $("#notas").innerHTML = '<span style="background:none;padding-left:0">' + L("Diferença entre cores vizinhas (✓ 5 ou mais se distinguem; ⚠ abaixo de 5 se confundem):", "Difference between neighboring colors (✓ 5 or more can be told apart; ⚠ below 5 look alike):", "Diferencia entre colores vecinos (✓ 5 o más se distinguen; ⚠ por debajo de 5 se confunden):") + "</span>" + nt.join("");
  }
  function minis() {
    const el = $("#minis");
    if (!el) return;
    if (!el.children.length) {
      for (const k of PALS) {
        const m = document.createElement("div"); m.className = "mini"; m.dataset.v = k; m.setAttribute("role", "button"); m.tabIndex = 0;
        m.innerHTML = '<canvas aria-hidden="true"></canvas><div class="nm"><span>' + letra(k) + " " + nomeP(k) + '</span><small></small></div><div class="gr"></div>';
        m.onclick = () => { st.pal = k; atualiza("pal"); window.scrollTo({ top: mapa.getBoundingClientRect().top + scrollY - 120, behavior: "smooth" }); };
        m.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); m.onclick(); } };
        el.appendChild(m);
      }
    }
    el.querySelectorAll(".mini").forEach((m) => {
      const k = m.dataset.v, c = cores(k, st.fx, st.vis, st.zero), md = menorDist(k, st.fx, st.vis);
      m.querySelector(".gr").innerHTML = c.map((x) => '<i style="background:' + css(x) + '"></i>').join("");
      const sm = m.querySelector("small"); sm.textContent = (md < 5 ? "⚠ " : "✓ ") + NF(md, 1); sm.className = md < 5 ? "ruim" : "bom";
      sm.title = L("menor diferença entre cores vizinhas nesta visão", "smallest difference between neighboring colors in this vision", "menor diferencia entre colores vecinos en esta visión");
    });
  }
  function visoes() {
    const el = $("#visoes");
    if (!el) return;
    if (!el.children.length) {
      for (const [v, nm] of VIS) {
        const m = document.createElement("div"); m.className = "mini"; m.dataset.vis = v; m.setAttribute("role", "button"); m.tabIndex = 0;
        m.innerHTML = '<canvas aria-hidden="true"></canvas><div class="nm"><span>' + nm + '</span><small></small></div><div class="gr"></div>';
        m.onclick = () => { st.vis = v; atualiza("vis"); };
        m.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); m.onclick(); } };
        el.appendChild(m);
      }
    }
    el.querySelectorAll(".mini").forEach((m) => {
      const v = m.dataset.vis, c = cores(st.pal, st.fx, v, st.zero), md = menorDist(st.pal, st.fx, v);
      m.setAttribute("aria-pressed", String(v === st.vis));
      m.querySelector(".gr").innerHTML = c.map((x) => '<i style="background:' + css(x) + '"></i>').join("");
      const sm = m.querySelector("small"); sm.textContent = (md < 5 ? "⚠ " : "✓ ") + NF(md, 1); sm.className = md < 5 ? "ruim" : "bom";
    });
  }
  function tab2() {
    if (!$("#tab2")) return;
    let h = $("#tab2 caption").outerHTML + "<thead><tr><th>" + L("Paleta", "Palette", "Paleta") + "</th>" + VIS.map((v) => '<th class="num">' + v[1] + "</th>").join("") + "</tr></thead><tbody>";
    for (const k of PALS) h += '<tr class="' + (k === st.pal ? "atual" : "") + '"><td>' + letra(k) + " " + PALN[k] + "</td>" + VIS.map(([v]) => { const m = menorDist(k, st.fx, v); return '<td class="num' + (m < 5 ? " ruim" : "") + '">' + NF(m, 1) + "</td>"; }).join("") + "</tr>";
    $("#tab2").innerHTML = h + "</tbody>";
  }

  // ------------------------------------------------------------ roscas
  let AM = null;
  function arco(cx, cy, r0, r1, a0, a1) {
    if (a1 - a0 >= 2 * Math.PI - 1e-6) a1 = a0 + 2 * Math.PI - 1e-4;
    const g = a1 - a0 > Math.PI ? 1 : 0, p = (r, a) => (cx + r * Math.sin(a)).toFixed(2) + " " + (cy - r * Math.cos(a)).toFixed(2);
    return "M" + p(r1, a0) + "A" + r1 + " " + r1 + " 0 " + g + " 1 " + p(r1, a1) + "L" + p(r0, a1) + "A" + r0 + " " + r0 + " 0 " + g + " 0 " + p(r0, a0) + "Z";
  }
  function roscas() {
    if (!AM) return;
    const b = fxDe(st.fx)[2], n = b.length + 1, t = LUTS[st.fx] || (LUTS[st.fx] = lut(st.fx)), c = cores(st.pal, st.fx, st.vis, st.zero);
    const nomeF = (i) => (i === 0 ? "0" : i === 1 ? "0–" + fmt(b[0]) : i === n ? "> " + fmt(b[n - 2]) : fmt(b[i - 2]) + "–" + fmt(b[i - 1])) + " t C/ha";
    let html = "";
    GRP.forEach(([g, nome], gi) => {
      const cont = new Float64Array(n + 1); let tot = 0;
      for (let i = 0; i < AM.v.length; i++) {
        if (st.bio && AM.b[i] !== st.bio) continue;
        if (g > 0 && AM.g[i] !== g) continue;
        cont[AM.v[i] ? t[AM.v[i]] : 0] += AM.a[i]; tot += AM.a[i];
      }
      let ent = 0, mx = 0, a = 0, path = "";
      for (let i = 0; i <= n; i++) { if (!cont[i]) continue; const p = cont[i] / tot; ent -= p * Math.log(p); mx = Math.max(mx, p); }
      for (let i = 0; i <= n; i++) {
        if (!cont[i]) continue;
        const p = cont[i] / tot, a1 = a + p * 2 * Math.PI;
        path += '<path d="' + arco(60, 60, 34, 58, a, a1) + '" fill="' + css(c[i]) + '" data-d="' + nome + " · " + nomeF(i) + " · " + NF(100 * p, 1) + '%"></path>';
        a = a1;
      }
      const centro = tot ? '<text x="60" y="57" text-anchor="middle" font-size="15" font-weight="700" fill="currentColor">' + NF(Math.exp(ent), 1) + '</text><text x="60" y="71" text-anchor="middle" font-size="7.5" fill="currentColor" opacity=".7">' + L("faixas efetivas", "effective classes", "rangos efectivos") + "</text>"
        : '<text x="60" y="63" text-anchor="middle" font-size="9" fill="currentColor" opacity=".6">' + L("sem pixels", "no pixels", "sin píxeles") + "</text>";
      html += '<div class="rosca' + (gi ? "" : " grande") + '"><svg viewBox="0 0 120 120" role="img" aria-label="' + nome + '">' + path + centro + '</svg><div class="t">' + nome + '</div><div class="m">' +
        (tot ? L("maior faixa: ", "fullest class: ", "rango más lleno: ") + NF(100 * mx, 0) + "% · " + NF(tot / 1e6, tot < 1e7 ? 2 : 1) + L(" milhões de ha", " million ha", " millones de ha") : "") + "</div></div>";
    });
    $("#roscas").innerHTML = html;
    $("#ros-dica").textContent = L("“Faixas efetivas” é a exponencial da entropia da área por faixa: quantas faixas, de tamanho igual, dariam a mesma diversidade.", "“Effective classes” is the exponential of the entropy of the area per class: how many equal-sized classes would give the same diversity.", "“Rangos efectivos” es la exponencial de la entropía del área por rango: cuántos rangos de igual tamaño darían la misma diversidad.");
    $("#roscas").querySelectorAll("path").forEach((p) => {
      const on = () => { $("#roscas").querySelectorAll("path.on").forEach((x) => x.classList.remove("on")); p.classList.add("on"); $("#ros-dica").textContent = p.dataset.d; };
      p.addEventListener("mouseenter", on); p.addEventListener("click", on);
    });
  }


  // ------------------------------------------------------------ tabela de paletas e mapas fixados
  const GRUPOS = [["internas", L("Sugestões internas", "Internal suggestions", "Sugerencias internas")], ["poke", "Poke Palettes"], ["gee", "GEE Community"],
    ["matematica", L("Pela matemática", "By math", "Por las matemáticas")]];
  const GRUPO = {}; PALS.forEach((k) => (GRUPO[k] = "internas"));
  const COLS = [["normal", L("Comum", "Normal", "Común")], ["protan", "Prot."], ["deutan", "Deut."], ["tritan", "Trit."], ["cinza", L("Cinza", "Gray", "Gris")], ["zero", L("Zero", "Zero", "Cero")], ["logo", L("Logo", "Logo", "Logo")], ["conf", L("Confusão", "Confusion", "Confusión")], ["nota", L("Nota", "Score", "Nota")]];
  const LOGO = oklab(hex2("#7FA99B"));
  const tf = { vc: new Set(["normal", "protan", "deutan", "tritan", "cinza"]), grp: "todas", corte: false, cor: true, cont: true, logo: false, mat: "todas", vista: "paleta", ord: "nota", lim: 40 };
  let NOTAS = {}, chaveN = "";
  function notas(k) {
    const ch = st.fx + "|" + st.zero + "|" + st.inv + "|" + [...tf.vc].sort().join(",");
    if (ch !== chaveN) { NOTAS = {}; chaveN = ch; }
    if (NOTAS[k]) return NOTAS[k];
    const o = {};
    // confusão: % dos pares de cores vizinhas, somando as visões marcadas, com diferença abaixo de 5
    let par = 0, ruins = 0;
    for (const [v] of VIS) {
      const c = cores(k, st.fx, v, st.zero).slice(1).map(oklab);
      let m = 1e9;
      for (let i = 1; i < c.length; i++) { const d = 100 * Math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1], c[i][2] - c[i - 1][2]); m = Math.min(m, d); if (tf.vc.has(v)) { par++; if (d < 5) ruins++; } }
      o[v] = m;
    }
    o.conf = par ? (100 * ruins) / par : 0;
    let z = 1e9;
    for (const [v] of VIS) { if (!tf.vc.has(v)) continue; const c = cores(k, st.fx, v, st.zero).slice(0, 2).map(oklab); z = Math.min(z, 100 * Math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1], c[1][2] - c[0][2])); }
    const P = cores(k, st.fx, "normal", st.zero).slice(1).map(oklab), dL = P.slice(1).map((p, i) => p[0] - P[i][0]);
    o.zero = z; o.desce = dL.every((x) => x < 0) || dL.every((x) => x > 0);
    o.croma = Math.max(...P.map((p) => Math.hypot(p[1], p[2])));
    // continuidade: maior ângulo entre dois passos seguidos no OKLab; acima de 45° a cor dá um salto
    const S = P.slice(1).map((p, i) => p.map((x, j) => x - P[i][j]));
    o.ang = 0;
    for (let i = 1; i < S.length; i++) {
      const a = S[i - 1], b = S[i], na = Math.hypot(...a), nb = Math.hypot(...b);
      if (na < 1e-6 || nb < 1e-6) continue;
      o.ang = Math.max(o.ang, Math.acos(Math.max(-1, Math.min(1, (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / na / nb))) * 180 / Math.PI);
    }
    o.cont = o.ang <= 45;
    // lembra a logo: quão perto a paleta passa do verde da logo (#7FA99B); 10 = passa em cima, 0 = 20 ou mais de distância
    o.dlogo = Math.min(...P.map((p) => 100 * Math.hypot(p[0] - LOGO[0], p[1] - LOGO[1], p[2] - LOGO[2])));
    o.logo = Math.max(0, 10 - o.dlogo / 2);
    // matizes: quantas faixas de 45° do círculo de cores a paleta usa (só cores com croma de 0,04 ou mais)
    o.mat = new Set(P.filter((p) => Math.hypot(p[1], p[2]) >= 0.04).map((p) => Math.floor((((Math.atan2(p[2], p[1]) * 180) / Math.PI + 360) % 360) / 45))).size;
    o.nota = Math.min(...[...tf.vc].map((v) => o[v]));
    o.passa = o.desce && o.nota >= 5 && o.zero >= 5;
    return (NOTAS[k] = o);
  }
  const fixados = () => st.fix.split(",").filter((k) => k && PAL_ANC[k]);
  function fixa(k) {
    let f = fixados();
    f = f.includes(k) ? f.filter((x) => x !== k) : [...f, k].slice(-4);
    st.fix = f.join(","); hash(); tabelaPal(); fixos();
  }
  function tabelaPal() {
    const el = $("#tpal"); if (!el) return;
    $("#c-grp").innerHTML = "";
    for (const [g, nm] of [["todas", L("Todas", "All", "Todas")], ...GRUPOS]) {
      const b = document.createElement("button"); b.type = "button"; b.className = "chip";
      b.textContent = nm + " (" + Object.keys(GRUPO).filter((k) => g === "todas" || GRUPO[k] === g).length + ")";
      b.setAttribute("aria-pressed", String(tf.grp === g));
      b.onclick = () => { tf.grp = g; tf.lim = 40; tabelaPal(); };
      $("#c-grp").appendChild(b);
    }
    $("#c-filt").innerHTML = "";
    const chipF = (el, nm, on, fn) => { const b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.textContent = nm; b.setAttribute("aria-pressed", String(on)); b.onclick = () => { fn(); tf.lim = 40; tabelaPal(); }; el.appendChild(b); };
    for (const [k, nm] of [["cont", L("Sem saltos de cor", "No color jumps", "Sin saltos de color")], ["cor", L("Só coloridas (sem cinzas)", "Only colored (no grays)", "Solo coloreadas (sin grises)")],
      ["logo", L("Lembram a logo", "Resemble the logo", "Recuerdan el logo")], ["corte", L("Só as que passam no corte", "Only those that pass the cut", "Solo las que pasan el corte")]])
      chipF($("#c-filt"), nm, tf[k], () => (tf[k] = !tf[k]));
    $("#c-vc").innerHTML = '<span class="rot">' + L("Visões que entram na nota:", "Visions counted in the score:", "Visiones que cuentan en la nota:") + "</span>";
    for (const [v, nm] of VIS) chipF($("#c-vc"), nm, tf.vc.has(v), () => { if (tf.vc.has(v)) { if (tf.vc.size > 1) tf.vc.delete(v); } else tf.vc.add(v); });
    $("#c-mat").innerHTML = '<span class="rot">' + L("Matizes:", "Hues:", "Matices:") + "</span>";
    for (const [k, nm] of [["todas", L("Todas", "All", "Todas")], ["1", "1"], ["2", "2"], ["3", "3"], ["4", L("4 ou mais", "4 or more", "4 o más")]])
      chipF($("#c-mat"), nm, tf.mat === k, () => (tf.mat = k));
    $("#c-vista").innerHTML = '<span class="rot">' + L("Ver:", "View:", "Ver:") + "</span>";
    for (const [k, nm] of [["paleta", L("Paleta grande", "Large palette", "Paleta grande")], ["notas", L("Todas as notas", "All scores", "Todas las notas")]])
      chipF($("#c-vista"), nm, tf.vista === k, () => (tf.vista = k));
    // descarte (só Poke Palettes e GEE Community): saltos de cor e paletas quase cinzas
    const ext = (k) => GRUPO[k] === "poke" || GRUPO[k] === "gee";
    let ks = Object.keys(GRUPO).filter((k) => tf.grp === "todas" || GRUPO[k] === tf.grp);
    if (tf.cor) ks = ks.filter((k) => !ext(k) || notas(k).croma >= 0.05);
    if (tf.cont) ks = ks.filter((k) => !ext(k) || notas(k).cont);
    if (tf.logo) ks = ks.filter((k) => notas(k).dlogo <= 8);
    if (tf.mat !== "todas") ks = ks.filter((k) => (tf.mat === "4" ? notas(k).mat >= 4 : notas(k).mat === +tf.mat));
    if (tf.corte) ks = ks.filter((k) => notas(k).passa);
    // as que passam no corte vêm primeiro; depois as sem saltos; dentro de cada bloco, a coluna escolhida
    const bloco = (k) => (notas(k).passa ? 2 : 0) + (notas(k).cont ? 1 : 0);
    const sg = tf.ord === "conf" ? -1 : 1;
    ks.sort(tf.ord === "nome" ? (a, b) => nomeP(a).localeCompare(nomeP(b)) : (a, b) => bloco(b) - bloco(a) || sg * (notas(b)[tf.ord] - notas(a)[tf.ord]) || notas(b).nota - notas(a).nota);
    const cols = tf.vista === "notas" ? COLS : COLS.filter(([c]) => c === "nota" || c === "logo" || c === "conf");
    const melhor = {}; for (const [c] of cols) melhor[c] = c === "conf" ? Math.min(1e9, ...ks.map((k) => Math.round(notas(k)[c] * 10))) : Math.max(-1, ...ks.map((k) => Math.round(notas(k)[c] * 10)));
    const fx = fixados(), gnome = Object.fromEntries(GRUPOS);
    const th = (c, nm) => '<th class="num ord' + (tf.ord === c ? " on" : "") + '" data-o="' + c + '">' + nm + "</th>";
    $("#tpal-n").innerHTML = "<b>" + ks.length + "</b> " + L("paletas aparecem com estes filtros", "palettes shown with these filters", "paletas aparecen con estos filtros") + " · " + ks.filter((k) => notas(k).passa).length + L(" passam no corte", " pass the cut", " pasan el corte");
    let h = "<caption>" + L("A nota de cada visão é a menor diferença entre cores vizinhas; ★ marca a maior de cada coluna entre as que aparecem. A nota final é a pior das visões marcadas em “Visões que entram na nota”. Passam no corte as que têm nota 5 ou mais, zero 5 ou mais e claridade sempre na mesma direção. Logo: 10 quando a paleta passa pelo verde da logo, caindo até 0. Confusão: em quantos pares de cores vizinhas, somando as visões marcadas, a diferença fica abaixo de 5 (0% é o ideal; a ★ marca a menor). “Sem saltos” e “Só coloridas” valem só para Poke Palettes e GEE Community: sem saltos quer dizer nenhuma mudança de direção da cor maior que 45° entre dois passos seguidos.",
      "Each vision score is the smallest difference between neighboring colors; ★ marks the highest in each column among those shown. The final score is the worst of the visions checked in “Visions counted in the score”. Palettes pass the cut with score 5 or more, zero 5 or more and lightness always in the same direction. Logo: 10 when the palette goes through the logo green, falling to 0. Confusion: share of neighboring color pairs, over the checked visions, with a difference below 5 (0% is ideal; ★ marks the lowest). “No jumps” and “Only colored” apply only to Poke Palettes and GEE Community: no jumps means no change of color direction above 45° between two consecutive steps.",
      "La nota de cada visión es la menor diferencia entre colores vecinos; ★ marca la mayor de cada columna entre las que aparecen. La nota final es la peor de las visiones marcadas en “Visiones que cuentan en la nota”. Pasan el corte las que tienen nota 5 o más, cero 5 o más y claridad siempre en la misma dirección. Logo: 10 cuando la paleta pasa por el verde del logo, bajando hasta 0. Confusión: en cuántos pares de colores vecinos, sumando las visiones marcadas, la diferencia queda por debajo de 5 (0% es lo ideal; la ★ marca la menor). “Sin saltos” y “Solo coloreadas” valen solo para Poke Palettes y GEE Community: sin saltos significa ningún cambio de dirección del color mayor que 45° entre dos pasos seguidos.") +
      '</caption><thead><tr><th></th><th class="ord' + (tf.ord === "nome" ? " on" : "") + '" data-o="nome">' + L("Paleta", "Palette", "Paleta") + "</th>" +
      cols.map(([c, nm]) => th(c, nm)).join("") + '<th title="' + L("claridade sempre na mesma direção", "lightness always in the same direction", "claridad siempre en la misma dirección") + '">' + L("Clar.", "Light.", "Clar.") + '</th><th title="' + L("sem saltos de cor", "no color jumps", "sin saltos de color") + '">' + L("Contín.", "Smooth", "Contin.") + "</th></tr></thead><tbody>";
    for (const k of ks.slice(0, tf.lim)) {
      const n = notas(k), c = cores(k, st.fx, "normal", st.zero).slice(1).map(css);
      const barra = '<span class="tgr' + (tf.vista === "paleta" ? " g" : "") + '">' + c.map((x) => '<i style="background:' + x + '"></i>').join("") + "</span>";
      const nome = letra(k) + " " + nomeP(k) + ' <small class="tg">' + gnome[GRUPO[k]] + " · " + n.mat + L(" matiz", " hue", " matiz") + (n.mat === 1 ? "" : L("es", "s", "es")) + "</small>";
      h += '<tr data-k="' + k + '" class="' + (k === st.pal ? "atual " : "") + (n.passa ? "passa" : "") + '"><td><button type="button" class="pino' + (fx.includes(k) ? " on" : "") + '" data-f="' + k + '" title="' + L("Fixar nos mapas ao lado", "Pin to the side maps", "Fijar en los mapas al lado") + '">📌</button></td><td class="' + (tf.vista === "paleta" ? "larga" : "") + '">' +
        (tf.vista === "paleta" ? barra + "<br>" + nome : barra + nome) + "</td>" +
        cols.map(([col]) => { const v = n[col], st_ = Math.round(v * 10) === melhor[col]; const ruim = col === "conf" ? v > 0 : v < 5 && col !== "logo"; return '<td class="num' + (ruim ? " ruim" : "") + '">' + (st_ ? "★ " : "") + (col === "conf" ? NF(v, 0) + "%" : NF(v, 1)) + "</td>"; }).join("") + "<td>" + (n.desce ? "✓" : '<span class="ruim-t">✗</span>') + '</td><td title="' + NF(n.ang, 0) + '°">' + (n.cont ? "✓" : '<span class="ruim-t">✗</span>') + "</td></tr>";
    }
    el.innerHTML = h + "</tbody>";
    $("#tpal-mais").style.display = ks.length > tf.lim ? "" : "none";
    $("#tpal-mais").textContent = L("Mostrar mais (", "Show more (", "Mostrar más (") + (ks.length - tf.lim) + L(" restantes)", " left)", " restantes)");
    el.querySelectorAll("th[data-o]").forEach((t) => (t.onclick = () => { tf.ord = t.dataset.o; tabelaPal(); }));
    el.querySelectorAll("tbody tr").forEach((tr) => (tr.onclick = (e) => { if (e.target.closest(".pino")) return; st.pal = tr.dataset.k; atualiza("pal"); }));
    el.querySelectorAll(".pino").forEach((b) => (b.onclick = () => fixa(b.dataset.f)));
  }
  function fixos() {
    const el = $("#fixos-l"); if (!el) return;
    const f = fixados();
    el.innerHTML = f.length ? "" : '<p class="sub">' + L("Clique em 📌 numa linha da tabela para fixar a paleta aqui (até 4). Os mapas seguem a mesma região e o mesmo zoom.", "Click 📌 on a table row to pin the palette here (up to 4). The maps follow the same region and zoom.", "Haz clic en 📌 en una fila de la tabla para fijar la paleta aquí (hasta 4). Los mapas siguen la misma región y el mismo zoom.") + "</p>";
    for (const k of f) {
      const n = notas(k), m = document.createElement("div"); m.className = "mini"; m.dataset.v = k;
      m.setAttribute("aria-pressed", String(k === st.pal));
      m.innerHTML = '<canvas aria-hidden="true"></canvas><div class="nm"><span>' + letra(k) + " " + nomeP(k) + '</span><small class="' + (n.nota < 5 ? "ruim" : "bom") + '">' + (n.nota < 5 ? "⚠ " : "✓ ") + NF(n.nota, 1) + '</small><button type="button" class="tira" title="' + L("Tirar", "Remove", "Quitar") + '">×</button></div><div class="gr">' +
        cores(k, st.fx, st.vis, st.zero).map((x) => '<i style="background:' + css(x) + '"></i>').join("") + "</div>";
      m.onclick = (e) => { if (e.target.closest(".tira")) { fixa(k); return; } st.pal = k; atualiza("pal"); };
      el.appendChild(m);
    }
    dimensiona(); redesenha();
  }
  const largo = window.matchMedia("(min-width: 1280px)");
  function posFixos() {
    const fx = $("#fixos"); if (!fx || !$("#card-mapa")) return;
    if (largo.matches) { if (fx.parentNode !== $(".es")) $(".es").appendChild(fx); }
    else if (fx.previousElementSibling !== $("#card-mapa")) $("#card-mapa").after(fx);
    dimensiona(); redesenha();
  }
  largo.addEventListener("change", posFixos);

  // ------------------------------------------------------------ estado
  function hash() {
    const p = new URLSearchParams(); for (const k in st) p.set(k, st[k]);
    history.replaceState(null, "", "#" + p.toString());
  }
  async function atualiza(o) {
    marca(); hash();
    $("#pal-nome").innerHTML = letra(st.pal) + " " + nomeP(st.pal);
    if (o === "vis" || o === "fx" || o === "zero" || o === "inv" || o === "init") montaChips();
    $("#inv").setAttribute("aria-pressed", String(st.inv === "1"));
    if (o === "reg" || o === "init") {
      $("#reg-nome").textContent = (REG.find((r) => r[0] === st.reg) || REG[0])[1];
      const d = await carrega(st.reg); dAtual = d; dimensiona(); encaixa();
    }
    if (o !== "bio") { legenda(); visoes(); minis(); tabelaPal(); fixos(); dimensiona(); tab2(); redesenha(); if ($("#ee-cod")) $("#ee-cod").textContent = codigoEE(); }
    roscas();
  }

  // ------------------------------------------------------------ interação no mapa
  const toques = new Map(); let ult = null;
  const pos = (e) => { const r = mapa.getBoundingClientRect(), k = mapa.width / r.width; return [(e.clientX - r.left) * k, (e.clientY - r.top) * k]; };
  function zoomEm(f, px, py) {
    const sx = view.cx + (px - mapa.width / 2) / view.s, sy = view.cy + (py - mapa.height / 2) / view.s;
    view.s *= f; limita();
    view.cx = sx - (px - mapa.width / 2) / view.s; view.cy = sy - (py - mapa.height / 2) / view.s; redesenha();
  }
  mapa.addEventListener("pointerdown", (e) => { mapa.setPointerCapture(e.pointerId); toques.set(e.pointerId, pos(e)); mapa.classList.add("arrasta"); ult = null; });
  mapa.addEventListener("pointermove", (e) => {
    if (!toques.has(e.pointerId)) return;
    const p = pos(e), a = toques.get(e.pointerId);
    if (toques.size === 1) { view.cx -= (p[0] - a[0]) / view.s; view.cy -= (p[1] - a[1]) / view.s; redesenha(); }
    toques.set(e.pointerId, p);
    if (toques.size === 2) {
      const [q1, q2] = [...toques.values()], d = Math.hypot(q1[0] - q2[0], q1[1] - q2[1]);
      if (ult) zoomEm(d / ult, (q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2);
      ult = d;
    }
  });
  const solta = (e) => { toques.delete(e.pointerId); ult = null; if (!toques.size) mapa.classList.remove("arrasta"); };
  mapa.addEventListener("pointerup", solta); mapa.addEventListener("pointercancel", solta);
  mapa.addEventListener("wheel", (e) => { e.preventDefault(); const p = pos(e); zoomEm(Math.pow(1.0015, -e.deltaY), p[0], p[1]); }, { passive: false });
  mapa.addEventListener("dblclick", (e) => { const p = pos(e); zoomEm(2, p[0], p[1]); });
  $("#z-mais").onclick = () => zoomEm(1.6, mapa.width / 2, mapa.height / 2);
  $("#z-menos").onclick = () => zoomEm(1 / 1.6, mapa.width / 2, mapa.height / 2);
  $("#z-tudo").onclick = () => { encaixa(); redesenha(); };
  $("#inv").onclick = () => { st.inv = st.inv === "1" ? "0" : "1"; atualiza("inv"); };
  $("#mais").onclick = () => { const a = $("#ctl").classList.toggle("aberto"); $("#mais").setAttribute("aria-expanded", String(a)); };
  // ------------------------------------------------------------ código para o Code Editor do Earth Engine
  function codigoEE() {
    const q = (s) => JSON.stringify(s);
    const pt = L("pt", "en", "es"), dec = (x) => (pt === "en" ? String(x) : String(x).replace(".", ","));
    const ext = [st.pal, ...fixados()].filter((k, i, a) => !PALS.includes(k) && a.indexOf(k) === i);
    const pal = PALS.concat(ext).map((k) => "    " + q((LET[k] ? LET[k] + " " : "") + nomeP(k)) + ": " + q(PAL_ANC[k].map((h) => h.replace("#", "").toUpperCase())));
    const fx = FX.map((f) => "    " + q(f[1] + (DESC[f[0]] ? " · " + L("descartada", "discarded", "descartado") : "")) + ": " + q(f[2]));
    const zr = ZERO.map((z) => "    " + q(z[1]) + ": " + q(z[2].replace("#", "").toUpperCase()));
    return [
      "// " + L("Faixas e cores do mapa de carbono na biomassa acima do solo", "Classes and colors of the aboveground biomass carbon map", "Rangos y colores del mapa de carbono en la biomasa aérea") + " (MapBiomas, " + L("Coleção 1 beta", "Collection 1 beta", "Colección 1 beta") + ")",
      "// " + L("Cole no Code Editor (code.earthengine.google.com) e clique em Run.", "Paste into the Code Editor (code.earthengine.google.com) and click Run.", "Pegue en el Code Editor (code.earthengine.google.com) y haga clic en Run."),
      "// " + L("Crie a sua paleta: copie uma linha de options.paletas, troque o nome e as cores e clique em Run.", "Make your own palette: copy a line in options.paletas, change the name and colors and click Run.", "Cree su propia paleta: copie una línea de options.paletas, cambie el nombre y los colores y haga clic en Run."),
      "// " + L("O mesmo vale para as faixas (options.faixas). Não é preciso mexer no resto do código.", "The same goes for the classes (options.faixas). No need to touch the rest of the code.", "Lo mismo vale para los rangos (options.faixas). No hace falta tocar el resto del código."),
      "",
      "var options = {",
      "  asset: 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/public_final_assets/mapbiomas_brazil_collection1_aboveground_biomass_carbon_v1',",
      "  banda: 'aboveground_biomass_carbon_',   // + " + L("ano", "year", "año") + " (t C/ha)",
      "  anos: [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],",
      "  inicio: { ano: 2025, paleta: " + q(LET[PROPOSTA] + " " + nomeP(PROPOSTA)) + ", faixas: " + q(FX[0][1]) + ", zero: " + q(ZERO[0][1]) + ", inverter: false },",
      "  // " + L("cada paleta: cores-âncora do menor para o maior valor; a interface interpola uma cor por faixa", "each palette: anchor colors from lowest to highest value; the interface interpolates one color per class", "cada paleta: colores ancla del menor al mayor valor; la interfaz interpola un color por rango"),
      "  paletas: {", pal.join(",\n") + ",", "    // " + L("exemplo: 'Minha paleta': ['FFFFCC', '41B6C4', '253494'],  (2 cores ou mais, em hexadecimal)", "example: 'My palette': ['FFFFCC', '41B6C4', '253494'],  (2 or more colors, in hex)", "ejemplo: 'Mi paleta': ['FFFFCC', '41B6C4', '253494'],  (2 colores o más, en hexadecimal)"), "  },",
      "  // " + L("cada conjunto: limites superiores das faixas, em t C/ha (a última faixa é maior que o último limite)", "each set: upper limits of the classes, in t C/ha (the last class is greater than the last limit)", "cada conjunto: límites superiores de los rangos, en t C/ha (el último rango es mayor que el último límite)"),
      "  faixas: {", fx.join(",\n") + ",", "    // " + L("exemplo: 'Minhas faixas': [1, 5, 20, 50, 100],  (limites em ordem crescente)", "example: 'My classes': [1, 5, 20, 50, 100],  (limits in increasing order)", "ejemplo: 'Mis rangos': [1, 5, 20, 50, 100],  (límites en orden creciente)"), "  },",
      "  // " + L("cor de 0 t C/ha (sem vegetação)", "color of 0 t C/ha (no vegetation)", "color de 0 t C/ha (sin vegetación)"),
      "  zero: {", zr.join(",\n"), "  }",
      "};",
      "",
      "// ---------- " + L("interface: lê o options; não precisa editar daqui para baixo", "interface: reads options; no need to edit below", "interfaz: lee options; no hace falta editar desde aquí") + " ----------",
      "var carbono = ee.Image(options.asset);",
      "",
      "// " + L("interpolação em passos iguais no espaço OKLab, como na página do estudo", "interpolation in equal steps in OKLab space, as on the study page", "interpolación en pasos iguales en el espacio OKLab, como en la página del estudio"),
      "function lin(c) { return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }",
      "function delin(c) { c = Math.min(1, Math.max(0, c)); return c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055; }",
      "function paraLab(h) {",
      "  var r = lin(parseInt(h.slice(0, 2), 16) / 255), g = lin(parseInt(h.slice(2, 4), 16) / 255), b = lin(parseInt(h.slice(4, 6), 16) / 255);",
      "  var l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);",
      "  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];",
      "}",
      "function deLab(p) {",
      "  var l = Math.pow(p[0] + 0.3963377774 * p[1] + 0.2158037573 * p[2], 3), m = Math.pow(p[0] - 0.1055613458 * p[1] - 0.0638541728 * p[2], 3), s = Math.pow(p[0] - 0.0894841775 * p[1] - 1.291485548 * p[2], 3);",
      "  var c = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];",
      "  return c.map(function (v) { var x = Math.round(delin(v) * 255).toString(16); return x.length < 2 ? '0' + x : x; }).join('').toUpperCase();",
      "}",
      "function rampa(ancoras, n) {",
      "  if (ancoras.length === n) return ancoras;",
      "  var A = ancoras.map(paraLab), P = [], d = [0], k = 400, i, j;",
      "  for (i = 0; i <= k; i++) {",
      "    var t = i / k * (A.length - 1), a = Math.min(Math.floor(t), A.length - 2), f = t - a;",
      "    P.push([0, 1, 2].map(function (c) { return A[a][c] + (A[a + 1][c] - A[a][c]) * f; }));",
      "    if (i) d.push(d[i - 1] + Math.sqrt(Math.pow(P[i][0] - P[i - 1][0], 2) + Math.pow(P[i][1] - P[i - 1][1], 2) + Math.pow(P[i][2] - P[i - 1][2], 2)));",
      "  }",
      "  var out = [];",
      "  for (j = 0; j < n; j++) {",
      "    var alvo = d[k] * j / (n - 1), q = 1;",
      "    while (q < k && d[q] < alvo) q++;",
      "    var w = d[q] === d[q - 1] ? 0 : (alvo - d[q - 1]) / (d[q] - d[q - 1]);",
      "    out.push(deLab([0, 1, 2].map(function (c) { return P[q - 1][c] + (P[q][c] - P[q - 1][c]) * w; })));",
      "  }",
      "  return out;",
      "}",
      "function num(x) { return " + (pt === "en" ? "String(x)" : "String(x).replace('.', ',')") + "; }",
      "",
      "var painel = ui.Panel({ style: { width: '320px', padding: '8px' } });",
      "ui.root.insert(0, painel);",
      "painel.add(ui.Label(" + q(L("Carbono na biomassa acima do solo", "Aboveground biomass carbon", "Carbono en la biomasa aérea")) + ", { fontWeight: 'bold', fontSize: '16px' }));",
      "function seletor(rotulo, itens, valor) {",
      "  painel.add(ui.Label(rotulo, { fontSize: '12px', margin: '8px 8px 0' }));",
      "  var s = ui.Select({ items: itens, value: valor, onChange: desenha, style: { stretch: 'horizontal' } });",
      "  painel.add(s);",
      "  return s;",
      "}",
      "var legenda = ui.Panel();",
      "var selAno = seletor(" + q(L("Ano", "Year", "Año")) + ", options.anos.map(String), String(options.inicio.ano));",
      "var selPal = seletor(" + q(L("Paleta", "Palette", "Paleta")) + ", Object.keys(options.paletas), options.inicio.paleta);",
      "var selFx = seletor(" + q(L("Faixas", "Classes", "Rangos")) + ", Object.keys(options.faixas), options.inicio.faixas);",
      "var selZero = seletor(" + q(L("Zero (sem vegetação)", "Zero (no vegetation)", "Cero (sin vegetación)")) + ", Object.keys(options.zero), options.inicio.zero);",
      "var chkInv = ui.Checkbox({ label: " + q(L("Inverter as cores", "Reverse the colors", "Invertir los colores")) + ", value: options.inicio.inverter, onChange: desenha });",
      "painel.add(chkInv);",
      "painel.add(ui.Label(" + q(L("Legenda (t C/ha)", "Legend (t C/ha)", "Leyenda (t C/ha)")) + ", { fontWeight: 'bold', margin: '12px 8px 4px' }));",
      "painel.add(legenda);",
      "",
      "function desenha() {",
      "  if (!chkInv) return;",
      "  var lim = options.faixas[selFx.getValue()], n = lim.length + 1;",
      "  var rp = rampa(options.paletas[selPal.getValue()], n).slice();",
      "  if (chkInv.getValue()) rp.reverse();",
      "  var cores = [options.zero[selZero.getValue()]].concat(rp);",
      "  var img = carbono.select(options.banda + selAno.getValue());",
      "  // " + L("classe 0 = 0 t C/ha; classe i = maior que o limite anterior e até o limite i", "class 0 = 0 t C/ha; class i = above the previous limit and up to limit i", "clase 0 = 0 t C/ha; clase i = mayor que el límite anterior y hasta el límite i"),
      "  var classe = ee.Image(0).where(img.gt(0), 1);",
      "  lim.forEach(function (l, i) { classe = classe.where(img.gt(l), i + 2); });",
      "  classe = classe.updateMask(img.mask());",
      "  Map.layers().reset([ui.Map.Layer(classe, { min: 0, max: n, palette: cores }, " + q(L("Carbono ", "Carbon ", "Carbono ")) + " + selAno.getValue() + ' (t C/ha)')]);",
      "  legenda.clear();",
      "  cores.forEach(function (c, i) {",
      "    var txt = i === 0 ? '0' : i === 1 ? '0 – ' + num(lim[0]) : i === n ? '> ' + num(lim[n - 2]) : num(lim[i - 2]) + ' – ' + num(lim[i - 1]);",
      "    legenda.add(ui.Panel([ui.Label('', { backgroundColor: '#' + c, padding: '8px', margin: '2px 6px 2px 8px' }), ui.Label(txt, { margin: '4px 0', fontSize: '12px' })], ui.Panel.Layout.flow('horizontal')));",
      "  });",
      "}",
      "Map.setCenter(-53, -14, 4);",
      "desenha();",
      "",
    ].join("\n");
  }
  if ($("#ee-cod")) {
    $("#ee-cod").textContent = codigoEE();
    $("#ee-copia").onclick = async () => {
      try { await navigator.clipboard.writeText(codigoEE()); $("#ee-copia").textContent = L("Código copiado", "Code copied", "Código copiado"); }
      catch (e) { const r = document.createRange(); r.selectNodeContents($("#ee-cod")); getSelection().removeAllRanges(); getSelection().addRange(r); }
      setTimeout(() => ($("#ee-copia").textContent = L("Copiar código", "Copy code", "Copiar código")), 2500);
    };
  }
  $("#link").onclick = async () => {
    try { await navigator.clipboard.writeText(location.href); $("#link").textContent = L("Link copiado", "Link copied", "Enlace copiado"); }
    catch (e) { prompt("", location.href); }
  };
  let rt = 0;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (!dAtual) return; const s0 = view.s / mapa.width; dimensiona(); view.s = s0 * mapa.width; redesenha(); }, 150); });
  new MutationObserver(() => { legenda(); redesenha(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  fetch(BASE + "dados/hist.json").then((r) => r.json()).then((j) => { AM = j; roscas(); });
  fetch(BASE + "dados/paletas_tabela.json").then((r) => r.json()).catch(() => []).then((j) => {
    for (const p of j) { if (!PAL_ANC[p.id]) PAL_ANC[p.id] = p.anc; if (p.nome && !PALN[p.id]) PALN[p.id] = p.nome; if (!GRUPO[p.id]) GRUPO[p.id] = p.grupo; }
    if (!PAL_ANC[st.pal]) st.pal = PALS[0];
    $("#tpal-mais") && ($("#tpal-mais").onclick = () => { tf.lim += 40; tabelaPal(); });
    posFixos(); atualiza("init");
  });
})();
