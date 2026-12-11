/* flora.js · pequena biblioteca procedural (Three.js) de plantas e elementos de ecossistemas brasileiros.
   Tudo é gerado por código, em metros, low-poly com sombreamento chapado: nada de modelo baixado nem licença de terceiros.
   Cada espécie vira um "molde" (geometrias fundidas por cor) desenhado com InstancedMesh: duas ou três chamadas de
   desenho por espécie, mesmo com milhares de plantas.

   Uso:
     import { ESPECIES, moldes, instanciar } from "./flora.js";
     const m = moldes(THREE, "tortuosa", 4, 11);          // 4 variantes, semente 11
     grupo.add(instanciar(THREE, m, posicoes));            // posicoes = [{x, z, rot, esc}]
*/
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

export function rng(seed) {
  let a = seed >>> 0;
  return function () { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const entre = (r, a, b) => a + (b - a) * r();

// ---------- kit: junta peças por cor e funde ----------
function Kit(THREE) {
  const porCor = new Map(), up = new THREE.Vector3(0, 1, 0);
  const add = (geo, cor, m) => {
    let g = geo.index ? geo.toNonIndexed() : geo;
    g.deleteAttribute("uv");
    if (m) g.applyMatrix4(m);
    if (!porCor.has(cor)) porCor.set(cor, []);
    porCor.get(cor).push(g);
  };
  const mat = (p, q, s) => new THREE.Matrix4().compose(p, q || new THREE.Quaternion(), s || new THREE.Vector3(1, 1, 1));
  return {
    // tronco ou galho de p0 a p1
    cil(cor, p0, p1, r0, r1, seg = 6) {
      const d = new THREE.Vector3().subVectors(p1, p0), len = d.length();
      if (len < 1e-3) return;
      const q = new THREE.Quaternion().setFromUnitVectors(up, d.clone().normalize());
      add(new THREE.CylinderGeometry(r1, r0, len, seg, 1), cor, mat(p0.clone().addScaledVector(d, 0.5), q));
    },
    // copa ou tufo: icosaedro deformado
    bolha(cor, p, sx, sy, sz, r, det = 0) {
      const g = new THREE.IcosahedronGeometry(1, det), pos = g.attributes.position;
      for (let i = 0; i < pos.count; i++) { const k = 0.82 + 0.36 * r(); pos.setXYZ(i, pos.getX(i) * k, pos.getY(i) * k, pos.getZ(i) * k); }
      g.computeVertexNormals();
      add(g, cor, mat(p, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, r() * 6.28, 0)), new THREE.Vector3(sx, sy, sz)));
    },
    cone(cor, p, raio, alt, seg, q) { const g = new THREE.ConeGeometry(raio, alt, seg, 1); g.translate(0, alt / 2, 0); add(g, cor, mat(p, q)); },
    caixa(cor, p, sx, sy, sz, q) { add(new THREE.BoxGeometry(sx, sy, sz), cor, mat(p, q)); },
    // folha plana (fronde de palmeira, sapopema): triângulo ou leque extrudado fino
    placa(cor, pontos, esp, p, q) {
      const sh = new THREE.Shape(pontos.map(([x, y]) => new THREE.Vector2(x, y)));
      const g = new THREE.ExtrudeGeometry(sh, { depth: esp, bevelEnabled: false });
      g.translate(0, 0, -esp / 2);
      add(g, cor, mat(p, q));
    },
    fundir() { return [...porCor.entries()].map(([cor, gs]) => ({ cor, geo: mergeGeometries(gs, false) })); },
  };
}

// ---------- espécies ----------
// cada construtor recebe (THREE, kit, r, opcoes) e desenha uma planta com base em (0,0,0)
const V = (THREE, x, y, z) => new THREE.Vector3(x, y, z);

function copaDeGalhos(THREE, k, r, { base, n, raioMin, raioMax, hMin, hMax, rGalho, corGalho, corCopa, sx, sy }) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 6.28 + r() * 0.8, rr = entre(r, raioMin, raioMax), h = entre(r, hMin, hMax);
    const fim = V(THREE, Math.cos(a) * rr, h, Math.sin(a) * rr);
    k.cil(corGalho, base, fim, rGalho, rGalho * 0.5, 5);
    const cc = corCopa[Math.floor(r() * corCopa.length)];
    k.bolha(cc, fim.clone().add(V(THREE, 0, sy * 0.4, 0)), sx * entre(r, 0.8, 1.2), sy * entre(r, 0.8, 1.2), sx * entre(r, 0.8, 1.2), r);
  }
}

export const ESPECIES = {
  // árvore de dossel ou emergente da Amazônia: tronco reto e alto, sapopemas, copa em guarda-chuva
  amazonica: {
    nome: "Árvore de dossel amazônica", alt: [24, 36],
    fazer(THREE, k, r, H) {
      const tr = 0.42 * H / 30, topo = V(THREE, entre(r, -0.6, 0.6), H * 0.72, entre(r, -0.6, 0.6));
      k.cil(0x6e5a48, V(THREE, 0, 0, 0), topo, tr, tr * 0.5, 7);
      for (let i = 0; i < 4; i++) { // sapopemas
        const a = (i / 4) * 6.28 + r(), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -a, 0));
        k.placa(0x75614e, [[0, 0], [tr + entre(r, 1.2, 2), 0], [tr * 0.6, entre(r, 2, 3.2)]], 0.12, V(THREE, 0, 0, 0), q);
      }
      copaDeGalhos(THREE, k, r, { base: topo, n: 5, raioMin: 3, raioMax: 6.5, hMin: H * 0.82, hMax: H * 0.92, rGalho: tr * 0.4, corGalho: 0x6e5a48,
        corCopa: [0x2f5d2a, 0x3a6a2e, 0x28502a, 0x46743a], sx: 3.6, sy: 2 });
    },
  },
  // árvore do sub-bosque e do dossel baixo
  arvoreta: {
    nome: "Árvore do sub-bosque", alt: [8, 17],
    fazer(THREE, k, r, H, o = {}) {
      const tr = 0.16 * H / 12, topo = V(THREE, entre(r, -0.4, 0.4), H * 0.7, entre(r, -0.4, 0.4));
      k.cil(0x6b5a4a, V(THREE, 0, 0, 0), topo, tr, tr * 0.6, 6);
      copaDeGalhos(THREE, k, r, { base: topo, n: 3, raioMin: 0.8, raioMax: 2.2, hMin: H * 0.78, hMax: H * 0.9, rGalho: tr * 0.5, corGalho: 0x6b5a4a,
        corCopa: o.copa || [0x3f7a36, 0x356d31, 0x4b8640], sx: 2, sy: 1.4 });
    },
  },
  // árvore da Mata Atlântica: copas arredondadas e de vários verdes
  mata: {
    nome: "Árvore da Mata Atlântica", alt: [15, 26],
    fazer(THREE, k, r, H) {
      const tr = 0.3 * H / 22, topo = V(THREE, entre(r, -0.5, 0.5), H * 0.62, entre(r, -0.5, 0.5));
      k.cil(0x6a5848, V(THREE, 0, 0, 0), topo, tr, tr * 0.55, 7);
      copaDeGalhos(THREE, k, r, { base: topo, n: 5, raioMin: 1.6, raioMax: 4.2, hMin: H * 0.72, hMax: H * 0.9, rGalho: tr * 0.45, corGalho: 0x6a5848,
        corCopa: [0x3e7b3a, 0x4d8a3c, 0x2f6a35, 0x5a9444], sx: 2.8, sy: 2.2 });
    },
  },
  // embaúba: tronco claro, galhos em candelabro e folhas grandes prateadas
  embauba: {
    nome: "Embaúba", alt: [9, 15],
    fazer(THREE, k, r, H) {
      const topo = V(THREE, 0, H * 0.7, 0);
      k.cil(0xcfc8b6, V(THREE, 0, 0, 0), topo, 0.14, 0.1, 6);
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * 6.28 + r(), fim = V(THREE, Math.cos(a) * 1.8, H * entre(r, 0.86, 0.98), Math.sin(a) * 1.8);
        k.cil(0xcfc8b6, topo, fim, 0.08, 0.05, 5);
        k.bolha(0xa3b59a, fim, 1.5, 0.35, 1.5, r);
      }
    },
  },
  // açaí: touceira de estipes finos
  acai: {
    nome: "Açaí", alt: [10, 18],
    fazer(THREE, k, r, H) {
      const n = 2 + Math.floor(r() * 3);
      for (let i = 0; i < n; i++) {
        const a = r() * 6.28, d = entre(r, 0.4, 1.4) * (i ? 1 : 0.2), h = H * entre(r, 0.75, 1);
        const topo = V(THREE, Math.cos(a) * d * 1.6, h, Math.sin(a) * d * 1.6);
        k.cil(0x7a7262, V(THREE, Math.cos(a) * d * 0.2, 0, Math.sin(a) * d * 0.2), topo, 0.08, 0.06, 5);
        frondes(THREE, k, r, topo, 9, 2.8, 0x4f7d33, 0.9);
      }
    },
  },
  // buriti: estipe grosso, folhas em leque e saia de folhas secas (veredas, Pantanal)
  buriti: {
    nome: "Buriti", alt: [12, 22],
    fazer(THREE, k, r, H) {
      const topo = V(THREE, 0, H, 0);
      k.cil(0x8c8478, V(THREE, 0, 0, 0), topo, 0.28, 0.24, 7);
      k.cone(0x8a6a3e, V(THREE, 0, H - 2.6, 0), 0.9, 2.2, 7);
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * 6.28 + r() * 0.3, inc = entre(r, -0.5, 0.6);
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(inc, -a, 0, "YXZ"));
        const pts = []; for (let j = 0; j <= 7; j++) { const t = -0.9 + (1.8 * j) / 7; pts.push([Math.sin(t) * 2, 1.2 + Math.cos(t) * 2]); } pts.push([0, 0.6]);
        k.placa(i % 3 ? 0x5c8a34 : 0x6d9a3c, pts, 0.05, topo, q);
      }
    },
  },
  // árvore tortuosa do Cerrado: tronco grosso, retorcido e de casca corticeira; copa rala
  tortuosa: {
    nome: "Árvore tortuosa do Cerrado", alt: [3, 8],
    fazer(THREE, k, r, H, o = {}) {
      let p = V(THREE, 0, 0, 0), rr = 0.11 + 0.05 * H / 5;
      const pontas = [];
      const segs = 3 + Math.floor(r() * 2);
      for (let i = 0; i < segs; i++) {
        const q = p.clone().add(V(THREE, entre(r, -0.9, 0.9), (H * 0.62) / segs, entre(r, -0.9, 0.9)));
        k.cil(o.tronco || 0x5e4330, p, q, rr, rr * 0.8, 6); p = q; rr *= 0.8;
        if (i >= segs - 2) pontas.push(p.clone());
      }
      const cores = o.copa || [0x6f8a3a, 0x7a9440, 0x5f7d34];
      for (const b of pontas) for (let j = 0; j < 2; j++) {
        const fim = b.clone().add(V(THREE, entre(r, -1.6, 1.6), entre(r, 0.4, 1.4), entre(r, -1.6, 1.6)));
        k.cil(o.tronco || 0x5e4330, b, fim, rr, rr * 0.5, 5);
        k.bolha(cores[Math.floor(r() * cores.length)], fim, entre(r, 0.9, 1.6), entre(r, 0.45, 0.75), entre(r, 0.9, 1.6), r);
      }
    },
  },
  // ipê-amarelo florido (mesma arquitetura da tortuosa, copa amarela)
  ipe: {
    nome: "Ipê-amarelo florido", alt: [5, 10],
    fazer(THREE, k, r, H) { ESPECIES.tortuosa.fazer(THREE, k, r, H, { copa: [0xf0c419, 0xe5b316, 0xf6d23a] }); },
  },
  // araucária: tronco reto, galhos em candelabro e copa em taça
  araucaria: {
    nome: "Araucária", alt: [18, 28],
    fazer(THREE, k, r, H) {
      const topo = V(THREE, 0, H * 0.84, 0);
      k.cil(0x6b4e3a, V(THREE, 0, 0, 0), topo, 0.32 * H / 24, 0.16, 7);
      const n = 7 + Math.floor(r() * 3);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * 6.28 + r() * 0.4, h0 = H * entre(r, 0.72, 0.84), rr = entre(r, 3.5, 5.5);
        const meio = V(THREE, Math.cos(a) * rr * 0.75, h0 + 0.3, Math.sin(a) * rr * 0.75), fim = V(THREE, Math.cos(a) * rr, h0 + entre(r, 1.2, 2.2), Math.sin(a) * rr);
        k.cil(0x6b4e3a, V(THREE, 0, h0, 0), meio, 0.09, 0.07, 4); k.cil(0x6b4e3a, meio, fim, 0.07, 0.05, 4);
        k.bolha(i % 2 ? 0x2c4f34 : 0x35593a, fim.clone().add(V(THREE, 0, 0.3, 0)), 1.3, 0.6, 1.3, r);
      }
      k.bolha(0x2c4f34, topo.clone().add(V(THREE, 0, 0.9, 0)), 1.2, 0.6, 1.2, r);
    },
  },
  // eucalipto de plantio: fuste reto e claro, copa estreita no terço de cima
  eucalipto: {
    nome: "Eucalipto (plantio)", alt: [20, 28],
    fazer(THREE, k, r, H) {
      k.cil(0xd8cfbd, V(THREE, 0, 0, 0), V(THREE, 0, H, 0), 0.13, 0.05, 6);
      for (let i = 0; i < 4; i++) k.bolha(i % 2 ? 0x6b8f5a : 0x5d8250, V(THREE, entre(r, -0.4, 0.4), H * (0.68 + i * 0.09), entre(r, -0.4, 0.4)), 1.1, 1.6, 1.1, r);
    },
  },
  // mandacaru: cacto colunar com braços em candelabro (Caatinga)
  mandacaru: {
    nome: "Mandacaru", alt: [3, 6],
    fazer(THREE, k, r, H) {
      const c = 0x5d8a6a;
      k.cil(c, V(THREE, 0, 0, 0), V(THREE, 0, H, 0), 0.2, 0.17, 8);
      const n = 2 + Math.floor(r() * 4);
      for (let i = 0; i < n; i++) {
        const a = r() * 6.28, h = H * entre(r, 0.3, 0.6), d = entre(r, 0.5, 0.9);
        const b = V(THREE, Math.cos(a) * d, h, Math.sin(a) * d);
        k.cil(c, V(THREE, 0, h - 0.15, 0), b, 0.14, 0.14, 7);
        k.cil(c, b, b.clone().add(V(THREE, 0, H * entre(r, 0.3, 0.5), 0)), 0.14, 0.12, 8);
      }
    },
  },
  // arbusto da Caatinga na seca: galhos cinzentos, quase sem folhas
  caatinga: {
    nome: "Arbusto da Caatinga (seca)", alt: [1.5, 4.5],
    fazer(THREE, k, r, H) {
      const folhas = r() < 0.4;
      for (let i = 0; i < 5; i++) {
        const fim = V(THREE, entre(r, -1.3, 1.3), H * entre(r, 0.7, 1), entre(r, -1.3, 1.3));
        k.cil(0x8a8178, V(THREE, 0, 0, 0), fim, 0.06, 0.02, 4);
        if (folhas) k.bolha(0x8f9a6a, fim, 0.7, 0.4, 0.7, r);
      }
    },
  },
  // arbusto genérico de sub-bosque ou de cerrado
  arbusto: {
    nome: "Arbusto", alt: [0.8, 2.5],
    fazer(THREE, k, r, H, o = {}) {
      const c = o.copa || [0x557f3a, 0x4a7333];
      k.bolha(c[0], V(THREE, 0, H * 0.5, 0), H * 0.55, H * 0.5, H * 0.55, r);
      k.bolha(c[1] || c[0], V(THREE, H * 0.3, H * 0.4, H * 0.1), H * 0.35, H * 0.35, H * 0.35, r);
    },
  },
  // tufo de capim
  capim: {
    nome: "Capim", alt: [0.4, 1.1],
    fazer(THREE, k, r, H, o = {}) {
      const c = o.cor || 0xc9b26a;
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * 6.28 + r(), inc = entre(r, 0.15, 0.5);
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.cos(a) * inc, 0, Math.sin(a) * inc));
        k.cone(i % 2 ? c : o.cor2 || c, V(THREE, 0, 0, 0), 0.1, H * entre(r, 0.7, 1), 3, q);
      }
    },
  },
  // cupinzeiro de terra
  cupinzeiro: {
    nome: "Cupinzeiro", alt: [0.8, 2],
    fazer(THREE, k, r, H) { k.bolha(0xa5633b, V(THREE, 0, H * 0.35, 0), H * 0.45, H * 0.7, H * 0.45, r, 1); },
  },
  rocha: {
    nome: "Rocha", alt: [0.4, 1.6],
    fazer(THREE, k, r, H) { k.bolha(0x9a948a, V(THREE, 0, H * 0.25, 0), H * entre(r, 0.8, 1.4), H * 0.5, H * entre(r, 0.8, 1.2), r, 1); },
  },
  // trecho de 2 m de linha de soja
  soja: {
    nome: "Soja", alt: [0.6, 0.9],
    fazer(THREE, k, r, H) { for (let i = 0; i < 3; i++) k.bolha(i % 2 ? 0x5f9a3a : 0x6aa543, V(THREE, -0.7 + i * 0.7, H * 0.55, 0), 0.5, H * 0.5, 0.28, r); },
  },
  // vaca Nelore (branca, com cupim)
  nelore: {
    nome: "Vaca Nelore", alt: [1.3, 1.45],
    fazer(THREE, k, r, H) {
      const c = 0xeae4d8, s = H / 1.4;
      k.caixa(c, V(THREE, 0, 1.0 * s, 0), 1.7 * s, 0.75 * s, 0.6 * s);
      k.bolha(c, V(THREE, 0.45 * s, 1.42 * s, 0), 0.25 * s, 0.22 * s, 0.2 * s, r);
      k.caixa(0xd8d0c2, V(THREE, 1.02 * s, 1.15 * s, 0), 0.45 * s, 0.36 * s, 0.3 * s);
      for (const [x, z] of [[0.65, 0.2], [0.65, -0.2], [-0.65, 0.2], [-0.65, -0.2]]) k.caixa(0xcfc6b6, V(THREE, x * s, 0.33 * s, z * s), 0.14 * s, 0.66 * s, 0.14 * s);
    },
  },
};

// ---------- fauna silvestre, pessoas, veículos (medidas reais aproximadas, em metros) ----------
const RX = (THREE, a) => new THREE.Quaternion().setFromEuler(new THREE.Euler(a, 0, 0));
const RZ = (THREE, a) => new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, a));
function rodas(THREE, k, pares, r, larg) { // pares = [[x, z]]
  for (const [x, z] of pares) k.cil(0x26262a, V(THREE, x, r, z - larg / 2), V(THREE, x, r, z + larg / 2), r, r, 10);
}
function pernas(THREE, k, cor, pts, h, esp) { for (const [x, z] of pts) k.caixa(cor, V(THREE, x, h / 2, z), esp, h, esp); }
const CORES_CARRO = [0xf2f2f0, 0xb9bec4, 0xb3262b, 0x2a4f8a, 0x2b2b2e, 0x6b7a3a];

Object.assign(ESPECIES, {
  pessoa: {
    nome: "Pessoa", alt: [1.6, 1.85],
    fazer(THREE, k, r, H) {
      const s = H / 1.75, camisa = [0xd9534f, 0x3f7fbf, 0xf0ad4e, 0x5cb85c, 0xeeeeee][Math.floor(r() * 5)], pele = [0x8d5a3b, 0xc68a5e, 0xe0b48a, 0x5a3a26][Math.floor(r() * 4)];
      for (const z of [-0.1, 0.1]) k.caixa(0x34495e, V(THREE, 0, 0.42 * s, z * s), 0.16 * s, 0.84 * s, 0.15 * s);
      k.caixa(camisa, V(THREE, 0, 1.13 * s, 0), 0.24 * s, 0.6 * s, 0.42 * s);
      for (const z of [-0.27, 0.27]) k.caixa(pele, V(THREE, 0, 1.08 * s, z * s), 0.1 * s, 0.56 * s, 0.1 * s);
      k.bolha(pele, V(THREE, 0, 1.6 * s, 0), 0.12 * s, 0.14 * s, 0.12 * s, r);
    },
  },
  moto: {
    nome: "Moto", alt: [1.05, 1.15],
    fazer(THREE, k, r, H) {
      const c = [0xc0392b, 0x1f1f22, 0x2c6eb5, 0xe0e0e0][Math.floor(r() * 4)];
      rodas(THREE, k, [[-0.68, 0], [0.68, 0]], 0.31, 0.12);
      k.caixa(0x3a3a3e, V(THREE, 0, 0.45, 0), 1.0, 0.25, 0.22);
      k.caixa(c, V(THREE, 0.18, 0.72, 0), 0.6, 0.28, 0.3);
      k.caixa(0x1d1d1f, V(THREE, -0.28, 0.8, 0), 0.6, 0.1, 0.28);
      k.cil(0x8a8a8f, V(THREE, 0.68, 0.31, 0), V(THREE, 0.5, 1.0, 0), 0.03, 0.03, 4);
      k.cil(0x1d1d1f, V(THREE, 0.5, 1.02, -0.36), V(THREE, 0.5, 1.02, 0.36), 0.025, 0.025, 4);
    },
  },
  carro: {
    nome: "Carro", alt: [1.45, 1.55],
    fazer(THREE, k, r, H) {
      const c = CORES_CARRO[Math.floor(r() * CORES_CARRO.length)];
      rodas(THREE, k, [[-1.35, -0.78], [-1.35, 0.78], [1.3, -0.78], [1.3, 0.78]], 0.31, 0.22);
      k.caixa(c, V(THREE, 0, 0.62, 0), 4.2, 0.62, 1.75);
      k.caixa(c, V(THREE, -0.25, 1.18, 0), 2.2, 0.55, 1.6);
      k.caixa(0x2b3a48, V(THREE, -0.25, 1.18, 0), 2.24, 0.42, 1.56);
    },
  },
  onibus: {
    nome: "Ônibus urbano", alt: [3.1, 3.3],
    fazer(THREE, k, r, H) {
      const c = [0xf1c40f, 0x2e86c1, 0x27ae60, 0xe74c3c][Math.floor(r() * 4)];
      rodas(THREE, k, [[-3.6, -1.05], [-3.6, 1.05], [3.8, -1.05], [3.8, 1.05]], 0.5, 0.3);
      k.caixa(c, V(THREE, 0, 1.75, 0), 12, 2.6, 2.5);
      k.caixa(0x22313f, V(THREE, 0, 2.3, 0), 11.6, 0.9, 2.54);
      k.caixa(0xf4f4f0, V(THREE, 0, 3.1, 0), 12, 0.12, 2.5);
    },
  },
  cegonha: {
    nome: "Caminhão-cegonha", alt: [4.3, 4.4],
    fazer(THREE, k, r) {
      // cavalo mecânico + carreta de dois andares com carros
      rodas(THREE, k, [[9.4, -1], [9.4, 1], [7.6, -1], [7.6, 1], [-6, -1], [-6, 1], [-7.4, -1], [-7.4, 1], [-8.8, -1], [-8.8, 1]], 0.5, 0.35);
      k.caixa(0xc0392b, V(THREE, 9.3, 1.9, 0), 2.4, 2.4, 2.5);
      k.caixa(0x22313f, V(THREE, 10.2, 2.4, 0), 0.6, 0.9, 2.4);
      k.caixa(0x5d6166, V(THREE, 7.6, 1.1, 0), 2.4, 0.4, 2.2);
      k.caixa(0x5d6166, V(THREE, -1.5, 1.05, 0), 15, 0.25, 2.5);
      k.caixa(0x5d6166, V(THREE, -1.5, 2.75, 0), 15, 0.18, 2.5);
      for (const x of [-8.5, -5, -1.5, 2, 5.5]) for (const z of [-1.2, 1.2]) k.caixa(0x5d6166, V(THREE, x, 2.0, z), 0.12, 1.9, 0.12);
      const mini = (x, y) => { const c = CORES_CARRO[Math.floor(r() * CORES_CARRO.length)]; k.caixa(c, V(THREE, x, y + 0.45, 0), 3.9, 0.55, 1.7); k.caixa(0x2b3a48, V(THREE, x - 0.2, y + 0.95, 0), 2.0, 0.45, 1.55); };
      for (const x of [-6.6, -2.5, 1.6]) mini(x, 1.2);
      for (const x of [-6.8, -2.7, 1.4, 5.3]) mini(x, 2.85);
    },
  },
  onca: {
    nome: "Onça-pintada", alt: [0.7, 0.8],
    fazer(THREE, k, r) {
      const c = 0xd9a03f;
      k.bolha(c, V(THREE, 0, 0.6, 0), 0.8, 0.27, 0.26, r, 1);
      k.bolha(c, V(THREE, 0.9, 0.72, 0), 0.2, 0.17, 0.17, r, 1);
      pernas(THREE, k, c, [[0.5, 0.13], [0.5, -0.13], [-0.5, 0.13], [-0.5, -0.13]], 0.5, 0.1);
      k.cil(c, V(THREE, -0.75, 0.62, 0), V(THREE, -1.4, 0.35, 0.15), 0.05, 0.04, 4);
      for (let i = 0; i < 14; i++) k.bolha(0x2a1d12, V(THREE, entre(r, -0.6, 0.6), entre(r, 0.6, 0.86), entre(r, -0.24, 0.24)), 0.06, 0.04, 0.06, r);
    },
  },
  capivara: {
    nome: "Capivara", alt: [0.55, 0.6],
    fazer(THREE, k, r) {
      const c = 0x8b6a45;
      k.bolha(c, V(THREE, 0, 0.42, 0), 0.55, 0.26, 0.26, r, 1);
      k.caixa(c, V(THREE, 0.55, 0.48, 0), 0.32, 0.24, 0.2);
      pernas(THREE, k, 0x6e5235, [[0.3, 0.12], [0.3, -0.12], [-0.3, 0.12], [-0.3, -0.12]], 0.22, 0.08);
    },
  },
  anta: {
    nome: "Anta", alt: [1.0, 1.1],
    fazer(THREE, k, r) {
      const c = 0x4a3f3a;
      k.bolha(c, V(THREE, 0, 0.75, 0), 0.95, 0.36, 0.34, r, 1);
      k.bolha(c, V(THREE, 0.95, 0.75, 0), 0.25, 0.2, 0.17, r, 1);
      k.cil(c, V(THREE, 1.15, 0.7, 0), V(THREE, 1.38, 0.55, 0), 0.06, 0.04, 5);
      pernas(THREE, k, c, [[0.55, 0.17], [0.55, -0.17], [-0.55, 0.17], [-0.55, -0.17]], 0.48, 0.13);
    },
  },
  tamandua: {
    nome: "Tamanduá-bandeira", alt: [0.75, 0.85],
    fazer(THREE, k, r) {
      const c = 0x6f6a62;
      k.bolha(c, V(THREE, 0, 0.55, 0), 0.55, 0.26, 0.2, r, 1);
      k.cone(c, V(THREE, 0.5, 0.58, 0), 0.1, 0.75, 6, RZ(THREE, -1.75));
      k.bolha(0x2a2622, V(THREE, -0.75, 0.6, 0), 0.5, 0.35, 0.08, r, 1);
      k.caixa(0x1e1b18, V(THREE, 0.15, 0.6, 0), 0.5, 0.1, 0.42, RZ(THREE, 0.7));
      pernas(THREE, k, 0x3b3731, [[0.3, 0.11], [0.3, -0.11], [-0.3, 0.11], [-0.3, -0.11]], 0.35, 0.08);
    },
  },
  tuiuiu: {
    nome: "Tuiuiú", alt: [1.3, 1.4],
    fazer(THREE, k, r) {
      k.bolha(0xf4f4f2, V(THREE, 0, 0.95, 0), 0.38, 0.24, 0.22, r, 1);
      k.cil(0x1a1a1a, V(THREE, 0.25, 1.05, 0), V(THREE, 0.32, 1.38, 0), 0.06, 0.05, 5);
      k.cil(0xc62828, V(THREE, 0.22, 1.0, 0), V(THREE, 0.26, 1.1, 0), 0.08, 0.07, 5);
      k.cone(0x1a1a1a, V(THREE, 0.34, 1.38, 0), 0.04, 0.32, 4, RZ(THREE, -1.9));
      for (const z of [-0.07, 0.07]) k.cil(0x1a1a1a, V(THREE, 0, 0, z), V(THREE, 0, 0.75, z), 0.015, 0.015, 3);
    },
  },
  ema: {
    nome: "Ema", alt: [1.4, 1.6],
    fazer(THREE, k, r) {
      const c = 0x8e8a80;
      k.bolha(c, V(THREE, 0, 0.95, 0), 0.42, 0.32, 0.28, r, 1);
      k.cil(c, V(THREE, 0.3, 1.05, 0), V(THREE, 0.42, 1.5, 0), 0.05, 0.04, 5);
      k.bolha(c, V(THREE, 0.45, 1.52, 0), 0.07, 0.05, 0.05, r);
      for (const z of [-0.08, 0.08]) k.cil(0x6a655c, V(THREE, 0, 0, z), V(THREE, 0, 0.7, z), 0.025, 0.03, 4);
    },
  },
  jacare: {
    nome: "Jacaré", alt: [0.3, 0.35],
    fazer(THREE, k, r) {
      const c = 0x4b5a32;
      k.bolha(c, V(THREE, 0, 0.16, 0), 0.75, 0.13, 0.22, r, 1);
      k.cone(c, V(THREE, 0.7, 0.14, 0), 0.12, 0.5, 4, RZ(THREE, -1.57));
      k.cone(c, V(THREE, -0.6, 0.12, 0), 0.13, 0.9, 4, RZ(THREE, 1.57));
      pernas(THREE, k, c, [[0.35, 0.25], [0.35, -0.25], [-0.3, 0.25], [-0.3, -0.25]], 0.1, 0.09);
    },
  },
});
void RX;

// ---------- campos úmidos ----------
Object.assign(ESPECIES, {
  // murundu: morrote de terra (1–2 m de altura, 5–12 m de diâmetro) no campo úmido, coberto de capim,
  // com arbustos e às vezes uma arvoreta no topo, onde o solo não encharca
  murundu: {
    nome: "Murundu", alt: [1, 1.9],
    fazer(THREE, k, r, H) {
      const R = H * entre(r, 2.0, 2.6), Rz = R * entre(r, 0.85, 1.1);
      k.bolha(0x7a6342, V(THREE, 0, 0, 0), R, H, Rz, r, 1);
      k.bolha(0x86a24a, V(THREE, 0, H * 0.5, 0), R * 0.86, H * 0.58, Rz * 0.86, r, 1);
      const n = 2 + Math.floor(r() * 3);
      for (let i = 0; i < n; i++) k.bolha(i % 2 ? 0x5f7d34 : 0x6f8a3a, V(THREE, entre(r, -R * 0.35, R * 0.35), H + 0.35, entre(r, -Rz * 0.35, Rz * 0.35)), entre(r, 0.6, 1.1), entre(r, 0.5, 0.8), entre(r, 0.6, 1.1), r);
      if (r() < 0.5) { const x = entre(r, -R * 0.2, R * 0.2), z = entre(r, -Rz * 0.2, Rz * 0.2), t = V(THREE, x + entre(r, -0.4, 0.4), H + entre(r, 2, 3.2), z);
        k.cil(0x5e4330, V(THREE, x, H * 0.85, z), t, 0.09, 0.05, 5); k.bolha(0x6f8a3a, t, 1.2, 0.6, 1.2, r); }
      if (r() < 0.35) k.bolha(0xa5633b, V(THREE, entre(r, -R * 0.3, R * 0.3), H + 0.3, entre(r, -Rz * 0.3, Rz * 0.3)), 0.35, 0.6, 0.35, r, 1); // cupinzeiro
    },
  },
  // sempre-viva (Paepalanthus, Eriocaulaceae): roseta rente ao chão e hastes finas com capítulos brancos
  sempreviva: {
    nome: "Sempre-viva (Paepalanthus)", alt: [0.3, 0.6],
    fazer(THREE, k, r, H) {
      k.cone(0x5f8a45, V(THREE, 0, 0, 0), 0.13, 0.08, 7);
      const n = 8 + Math.floor(r() * 8);
      for (let i = 0; i < n; i++) {
        const a = r() * 6.28, inc = entre(r, 0, 0.35), h = H * entre(r, 0.75, 1);
        const fim = V(THREE, Math.cos(a) * Math.sin(inc) * h, h * Math.cos(inc), Math.sin(a) * Math.sin(inc) * h);
        k.cil(0xcfc7a0, V(THREE, 0, 0.04, 0), fim, 0.008, 0.006, 3);
        k.bolha(0xf7f4ea, fim, 0.035, 0.03, 0.035, r);
      }
    },
  },
});

function frondes(THREE, k, r, topo, n, comp, cor, queda) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 6.28 + r() * 0.4, q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -a, entre(r, -queda, -0.2), "YXZ"));
    k.placa(cor, [[0, -0.05], [comp, -0.5], [comp * 0.95, -0.35], [0, 0.08]], 0.04, topo, q);
  }
}

// ---------- moldes e instâncias ----------
const MAT = new Map();
function material(THREE, cor) {
  if (!MAT.has(cor)) MAT.set(cor, new THREE.MeshStandardMaterial({ color: cor, roughness: 0.92, metalness: 0, flatShading: true }));
  return MAT.get(cor);
}

// n variantes da espécie; cada uma com sua altura (dentro de alt) e seus galhos
export function moldes(THREE, id, n = 3, semente = 1, opcoes) {
  const esp = ESPECIES[id], r = rng(semente * 7919 + id.length * 131), out = [];
  for (let i = 0; i < n; i++) {
    const k = Kit(THREE), H = entre(r, esp.alt[0], esp.alt[1]);
    esp.fazer(THREE, k, r, H, opcoes);
    out.push({ partes: k.fundir().map((p) => ({ geo: p.geo, mat: material(THREE, p.cor) })), H });
  }
  return { id, nome: esp.nome, variantes: out };
}

// posicoes = [{x, z, rot, esc}]; distribui entre as variantes; devolve um Group
export function instanciar(THREE, molde, posicoes, sombra = true) {
  const g = new THREE.Group(), nv = molde.variantes.length, d = new THREE.Object3D();
  molde.variantes.forEach((v, iv) => {
    const ps = posicoes.filter((_, i) => i % nv === iv);
    if (!ps.length) return;
    for (const parte of v.partes) {
      const im = new THREE.InstancedMesh(parte.geo, parte.mat, ps.length);
      ps.forEach((p, i) => { d.position.set(p.x, p.y || 0, p.z); d.rotation.set(0, p.rot || 0, 0); const e = p.esc || 1; d.scale.set(e, e, e); d.updateMatrix(); im.setMatrixAt(i, d.matrix); });
      im.castShadow = sombra; im.receiveShadow = true;
      im.computeBoundingSphere();
      g.add(im);
    }
  });
  return g;
}
