"use strict";
/* ponto.js · inspeção do ponto na aba Massa e volume.
   Clique no mapa → para o pixel de 30 m (grade da Col. 11, 0,00025°) e os 8 vizinhos, a API da Plataforma MapBiomas devolve:
     - o carbono acima do solo da fonte escolhida: o mapa integrado ou uma referência (série no tempo, t C/ha) · projeto-ybyra-br
     - bioma, estado e região do ponto                                                                 · projeto-ybyra-br
     - cobertura da Col. 11, fogo (Col. 5.1) e distância da borda (Degradação)                          · API pública (tenant mapbiomas)
   A área em volta vem dos blocos de imagem do mapa (area.js). Um controle de ano com play/pause percorre a série.
   Tudo o que já foi consultado fica guardado no navegador (localStorage) e os exemplos vêm prontos em pontos_salvos.json.

   Contrato usado (29/11/2026). Quem mantém as duas pontas somos nós; mudanças aqui acompanham mudanças lá.
     GET {PRJ}/themes e {PRJ}/themes/subthemes?page=1&pageSize=200   cabeçalho tenant-id → fontes de carbono (as chaves têm sufixo aleatório)
     GET {PRJ}/legends?subthemeKey=…  e  {PRJ}/legends/{id}           → legenda (faixas e cores)
     GET {PRJ}/maps/pixel-history?subthemeKey&legendKey&pixelValue[]&latitude&longitude → {history:[{year,pixelValue,rawPixelValue}]}
       (camadas de imagem única, sem ano, devolvem history vazio: o valor sai da cor do bloco)
     GET {PRJ}/territories/point?latitude&longitude                    → {territories:[{category:{name}, name}]}
     GET {PRJ}/maps/map?subthemeKey&legendKey&pixelValue[]&year        → {url: tiles XYZ do Earth Engine, temporária} */
(function () {
  const PRJ = "https://prd.plataforma.mapbiomas.org/api/v1/projeto-ybyra-br";
  const TENANT = "ipam-caf86d56";
  const PUB = "https://plataforma.mapbiomas.org/api/v1/brazil";
  const COB = { subtema: "coverage_coverage-30m-droufo", legendaId: "5837836a-c21c-4109-b3ef-5d8eb4ac1dc7" }; // Col. 11 na API pública
  const FOGO = { subtema: "fogo-copia-1h7mac_annual-t5v51p", legenda: "total-burned-2yo2gt", valores: [1] };   // Fogo Col. 5.1
  const BORDA = { subtema: "degradacao-copia-4bspsc_edge-are-7skmi1", legenda: "edge-area-j2yyny", valores: [1, 2, 3, 4, 5, 6, 7, 8] }; // Degradação
  const BRASIL = [[-33.8, -74], [5.3, -34.7]];
  const $ = (id) => document.getElementById(id);
  const F = (n, d = 3) => new Intl.NumberFormat("pt-BR", { maximumSignificantDigits: d }).format(n);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  if (!$("mapa")) return;

  // ---------- rede ----------
  async function pedir(url, { prj = true, tempo = 45000 } = {}) {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), tempo);
    try {
      const r = await fetch(url, { headers: prj ? { "tenant-id": TENANT } : {}, signal: ac.signal });
      if (!r.ok) throw new Error("HTTP " + r.status);
      return await r.json();
    } finally { clearTimeout(t); }
  }
  const qs = (o) => Object.entries(o).flatMap(([k, v]) => (Array.isArray(v) ? v : [v]).map((x) => encodeURIComponent(k) + "=" + encodeURIComponent(x))).join("&");
  const folhas = (items) => items.flatMap((i) => (i.children && i.children.length ? folhas(i.children) : [i]));
  const nomePt = (n) => (typeof n === "string" ? n : (n && (n["pt-BR"] || n["en-US"])) || "");
  const legendaDe = (det) => ({ legenda: det.key, itens: folhas(det.items).map((i) => ({ v: i.pixelValue, cor: i.color, nome: nomePt(i.name) })) });

  // ---------- pixels guardados: memória + navegador + exemplos prontos ----------
  // chave = camada|ix|iy ; valor = [[ano, pixelValue, rawPixelValue], …] (ou objeto, para território)
  const GUARDA = "carboncal:massa-volume:pixels:v1", MAX_GUARDA = 1500;
  const mem = new Map();
  let disco = {};
  try { disco = JSON.parse(localStorage.getItem(GUARDA) || "{}"); } catch (_) { disco = {}; }
  let gravarPendente = null;
  function guardar(k, v) {
    disco[k] = { t: Date.now(), v };
    clearTimeout(gravarPendente);
    gravarPendente = setTimeout(() => {
      const ks = Object.keys(disco);
      if (ks.length > MAX_GUARDA) ks.sort((a, b) => disco[a].t - disco[b].t).slice(0, ks.length - MAX_GUARDA).forEach((x) => delete disco[x]);
      try { localStorage.setItem(GUARDA, JSON.stringify(disco)); } catch (_) {}
    }, 800);
  }
  const salvos = fetch("pontos_salvos.json").then((r) => (r.ok ? r.json() : {})).then((j) => (j && j.pixels) || {}).catch(() => ({}));
  async function lembrar(k, buscar) {
    if (mem.has(k)) return mem.get(k);
    const p = (async () => {
      if (disco[k]) return disco[k].v;
      const s = (await salvos)[k];
      if (s !== undefined) return s;
      const v = await buscar();
      guardar(k, v);
      return v;
    })().catch((e) => { mem.delete(k); throw e; });
    mem.set(k, p);
    return p;
  }
  const historico = (h) => (h && h.history || []).filter((x) => x.year).map((x) => [x.year, x.pixelValue ?? null, x.rawPixelValue ?? null]);

  // ---------- fontes de carbono (integrado, referências e versões alternativas) ----------
  let fontesP = null;
  function fontes() {
    if (!fontesP) fontesP = (async () => {
      // a lista de camadas muda pouco: fica guardada no navegador por um dia (a plataforma às vezes demora a responder)
      const CHL = "carboncal:massa-volume:camadas:v1";
      let ts, ss, g = null;
      try { g = JSON.parse(localStorage.getItem(CHL) || "null"); } catch (_) {}
      if (g && Date.now() - g.t < 864e5) ({ ts, ss } = g);
      else {
        [ts, ss] = await Promise.all([pedir(PRJ + "/themes?page=1&pageSize=100"), pedir(PRJ + "/themes/subthemes?page=1&pageSize=200")]);
        try { localStorage.setItem(CHL, JSON.stringify({ t: Date.now(), ts: { themes: (ts.themes || []).map((t) => ({ id: t.id, key: t.key })) }, ss: { subthemes: (ss.subthemes || []).map((x) => ({ key: x.key, name: x.name, themeId: x.themeId, visibility: x.visibility, asset: x.asset ? { years: x.asset.years || [] } : null })) } })); } catch (_) {}
      }
      const tema = new Map((ts.themes || []).map((t) => [t.id, t.key]));
      const ordem = (k) => { const m = k.match(/(alfa|beta|final)?-?v(\d+)-(\d+)/) || []; return ({ alfa: 1, beta: 2, final: 3 }[m[1]] || 0) * 1e6 + (+m[2] || 0) * 1e3 + (+m[3] || 0); };
      const out = [];
      for (const s of ss.subthemes || []) {
        const tk = tema.get(s.themeId) || "";
        if (s.visibility !== "public" || !s.asset || /desvio/.test(s.key)) continue;
        let grupo = null;
        if (tk === "carbono_na_biomassa" && /acima-do-solo/.test(s.key)) grupo = "integrado";
        else if (/^refer/.test(tk)) grupo = "ref";
        else if (/^vers/.test(tk)) grupo = "alt";
        if (!grupo) continue;
        const nome = nomePt(s.name).replace(/\s*[—–-]\s*carbono( na biomassa)?( acima do solo)? \(t C\/ha\)/i, "").replace(/\s*\(t C\/ha\)/, "").replace(/, carbono t C\/ha/, "");
        const m = s.key.match(/(alfa|beta|final)-v(\d+)-(\d+)/);
        out.push({ chave: s.key, grupo, nome: grupo === "integrado" ? `Integrado ${m ? `${m[1]} v${m[2]}_${m[3]}` : ""}`.trim() : nome,
          anos: (s.asset.years || []).slice().sort((a, b) => a - b), fator: /biomassa/.test(s.key) && !/carbono/.test(s.key) ? 0.47 : 1, ordem: ordem(s.key) });
      }
      out.sort((a, b) => ({ integrado: 0, alt: 2, ref: 1 }[a.grupo] - { integrado: 0, alt: 2, ref: 1 }[b.grupo]) || b.ordem - a.ordem || a.nome.localeCompare(b.nome));
      if (!out.length) throw new Error("nenhuma camada de carbono pública");
      return out;
    })().catch((e) => { fontesP = null; throw e; });
    return fontesP;
  }
  const legendasP = new Map();
  function legendaFonte(f) {
    if (!legendasP.has(f.chave)) legendasP.set(f.chave, (async () => {
      const l = ((await pedir(PRJ + "/legends?" + qs({ page: 1, pageSize: 10, subthemeKey: f.chave }))).legends || [])[0];
      return legendaDe((await pedir(PRJ + "/legends/" + l.id)).legend);
    })().catch((e) => { legendasP.delete(f.chave); throw e; }));
    return legendasP.get(f.chave);
  }
  let coberturaP = null;
  const cobertura = () => (coberturaP = coberturaP || pedir(PUB + "/legends/" + COB.legendaId + "?tenantId=mapbiomas", { prj: false }).then((r) => legendaDe(r.legend)).catch((e) => { coberturaP = null; throw e; }));

  // ---------- consultas por pixel (com guarda) ----------
  const pxk = (ix, iy) => ix + "|" + iy;
  async function histCarbono(f, ix, iy) {
    if (!f.anos.length) return null; // imagem única: sem série; o valor sai do bloco
    const L = await legendaFonte(f), p = AREA.centroDe(ix, iy);
    return lembrar(f.chave + "|" + pxk(ix, iy), async () => historico(await pedir(PRJ + "/maps/pixel-history?" + qs({ subthemeKey: f.chave, legendKey: L.legenda, pixelValue: L.itens.map((i) => i.v), latitude: p.lat, longitude: p.lon }))));
  }
  async function histPublico(cfg, valores, legenda, ix, iy) {
    const p = AREA.centroDe(ix, iy);
    return lembrar(cfg.subtema + "|" + pxk(ix, iy), async () => historico(await pedir(PUB + "/maps/pixel-history?" + qs({ tenantId: "mapbiomas", subthemeKey: cfg.subtema, legendKey: legenda, pixelValue: valores, latitude: p.lat, longitude: p.lon }), { prj: false })));
  }
  async function territorio(ix, iy) {
    const p = AREA.centroDe(ix, iy);
    return lembrar("ter|" + pxk(ix, iy), async () => {
      const ter = await pedir(PRJ + "/territories/point?" + qs({ latitude: p.lat, longitude: p.lon })), o = {};
      for (const t of ter.territories || []) {
        const cat = nomePt(t.category && t.category.name), n = nomePt(t.name);
        if (/^bioma/i.test(cat)) o.bioma = n; else if (/^estado/i.test(cat)) o.uf = n; else if (/^regi/i.test(cat)) o.regiao = n; else if (/^munic/i.test(cat)) o.mun = n;
      }
      return o;
    });
  }
  // várias consultas com no máximo `n` ao mesmo tempo (a plataforma calcula cada uma no Earth Engine)
  async function emLotes(itens, n, fn) { const out = new Array(itens.length); let i = 0; await Promise.all(Array.from({ length: Math.min(n, itens.length) }, async () => { while (i < itens.length) { const k = i++; out[k] = await fn(itens[k]).catch(() => null); } })); return out; }
  const valorEm = (h, ano, fator) => { const x = (h || []).find((e) => e[0] === ano); if (!x) return undefined; return x[2] != null ? x[2] * fator : x[1] === 0 ? 0 : null; };

  // ---------- classe + bioma → ecossistema da paisagem 3D ----------
  function ecoDe(classe, bioma) {
    if ([3, 6].includes(classe)) return bioma === "Amazônia" ? "amazonia" : bioma === "Mata Atlântica" || bioma === "Pampa" ? "mata" : bioma === "Caatinga" ? "caatinga" : "cerradao";
    if ([4, 7].includes(classe)) return bioma === "Caatinga" ? "caatinga" : bioma === "Pantanal" ? "pantanal" : "savana";
    if (classe === 9) return "silvi";
    if (classe === 11 && (bioma === "Cerrado" || bioma === "Mata Atlântica" || bioma === "Amazônia")) return "umido";
    if ([11, 12].includes(classe)) return bioma === "Pantanal" ? "pantanal" : bioma === "Pampa" ? "pampa" : bioma === "Caatinga" ? "caatinga" : "campo";
    if (classe === 15 || classe === 21) return "pastagem";
    if ([39, 40, 41, 46, 47, 48, 62, 20, 35].includes(classe)) return "soja";
    if (classe === 24) return "cidade";
    return "vazio";
  }

  // ---------- símbolos das classes da Col. 11 (como na tabela periódica: número + sigla) ----------
  const SIMB = { 3: ["Fl", "Floresta"], 4: ["Sv", "Savana"], 5: ["Mg", "Mangue"], 6: ["Fa", "Fl. alagável"], 49: ["Ra", "Restinga arb."],
    11: ["Al", "Campo alagado"], 12: ["Ca", "Campo"], 32: ["Ap", "Apicum"], 29: ["Af", "Afloramento"], 50: ["Rh", "Restinga herb."],
    13: ["Nf", "Outra não flor."], 77: ["Ha", "Herb.-arbust."], 84: ["Ms", "Marisma"], 7: ["Sa", "Sav. alagada"],
    15: ["Ps", "Pastagem"], 9: ["Si", "Silvicultura"], 21: ["Mo", "Mosaico"], 39: ["Sj", "Soja"], 20: ["Cn", "Cana"], 40: ["Ar", "Arroz"],
    62: ["Ad", "Algodão"], 41: ["Lt", "Lav. temporária"], 46: ["Cf", "Café"], 47: ["Ct", "Citrus"], 35: ["Dd", "Dendê"], 48: ["Lp", "Lav. perene"],
    24: ["Ur", "Urbano"], 30: ["Mn", "Mineração"], 25: ["Nv", "Não vegetada"], 23: ["Pr", "Praia"], 33: ["Ag", "Água"], 31: ["Aq", "Aquicultura"], 75: ["Fv", "Fotovoltaica"] };
  const simbolo = (c) => SIMB[c] || [c != null ? "?" : "–", c != null ? "classe " + c : "sem dado"];
  const num2 = (c) => (c == null ? "–" : String(c).padStart(2, "0"));
  const rotuloClasse = (c) => (c == null ? "sem dado" : `${num2(c)} - ${simbolo(c)[1]}`);

  // ---------- estado ----------
  const E = { fonte: null, fontes: [], ano: null, px: null, dados: null, tocando: false, laco: null };

  // ---------- mapa ----------
  const map = L.map("mapa", { zoomControl: true, attributionControl: true }).fitBounds(BRASIL);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { maxZoom: 18, attribution: "Imagens © Esri" }).addTo(map);
  let sobre = null, sobreChave = "", marcador = null, janela = null;
  const urls = new Map();
  function urlBloco(chave, legenda, valores, ano, prj) {
    const k = chave + "|" + (ano || "");
    if (!urls.has(k)) urls.set(k, pedir((prj ? PRJ : PUB) + "/maps/map?" + qs({ ...(prj ? {} : { tenantId: "mapbiomas", region: "brazil" }), subthemeKey: chave, legendKey: legenda, pixelValue: valores, ...(ano ? { year: ano } : {}) }), { prj }).then((x) => x.url).catch((e) => { urls.delete(k); throw e; }));
    return urls.get(k);
  }
  const urlCarbono = async (f, ano) => { const L = await legendaFonte(f); return urlBloco(f.chave, L.legenda, L.itens.map((i) => i.v), f.anos.length ? ano : null, true); };
  const urlCobertura = async (ano) => { const c = await cobertura(); return urlBloco(COB.subtema, c.legenda, c.itens.map((i) => i.v), Math.max(1985, Math.min(2025, ano)), false); };
  async function mostrarCamada() {
    const f = E.fonte; if (!f) return;
    if (!$("pt-camada").checked) { if (sobre) { map.removeLayer(sobre); sobre = null; sobreChave = ""; } return; }
    const ano = f.anos.length ? E.ano : null, k = f.chave + "|" + ano;
    if (k === sobreChave && sobre) return;
    try {
      const [u, L] = await Promise.all([urlCarbono(f, ano), legendaFonte(f)]);
      if (sobre) map.removeLayer(sobre);
      sobre = window.L.tileLayer(u, { opacity: 0.75, maxZoom: 18, attribution: `${esc(f.nome)} (MapBiomas Carbono)` }).addTo(map);
      sobreChave = k;
      $("pt-leg").innerHTML = `<span class="pt-leg-tit">t C/ha${ano ? " · " + ano : ""}</span>` + L.itens.map((i) => `<i style="background:${i.cor}" title="${esc(i.nome)}"></i>`).join("") + `<span class="pt-leg-ext">0 → &gt;150</span>`;
    } catch (e) { $("pt-leg").textContent = "Esta camada não carregou no mapa; o clique no ponto continua funcionando."; }
  }
  $("pt-camada").addEventListener("change", () => { sobreChave = ""; mostrarCamada(); });

  // ---------- fonte e ano ----------
  function montarFontes() {
    const g = { integrado: "Mapa integrado", ref: "Referências", alt: "Versões alternativas (dados de entrada)" };
    $("pt-fonte").innerHTML = ["integrado", "ref", "alt"].map((k) => { const fs = E.fontes.filter((f) => f.grupo === k); return fs.length ? `<optgroup label="${g[k]}">` + fs.map((f) => `<option value="${esc(f.chave)}"${f === E.fonte ? " selected" : ""}>${esc(f.nome)}${f.anos.length ? ` (${f.anos[0]}${f.anos.length > 1 ? "–" + f.anos[f.anos.length - 1] : ""})` : " (imagem única)"}</option>`).join("") + "</optgroup>" : ""; }).join("");
  }
  function montarAnos() {
    const f = E.fonte, anos = f ? f.anos : [];
    $("pt-tempo").hidden = anos.length < 2;
    if (anos.length) { if (!anos.includes(E.ano)) E.ano = anos[anos.length - 1]; } else E.ano = null;
    $("pt-ano").min = 0; $("pt-ano").max = Math.max(0, anos.length - 1); $("pt-ano").value = Math.max(0, anos.indexOf(E.ano));
    $("pt-ano-out").textContent = E.ano || (f && !anos.length ? "ano nominal" : "");
    $("pt-ano-esc").innerHTML = anos.length > 1 ? `<span>${anos[0]}</span><span>${anos[anos.length - 1]}</span>` : "";
  }
  $("pt-fonte").addEventListener("change", async () => {
    parar();
    E.fonte = E.fontes.find((f) => f.chave === $("pt-fonte").value) || E.fonte;
    montarAnos(); sobreChave = ""; mostrarCamada();
    if (E.px) await atualizar(true);
  });
  $("pt-ano").addEventListener("input", () => { parar(); irAno(E.fonte.anos[+$("pt-ano").value]); });
  async function irAno(ano) {
    E.ano = ano; $("pt-ano").value = E.fonte.anos.indexOf(ano); $("pt-ano-out").textContent = ano;
    mostrarCamada();
    if (E.px) await atualizar(false);
  }
  function parar() { E.tocando = false; clearTimeout(E.laco); $("pt-play").textContent = "▶ Play"; $("pt-play").setAttribute("aria-pressed", "false"); }
  $("pt-play").addEventListener("click", () => {
    if (E.tocando) return parar();
    E.tocando = true; $("pt-play").textContent = "⏸ Pausa"; $("pt-play").setAttribute("aria-pressed", "true");
    const passo = async () => {
      if (!E.tocando) return;
      const anos = E.fonte.anos, i = anos.indexOf(E.ano), t0 = performance.now();
      await irAno(anos[(i + 1) % anos.length]);
      if (E.tocando) E.laco = setTimeout(passo, Math.max(250, 1600 - (performance.now() - t0)));
    };
    passo();
  });

  // ---------- inspeção ----------
  let espera = null, pedidoN = 0;
  function inspecionar(lat, lon) { clearTimeout(espera); espera = setTimeout(() => executar(lat, lon), 300); }
  async function executar(lat, lon) {
    const px = AREA.pixelDe(lat, lon), c = AREA.centroDe(px.ix, px.iy);
    E.px = px; E.dados = null;
    if (marcador) marcador.setLatLng([c.lat, c.lon]); else marcador = window.L.circleMarker([c.lat, c.lon], { radius: 7, color: "#fff", weight: 3, fillColor: "#1a7f37", fillOpacity: 1 }).addTo(map);
    const d = AREA.PASSO, b = [[(px.iy - 1) * d, (px.ix - 1) * d], [(px.iy + 2) * d, (px.ix + 2) * d]];
    if (janela) janela.setBounds(b); else janela = window.L.rectangle(b, { color: "#fff", weight: 1.5, fill: false, dashArray: "4 3" }).addTo(map);
    $("pt-status").textContent = `Lendo o pixel em ${F(c.lat, 6)}, ${F(c.lon, 6)} e os 8 vizinhos… (a plataforma calcula na hora; o que já foi lido fica guardado)`;
    $("pt-res").hidden = true;
    lembrarRecente(c.lat, c.lon);
    await atualizar(true);
  }

  // lê (ou relê) tudo o que o ponto precisa para a fonte e o ano atuais e redesenha
  async function atualizar(tudo) {
    const meu = ++pedidoN, px = E.px, f = E.fonte;
    if (!px || !f) return;
    try {
      const [cob] = await Promise.all([cobertura().catch(() => null)]);
      if (tudo || !E.dados || E.dados.chave !== pxk(px.ix, px.iy)) {
        const [ter, hcob, hfogo, hborda] = await Promise.all([
          territorio(px.ix, px.iy).catch(() => ({})),
          cob ? histPublico(COB, cob.itens.map((i) => i.v), cob.legenda, px.ix, px.iy).catch(() => []) : [],
          histPublico(FOGO, FOGO.valores, FOGO.legenda, px.ix, px.iy).catch(() => []),
          histPublico(BORDA, BORDA.valores, BORDA.legenda, px.ix, px.iy).catch(() => []),
        ]);
        E.dados = { chave: pxk(px.ix, px.iy), ter, hcob, hfogo, hborda, cob, viz: new Map() };
      }
      // série do pixel central e dos 8 vizinhos na fonte atual (guardadas por fonte)
      const D = E.dados;
      if (!D.fogoViz) {
        D.fogoViz = new Map();
        const nove9 = []; for (let dy = 1; dy >= -1; dy--) for (let dx = -1; dx <= 1; dx++) nove9.push({ ix: px.ix + dx, iy: px.iy + dy });
        emLotes(nove9, 4, (p) => histPublico(FOGO, FOGO.valores, FOGO.legenda, p.ix, p.iy)).then((hs) => {
          nove9.forEach((p, i) => D.fogoViz.set(pxk(p.ix, p.iy), hs[i] || []));
          if (E.dados === D && D.viz.has(E.fonte.chave)) mostrar(pedidoN);
        });
      }
      if (!D.viz.has(f.chave)) {
        const nove = []; for (let dy = 1; dy >= -1; dy--) for (let dx = -1; dx <= 1; dx++) nove.push({ ix: px.ix + dx, iy: px.iy + dy });
        const centro = await histCarbono(f, px.ix, px.iy).catch(() => null);
        if (meu !== pedidoN) return;
        D.viz.set(f.chave, { nove, h: nove.map((p) => (p.ix === px.ix && p.iy === px.iy ? centro : undefined)) });
        mostrar(meu); // mostra o centro já, os vizinhos chegam depois
        const hs = await emLotes(nove, 4, (p) => (p.ix === px.ix && p.iy === px.iy ? Promise.resolve(centro) : histCarbono(f, p.ix, p.iy)));
        if (meu !== pedidoN) return;
        D.viz.get(f.chave).h = hs;
      }
      await mostrar(meu);
    } catch (e) {
      if (meu === pedidoN) $("pt-status").textContent = "A plataforma não respondeu agora. Tente de novo em instantes.";
    }
  }

  async function mostrar(meu) {
    const f = E.fonte, D = E.dados, px = E.px, V = D.viz.get(f.chave), T = D.ter || {};
    const L = await legendaFonte(f).catch(() => null);
    const ano = E.ano, anoCob = ano ? Math.max(1985, Math.min(2025, ano)) : 2025;
    const iC = V.nove.findIndex((p) => p.ix === px.ix && p.iy === px.iy), hC = V.h[iC];
    const serie = (hC || []).map(([a, pv, raw]) => ({ ano: a, v: raw != null ? raw * f.fator : pv === 0 ? 0 : null, cls: pv }));
    const classeEm = (a) => { const h = (D.hcob || []).find((x) => x[0] === a) || (D.hcob || []).slice(-1)[0]; return h ? h[1] : null; };
    const nomeClasse = (c) => { const i = D.cob && D.cob.itens.find((x) => x.v === c); return i ? i.nome : c != null ? "classe " + c : "classe desconhecida"; };
    const classe = classeEm(anoCob), eco = ecoDe(classe, T.bioma);
    let dens = f.anos.length ? valorEm(hC, ano, f.fator) : undefined, media = false;
    if (dens === undefined) dens = null;
    const local = [T.mun, T.uf, T.bioma].filter(Boolean).join(" · ");
    $("pt-status").textContent = "";
    $("pt-res").hidden = false;
    $("pt-local").innerHTML = `<b>${esc(local || "Fora dos limites do Brasil")}</b>${T.regiao ? ` <span>· ${esc(T.regiao)}</span>` : ""}`;
    $("pt-classe").innerHTML = classe != null ? `Cobertura em ${anoCob}: <b>${num2(classe)} - ${esc(nomeClasse(classe))}</b> (Coleção 11)` : "Cobertura: sem resposta da Coleção 11.";
    desenharSerie(serie, ano, L, (a) => { parar(); irAno(a); }, D);
    desenharHistorico(D, anoCob, f);
    $("pt-serie-box").hidden = !serie.length;
    // saltos: queda forte que volta em até 3 anos costuma ser troca de fonte ou de classe, não perda real
    const saltos = [];
    for (let i = 1; i < serie.length - 1; i++) {
      const a = serie[i - 1].v;
      if (!(a > 2) || serie[i].v == null || serie[i].v >= a * 0.4 || saltos.includes(serie[i].ano)) continue;
      for (let j = i + 1; j < Math.min(serie.length, i + 4); j++) if (serie[j].v != null && serie[j].v > a * 0.6) { for (let x = i; x < j; x++) saltos.push(serie[x].ano); break; }
    }
    $("pt-saltos").textContent = saltos.length ? `Atenção: em ${saltos.length > 1 ? saltos.slice(0, -1).join(", ") + " e " + saltos.slice(-1) : saltos[0]} o valor despenca e depois volta. Isso costuma ser troca de fonte ou de classe, não perda real de vegetação.` : "";
    $("pt-saltos").hidden = !saltos.length;
    const at = atributos(D, anoCob);
    $("pt-attrs").innerHTML = textoAtributos(at, classe);
    // janela 3 × 3
    const nove = V.nove.map((p, i) => ({ ...p, v: f.anos.length ? valorEm(V.h[i], ano, f.fator) : undefined }));
    const base = { pxIx: px.ix, pxIy: px.iy, lat: AREA.centroDe(px.ix, px.iy).lat, lon: AREA.centroDe(px.ix, px.iy).lon, ano: ano || null, fonteSlug: f.chave.replace(/-[a-z0-9]{6}$/, ""), dens, densPixel: dens, eco, media, local, bioma: T.bioma,
      classePixel: classe, classe: nomeClasse(classe), versao: f.nome, fonteNome: f.nome, attrs: at };
    const escreverValor = () => { $("pt-valor").innerHTML = base.dens != null
      ? `<span class="pt-num">${F(base.dens)}</span> t C/ha${ano ? " em " + ano : ""} <span class="pt-fonte-nome">· ${esc(f.nome)}</span>` + (base.pelaCor ? ` <span class="aviso">pela cor do mapa (faixa)</span>` : "")
      : `<span class="aviso">${f.anos.length ? "Sem valor de carbono" : "Lendo o valor no mapa"} neste ponto em ${esc(f.nome)}${ano ? " (" + ano + ")" : ""}.</span>`; };
    // o valor exato do pixel aparece na hora; a área em volta (blocos) chega depois
    const ctxJ = { ano: anoCob, classeC: classe, at, D };
    escreverValor(); desenharJanela(nove, null, L, f, ctxJ);
    if (E.tocando && f.anos.length) { const i = f.anos.indexOf(ano), prox = f.anos[(i + 1) % f.anos.length]; lerArea(f, prox, Math.max(1985, Math.min(2025, prox)), [], L).catch(() => null); } // adianta o próximo ano
    const g = await lerArea(f, ano, anoCob, nove, L).catch(() => null);
    if (meu !== pedidoN) return;
    if (dens == null && g) { const q = px.ix - g.ix0, r = g.iyN - px.iy, k = q >= 0 && r >= 0 && q < g.nx && r < g.nz ? g.cmid[r * g.nx + q] : null; if (k != null) { base.dens = base.densPixel = k; base.pelaCor = true; } }
    escreverValor();
    desenharJanela(nove, g, L, f, ctxJ);
    if (g) mostrarArea(g, base);
    if (window.MV) {
      const est = window.MV_ESTADO || {}, usarArea = g && est.area !== "pixel" && g.resumo.densMedia != null;
      if (base.dens != null || usarArea) window.MV.aplicarPonto({ ...base, dens: usarArea ? g.resumo.densMedia : base.dens, deArea: !!usarArea, grade: g });
    }
    mostrarCamada();
  }

  // ---------- atributos do pixel ----------
  function atributos(D, ano) {
    const queimas = (D.hfogo || []).filter((h) => h[1] === 1 && h[0] <= ano).map((h) => h[0]);
    const H = (D.hcob || []).filter((h) => h[0] <= ano).sort((a, b) => a[0] - b[0]);
    let idade = null, primaria = false;
    if (H.length && AREA.NATIVA.has(H[H.length - 1][1])) {
      let i = H.length - 1; while (i > 0 && AREA.NATIVA.has(H[i - 1][1])) i--;
      if (i > 0 && AREA.HUMANO.has(H[i - 1][1])) idade = ano - H[i][0] + 1; else primaria = i === 0;
    }
    const hb = (D.hborda || []).filter((h) => h[2] != null && h[0] <= ano).sort((a, b) => a[0] - b[0]).pop();
    return { queimas, ultimaQueima: queimas.length ? queimas[queimas.length - 1] : null, idade, primaria, bordaPixel: hb ? +hb[2] : null, anoBorda: hb ? hb[0] : null, ano };
  }
  function textoAtributos(a, classe) {
    const l = [];
    if (a.queimas.length) l.push(`🔥 Queimou <b>${a.queimas.length} ${a.queimas.length > 1 ? "vezes" : "vez"}</b> de 1985 a ${a.ano}; a última em <b>${a.ultimaQueima}</b> (MapBiomas Fogo).`);
    else l.push(`🔥 Sem queima registrada neste pixel de 1985 a ${a.ano} (MapBiomas Fogo).`);
    if (a.idade != null) l.push(`🌱 Vegetação secundária com <b>${a.idade} ${a.idade > 1 ? "anos" : "ano"}</b> em ${a.ano}: voltou a ser nativa depois de um uso humano.`);
    else if (a.primaria) l.push(`🌳 Vegetação nativa de 1985 a ${a.ano}, sem uso humano registrado.`);
    if (a.bordaPixel != null) l.push(`↔️ A <b>${F(a.bordaPixel, 3)} m</b> da borda com uso humano em ${a.anoBorda} (MapBiomas Degradação).`);
    else if (AREA.LENHOSA.has(classe)) l.push("↔️ A mais de 1 km da borda, ou fora da camada de borda.");
    return l.map((t) => `<li>${t}</li>`).join("");
  }

  // ---------- área em volta ----------
  const cacheArea = new Map();
  async function lerArea(f, ano, anoCob, nove, L) {
    const est = window.MV_ESTADO || {}, A = est.A || { lx: 100, wz: 100 }, px = E.px;
    const k = [pxk(px.ix, px.iy), f.chave, ano, anoCob, A.lx, A.wz, A.px || 0].join("|");
    if (!cacheArea.has(k)) {
      if (!E.tocando && nove.length) $("pt-area").innerHTML = `<p class="sub">Lendo a área em volta (${F(A.lx)} × ${F(A.wz)} m) nos mapas de cobertura e de carbono…</p>`;
      cacheArea.set(k, (async () => {
        const [cob, urlCob, urlC] = await Promise.all([cobertura(), urlCobertura(anoCob), urlCarbono(f, ano).catch(() => null)]);
        const c = AREA.centroDe(px.ix, px.iy);
        return AREA.ler({ lat: c.lat, lon: c.lon, lx: A.lx, wz: A.wz, px: A.px, urlCob, urlC, palCob: cob.itens, palC: L ? L.itens : [], fatorC: f.fator });
      })().catch((e) => { cacheArea.delete(k); throw e; }));
    }
    const g = await cacheArea.get(k);
    const exatos = nove.filter((p) => p.v != null && p.v !== undefined);
    return exatos.length ? AREA.aplicarExatos(g, exatos) : g;
  }
  function mostrarArea(g, base) {
    const R = g.resumo, D = E.dados, nomes = new Map((D.cob ? D.cob.itens : []).map((i) => [i.v, i]));
    const comp = R.composicao.filter((x) => x.frac >= 0.005);
    const cor = (v) => (nomes.get(v) || {}).cor || "#999", nome = (v) => (nomes.get(v) || {}).nome || "classe " + v;
    const barra = comp.map((x) => `<i style="flex:${x.frac};background:${cor(x.v)}" title="${esc(nome(x.v))} ${F(x.frac * 100, 2)}%"></i>`).join("");
    const lista = comp.slice(0, 6).map((x) => `<span><i class="sw" style="background:${cor(x.v)}"></i>${esc(nome(x.v))} ${F(x.frac * 100, 2)}%</span>`).join("");
    const B = R.borda, nEx = g.exato.filter(Boolean).length;
    $("pt-area").innerHTML = `<p class="pt-area-tit">Na área em volta: ${g.nx} × ${g.nz} pixels de 30 m (${F(R.areaHa, 3)} ha)</p><div class="pt-comp">${barra}</div><div class="pt-comp-leg">${lista}</div>` +
      (R.densMedia != null ? `<p class="sub">Carbono: <b>${F(R.densMedia)} t C/ha</b> em média, ${F(R.tC)} t C no total. ${nEx ? `${nEx} ${nEx > 1 ? "pixels com valor exato" : "pixel com valor exato"}, os demais pelo meio da faixa de cor do mapa.` : "Todos pelo meio da faixa de cor do mapa: esta camada não tem consulta por pixel."}</p>` : "") +
      (B ? (B.ate300 > 0 ? `<p class="sub">Borda: ${F(B.ate30 * 100, 2)}% da vegetação lenhosa está a até 30 m de uso humano, ${F(B.ate100 * 100, 2)}% a até 100 m e ${F(B.ate300 * 100, 2)}% a até 300 m.</p>` : `<p class="sub">Borda: nenhuma vegetação lenhosa da área está a menos de 300 m de uso humano.</p>`) : "");
  }

  // ---------- desenhos ----------
  const corDe = (L, v) => { if (!L || v == null) return "var(--paper-2)"; const b = AREA.MEIO_FAIXA.findIndex((m, i) => i === AREA.MEIO_FAIXA.length - 1 || v < (m + AREA.MEIO_FAIXA[i + 1]) / 2); const it = L.itens.find((x) => x.v === b); return it ? it.cor : "#999"; };
  // cada casa é um "elemento": número e sigla da classe no canto, bandeiras de fogo, borda e idade,
  // o carbono no meio, o nome curto embaixo e uma faixa com a cor oficial da classe
  function desenharJanela(nove, g, L, f, ctx) {
    const s = 84, gap = 5, W = 3 * s + 2 * gap, D = ctx.D, ano = ctx.ano;
    const haPixel = (iy) => { const lat = AREA.centroDe(0, iy).lat, m = AREA.PASSO * 111320; return (m * m * Math.cos((lat * Math.PI) / 180)) / 1e4; };
    const total = (t) => (t >= 1 ? F(t, 3) + " t C" : F(t * 1000, 3) + " kg C");
    const naGrade = (p, arr) => { if (!g) return null; const q = p.ix - g.ix0, r = g.iyN - p.iy; return q >= 0 && r >= 0 && q < g.nx && r < g.nz ? arr[r * g.nx + q] : null; };
    const corCob = (c) => { const it = D.cob && D.cob.itens.find((x) => x.v === c); return it ? it.cor : "#999"; };
    const legiveis = [];
    $("pt-janela").innerHTML = nove.map((p, i) => {
      const x = (i % 3) * (s + gap), y = Math.floor(i / 3) * (s + gap), centro = i === 4;
      const exato = p.v !== undefined && p.v !== null, v = exato ? p.v : g ? naGrade(p, g.cmid) : null;
      const cls = centro ? ctx.classeC : g ? naGrade(p, g.cls) : null, [sg, nm] = cls == null && !g ? ["…", "lendo…"] : simbolo(cls);
      const fogo = (D.fogoViz && D.fogoViz.get(pxk(p.ix, p.iy))) || null;
      const queimas = fogo ? fogo.filter((h) => h[1] === 1 && h[0] <= ano).map((h) => h[0]) : [];
      const ult = queimas.length ? queimas[queimas.length - 1] : null, recente = ult != null && ano - ult <= 1;
      const borda = centro ? ctx.at && ctx.at.bordaPixel != null && ctx.at.bordaPixel <= 30 : g && AREA.LENHOSA.has(cls) && naGrade(p, g.borda) <= g.cel * 1.5;
      const idade = centro && ctx.at ? ctx.at.idade : null;
      const escuro = v == null || v < 30, tc = escuro ? "escuro" : "";
      const flags = [];
      if (ult != null) flags.push(`<tspan class="pt-flag${recente ? " forte" : ""}">🔥${String(ult).slice(2)}</tspan>`);
      const linha2 = [];
      if (borda) linha2.push("↔");
      if (idade != null) linha2.push("🌱" + idade);
      const desc = [`${cls != null ? rotuloClasse(cls) : "classe sem dado"}`, v != null ? F(v) + " t C/ha" + (exato ? "" : " (faixa do mapa)") + ` = ${total(v * haPixel(p.iy))} no pixel de ${F(haPixel(p.iy) * 1e4, 3)} m²` : "carbono sem dado",
        ult != null ? `última queima em ${ult} (${queimas.length} desde 1985)` : fogo ? "sem queima desde 1985" : "", borda ? "na borda com uso humano" : "", idade != null ? `vegetação secundária com ${idade} anos` : ""].filter(Boolean).join("; ");
      legiveis.push(desc);
      return `<g class="pt-casa${centro ? " centro" : ""}" data-i="${i}" tabindex="0" role="button" aria-label="${centro ? "Pixel clicado" : "Pixel vizinho"}: ${esc(desc)}"><title>${esc(desc)}</title>` +
        `<rect x="${x}" y="${y}" width="${s}" height="${s}" rx="7" fill="${corDe(L, v)}" class="pt-casa-fundo"/>` +
        `<path d="M${x} ${y + s - 17}h${s}v10a7 7 0 0 1 -7 7h-${s - 14}a7 7 0 0 1 -7 -7z" fill="${cls != null ? corCob(cls) : "rgba(0,0,0,.15)"}"/>` +
        (v != null ? `<text x="${x + 6}" y="${y + 14}" class="pt-casa-num ${tc}">${(() => { const t = v * haPixel(p.iy); return t >= 1 ? F(t, 3) + " tC" : F(t * 1000, 3) + " kgC"; })()}</text>` : "") +
        (flags.length ? `<text x="${x + s - 5}" y="${y + 14}" text-anchor="end" class="pt-casa-num ${tc}">${flags.join("")}</text>` : "") +
        (linha2.length ? `<text x="${x + s - 5}" y="${y + 30}" text-anchor="end" class="pt-casa-num pt-flag2 ${tc}">${linha2.join(" ")}</text>` : "") +
        `<text x="${x + s / 2}" y="${y + s / 2 + 2}" text-anchor="middle" class="pt-casa-v ${tc}">${v != null ? (exato ? "" : "≈") + F(v, 3) + '<tspan class="pt-casa-un" dx="2">tC/ha</tspan>' : p.v === undefined ? "…" : "—"}</text>` +
        `<text x="${x + s / 2}" y="${y + s - 5}" text-anchor="middle" class="pt-casa-faixa">${cls != null ? esc(rotuloClasse(cls)) : esc(nm)}</text></g>`;
    }).join("");
    $("pt-janela").setAttribute("viewBox", `-2 -2 ${W + 4} ${W + 4}`);
    $("pt-janela").querySelectorAll(".pt-casa").forEach((el) => {
      const i = +el.dataset.i; if (i === 4) return;
      const ir = () => { const c = AREA.centroDe(nove[i].ix, nove[i].iy); executar(c.lat, c.lon); };
      el.addEventListener("click", ir); el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ir(); } });
    });
    const vs = nove.map((p) => (p.v !== undefined && p.v !== null ? p.v : g ? naGrade(p, g.cmid) : null)).filter((v) => v != null);
    $("pt-janela-nota").innerHTML = (vs.length ? `Média dos ${vs.length} pixels: <b>${F(vs.reduce((a, b) => a + b, 0) / vs.length)} t C/ha</b> (cerca de 0,7 ha). ` : "") +
      `Canto: carbono total no pixel; faixa de baixo: número e nome da classe da Col. 11 em ${ano}, na cor da classe. 🔥 ano da última queima (forte se foi no ano ou no anterior), ↔ borda com uso humano, 🌱 idade da vegetação secundária; ≈ valor pela faixa do mapa. Toque num vizinho para ir até ele.`;
  }
  // faixa do uso e cobertura do pixel (Col. 11, 1985–2025): um ano por coluna, cor e sigla da classe, e os períodos em texto
  function desenharHistorico(D, anoSel, f) {
    const H = (D.hcob || []).filter((h) => h[0]).sort((a, b) => a[0] - b[0]);
    $("pt-hist-box").hidden = !H.length;
    if (!H.length) return;
    const W = 560, n = H.length, bw = W / n, alt = 26;
    const cor = (c) => { const it = D.cob && D.cob.itens.find((x) => x.v === c); return it ? it.cor : "#ccc"; };
    // períodos seguidos da mesma classe
    const per = [];
    for (const [a, c] of H) { const u = per[per.length - 1]; if (u && u.c === c) u.fim = a; else per.push({ c, ini: a, fim: a }); }
    let svg = H.map(([a, c], i) => `<rect class="pt-hcob${a === anoSel ? " sel" : ""}" data-ano="${a}" x="${(i * bw).toFixed(2)}" y="0" width="${(bw + 0.3).toFixed(2)}" height="${alt}" fill="${cor(c)}"><title>${a}: ${rotuloClasse(c)}</title></rect>`).join("");
    // sigla no meio de cada período largo o bastante
    svg += per.map((p) => { const i0 = H.findIndex((h) => h[0] === p.ini), i1 = H.findIndex((h) => h[0] === p.fim), w = (i1 - i0 + 1) * bw;
      return w >= 26 ? `<text x="${(i0 * bw + w / 2).toFixed(1)}" y="${alt / 2 + 4}" text-anchor="middle" class="pt-hcob-sg">${num2(p.c)}</text>` : ""; }).join("");
    const iSel = H.findIndex((h) => h[0] === anoSel);
    if (iSel >= 0) svg += `<rect x="${(iSel * bw).toFixed(2)}" y="-1" width="${bw.toFixed(2)}" height="${alt + 2}" class="pt-hcob-marca"/>`;
    for (const a of [H[0][0], 1990, 2000, 2010, 2020, H[n - 1][0]]) { const i = H.findIndex((h) => h[0] === a); if (i >= 0) svg += `<text x="${(i * bw + bw / 2).toFixed(1)}" y="${alt + 13}" text-anchor="middle" class="pt-ano">${a}</text>`; }
    $("pt-hist").innerHTML = svg;
    $("pt-hist").querySelectorAll(".pt-hcob").forEach((r) => r.addEventListener("click", () => { const a = +r.dataset.ano; if (f.anos.includes(a)) { parar(); irAno(a); } }));
    $("pt-hist-per").innerHTML = per.map((p) => `<span><i class="sw" style="background:${cor(p.c)}"></i>${p.ini === p.fim ? p.ini : p.ini + "–" + p.fim} <b>${esc(rotuloClasse(p.c))}</b></span>`).join('<span class="pt-seta">→</span>');
  }

  function desenharSerie(serie, ano, L, escolher, D) {
    // barras do carbono em cima; logo abaixo, uma fileira de barras iguais com a cor da classe da Col. 11 em cada ano
    const W = 560, H = 140, b = 42, fx = 16, n = serie.length || 1, bw = (W - 10) / n, mx = Math.max(1, ...serie.map((h) => h.v || 0));
    const classeAno = (a) => { const h = D && (D.hcob || []).find((x) => x[0] === Math.min(a, 2025)); return h ? h[1] : null; };
    const corCls = (c) => { const it = D && D.cob && D.cob.itens.find((x) => x.v === c); return it ? it.cor : "rgba(0,0,0,.08)"; };
    $("pt-serie").innerHTML = serie.map((h, i) => {
      const hh = h.v != null ? Math.max(2, ((H - b - 14) * h.v) / mx) : 0, x = 5 + i * bw;
      return `<g class="pt-barra${h.ano === ano ? " sel" : ""}" data-ano="${h.ano}" tabindex="0" role="button" aria-label="${h.ano}: ${h.v != null ? F(h.v) + " t C/ha" : "sem dado"}">` +
        `<rect x="${x + 2}" y="0" width="${bw - 4}" height="${H - b + fx + 8}" class="pt-alvo"/>` +
        `<rect x="${x + 3}" y="${H - b - hh}" width="${bw - 6}" height="${hh}" rx="2" fill="${corDe(L, h.v)}"/>` +
        (() => { const c = classeAno(h.ano); return `<rect x="${x + 3}" y="${H - b + 4}" width="${bw - 6}" height="${fx}" rx="2" fill="${corCls(c)}"><title>${h.ano}: ${rotuloClasse(c)}</title></rect>` +
          (c != null && bw >= 22 ? `<text x="${x + bw / 2}" y="${H - b + 4 + fx / 2 + 3.5}" text-anchor="middle" class="pt-serie-cls">${num2(c)}</text>` : ""); })() +
        `<text x="${x + bw / 2}" y="${H - 6}" text-anchor="middle" class="pt-ano">${String(h.ano).slice(2)}</text>` +
        (h.ano === ano && h.v != null ? `<text x="${x + bw / 2}" y="${H - b - hh - 4}" text-anchor="middle" class="pt-rot">${F(h.v)}</text>` : "") + `</g>`;
    }).join("");
    $("pt-serie").querySelectorAll(".pt-barra").forEach((g) => {
      const ir = () => escolher(+g.dataset.ano);
      g.addEventListener("click", ir); g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ir(); } });
    });
  }

  // ---------- pontos recentes (guardados no navegador) ----------
  const REC = "carboncal:massa-volume:recentes";
  function lembrarRecente(lat, lon) {
    let l = []; try { l = JSON.parse(localStorage.getItem(REC) || "[]"); } catch (_) {}
    l = [[+lat.toFixed(5), +lon.toFixed(5)], ...l.filter(([a, b]) => Math.abs(a - lat) > 1e-4 || Math.abs(b - lon) > 1e-4)].slice(0, 4);
    try { localStorage.setItem(REC, JSON.stringify(l)); } catch (_) {}
    desenharRecentes(l);
  }
  function desenharRecentes(l) {
    if (!l) { try { l = JSON.parse(localStorage.getItem(REC) || "[]"); } catch (_) { l = []; } }
    $("pt-recentes").hidden = !l.length;
    $("pt-recentes-chips").innerHTML = l.map(([a, b]) => `<button type="button" class="chip" data-pt="${a},${b}">${F(a, 5)}, ${F(b, 5)}</button>`).join("");
    $("pt-recentes-chips").querySelectorAll("[data-pt]").forEach(ligarAtalho);
  }
  function ligarAtalho(btn) { btn.addEventListener("click", () => { const [lat, lon] = btn.dataset.pt.split(",").map(Number); map.setView([lat, lon], 15); inspecionar(lat, lon); }); }

  // ---------- entradas ----------
  map.on("click", (e) => inspecionar(e.latlng.lat, e.latlng.lng));
  $("pt-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const m = $("pt-coord").value.replace(/;/g, " ").match(/(-?\d+(?:[.,]\d+)?)[\s,]+(-?\d+(?:[.,]\d+)?)/);
    if (!m) { $("pt-status").textContent = "Escreva latitude e longitude, por exemplo: -15.6, -47.7"; return; }
    const lat = +m[1].replace(",", "."), lon = +m[2].replace(",", ".");
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) { $("pt-status").textContent = "Coordenada fora do intervalo."; return; }
    map.setView([lat, lon], Math.max(map.getZoom(), 15)); inspecionar(lat, lon);
  });
  $("pt-gps").addEventListener("click", () => {
    if (!navigator.geolocation) { $("pt-status").textContent = "Este navegador não informa a localização."; return; }
    $("pt-status").textContent = "Pedindo sua localização ao navegador…";
    navigator.geolocation.getCurrentPosition((p) => { map.setView([p.coords.latitude, p.coords.longitude], 15); inspecionar(p.coords.latitude, p.coords.longitude); },
      () => { $("pt-status").textContent = "Localização não autorizada. Clique no mapa ou escreva a coordenada."; }, { timeout: 15000 });
  });
  document.querySelectorAll(".pt-atalhos [data-pt]").forEach(ligarAtalho);
  window.addEventListener("mb:tema", () => map.invalidateSize());
  // trocar a área (pixel, campo, ha, km²) com um ponto ativo relê a vizinhança
  let areaAnterior = null;
  window.addEventListener("mv:estado", (e) => {
    const k = e.detail.A ? e.detail.A.lx + "x" + e.detail.A.wz : "";
    if (areaAnterior !== null && k !== areaAnterior && E.px && E.dados) atualizar(false);
    areaAnterior = k;
  });

  // usado pelos botões de lugar do painel (app.js): leva o mapa ao pixel e inspeciona
  window.PT = { ir(lat, lon) { map.setView([lat, lon], 15); inspecionar(lat, lon); } };

  // ---------- início ----------
  desenharRecentes();
  fontes().then((fs) => {
    E.fontes = fs; E.fonte = fs.find((f) => f.grupo === "integrado") || fs[0];
    const ini = window.MV_INICIO || {};
    if (ini.fonte) E.fonte = fs.find((f) => f.chave.includes(ini.fonte)) || E.fonte;
    montarFontes();
    if (ini.ano && E.fonte.anos.includes(ini.ano)) E.ano = ini.ano;
    montarAnos(); mostrarCamada();
    if (Number.isFinite(ini.lat) && Number.isFinite(ini.lon)) { map.setView([ini.lat, ini.lon], 15); executar(ini.lat, ini.lon); }
  }).catch(() => { $("pt-status").textContent = "A lista de camadas da plataforma não carregou. Recarregue a página em instantes."; });
})();
