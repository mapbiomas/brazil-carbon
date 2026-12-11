// Outros módulos no mesmo mockup: Cobertura e Agricultura ganham a opção de ligar o carbono (pílulas Área · Carbono total · t C/ha).
// O carbono vem desligado; o módulo Carbono continua sendo o tema próprio da página (mockup.js).
(() => {
const D = window.DADOS, ANOS = D.anos;
const $ = (id) => document.getElementById(id);
const nf = (x, d = 0) => x.toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d});
const AG = [['Soja', '#f5b3c8'], ['Cana', '#db7093'], ['Arroz', '#c71585'], ['Algodão', '#ff69b4'], ['Outras lavouras temporárias', '#f54ca9'],
            ['Café', '#d68fe2'], ['Citrus', '#9932cc'], ['Dendê', '#9065d0'], ['Outras lavouras perenes', '#e6ccff']];
// carbono: regra única do explorador (i18n.js): Gt C a partir de 0,1 Gt, milhões de t C a partir de 1 milhão, abaixo t C
const fmtT = (x) => MBI18N.fmtC(x);
const curT = (x) => MBI18N.fmtC(x, {casasGt: 1});
const fmtCO2 = (x) => MBI18N.fmtC(x, {gas: 'CO₂e'});
// linha = [carbono (t C), área com dado (ha), área da classe (ha), chuva (m³) ou null, área com COS (ha) ou null, COS (t) ou null, emissão por fogo (t CO2e) ou null, área queimada (ha) ou null]
const M = {
  area: {nome: 'Área', cor: 'var(--area-m)', v: (r) => r[2], fmt: (x) => x >= 1e6 ? nf(x / 1e6, 1) + ' Mha' : nf(x / 1e3, 0) + ' mil ha', curto: (x) => x >= 1e6 ? nf(x / 1e6, 0) + ' Mha' : nf(x / 1e3, 0) + ' mil', soma: true},
  carb: {nome: 'Carbono total', cor: 'var(--carb-m)', v: (r) => r[0], fmt: fmtT, curto: curT, soma: true},
  dens: {nome: 't C/ha', cor: 'var(--dens-m)', v: (r) => r[1] > 0 ? r[0] / r[1] : 0, fmt: (x) => nf(x, 1) + ' t C/ha', curto: (x) => nf(x, 0), soma: false},
  chuva: {nome: 'Chuva total', cor: 'var(--rain-m)', v: (r) => r[3] || 0, fmt: (x) => nf(x / 1e9, 0) + ' km³', curto: (x) => nf(x / 1e9, 0), soma: true, req: 'chuva'},
  ef: {nome: 'EF', rot: 'emissão por fogo', dica: 'Emissões por fogo, total (t CO₂e = CO₂ + CH₄ + N₂O)', cor: 'var(--fogo-m)', v: (r) => r[6] || 0,
    fmt: fmtCO2, curto: fmtCO2, soma: true, req: 'fogo'},
  efha: {nome: 'EF/ha', rot: 'emissão por ha da classe', dica: 'Emissões por fogo ÷ área da classe (t CO₂e/ha de território)', cor: 'var(--fogo-m)', v: (r) => r[2] > 0 && r[6] != null ? r[6] / r[2] : 0,
    fmt: (x) => nf(x, 2) + ' t CO₂e/ha', curto: (x) => nf(x, 1), soma: false, req: 'fogo'},
  aq: {nome: 'AQ', rot: 'área queimada', dica: 'Área queimada no ano (ha)', cor: 'var(--fogo-m)', v: (r) => r[7] || 0,
    fmt: (x) => x >= 1e6 ? nf(x / 1e6, 1) + ' Mha' : nf(x / 1e3, 0) + ' mil ha', curto: (x) => nf(x / 1e6, 1), soma: true, req: 'fogo'},
  cos: {nome: 'COS total', rot: 'COS total', dica: 'Carbono orgânico do solo, 0–30 cm (MapBiomas Solo Col. 3)', cor: 'var(--solo-m)', v: (r) => r[5] || 0, fmt: fmtT, curto: curT, soma: true, req: 'solo'},
  cosha: {nome: 'COS t C/ha', rot: 'COS', dica: 'Σ COS ÷ Σ área (média ponderada pela área)', cor: 'var(--solo-m)', v: (r) => r[4] > 0 ? r[5] / r[4] : 0, fmt: (x) => nf(x, 1) + ' t C/ha', curto: (x) => nf(x, 0), soma: false, req: 'solo'},
  lamina: {nome: 'mm', rot: 'chuva', dica: 'lâmina média: Σ volume ÷ Σ área', cor: 'var(--rain-m)', v: (r) => r[2] > 0 && r[3] != null ? r[3] / (r[2] * 10) : 0, fmt: (x) => nf(x, 0) + ' mm', curto: (x) => nf(x, 0), soma: false, req: 'chuva'},
};
// temas que oferecem métricas para cruzar com o uso e cobertura; total = Σ valor × área; densidade ou média = Σ ÷ Σ área
const TEMAS = [
  {id: 'carbono', ic: '◉', nome: 'Carbono', m: ['carb', 'dens']},
  {id: 'fogo', ic: '♨', nome: 'Fogo', m: ['ef', 'efha', 'aq'], fut: [['FF', 'Frequência do fogo (média ponderada pela área)'],
    ['TSF', 'Tempo desde o último fogo (média ponderada pela área)'], ['IRF', 'Intervalo de retorno do fogo (média ponderada pela área)'], ['DF', 'Dias com fumaça (média ponderada pela área)']]},
  {id: 'atm', ic: '☁', nome: 'Atmosfera', m: ['chuva', 'lamina']},
  {id: 'solo', ic: '▤', nome: 'Solo', m: ['cos', 'cosha'], fut: [['Silte', 'Silte (%, média ponderada pela área) · a Col. 3 tem por território, ainda não por classe'], ['Argila', 'Argila (%, média ponderada pela área) · a Col. 3 tem por território, ainda não por classe'], ['Areia', 'Areia (%, média ponderada pela área) · a Col. 3 tem por território, ainda não por classe']]},
];
let tema = 'carbono';
const TM = () => TEMAS.find((x) => x.id === tema);
const ordem = () => ['area', ...(TM().m || [])];
const MOD = {};
let atual = null, grpSel = null, painel = new Set(['area']);   // carbono desligado por padrão
const cards = {mDonut: null, mSerie: null, mRank: null};

let SOLO = null, FOGO = null;
fetch('fogo_emissoes.json?v=13').then((r) => r.json()).then((j) => { FOGO = j; if (atual) desenhar(); }).catch(() => {});
fetch('solo_cos.json?v=13').then((r) => r.json()).then((j) => { SOLO = j; if (atual) desenhar(); }).catch(() => {});
MOD.cobertura = {nome: 'Cobertura', tit: 'Cobertura por classe', stit: 'Série temporal por classe', grupos: D.grupos,
  linhas: (t, i) => D.serie[t][i].map((r, g) => { const so = SOLO && SOLO.serie[t] && SOLO.serie[t][i]; const fo = FOGO && FOGO.cobertura[t] && FOGO.cobertura[t][i];
    return [r[0], r[1], r[2], r[3], so ? so[g][0] : null, so ? so[g][1] : null, fo ? fo[g][0] : null, fo ? fo[g][1] : null]; }),
  terr: (t) => !!D.serie[t], tem: {chuva: true, solo: true, fogo: true},
  fonte: 'área da classe (Col. 11, 30 m); carbono da pré-integração alfa v0_2_pre, 30 m.'};
fetch('agricultura_v0_2_pre.json?v=13').then((r) => r.json()).then((a) => {
  const ia = ANOS.map((x) => a.anos.indexOf(x));
  MOD.agricultura = {nome: 'Agricultura', tit: 'Uso agrícola por cultura', stit: 'Série temporal por cultura',
    grupos: a.classes.map((c, i) => ({id: 'c' + c, nome: AG[i][0], cor: AG[i][1]})),
    linhas: (t, i) => (a.serie[t] ? a.serie[t][ia[i]] : a.classes.map(() => [0, 0, 0])).map((r, g) => { const fo = FOGO && FOGO.agricultura[t] && FOGO.agricultura[t][i]; return [r[0], r[1], r[2], null, null, null, fo ? fo[g][0] : null, fo ? fo[g][1] : null]; }), terr: (t) => !!a.serie[t], tem: {fogo: true},
    aviso: 'As lavouras ainda recebem fatores fixos de carbono (temporárias 4,7 t C/ha, cana 9,9, perenes 30). Com o carbono ligado, o t C/ha de cada cultura fica quase constante e o total acompanha a área.',
    fonte: 'área das culturas (Col. 11, 30 m); carbono da pré-integração alfa v0_2_pre (entrega do GT agricultura), 30 m.'};
}).catch(() => {});

const css = `
.mod{--area-m:#a3abaf;--carb-m:#4f7f31;--dens-m:#b7791f;--rain-m:#2f6fa8;--solo-m:#8a5a2b;--fogo-m:#c2410c;--pil:#eef2ef;--pil-on:#3d7888;--lin:#e3e8e9;--fg2:#5d6b64;--fg3:#8a968f}
.mod h2{font-size:15px;margin:0}.mod .sub{color:var(--muted,#6f777b);font-size:12px;margin:2px 0 8px}
.mod .barra{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:6px 0}
.mod .barra>span{font-size:11px;color:var(--fg3);text-transform:uppercase;letter-spacing:.06em}
.mod .pilulas{display:inline-flex;gap:4px;flex-wrap:wrap}
.mod .pil{font:700 11px inherit;font-family:inherit;border:1px solid transparent;background:var(--pil);color:var(--fg2);border-radius:12px;padding:3px 9px;cursor:pointer;display:inline-flex;align-items:center;gap:5px}
.mod .pil::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c)}
.mod .pil[aria-pressed="true"]{background:var(--pil-on);color:#fff}.mod .pil[aria-pressed="true"]::before{background:#fff}
.mod .pil.peq{font-size:10px;padding:2px 7px}
.mod .pil:disabled{opacity:.45;cursor:help}
.mod .temas{display:flex;gap:4px;flex-wrap:wrap}
.mod .tm{font:700 11px inherit;font-family:inherit;border:1px solid var(--lin);background:#fff;color:var(--fg2);border-radius:14px;padding:3px 10px;cursor:pointer}
.mod .tm[aria-pressed="true"]{border-color:var(--pil-on);color:var(--pil-on);background:#eef5f7}
.mod .tm small{font-weight:500;color:var(--fg3);margin-left:3px}
.mod .dica{font-size:11px;color:var(--fg3);margin:2px 0 8px}
.mod .aviso{font-size:11px;color:var(--fg2);border:1px dashed var(--lin);border-radius:6px;padding:7px 9px;margin:0 0 10px}
.mod .card{border:1px solid var(--lin);border-radius:8px;padding:10px 12px;margin-bottom:10px;background:#fff}
.mod .card-topo{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;flex-wrap:wrap}
.mod h3{font-size:13px;margin:0}.mod h3 small{display:block;font-weight:400;color:var(--fg2);font-size:11px;margin-top:2px}
.mod svg{display:block;max-width:100%;height:auto}.mod svg text{fill:var(--fg2);font:10px inherit;font-family:inherit}
.mod .lg{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:5px 10px;margin-top:6px}
.mod .lg div{display:grid;grid-template-columns:10px 1fr;gap:6px;cursor:pointer;border-radius:4px;padding:2px}
.mod .lg div.sel{background:#eef5f0}.mod .lg i{width:10px;height:10px;border-radius:50%;margin-top:2px}
.mod .lg b{font-size:11px;display:block}.mod .lg em{font-style:normal;color:var(--fg3);font-size:10.5px;display:block}
.mod .rank{display:grid;gap:6px}.mod .rank .nome{font-size:11px;font-weight:700;color:var(--fg2)}
.mod .rank .bar{display:grid;grid-template-columns:minmax(0,1fr) 110px;align-items:center;gap:8px}
.mod .rank .bar div{height:9px;border-radius:2px;min-width:2px}.mod .rank .bar span{font-size:11px;text-align:right}
.mod .rodape{color:var(--fg3);font-size:10.5px;line-height:1.45}
.tema.mod-t{cursor:pointer}.tema.mod-t .tema-h small{margin-left:4px;font-weight:500;color:#8a968f;font-size:10px}`;
document.head.insertAdjacentHTML('beforeend', `<style>${css}</style>`);

const mod = () => MOD[atual];
const ativos = (id) => cards[id] || painel;
const disp = (k) => !M[k].req || (mod().tem || {})[M[k].req];
const ordenar = (s) => { const o = ordem().filter((k) => s.has(k) && disp(k)); return o.length ? o : ['area']; };
const T = () => $('selTerr').value;
const yi = () => Math.max(0, ANOS.indexOf(+$('ano').value));
const linhas = (t, i) => mod().linhas(t, i);
const tot = (t, i) => linhas(t, i).reduce((a, r) => a.map((x, j) => r[j] == null ? x : (x || 0) + r[j]), [0, 0, 0, null, null, null, null, null]);
const curto = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;

function pilulas(el, ativo, aoMudar, peq) {
  el.innerHTML = '';
  ordem().forEach((k) => {
    const b = document.createElement('button'); b.className = 'pil' + (peq ? ' peq' : ''); b.type = 'button';
    b.style.setProperty('--c', M[k].cor); b.textContent = M[k].nome; b.setAttribute('aria-pressed', ativo.has(k) && !!disp(k));
    if (M[k].dica) b.title = M[k].dica;
    if (!disp(k)) { b.disabled = true; b.title = 'Sem este dado no módulo ' + mod().nome + ' no mockup.'; }
    else b.onclick = () => { const s = new Set(ativo); s.has(k) ? s.delete(k) : s.add(k); if (s.size) aoMudar(s); };
    el.appendChild(b);
  });
  (TM().fut || []).forEach(([sg, nome]) => {   // proposta: métricas que o tema ofereceria (dado ainda não carregado no mockup)
    const b = document.createElement('button'); b.className = 'pil' + (peq ? ' peq' : ''); b.type = 'button'; b.disabled = true;
    b.style.setProperty('--c', '#c9a227'); b.textContent = sg; b.title = nome + ' · proposta, dado ainda não carregado no mockup'; el.appendChild(b);
  });
}
function arco(cx, cy, r0, r1, a0, a1) {
  const p = (r, a) => [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  const g = a1 - a0 > Math.PI ? 1 : 0, [x0, y0] = p(r1, a0), [x1, y1] = p(r1, a1), [x2, y2] = p(r0, a1), [x3, y3] = p(r0, a0);
  return `M${x0},${y0}A${r1},${r1} 0 ${g} 1 ${x1},${y1}L${x2},${y2}A${r0},${r0} 0 ${g} 0 ${x3},${y3}Z`;
}
function donut() {
  const G = mod().grupos, s = ordenar(ativos('mDonut')), r = linhas(T(), yi()), tt = tot(T(), yi());
  $('mdTit').textContent = mod().tit; $('mdSub').textContent = ANOS[yi()] + ' · ' + s.map((k) => M[k].nome).join(' + ');
  let svg = '';
  const aneis = s.filter((k) => M[k].soma);
  if (aneis.length) {
    let b = '';
    aneis.forEach((k, j) => {
      const vals = r.map(M[k].v), soma = vals.reduce((a, x) => a + x, 0) || 1, r1 = 100 - j * 30, r0 = r1 - 25; let a = 0;
      vals.forEach((v, gi) => { const e = a + 2 * Math.PI * v / soma;
        if (v > 0) b += `<path d="${arco(110, 105, r0, r1, a, Math.max(a + 0.002, e - 0.004))}" fill="${G[gi].cor}" opacity="${G[gi].id === grpSel ? 1 : 0.8}"><title>${G[gi].nome}: ${M[k].fmt(v)}</title></path>`;
        a = e; });
      b += `<circle cx="238" cy="${40 + j * 22}" r="5" fill="${M[k].cor}"/><text x="248" y="${44 + j * 22}">${['anel externo', 'anel interno'][j]}: ${M[k].nome}</text>`;
    });
    svg += `<svg viewBox="0 0 400 210" role="img" aria-label="Rosca por classe">${b}</svg>`;
  }
  s.filter((k) => !M[k].soma).forEach((k) => {
    const dv = r.map(M[k].v), mx = Math.max(...dv, 1), h = 22 * G.length + 30;
    let b = `<text x="0" y="12" font-weight="700">${M[k].nome} por classe</text>`;
    G.forEach((g, gi) => { const y = 24 + gi * 22, l = 200 * dv[gi] / mx;
      b += `<text x="0" y="${y + 11}">${curto(g.nome, 24)}</text><rect x="150" y="${y + 2}" width="${Math.max(1, l)}" height="12" rx="2" fill="${g.cor}"/><text x="${156 + l}" y="${y + 11}">${M[k].fmt(dv[gi])}</text>`; });
    svg += `<svg viewBox="0 0 400 ${h}" role="img" aria-label="${M[k].nome} por classe">${b}</svg>`;
  });
  $('mdGraf').innerHTML = svg;
  $('mdLeg').innerHTML = G.map((g, gi) => {
    const p = s.map((k) => { const v = M[k].v(r[gi]), base = k === 'area' ? tt[2] : k === 'carb' ? tt[0] : k === 'chuva' ? tt[3] : k === 'cos' ? tt[5] : k === 'ef' ? tt[6] : k === 'aq' ? tt[7] : 0;
      return `<em>${M[k].fmt(v)}${base ? ' (' + nf(100 * v / base, 1) + '%)' : ''}</em>`; }).join('');
    return `<div class="${g.id === grpSel ? 'sel' : ''}" data-g="${g.id}" title="Usar no ranking e na série"><i style="background:${g.cor}"></i><span><b>${g.nome}</b>${p}</span></div>`;
  }).join('');
  $('mdLeg').querySelectorAll('div').forEach((d) => d.onclick = () => { grpSel = d.dataset.g; desenhar(); });
}
function serie() {
  const G = mod().grupos, s = ordenar(ativos('mSerie')), gi = Math.max(0, G.findIndex((g) => g.id === grpSel)), t = T(), y = yi();
  $('msTit').textContent = mod().stit; $('msSub').textContent = ANOS.length + ' anos: ' + ANOS[0] + '–' + ANOS.at(-1);
  const W = 400, H = 120, L = 48, R = 8, top = 8, bw = (W - L - R) / ANOS.length;
  let out = '';
  s.forEach((k) => {
    const m = M[k]; let b = `<text x="0" y="10" font-weight="700">${m.nome}</text>`;
    if (m.soma) {
      const tots = ANOS.map((_, i) => linhas(t, i).reduce((a, x) => a + m.v(x), 0)), mx = Math.max(...tots) || 1;
      [0, .5, 1].forEach((f) => { const yy = top + 12 + (H - 30) * (1 - f); b += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="#e3e8e9"/><text x="${L - 4}" y="${yy + 3}" text-anchor="end">${m.curto(mx * f)}</text>`; });
      ANOS.forEach((a, i) => { let yy = top + 12 + (H - 30);
        linhas(t, i).forEach((x, g) => { const h = (H - 30) * m.v(x) / mx; yy -= h;
          b += `<rect x="${L + i * bw + 2}" y="${yy}" width="${bw - 4}" height="${Math.max(0, h)}" fill="${G[g].cor}" opacity="${i === y ? 1 : .72}"><title>${a} · ${G[g].nome}: ${m.fmt(m.v(x))}</title></rect>`; }); });
    } else {
      const v = ANOS.map((_, i) => m.v(tot(t, i))), vg = ANOS.map((_, i) => m.v(linhas(t, i)[gi]));
      const mx = Math.max(...v, ...vg, 1) * 1.1, Y = (x) => top + 12 + (H - 30) * (1 - x / mx), X = (i) => L + i * bw + bw / 2;
      [0, .5, 1].forEach((f) => { const yy = Y(mx * f); b += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="#e3e8e9"/><text x="${L - 4}" y="${yy + 3}" text-anchor="end">${nf(mx * f, 0)}</text>`; });
      const pl = (arr) => arr.map((x, i) => `${X(i)},${Y(x)}`).join(' ');
      b += `<polyline points="${pl(v)}" fill="none" stroke="${m.cor}" stroke-width="2"/><polyline points="${pl(vg)}" fill="none" stroke="${G[gi].cor}" stroke-width="2" stroke-dasharray="4 3"/>`;
      b += `<text x="${W - R}" y="10" text-anchor="end">— território · - - ${curto(G[gi].nome, 20)}</text>`;
    }
    ANOS.forEach((a, i) => { if (i % 2 === 0 || i === ANOS.length - 1) b += `<text x="${L + i * bw + bw / 2}" y="${H + 2}" text-anchor="middle">${a}</text>`; });
    out += `<svg viewBox="0 0 ${W} ${H + 6}" role="img" aria-label="Série de ${m.nome}">${b}</svg>`;
  });
  $('msGraf').innerHTML = out;
}
function ranking() {
  const G = mod().grupos, s = ordenar(ativos('mRank')), gi = Math.max(0, G.findIndex((g) => g.id === grpSel)), y = yi();
  $('mrSub').textContent = G[gi].nome + ' · ' + ANOS[y];
  const bio = D.territorios.filter((t) => t.tipo === 'Bioma' && mod().terr(t.id)), chave = s[0];
  const L = bio.map((t) => ({t, r: linhas(t.id, y)[gi]})).filter((x) => x.r[2] > 0).sort((a, b) => M[chave].v(b.r) - M[chave].v(a.r));
  const mx = Object.fromEntries(s.map((k) => [k, Math.max(...L.map((x) => M[k].v(x.r)), 1e-9)]));
  const cor = (k) => k === 'area' ? 'var(--area-m)' : M[k].soma ? G[gi].cor : M[k].cor;
  $('mrLista').innerHTML = (L.length ? L.map((x, i) => `<div><span class="nome">${i + 1}º ${x.t.nome}</span>` +
    s.map((k) => `<div class="bar"><div style="width:${100 * M[k].v(x.r) / mx[k]}%;background:${cor(k)}"></div><span>${M[k].fmt(M[k].v(x.r))}</span></div>`).join('') + '</div>').join('')
    : '<span class="dica">Sem área desta classe nos biomas neste ano.</span>') + `<span class="dica">Ordenado por ${M[chave].nome}. Clique numa classe da legenda para trocar.</span>`;
}
function desenhar() {
  if (!atual || !mod()) return;
  ['tC', 'tA'].forEach((id) => $(id).classList.remove('ativo'));
  if (!mod().terr(T())) { $('pMod').querySelector('.sub').textContent = 'Este módulo não tem dado para o território escolhido.'; return; }
  const tnome = $('selTerr').options[$('selTerr').selectedIndex].text, tt = tot(T(), yi()), lig = ordenar(painel).filter((k) => k !== 'area'), comC = lig.length > 0;
  $('mNome').textContent = mod().nome;
  $('crumb').textContent = `${tnome === 'Brasil' ? 'Brasil' : 'Brasil › ' + tnome} · ${mod().nome}` + (comC ? ` + ${TM().nome.toLowerCase()} ligado` : '');
  $('mSub').textContent = `${tnome} · ${ANOS[yi()]} · área ${nf(tt[2] / 1e6, 1)} Mha` + lig.map((k) => M[k].req === 'solo' && tt[5] == null ? ` · COS sem dado em ${ANOS[yi()]} (a Col. 3 vai até 2024)` : M[k].req === 'fogo' && tt[6] == null ? ` · emissões sem dado em ${ANOS[yi()]} (o monitor começa em 2019)` : ` · ${M[k].rot || M[k].nome.toLowerCase()} ${M[k].fmt(M[k].v(tt))}`).filter((x, i, arr) => arr.indexOf(x) === i).join('');
  $('mAviso').textContent = mod().aviso || ''; $('mAviso').style.display = mod().aviso && comC && tema === 'carbono' ? '' : 'none';
  $('mRod').textContent = 'Área = área da classe. Total = Σ (valor do pixel × área do pixel) na classe (Σq). Densidade ou média = Σq ÷ Σ área; para variáveis de estado (frequência do fogo, tempo desde o último fogo, dias com fumaça, % de argila) é a média ponderada pela área. Carbono: ' + mod().fonte + ' Chuva: ERA5-Land, média de cada classe × área da classe. COS: MapBiomas Solo Col. 3 beta (0–30 cm, cobertura Col. 10, até 2024; em 2025 fica vazio). Fogo: Monitor de emissões por fogo (IPAM, MapBiomas Fogo), 2019–2025 (EF = CO₂e total; EF/ha = EF ÷ área da classe; AQ = área queimada). FF, TSF, IRF e DF ainda são proposta. Silte, argila e areia: a Col. 3 tem os teores por território, ainda não por classe de cobertura.';
  $('mTemas').innerHTML = TEMAS.map((x) => `<button type="button" class="tm" data-t="${x.id}" aria-pressed="${x.id === tema}" title="${!x.m ? 'Proposta: as métricas deste tema aparecem desligadas porque o dado ainda não está no mockup' : 'Métricas que o tema ' + x.nome + ' oferece para cruzar com o uso e cobertura'}">${x.ic} ${x.nome}${!x.m ? '<small>proposta</small>' : ''}</button>`).join('');
  $('mTemas').querySelectorAll('.tm').forEach((b) => b.onclick = () => { tema = b.dataset.t; painel = new Set(['area']); for (const c in cards) cards[c] = null; desenhar(); });
  pilulas($('mPil'), painel, (s) => { painel = s; for (const k in cards) cards[k] = null; desenhar(); });
  for (const id in cards) pilulas(document.querySelector('#' + id + ' .pilulas'), ativos(id), (s) => { cards[id] = s; desenhar(); }, true);
  donut(); serie(); ranking();
}

// painel do módulo, ao lado do painel do Carbono
const pc = document.querySelector('aside.painel');
pc.insertAdjacentHTML('beforeend', `<div class="mod" id="pMod" hidden>
  <h2 id="mNome"></h2><p class="sub" id="mSub"></p>
  <div class="barra"><span>Cruzar com</span><div class="temas" id="mTemas"></div></div>
  <div class="barra"><span>Mostrar</span><div class="pilulas" id="mPil"></div></div>
  <p class="dica">Escolha um tema para ver, ao lado da <b>Área</b>, as métricas que ele oferece para cruzar com cada classe: o total e o total ponderado pela área. Elas vêm desligadas; clique para ligar. As pílulas daqui valem para todos os cards; as de cada card, só para ele.</p>
  <p class="aviso" id="mAviso"></p>
  <article class="card" id="mDonut"><div class="card-topo"><h3><span id="mdTit"></span> <small id="mdSub"></small></h3><div class="pilulas"></div></div><div id="mdGraf"></div><div class="lg" id="mdLeg"></div></article>
  <article class="card" id="mSerie"><div class="card-topo"><h3><span id="msTit"></span> <small id="msSub"></small></h3><div class="pilulas"></div></div><div id="msGraf"></div></article>
  <article class="card" id="mRank"><div class="card-topo"><h3>Ranking dos biomas <small id="mrSub"></small></h3><div class="pilulas"></div></div><div class="rank" id="mrLista"></div></article>
  <p class="rodape" id="mRod"></p></div>`);
fetch('cores_classes.json?v=1').then((r) => r.json()).then((c) => { window.COR_CL = c; }).catch(() => {});
const filhosCarbono = [...pc.children].filter((e) => e.id !== 'pMod');

function trocar(k) {
  atual = k; const ehMod = !!k;
  window.MODO_MOD = k || null;
  if (ehMod) {
    const ag = k === 'agricultura', AGRI = ['9', '20', '35', '39', '40', '41', '46', '47', '48', '62'];
    $('imgMapa').src = (ag ? 'mapa_agricultura_2024.png' : 'mapa_cobertura_2024.png') + '?v=1';
    $('legTit').textContent = ag ? 'Agricultura' : 'Cobertura e uso da terra'; $('legSub').textContent = 'Coleção 11 · 2024';
    const cl = Object.entries(window.COR_CL || {}).filter(([c]) => !ag || AGRI.includes(c));
    Object.assign($('legItens').style, {display: 'grid', gridTemplateColumns: ag ? '1fr' : '1fr 1fr', columnGap: '8px', fontSize: '10.5px'}); $('legItens').closest('.leg').style.maxWidth = ag ? '' : '320px';
    $('legItens').innerHTML = cl.map(([, [n, cor]]) => `<div><i style="background:${cor}"></i>${n}</div>`).join('');
  } else { $('legItens').removeAttribute('style'); $('legItens').closest('.leg').style.maxWidth = ''; if (typeof render === 'function') render(); }
  filhosCarbono.forEach((e) => { e.style.display = ehMod ? 'none' : ''; }); $('pMod').hidden = !ehMod;
  document.querySelectorAll('.tema.mod-t').forEach((t) => t.classList.toggle('ativo', t.dataset.m === k));
  ['tC', 'tA'].forEach((id) => { if (ehMod) $(id).classList.remove('ativo'); });
  if (ehMod) { grpSel = mod().grupos[0].id; for (const c in cards) cards[c] = null; desenhar(); }
}
// temas Cobertura e Agricultura na lateral (o carbono vira uma opção dentro deles)
const cob = [...document.querySelectorAll('.tema')].find((t) => /COBERTURA/.test(t.textContent) && !t.id);
const novo = (m, rot) => `<div class="tema mod-t" data-m="${m}" role="button" tabindex="0"><div class="tema-h">${rot}<small>cruzar com carbono, fogo, chuva, solo</small></div></div>`;
if (cob) cob.remove();
document.querySelector('aside.side .tabs').insertAdjacentHTML('afterend', novo('cobertura', '▦ COBERTURA') + novo('agricultura', '✿ AGRICULTURA'));
document.querySelectorAll('.tema.mod-t').forEach((t) => {
  const ir = () => { if (MOD[t.dataset.m]) trocar(t.dataset.m); };
  t.addEventListener('click', ir); t.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); ir(); } });
});
// voltar ao Carbono: qualquer camada do tema Carbono ou Atmosfera
document.querySelectorAll('input[name=cam]').forEach((i) => i.addEventListener('change', () => trocar(null)));
$('tC').addEventListener('click', () => { if (atual) trocar(null); });
$('selTerr').addEventListener('change', desenhar); $('ano').addEventListener('input', desenhar);
window.addEventListener('resize', () => { if (atual) desenhar(); });
})();
