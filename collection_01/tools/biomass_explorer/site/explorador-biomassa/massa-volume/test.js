"use strict";
// node massa-volume/test.js
const assert = require("node:assert/strict");
const M = require("./app.js");
const perto = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} ≠ ${b}`);

// cadeia de conversões: 47 t C em 1 ha
let r = M.calcular(47, 1);
perto(r.C, 47); perto(r.B, 100); perto(r.Vm, 100 / 0.6); perto(r.CO2, 47 * 44 / 12);
perto(r.Vg, 47 / 2.26); perto(r.ladoMadeira, Math.cbrt(100 / 0.6));
perto(r.hCO2, (47 * 44 / 12 * 1000) / 1.8 / 1e4);   // ≈ 9,57 m
perto(r.litros, (47 * 44 / 12 * 1000) / 2.27);
// a altura da camada de CO₂ não depende da área (só da densidade)
perto(M.calcular(47, 100).hCO2, r.hCO2);
// parâmetros
perto(M.calcular(50, 1, { fc: 0.5, rhoMadeira: 0.5 }).Vm, 200);
assert.equal(M.calcular(-3, 1).C, 0);
assert.equal(M.calcular(0, 1).ladoMadeira, 0);

// equivalência: 100 t = 222,2 vacas de 450 kg; ocupação 222,2 × 1,76 m² / 10.000 m²
const e = M.equivalencia(100, M.OBJETOS.vaca, M.AREAS.ha);
perto(e.n, 100000 / 450); perto(e.ocupacao, (100000 / 450) * 2.2 * 0.8 / 1e4); assert.equal(e.camadas, 1);
assert.ok(M.equivalencia(1e6, M.OBJETOS.cegonha, M.AREAS.pixel).camadas > 1);

// passo dos ícones
assert.equal(M.passoIcone(50), 1); assert.equal(M.passoIcone(400), 1); assert.equal(M.passoIcone(401), 2);
assert.equal(M.passoIcone(1900), 5); assert.equal(M.passoIcone(58000), 200);
assert.ok(58000 / M.passoIcone(58000) <= 400);

// áreas
perto(M.areaHa(M.AREAS.campo), 0.714); perto(M.areaHa(M.AREAS.pixel), 0.09); perto(M.areaHa(M.AREAS.km2), 100);

// densidade a partir de linhas no formato do dados.json
const D = { fontes: ["esa", "agricultura"], unidade: { esa: "AGB", agricultura: "C" }, anos: { esa: [2020], agricultura: [2020] },
  biomas: ["Amazônia", "Cerrado"], meta: { agb_para_carbono: 0.47 },
  linhas: [[0, 2020, 0, 0, 3, 110, 100, 26000, null, null], [0, 2020, 1, 0, 3, 110, 100, 26000, null, null], [0, 2019, 0, 0, 3, 1, 1, 9e9], [1, 2020, 0, 1, 39, 10, 10, 47]] };
const am = M.LUGARES.find((l) => l.id === "amazonia");
perto(M.densidadeLugar(D, am, "esa", 2020).dens, (52000 * 0.47) / 200);
assert.equal(M.escolherFonte(D, am).integrado, false);
perto(M.densidadeLugar(D, M.LUGARES.find((l) => l.id === "soja"), "agricultura", 2020).dens, 4.7);
assert.equal(M.totalBrasil(D), null);
// com integrado no dados.json, ele é preferido (bandas já em t C/ha → unidade C)
const D2 = { ...D, fontes: [...D.fontes, "integrado_alfa_v0_1"], unidade: { ...D.unidade, integrado_alfa_v0_1: "C" }, anos: { ...D.anos, integrado_alfa_v0_1: [2024, 2025] },
  linhas: [...D.linhas, [2, 2025, 0, 0, 3, 100, 100, 9000], [2, 2025, 0, 1, 4, 100, 100, 1000], [2, 2024, 0, 0, 3, 100, 100, 1]] };
const x = M.escolherFonte(D2, am); assert.equal(x.integrado, true); assert.equal(x.ano, 2025); perto(x.dens, 90);
perto(M.totalBrasil(D2).tC, 10000);

// desafio: uma certa e duas erradas por fator 10
const ops = M.opcoesDesafio(58, () => 0.3);
assert.equal(ops.length, 3); assert.equal(ops.filter((o) => o.certo).length, 1);
assert.deepEqual(ops.map((o) => o.v).sort((a, b) => a - b), [5.8, 58, 580]);

// formatação
assert.equal(M.massa(0.5), "500 kg"); assert.equal(M.volume(0.25), "250 L"); assert.equal(M.comprimento(0.1), "10 cm");
assert.equal(M.num(123.4), "123");

// os valores de reserva dos lugares batem com o dados.json real (30 m, 2020), se ele existir
try {
  const real = require("../dados.json");
  for (const l of M.LUGARES) { const d = M.densidadeLugar(real, l, l.fonte, 2020); assert.ok(d, l.id); assert.ok(Math.abs(d.dens - l.dens) < 0.06, `${l.id}: ${d.dens} × ${l.dens}`); }
} catch (err) { if (err.code !== "MODULE_NOT_FOUND") throw err; }
// ---------- área em volta (area.js) ----------
const AR = require("./area.js");
// cor → classe pela cor mais próxima; cor longe demais de todas → null
const kc = AR.classificador([{ v: 3, cor: "#1f8d49" }, { v: 15, cor: "#edde8e" }], 60);
assert.equal(kc(31, 140, 73), 3); assert.equal(kc(36, 145, 70), 3); assert.equal(kc(237, 222, 141), 15); assert.equal(kc(0, 0, 255), null);
// borda: grade 5 × 1, pastagem à esquerda, floresta à direita, células de 10 m
const cls = [15, 3, 3, 3, 3], DB = AR.distanciaBorda(cls, 5, 1, 10);
assert.deepEqual(Array.from(DB), [0, 10, 20, 30, 40]);
// sem uso humano: distância infinita
assert.equal(AR.distanciaBorda([3, 3], 2, 1, 10)[0], Infinity);
// diagonal vale √2 × célula
perto(AR.distanciaBorda([15, 3, 3, 3], 2, 2, 10)[3], 10 * Math.SQRT2);
// resumo: composição, carbono total (meio da faixa × área) e frações de borda
const R = AR.resumir({ cls, cmid: [0.375, 37.5, 37.5, 37.5, null], borda: Array.from(DB), cel: 10 });
perto(R.areaHa, 0.05); assert.equal(R.composicao[0].v, 3); perto(R.composicao[0].frac, 0.8);
perto(R.tC, (0.375 + 3 * 37.5) * 0.01); perto(R.densMedia, (0.375 + 3 * 37.5) / 4);
perto(R.borda.ate30, 0.75); perto(R.borda.ate100, 1);
assert.equal(AR.MEIO_FAIXA.length, 13);

console.log("ok: massa-volume");
