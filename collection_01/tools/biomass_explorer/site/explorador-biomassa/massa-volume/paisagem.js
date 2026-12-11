/* paisagem.js · cena 3D da aba Massa e volume. Escuta o evento "mv:estado" do app.js e monta a paisagem do lugar
   escolhido com a biblioteca flora.js. Ilustrativa: número e tamanho das plantas são típicos do ecossistema, não
   medidos naquele lugar. Os objetos de comparação (carros, vacas, ônibus…) aparecem estacionados ao lado, na
   quantidade que pesa o mesmo que a biomassa seca da área. */
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { ESPECIES, moldes, instanciar, rng } from "./flora.js";

const caixa = document.getElementById("cena"), msg = document.getElementById("cena-msg");
const MAX_LOTE = 300;

// ---------- ecossistemas: plantas por hectare (valores indicativos) ----------
// [espécie, n por ha, opções] ; esc = fator de escala; cor/copa = cores
const PALHA = { cor: 0xc9b26a, cor2: 0xb89d55 }, VERDE = { cor: 0x8fae4a, cor2: 0x7a9a3e }, PAMPA = { cor: 0x7aa64e, cor2: 0x5e8a3e, esc: 0.7 };
const ECOS = {
  amazonia: { nome: "floresta amazônica de terra firme", solo: 0x4a3b2b, itens: [["amazonica", 70], ["arvoreta", 220], ["acai", 35], ["arbusto", 180, { copa: [0x2f5d2a, 0x3a6a2e] }]], fauna: [["onca", 1], ["anta", 1]] },
  mata: { nome: "floresta da Mata Atlântica", solo: 0x4d3d2c, itens: [["mata", 70], ["arvoreta", 160, { copa: [0x4d8a3c, 0x3e7b3a] }], ["embauba", 14], ["acai", 25], ["arbusto", 150]], fauna: [["capivara", 2]] },
  silvi: { nome: "plantio de eucalipto (espaçamento 3 × 2 m)", solo: 0x8a6a4a, linhas: { esp: "eucalipto", dx: 3, dz: 2 }, itens: [["capim", 300, VERDE]], fauna: [] },
  cerradao: { nome: "cerradão, a floresta do Cerrado", solo: 0x8e4f2e, itens: [["tortuosa", 260, { esc: 1.6 }], ["arvoreta", 60, { copa: [0x6f8a3a, 0x5f7d34] }], ["ipe", 8, { esc: 1.3 }], ["arbusto", 200, { copa: [0x6f8a3a, 0x7a9440] }], ["capim", 500, PALHA]], fauna: [["tamandua", 1]] },
  savana: { nome: "cerrado típico, a savana", solo: 0xb3a05e, itens: [["tortuosa", 220], ["ipe", 12], ["arbusto", 250, { copa: [0x7a9440, 0x6f8a3a] }], ["capim", 2200, PALHA], ["cupinzeiro", 6]], fauna: [["tamandua", 1], ["ema", 2]] },
  caatinga: { nome: "Caatinga na estação seca", solo: 0xbfae8e, itens: [["caatinga", 380], ["tortuosa", 40, { copa: [0x8f9a6a, 0x9aa070] }], ["mandacaru", 30], ["rocha", 40], ["capim", 300, { cor: 0xbfae86, cor2: 0xa99a76 }]], fauna: [] },
  soja: { nome: "lavoura de soja (linhas a cada 0,5 m)", solo: 0x8a5a38, soja: true, itens: [], fauna: [] },
  pantanal: { nome: "campo alagável do Pantanal", solo: 0x7f9a4a, agua: true, itens: [["capim", 2200, { cor: 0x88a84a, cor2: 0x6f9a3e }], ["buriti", 10], ["murundu", 15]], fauna: [["tuiuiu", 4], ["jacare", 3, { agua: true }], ["capivara", 6]] },
  pastagem: { nome: "pastagem plantada", solo: 0x93a24e, itens: [["capim", 2600, VERDE], ["tortuosa", 3, { esc: 1.4 }], ["cupinzeiro", 10]], fauna: [["nelore", 2]] },
  umido: { nome: "campo úmido com murundus", solo: 0x6f8a46, itens: [["capim", 2600, { cor: 0x7fa24a, cor2: 0x6a8f3e }], ["murundu", 35], ["sempreviva", 500], ["buriti", 2]], fauna: [["ema", 1]] },
  campo: { nome: "campo nativo", solo: 0xb8a462, itens: [["capim", 2800, PALHA], ["arbusto", 40, { copa: [0x7a9440, 0x6f8a3a] }], ["cupinzeiro", 5]], fauna: [["ema", 2]] },
  cidade: { nome: "área urbana", solo: 0x8f8f8a, itens: [["pessoa", 40], ["carro", 60], ["moto", 15], ["onibus", 3], ["arvoreta", 12, { copa: [0x4b8640, 0x3f7a36] }]], fauna: [] },
  vazio: { nome: "área sem vegetação representada nesta classe", solo: 0xa49c8c, itens: [["rocha", 8]], fauna: [] },
  pampa: { nome: "campo nativo do Pampa", solo: 0x6f8f45, itens: [["capim", 2800, PAMPA], ["rocha", 6], ["arvoreta", 8, { capao: true }]], fauna: [["ema", 2]] },
};
const ecoPorDensidade = (d) => (d >= 90 ? "amazonia" : d >= 45 ? "mata" : d >= 18 ? "cerradao" : d >= 6 ? "savana" : d >= 2 ? "caatinga" : d >= 0.6 ? "pastagem" : "pampa");

// ---------- cena ----------
let renderer, scene, camera, controls, sol, mundo, pedido = false, ultimo = null, camModo = "iso", ext = 60;
// alvos do zoom: nome do elemento → { ps: [{x, z, h}], i } ; voo = animação da câmera em andamento
let alvos = new Map(), voo = null, foco = "__paisagem";
// camadas que a pessoa liga e desliga (guardadas no navegador): grade e medidas, valores, parede de carbono, comparação
const CAMADAS_K = "carboncal:massa-volume:camadas3d:v1";
let camadas = { grade: true, valores: true, parede: true, comp: true }, grupos = {};
try { camadas = { ...camadas, ...JSON.parse(localStorage.getItem(CAMADAS_K) || "{}") }; } catch (_) {}
function emCamada(tipo, obj) { (grupos[tipo] = grupos[tipo] || []).push(obj); obj.visible = camadas[tipo] !== false; return obj; }
function aplicarCamadas() { for (const [t, objs] of Object.entries(grupos)) for (const o of objs) o.visible = camadas[t] !== false; pedir(); }
const cacheMoldes = new Map();
const molde = (id, o) => { const k = id + JSON.stringify(o || {}); if (!cacheMoldes.has(k)) cacheMoldes.set(k, moldes(THREE, id, id === "capim" || id === "soja" ? 3 : 4, 11, o)); return cacheMoldes.get(k); };
const escuro = () => document.documentElement.dataset.theme === "dark";

function iniciar() {
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  } catch (e) { msg.textContent = "Seu navegador não abriu o 3D (WebGL). Os desenhos abaixo continuam valendo."; return false; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  caixa.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 5000);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI / 2 - 0.02; controls.minDistance = 2;
  controls.addEventListener("change", pedir);
  scene.add(new THREE.HemisphereLight(0xeaf2ff, 0x5a4a35, 0.9));
  sol = new THREE.DirectionalLight(0xfff1d6, 2.2); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.04;
  scene.add(sol, sol.target);
  aplicarTema();
  new ResizeObserver(redimensionar).observe(caixa);
  redimensionar();
  msg.remove();
  return true;
}
function aplicarTema() {
  const c = new THREE.Color(escuro() ? 0x2a3440 : 0xcfe2ec);
  scene.background = c; scene.fog = new THREE.Fog(c, ext * 2.2, ext * 6);
  pedir();
}
function redimensionar() {
  const w = caixa.clientWidth, h = caixa.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); pedir();
}
function pedir() { if (!pedido) { pedido = true; requestAnimationFrame(quadro); } }
function quadro() {
  pedido = false;
  if (voo) {
    const t = Math.min(1, (performance.now() - voo.t0) / voo.dur), e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    camera.position.lerpVectors(voo.de, voo.ate, e); controls.target.lerpVectors(voo.alvoDe, voo.alvoAte, e);
    if (t >= 1) voo = null;
    pedir();
  }
  if (controls.update()) pedir();
  renderer.render(scene, camera);
}
// leva a câmera até um ponto, olhando para ele de uma distância proporcional ao tamanho do elemento
function voar(alvo, dist, dir, elevMin = 0.25) {
  let base = dir ? dir.clone() : camera.position.clone().sub(controls.target);
  if (base.lengthSq() < 1e-6) base.set(1, 0.7, 1);
  base.normalize();
  if (!dir && base.y < elevMin) { base.y = elevMin; base.normalize(); } // não deixa a câmera rente demais nem abaixo do chão
  const d = base.multiplyScalar(dist);
  voo = { de: camera.position.clone(), ate: alvo.clone().add(d), alvoDe: controls.target.clone(), alvoAte: alvo.clone(), t0: performance.now(), dur: 750 };
  pedir();
}

// distribui n pontos num retângulo lx × wz centrado, com grade tremida
function espalhar(n, lx, wz, r, filtro) {
  const out = [], cel = Math.sqrt((lx * wz) / Math.max(n, 1)), nx = Math.max(1, Math.round(lx / cel)), nz = Math.max(1, Math.ceil(n / nx));
  for (let i = 0; i < n; i++) {
    const cx = i % nx, cz = Math.floor(i / nx);
    const p = { x: -lx / 2 + (cx + r()) * (lx / nx), z: -wz / 2 + (cz + r()) * (wz / nz), rot: r() * 6.28 };
    if (!filtro || filtro(p)) out.push(p);
  }
  return out;
}

function montar(est) {
  if (mundo) { mundo.traverse((o) => { if (o.isInstancedMesh) o.dispose(); }); scene.remove(mundo); }
  mundo = new THREE.Group(); scene.add(mundo);
  const r = rng(29);
  const ecoId = est.eco && ECOS[est.eco] ? est.eco : est.lugar && ECOS[est.lugar] ? est.lugar : ecoPorDensidade(est.dens), eco = ECOS[ecoId];
  const km = est.area === "km2";
  let lx = km ? 100 : est.A.lx, wz = km ? 100 : est.A.wz;
  if (est.grade) { const G = est.grade, cx = G.celX || G.cel, cy = G.celY || G.cel; lx = (km ? Math.min(G.nx, Math.max(1, Math.round(100 / cx))) : G.nx) * cx; wz = (km ? Math.min(G.nz, Math.max(1, Math.round(100 / cy))) : G.nz) * cy; }
  const ha = (lx * wz) / 1e4;
  const legenda = new Set();
  alvos = new Map(); voo = null; foco = "__paisagem"; grupos = {};
  const por = (id, ps, o) => {
    if (!ps.length) return;
    const mo = o && (o.copa || o.cor || o.tronco) ? { copa: o.copa, cor: o.cor, cor2: o.cor2, tronco: o.tronco } : undefined, m = molde(id, mo);
    const hMed = m.variantes.reduce((a, v) => a + v.H, 0) / m.variantes.length;
    if (m.raio == null) { const b = new THREE.Box3(); m.variantes.forEach((v) => v.partes.forEach((pt) => { pt.geo.computeBoundingBox(); b.union(pt.geo.boundingBox); })); m.raio = Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2; }
    const pp = ps.map((p) => ({ ...p, esc: (o && o.esc || 1) * (0.85 + r() * 0.3) }));
    mundo.add(instanciar(THREE, m, pp, id !== "capim"));
    const nome = ESPECIES[id].nome; legenda.add(nome);
    if (!alvos.has(nome)) alvos.set(nome, { ps: [], i: -1 });
    alvos.get(nome).ps.push(...pp.map((p) => ({ x: p.x, z: p.z, h: hMed * p.esc, raio: m.raio * p.esc })));
  };
  let textoGrade = "";

  // chão: entorno neutro e a área com a cor do solo do ecossistema
  const entorno = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshStandardMaterial({ color: escuro() ? 0x3b4034 : 0xb9b59c, roughness: 1 }));
  entorno.rotation.x = -Math.PI / 2; entorno.position.y = -0.05; entorno.receiveShadow = true; mundo.add(entorno);
  if (est.grade) { textoGrade = plantarGrade(est, lx, wz, km, r, legenda, por); if (est.px) { marcarJanela(est, lx, wz, km); textoGrade += " Moldura amarela: o pixel clicado; brancas: os 8 vizinhos (no chão e repetidas acima da copa)."; } }
  else {
  const chao = new THREE.Mesh(new THREE.PlaneGeometry(lx, wz), new THREE.MeshStandardMaterial({ color: eco.solo, roughness: 1 }));
  chao.rotation.x = -Math.PI / 2; chao.receiveShadow = true; mundo.add(chao);
  // água (Pantanal)
  const lagoas = [];
  if (eco.agua) {
    for (let i = 0; i < 3; i++) lagoas.push({ x: (r() - 0.5) * lx * 0.6, z: (r() - 0.5) * wz * 0.6, rr: Math.min(lx, wz) * (0.08 + r() * 0.08) });
    for (const l of lagoas) { const m = new THREE.Mesh(new THREE.CircleGeometry(l.rr, 24), new THREE.MeshStandardMaterial({ color: 0x3f7fa6, roughness: 0.25, metalness: 0.1 })); m.rotation.x = -Math.PI / 2; m.position.set(l.x, 0.03, l.z); mundo.add(m); }
    legenda.add("Água");
  }
  const naAgua = (p) => lagoas.some((l) => Math.hypot(p.x - l.x, p.z - l.z) < l.rr);


  if (eco.linhas) { // plantio em linhas
    const ps = []; for (let x = -lx / 2 + eco.linhas.dx / 2; x < lx / 2; x += eco.linhas.dx) for (let z = -wz / 2 + eco.linhas.dz / 2; z < wz / 2; z += eco.linhas.dz) ps.push({ x: x + (r() - 0.5) * 0.3, z: z + (r() - 0.5) * 0.3, rot: r() * 6.28 });
    por(eco.linhas.esp, ps);
  }
  if (eco.soja) { // linhas de soja a cada 0,5 m, trechos de 2 m
    const ps = []; for (let z = -wz / 2 + 0.25; z < wz / 2; z += 0.5) for (let x = -lx / 2 + 1; x < lx / 2; x += 2) ps.push({ x, z, rot: (r() - 0.5) * 0.1 });
    por("soja", ps);
  }
  for (const [id, n, o] of eco.itens) {
    const qtd = Math.max(id === "capim" ? 0 : 1, Math.round(n * ha));
    let ps;
    if (o && o.capao) { const c = { x: lx * 0.25, z: -wz * 0.2 }; ps = espalhar(qtd, Math.min(14, lx * 0.4), Math.min(14, wz * 0.4), r).map((p) => ({ ...p, x: p.x + c.x, z: p.z + c.z })); }
    else ps = espalhar(qtd, lx, wz, r, (p) => !naAgua(p));
    por(id, ps, o);
  }
  for (const [id, n, o] of eco.fauna) {
    if (ha < 0.3 && n < 2) continue;
    let ps = espalhar(Math.max(1, Math.round(n * Math.max(ha, 0.5))), lx * 0.7, wz * 0.7, r, (p) => (o && o.agua ? true : !naAgua(p)));
    if (o && o.agua && lagoas.length) ps = ps.map((p, i) => { const l = lagoas[i % lagoas.length], a = r() * 6.28; return { x: l.x + Math.cos(a) * l.rr * 1.05, z: l.z + Math.sin(a) * l.rr * 1.05, rot: a + 1.57 }; });
    por(id, ps);
  }
  } // fim do ramo sem grade
  const borda = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(lx, 0.01, wz)), new THREE.LineDashedMaterial({ color: 0xf5f0e6, dashSize: 2, gapSize: 1.2 }));
  borda.computeLineDistances(); borda.position.y = 0.06; mundo.add(borda);

  // objetos de comparação estacionados ao lado
  let nota = "";
  const nArea = km ? est.n / 100 : est.n;
  let lote = { x0: 0, x1: 0, z1: wz / 2 };
  if (est.m3d && nArea > 0) {
    const esp = ESPECIES[est.m3d], mostrar = Math.max(1, Math.min(MAX_LOTE, Math.round(nArea)));
    const dim = { pessoa: [0.9, 0.9], moto: [2.4, 1.2], carro: [5, 2.6], onibus: [13, 3.6], cegonha: [24, 3.8], nelore: [2.8, 1.4], onca: [2.3, 1], capivara: [1.5, 0.9] }[est.m3d] || [3, 2];
    const porFila = Math.max(1, Math.floor(Math.max(lx, 40) / dim[0])), cols = Math.min(porFila, mostrar), x0 = (-cols * dim[0]) / 2, ps = [];
    for (let i = 0; i < mostrar; i++) ps.push({ x: x0 + (i % porFila + 0.5) * dim[0], z: wz / 2 + 4 + (Math.floor(i / porFila) + 0.5) * dim[1], rot: 0 });
    const mLote = molde(est.m3d);
    mundo.add(emCamada("comp", instanciar(THREE, mLote, ps)));
    lote = { x0, x1: -x0, z1: wz / 2 + 4 + Math.ceil(mostrar / porFila) * dim[1] };
    alvos.set("__comparacao", { ps: ps.map((p) => ({ x: p.x, z: p.z, h: mLote.variantes[0].H })), i: -1, nome: esp.nome, caixa: { x0, x1: -x0, z0: wz / 2 + 4, z1: lote.z1 } });
    nota = nArea < 0.995 ? `Ao lado, 1 ${est.objUm}: a biomassa seca da área pesa só ${(nArea * 100).toLocaleString("pt-BR", { maximumFractionDigits: 0 })}% dele.`
      : `Ao lado, estacionados: ${mostrar.toLocaleString("pt-BR")} ${est.objNome}, que pesam o mesmo que a biomassa seca ${km ? "de 1 hectare" : "da área"}${mostrar < Math.round(nArea) ? ` (mostrando ${MAX_LOTE} de ${Math.round(nArea).toLocaleString("pt-BR")})` : ""}.`;
  } else if (nArea > 0) nota = `${est.objNome[0].toUpperCase() + est.objNome.slice(1)} não têm modelo 3D; veja o desenho visto de cima.`;

  // luz, sombra e câmera para o tamanho da cena
  const extAnt = ext;
  ext = Math.max(lx, wz, lote.z1 - -wz / 2, lote.x1 - lote.x0) * 0.6 + 10;
  const cz = (lote.z1 - wz / 2) / 2;
  sol.position.set(ext * 0.8, ext * 1.6, -ext * 0.4 + cz); sol.target.position.set(0, 0, cz);
  Object.assign(sol.shadow.camera, { left: -ext * 1.3, right: ext * 1.3, top: ext * 1.3, bottom: -ext * 1.3, near: 1, far: ext * 5 });
  sol.shadow.camera.updateProjectionMatrix();
  controls.maxDistance = ext * 5;
  aplicarTema();
  if (!montar.feito) { irCamera(camModo, { lx, wz, cz }); montar.feito = true; }
  else {
    // mesma direção e mesma distância relativa; o alvo segue o centro da cena se a pessoa estava olhando a paisagem toda
    irCamera.ult = { lx, wz, cz };
    const off = camera.position.clone().sub(controls.target).multiplyScalar(ext / (extAnt || ext));
    if (Math.abs(controls.target.x) < extAnt * 0.5 && Math.abs(controls.target.z - cz) < extAnt * 0.8) controls.target.set(0, controls.target.y, cz);
    camera.position.copy(controls.target).add(off); controls.update(); pedir();
  }

  // textos
  const leg = document.querySelector(".cena-leg") || caixa.insertAdjacentElement("afterend", Object.assign(document.createElement("div"), { className: "cena-leg" }));
  desenharBotoes(leg, [...legenda]);
  document.getElementById("pais-sub").textContent = `${est.grade ? "A área em volta do ponto inspecionado" : (est.nome || est.eco ? "" : "Valor livre: ") + eco.nome[0].toUpperCase() + eco.nome.slice(1)}${km ? ", mostrando 1 hectare do km²" : ""}. Arraste para girar, use a roda ou dois dedos para aproximar.`;
  document.getElementById("pais-nota").textContent = (nota ? nota + " " : "") + (textoGrade ? textoGrade + " Espécies e formas das plantas são ilustrativas." : "Ilustração: número e tamanho das plantas são típicos do ecossistema, não medidos neste lugar.");
}


// ---------- paisagem célula a célula (área em volta de um ponto inspecionado) ----------
// classe da Col. 11 + bioma → ecossistema (mesma regra do ponto.js)
function ecoDe(c, bioma) {
  if ([3, 6].includes(c)) return bioma === "Amazônia" ? "amazonia" : bioma === "Mata Atlântica" || bioma === "Pampa" ? "mata" : bioma === "Caatinga" ? "caatinga" : "cerradao";
  if ([4, 7].includes(c)) return bioma === "Caatinga" ? "caatinga" : bioma === "Pantanal" ? "pantanal" : "savana";
  if (c === 9) return "silvi";
  if (c === 11 && (bioma === "Cerrado" || bioma === "Mata Atlântica" || bioma === "Amazônia")) return "umido";
  if ([11, 12].includes(c)) return bioma === "Pantanal" ? "pantanal" : bioma === "Pampa" ? "pampa" : bioma === "Caatinga" ? "caatinga" : "campo";
  if (c === 15 || c === 21) return "pastagem";
  if ([39, 40, 41, 46, 47, 48, 62, 20, 35].includes(c)) return "soja";
  if (c === 24) return "cidade";
  if (c === 33 || c === 31) return "agua";
  return "vazio";
}
// carbono típico de cada ecossistema (t C/ha): o carbono da célula escala a quantidade de plantas lenhosas
const REF = { umido: 0.9, amazonia: 120, mata: 70, cerradao: 25, savana: 8, caatinga: 14, silvi: 43, soja: 4.7, pantanal: 0.8, pastagem: 0.5, pampa: 0.4, campo: 0.8, cidade: 1, vazio: 1 };
const LENHOSAS = new Set(["amazonica", "arvoreta", "mata", "embauba", "acai", "buriti", "tortuosa", "ipe", "araucaria", "caatinga", "arbusto", "mandacaru"]);
const GRANDES = new Set(["amazonica", "mata", "araucaria"]);
const CLASSE_LENHOSA = new Set([3, 4, 5, 6, 49]);

function plantarGrade(est, lx, wz, km, r, legenda, por) {
  const G = est.grade;
  let nx = G.nx, nz = G.nz, x0 = 0, z0 = 0;
  if (km) { nx = Math.min(G.nx, Math.max(1, Math.round(100 / (G.celX || G.cel)))); nz = Math.min(G.nz, Math.max(1, Math.round(100 / (G.celY || G.cel)))); x0 = Math.floor((G.nx - nx) / 2); z0 = Math.floor((G.nz - nz) / 2); } // ~1 ha no centro do km²
  const cx = lx / nx, cz = wz / nz, idx = (ix, iz) => (z0 + iz) * G.nx + x0 + ix;
  const at = est.attrs || {}, ano = at.ano || 2025;
  const fogoRecente = at.ultimaQueima != null && ano - at.ultimaQueima <= 1;
  const fogoFrequente = at.queimas && at.queimas.length >= 8;
  const fatorIdade = at.idade != null ? 0.35 + 0.65 * Math.min(1, at.idade / 25) : 1;

  // chão: uma cor por célula (solo do ecossistema, água em azul)
  const cv = document.createElement("canvas"); cv.width = nx; cv.height = nz;
  const ctx = cv.getContext("2d"), cont = {};
  for (let iz = 0; iz < nz; iz++) for (let ix = 0; ix < nx; ix++) {
    const c = G.cls[idx(ix, iz)], e = c == null ? "vazio" : ecoDe(c, est.bioma);
    cont[e] = (cont[e] || 0) + 1;
    let cor = e === "agua" ? 0x3f7fa6 : (ECOS[e] || ECOS.vazio).solo;
    if (fogoRecente && [4, 11, 12].includes(c)) cor = 0x4a423a;
    ctx.fillStyle = "#" + cor.toString(16).padStart(6, "0"); ctx.fillRect(ix, iz, 1, 1);
  }
  const tex = new THREE.CanvasTexture(cv); tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.colorSpace = THREE.SRGBColorSpace;
  const chao = new THREE.Mesh(new THREE.PlaneGeometry(lx, wz), new THREE.MeshStandardMaterial({ map: tex, roughness: 1 }));
  chao.rotation.x = -Math.PI / 2; chao.receiveShadow = true; mundo.add(chao);
  if (cont.agua) legenda.add("Água");

  // plantas: quantidade por célula = densidade típica × área da célula × (carbono da célula ÷ típico) para lenhosas
  const baldes = new Map();
  let celBorda = 0;
  const pôr = (id, o, p) => { const k = id + JSON.stringify(o || {}); if (!baldes.has(k)) baldes.set(k, { id, o, ps: [] }); baldes.get(k).ps.push(p); };
  const sortear = (esperado) => Math.floor(esperado) + (r() < esperado - Math.floor(esperado) ? 1 : 0);
  const celHa = (cx * cz) / 1e4;
  for (let iz = 0; iz < nz; iz++) for (let ix = 0; ix < nx; ix++) {
    const i = idx(ix, iz), c = G.cls[i], e = c == null ? "vazio" : ecoDe(c, est.bioma), E = ECOS[e];
    if (!E) continue;
    const xA = -lx / 2 + ix * cx, zA = -wz / 2 + iz * cz;
    const cm = G.cmid[i], f = cm != null && REF[e] ? Math.max(0.15, Math.min(2, cm / REF[e])) : 1;
    const b = G.borda[i], naBorda = CLASSE_LENHOSA.has(c) && b <= 30, pertoBorda = CLASSE_LENHOSA.has(c) && b <= 100;
    if (naBorda) celBorda++;
    const secundaria = c === est.classePixel ? fatorIdade : 1;
    const dentro = () => ({ x: xA + r() * cx, z: zA + r() * cz, rot: r() * 6.28 });
    if (E.linhas) { for (let x = -lx / 2 + E.linhas.dx / 2; x < lx / 2; x += E.linhas.dx) if (x >= xA && x < xA + cx) for (let z = -wz / 2 + E.linhas.dz / 2; z < wz / 2; z += E.linhas.dz) if (z >= zA && z < zA + cz) pôr(E.linhas.esp, null, { x, z, rot: r() * 6.28 }); }
    if (E.soja) { for (let z = -wz / 2 + 0.25; z < wz / 2; z += 0.5) if (z >= zA && z < zA + cz) for (let x = xA + 1; x < xA + cx; x += 2) pôr("soja", null, { x, z, rot: (r() - 0.5) * 0.1 }); }
    for (const [id, n, o0] of E.itens) {
      if (o0 && o0.capao) continue;
      let o = o0 ? { ...o0 } : null, mult = 1;
      if (LENHOSAS.has(id)) { mult = f; if (GRANDES.has(id)) mult *= naBorda ? 0.45 : pertoBorda ? 0.75 : 1; if (id === "arbusto" && naBorda) mult *= 1.5; }
      if (id === "capim" && fogoRecente && [4, 11, 12].includes(c)) { o = { ...(o || {}), cor: 0x3d3833, cor2: 0x6b6150, esc: 0.45 }; }
      if (id === "tortuosa" && fogoFrequente) o = { ...(o || {}), tronco: 0x2e2620 };
      if (LENHOSAS.has(id) && secundaria < 1) o = { ...(o || {}), esc: ((o && o.esc) || 1) * secundaria };
      const k = sortear(n * celHa * mult);
      for (let j = 0; j < k; j++) pôr(id, o, dentro());
    }
    if (naBorda && (e === "amazonia" || e === "mata" || e === "cerradao")) { const k = sortear(40 * celHa); for (let j = 0; j < k; j++) pôr("embauba", null, dentro()); }
  }
  for (const v of baldes.values()) por(v.id, v.ps, v.o);
  // fauna: proporcional à área de cada ecossistema presente
  for (const [e, n] of Object.entries(cont)) {
    const E = ECOS[e]; if (!E || !E.fauna) continue;
    const celulas = []; for (let iz = 0; iz < nz; iz++) for (let ix = 0; ix < nx; ix++) { const c = G.cls[idx(ix, iz)]; if ((c == null ? "vazio" : ecoDe(c, est.bioma)) === e) celulas.push([ix, iz]); }
    for (const [id, q] of E.fauna) {
      const k = sortear(q * n * celHa);
      const ps = []; for (let j = 0; j < k; j++) { const [ix, iz] = celulas[Math.floor(r() * celulas.length)]; ps.push({ x: -lx / 2 + (ix + r()) * cx, z: -wz / 2 + (iz + r()) * cz, rot: r() * 6.28 }); }
      if (ps.length) por(id, ps);
    }
  }
  const nomes = { amazonia: "floresta amazônica", mata: "floresta", cerradao: "floresta", savana: "savana", caatinga: "caatinga", silvi: "silvicultura", soja: "lavoura", pantanal: "campo alagável", pastagem: "pastagem", pampa: "campo", campo: "campo", cidade: "área urbana", agua: "água", vazio: "outras coberturas" };
  const tot = nx * nz, partes = Object.entries(cont).sort((a, b) => b[1] - a[1]).filter(([, n]) => n / tot >= 0.03).map(([e, n]) => `${Math.round((100 * n) / tot)}% ${nomes[e] || e}`);
  const extras = [];
  if (fogoRecente) extras.push(`queimou em ${at.ultimaQueima}: capim baixo e chão escuro nas áreas abertas nativas`);
  else if (fogoFrequente) extras.push(`fogo frequente (${at.queimas.length} vezes desde 1985): troncos chamuscados`);
  if (at.idade != null) extras.push(`vegetação secundária de ${at.idade} anos: árvores mais baixas na classe do ponto`);
  if (celBorda >= 2) extras.push("borda: menos árvores grandes e mais embaúbas perto do uso humano");
  return `Montada pixel a pixel (${nx} × ${nz} pixels de ~${Math.round(cx)} m) com a cobertura e o carbono reais${km ? " do hectare central do km²" : " da área em volta do ponto"}: ${partes.join(", ")}.` + (extras.length ? " " + extras.join("; ").replace(/^./, (c) => c.toUpperCase()) + "." : "");
}

// botões sob a cena: Paisagem (vista inteira), Comparação (os objetos estacionados) e cada elemento da paisagem.
// Tocar de novo no mesmo elemento leva à próxima unidade igual.
function desenharBotoes(leg, nomes) {
  const comp = alvos.get("__comparacao");
  const bt = (k, rot, tit) => `<button type="button" class="chip" data-alvo="${k}" aria-pressed="${k === foco}" title="${tit}">${rot}</button>`;
  leg.innerHTML = bt("__paisagem", "Paisagem", "Volta à vista da paisagem inteira") +
    (alvos.get("__janela") ? bt("__janela", "Pixels 3 × 3", "Mostra de cima os 9 pixels da janela: amarelo é o pixel clicado") : "") +
    (alvos.get("__funcao") ? bt("__funcao", "Carbono na linha", "Mostra o painel com o carbono ao longo da linha do pixel clicado") : "") +
    (comp ? bt("__comparacao", `Comparação: ${comp.nome}`, "Mostra os objetos estacionados ao lado; toque de novo para ir de um em um") : "") +
    nomes.map((n) => { const a = alvos.get(n); return a && a.ps.length ? bt(n, `${n} <small>${a.ps.length.toLocaleString("pt-BR")}</small>`, a.ps.length > 1 ? "Toque para aproximar; toque de novo para ir à próxima unidade" : "Toque para aproximar") : `<span>${n}</span>`; }).join("");
  leg.querySelectorAll("[data-alvo]").forEach((b) => (b.onclick = () => focar(b.dataset.alvo, leg)));
}
function focar(k, leg) {
  if (k === "__paisagem") { foco = k; voo = null; irCamera("iso"); }
  else if (k === "__funcao") { const j = alvos.get(k); voar(new THREE.Vector3(0, j.h / 2, j.cz), Math.max(22, j.lado * 0.62), new THREE.Vector3(0, 0.15, 1)); foco = k; }
  else if (k === "__janela") { const j = alvos.get(k); const dj = camera.position.clone().sub(controls.target).normalize(); if (dj.y < 0.6) { dj.y = 0.6; } voar(new THREE.Vector3(j.cx, 0, j.cz), Math.max(30, j.lado * 1.6 + j.h), dj); foco = k; }
  else {
    const a = alvos.get(k); if (!a) return;
    if (k === "__comparacao" && foco !== k) {
      // primeiro toque: o lote inteiro; os seguintes vão de um em um
      const c = a.caixa, w = Math.max(c.x1 - c.x0, c.z1 - c.z0);
      voar(new THREE.Vector3(0, 0.5, (c.z0 + c.z1) / 2), Math.max(6, w * 0.6)); a.i = -1;
    } else {
      a.i = (a.i + 1) % a.ps.length;
      const p = a.ps[a.i];
      voar(new THREE.Vector3(p.x, p.h * 0.45, p.z), Math.max(3, p.h * 1.6 + 2, (p.raio || 0) * 3.2 + 3), null, 0.45);
    }
    foco = k;
  }
  leg.querySelectorAll("[data-alvo]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.alvo === foco));
    const a = alvos.get(b.dataset.alvo), sm = b.querySelector("small");
    if (sm && a) sm.textContent = b.dataset.alvo === foco && a.i >= 0 ? `${a.i + 1}/${a.ps.length.toLocaleString("pt-BR")}` : a.ps.length.toLocaleString("pt-BR");
  });
}

// molduras dos 9 pixels da janela 3 × 3: no chão e repetidas logo acima da copa mais alta (para aparecer sobre as árvores).
// Amarelo = pixel clicado; branco = os 8 vizinhos. Pixels fora da área desenhada aparecem sobre o entorno.
function marcarJanela(est, lx, wz, km) {
  const G = est.grade, cx = G.celX || G.cel, cy = G.celY || G.cel;
  let nx = G.nx, nz = G.nz, x0 = 0, z0 = 0;
  if (km) { nx = Math.min(G.nx, Math.max(1, Math.round(100 / cx))); nz = Math.min(G.nz, Math.max(1, Math.round(100 / cy))); x0 = Math.floor((G.nx - nx) / 2); z0 = Math.floor((G.nz - nz) / 2); }
  const cel = (ix, iy) => { const q = ix - G.ix0 - x0, r = G.iyN - iy - z0; return { x: -lx / 2 + q * cx, z: -wz / 2 + r * cy }; };
  const a = cel(est.px.ix - 1, est.px.iy + 1), lado = 3 * Math.max(cx, cy);
  // altura da copa mais alta dentro da janela
  let hTop = 2;
  for (const [k, v] of alvos) if (!k.startsWith("__")) for (const p of v.ps) if (p.x >= a.x && p.x <= a.x + 3 * cx && p.z >= a.z && p.z <= a.z + 3 * cy) hTop = Math.max(hTop, p.h);
  const g = new THREE.Group(), esp = Math.max(0.4, cx / 32);
  const branco = new THREE.MeshBasicMaterial({ color: 0xffffff }), amarelo = new THREE.MeshBasicMaterial({ color: 0xffcf33 });
  const moldura = (x, z, y, mat, e) => {
    for (const [px, pz, sx, sz] of [[x + cx / 2, z, cx + e, e], [x + cx / 2, z + cy, cx + e, e], [x, z + cy / 2, e, cy + e], [x + cx, z + cy / 2, e, cy + e]]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(sx, e * 0.6, sz), mat); m.position.set(px, y, pz); g.add(m);
    }
  };
  const yAlto = hTop + 1.5;
  for (let dy = 1; dy >= -1; dy--) for (let dx = -1; dx <= 1; dx++) {
    if (!dx && !dy) continue;
    const c = cel(est.px.ix + dx, est.px.iy + dy);
    moldura(c.x, c.z, 0.12, branco, esp); moldura(c.x, c.z, yAlto, branco, esp * 0.8);
  }
  const c0 = cel(est.px.ix, est.px.iy);
  moldura(c0.x, c0.z, 0.16, amarelo, esp * 1.6); moldura(c0.x, c0.z, yAlto + 0.05, amarelo, esp * 1.6);
  // o pixel clicado ganha um "teto" amarelo translúcido, visível de cima e de lado
  const teto = new THREE.Mesh(new THREE.PlaneGeometry(cx, cy), new THREE.MeshBasicMaterial({ color: 0xffcf33, transparent: true, opacity: 0.38, side: THREE.DoubleSide, depthWrite: false }));
  teto.rotation.x = -Math.PI / 2; teto.position.set(c0.x + cx / 2, yAlto, c0.z + cy / 2); g.add(teto);
  // postes finos nos 4 cantos da janela, ligando o chão à moldura do alto
  for (const [px, pz] of [[a.x, a.z], [a.x + 3 * cx, a.z], [a.x, a.z + 3 * cy], [a.x + 3 * cx, a.z + 3 * cy]]) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(esp * 0.7, yAlto, esp * 0.7), branco); m.position.set(px, yAlto / 2, pz); g.add(m);
  }
  g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.renderOrder = 2; } });
  mundo.add(emCamada("grade", g));
  alvos.set("__janela", { ps: [], cx: a.x + 1.5 * cx, cz: a.z + 1.5 * cy, lado, h: yAlto });
  anotarPlanta(est, { lx, wz, cx, cy, x0, z0, cel, a, c0, yAlto, G });
}

// ---------- anotações de planta (arquiteto) e de função (matemático) ----------
// texto num plano: deitado (planta) ou em pé (painel); largura em metros
function rotulo(linhas, larg, { cor = "#1f1a14", fundo = "rgba(255,255,255,0.86)", deitado = true, negrito = true, altMax = Infinity } = {}) {
  // o quadro do texto se ajusta ao comprimento das linhas; larg e altMax são os limites em metros
  linhas = [].concat(linhas);
  const fonte = (i) => `${negrito && i === 0 ? 800 : 600} ${i === 0 ? 70 : 54}px "Source Sans 3", system-ui, sans-serif`;
  const med = document.createElement("canvas").getContext("2d");
  const W = Math.ceil(Math.max(...linhas.map((t, i) => { med.font = fonte(i); return med.measureText(t).width; })) + 48), lh = 92, H = lh * linhas.length + 24;
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
  const ctx = cv.getContext("2d");
  if (fundo) { ctx.fillStyle = fundo; ctx.beginPath(); ctx.roundRect ? ctx.roundRect(0, 0, W, H, 26) : ctx.rect(0, 0, W, H); ctx.fill(); }
  ctx.fillStyle = cor; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  linhas.forEach((t, i) => { ctx.font = fonte(i); ctx.fillText(t, W / 2, 12 + lh * (i + 0.5)); });
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  let w = larg, h = (larg * H) / W;
  if (h > altMax) { h = altMax; w = (altMax * W) / H; }
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
  if (deitado) m.rotation.x = -Math.PI / 2;
  m.renderOrder = 3;
  return m;
}
const barra = (x1, z1, x2, z2, y, e, mat) => {
  const dx = x2 - x1, dz = z2 - z1, L = Math.hypot(dx, dz);
  const m = new THREE.Mesh(new THREE.BoxGeometry(L, e * 0.5, e), mat);
  m.position.set((x1 + x2) / 2, y, (z1 + z2) / 2); m.rotation.y = -Math.atan2(dz, dx); return m;
};
const fmt = (n, d = 3) => new Intl.NumberFormat("pt-BR", { maximumSignificantDigits: d }).format(n);

function anotarPlanta(est, o) {
  const { lx, wz, cx, cy, x0, z0, cel, a, c0, yAlto, G } = o;
  const gV = new THREE.Group(), gG = new THREE.Group(), gP = new THREE.Group(), tinta = new THREE.MeshBasicMaterial({ color: 0xffffff }), tintaEsc = new THREE.MeshBasicMaterial({ color: 0x2a2119 });
  const e = Math.max(0.35, cx / 40), haPix = (cx * cy) / 1e4;
  // 1) rótulo de cada um dos 9 pixels, deitado sobre a moldura do alto: t C/ha e total no pixel
  for (let dy = 1; dy >= -1; dy--) for (let dx = -1; dx <= 1; dx++) {
    const ix = est.px.ix + dx, iy = est.px.iy + dy, q = ix - G.ix0, r = G.iyN - iy;
    const v = q >= 0 && r >= 0 && q < G.nx && r < G.nz ? G.cmid[r * G.nx + q] : null;
    if (v == null) continue;
    const t = v * haPix, p = cel(ix, iy);
    const rt = rotulo([`${fmt(v)} t C/ha`, t >= 1 ? `${fmt(t)} t C no pixel` : `${fmt(t * 1000)} kg C no pixel`], cx * 0.85, dx || dy ? { altMax: cy * 0.4 } : { fundo: "rgba(255,207,51,0.92)", altMax: cy * 0.4 });
    rt.position.set(p.x + cx / 2, yAlto + 0.3, p.z + cy / 2); gV.add(rt);
  }
  // 2) cotas da janela 3 × 3 (lado oeste e lado norte), como numa planta
  const yC = yAlto + 0.2, off = Math.max(3, cx * 0.18);
  const cotaX = (zLinha) => {
    gG.add(barra(a.x, zLinha, a.x + 3 * cx, zLinha, yC, e, tinta));
    for (let i = 0; i <= 3; i++) gG.add(barra(a.x + i * cx, zLinha - off * 0.35, a.x + i * cx, zLinha + off * 0.35, yC, e, tinta));
    const rt = rotulo([`${fmt(3 * cx)} m · 3 pixels de ${fmt(cx)} m`], 3 * cx * 0.8, { altMax: Math.max(3, cx * 0.16) }); rt.position.set(a.x + 1.5 * cx, yC + 0.1, zLinha - off * 1.1); gG.add(rt);
  };
  const cotaZ = (xLinha) => {
    gG.add(barra(xLinha, a.z, xLinha, a.z + 3 * cy, yC, e, tinta));
    for (let i = 0; i <= 3; i++) gG.add(barra(xLinha - off * 0.35, a.z + i * cy, xLinha + off * 0.35, a.z + i * cy, yC, e, tinta));
    const rt = rotulo([`${fmt(3 * cy)} m`], cy * 0.8, { altMax: Math.max(3, cx * 0.16) }); rt.rotation.z = Math.PI / 2; rt.position.set(xLinha - off * 1.1, yC + 0.1, a.z + 1.5 * cy); gG.add(rt);
  };
  cotaX(a.z - off); cotaZ(a.x - off);
  // 3) norte e escala gráfica no chão, fora da área (entorno), no canto noroeste
  const nx0 = -lx / 2 - 10, nz0 = -wz / 2 + 2;
  const seta = new THREE.Mesh(new THREE.ConeGeometry(2.2, 6, 3), tintaEsc); seta.rotation.x = -Math.PI / 2; seta.position.set(nx0, 0.4, nz0 - 1); gG.add(seta);
  const rn = rotulo(["N"], 5, { fundo: null }); rn.position.set(nx0, 0.2, nz0 - 7.5); gG.add(rn);
  const esc = lx > 150 ? 50 : 20, ex0 = -lx / 2, ez = -wz / 2 - 6;
  for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(esc / 4, 0.25, 1.4), i % 2 ? tinta : tintaEsc); m.position.set(ex0 + (i + 0.5) * (esc / 4), 0.15, ez); gG.add(m); }
  const re = rotulo([`0 — ${esc / 2} — ${esc} m`], esc * 0.9, {}); re.position.set(ex0 + esc / 2, 0.2, ez - 3.2); gG.add(re);
  // 4) função: carbono ao longo da linha (oeste → leste) que passa pelo pixel clicado, num painel em pé na borda sul
  const rC = G.iyN - est.px.iy, cols = [];
  const nxV = Math.round(lx / cx);
  for (let i = 0; i < nxV; i++) { const q = x0 + i; cols.push(q >= 0 && q < G.nx && rC >= 0 && rC < G.nz ? G.cmid[rC * G.nx + q] : null); }
  const vals = cols.filter((v) => v != null);
  if (vals.length >= 2) {
    const zP = wz / 2 + 1.5, alt = Math.max(8, Math.min(18, lx * 0.14)), vmax = Math.max(...vals) * 1.1 || 1;
    const k = alt / vmax, mat = new THREE.MeshBasicMaterial({ color: 0x1a7f37 }), eL = Math.max(0.3, cx / 45);
    const fundoP = new THREE.Mesh(new THREE.PlaneGeometry(lx, alt + 4), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false }));
    fundoP.position.set(0, (alt + 4) / 2, zP - 0.05); gP.add(fundoP);
    // eixos e marcas (0 e máximo)
    const vbar = (x1, y1, x2, y2, m, ee) => { const L = Math.hypot(x2 - x1, y2 - y1), b = new THREE.Mesh(new THREE.BoxGeometry(L, ee, 0.1), m); b.position.set((x1 + x2) / 2, (y1 + y2) / 2, zP); b.rotation.z = Math.atan2(y2 - y1, x2 - x1); return b; };
    gP.add(vbar(-lx / 2, 1, lx / 2, 1, tintaEsc, eL * 0.7));
    for (const f of [0.5, 1]) { const y = 1 + (vmax / 1.1) * f * k; gP.add(vbar(-lx / 2, y, lx / 2, y, new THREE.MeshBasicMaterial({ color: 0xcbbca4 }), eL * 0.35)); const rt = rotulo([`${fmt((vmax / 1.1) * f, 2)} t C/ha`], 12, { deitado: false, fundo: null, altMax: 1.8 }); rt.position.set(-lx / 2 + 5, y + 1.1, zP + 0.05); gP.add(rt); }
    // a função em degraus: um patamar por pixel, como o dado é (constante dentro do pixel)
    let ant = null;
    cols.forEach((v, i) => {
      if (v == null) { ant = null; return; }
      const xa = -lx / 2 + i * cx, xb = xa + cx, y = 1 + v * k;
      gP.add(vbar(xa, y, xb, y, mat, eL));
      if (ant != null) gP.add(vbar(xa, 1 + ant * k, xa, y, mat, eL));
      if (x0 + i === est.px.ix - G.ix0) { const dot = new THREE.Mesh(new THREE.SphereGeometry(eL * 2.2, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffcf33 })); dot.position.set(xa + cx / 2, y, zP + 0.1); gP.add(dot); }
      ant = v;
    });
    const tit = rotulo(["Carbono ao longo da linha do pixel clicado (oeste → leste)"], lx * 0.8, { deitado: false, fundo: null, altMax: 2.6 });
    tit.position.set(0, alt + 2.6, zP + 0.05); gP.add(tit);
    alvos.set("__funcao", { ps: [], cx: 0, cz: zP, lado: lx, h: alt });
  }
  for (const [t, gr] of [["valores", gV], ["grade", gG], ["parede", gP]]) { gr.traverse((m) => { if (m.isMesh) m.castShadow = false; }); mundo.add(emCamada(t, gr)); }
}

function irCamera(modo, d) {
  d = d || irCamera.ult; irCamera.ult = d;
  camModo = modo;
  foco = "__paisagem"; voo = null;
  document.querySelectorAll(".cena-leg [data-alvo]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.alvo === foco)));
  if (modo === "rente") { camera.position.set(-d.lx / 2 + 2, 1.7, d.wz / 2 - 2); controls.target.set(0, 4, 0); }
  else { const L = ext; camera.position.set(L * 1.05, L * 0.8, L * 1.05 + d.cz); controls.target.set(0, 0, d.cz); }
  controls.update(); pedir();
  document.querySelectorAll("[data-cam]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cam === modo)));
}

function receber(est) {
  if (!est || !renderer) return;
  const chave = [est.eco || est.lugar || ecoPorDensidade(est.dens), est.area, est.m3d, Math.round(est.n * 1000), est.grade ? est.grade.nx + "x" + est.grade.nz + ":" + est.grade.resumo.tC.toFixed(4) + ":" + est.grade.cls.slice(0, 50).join(",") : "", est.attrs ? JSON.stringify(est.attrs) : ""].join("|");
  if (chave === ultimo) return;
  ultimo = chave;
  montar(est);
}

function ligarCamadas() {
  document.querySelectorAll("[data-camada3d]").forEach((cb) => {
    cb.checked = camadas[cb.dataset.camada3d] !== false;
    cb.onchange = () => { camadas[cb.dataset.camada3d] = cb.checked; try { localStorage.setItem(CAMADAS_K, JSON.stringify(camadas)); } catch (_) {} aplicarCamadas(); };
  });
}

if (iniciar()) {
  ligarCamadas();
  document.querySelectorAll("[data-cam]").forEach((b) => (b.onclick = () => irCamera(b.dataset.cam)));
  window.addEventListener("mv:estado", (e) => receber(e.detail));
  window.addEventListener("mb:tema", () => { ultimo = null; receber(window.MV_ESTADO); });
  receber(window.MV_ESTADO);
}
