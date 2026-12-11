// Mockup do módulo Carbono no Meu MapBiomas: painel de estatísticas de quantidade, legenda e inspetor de pixel.
const D = window.DADOS, ANOS = D.anos, G = D.grupos;
const nf = (x, d = 0) => x.toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = x => nf(100 * x, 1) + '%';
const CORES = ["#D9D9D4", "#EBE8B1", "#B1DB4B", "#6FC649", "#26B666", "#059F80", "#048F8B", "#037987", "#02617C", "#024569", "#1B2F5B"];
const FAIXAS = ["0 (sem vegetação)", "até 0,5", "0,5 a 1", "1 a 2", "2 a 5", "5 a 10", "10 a 25", "25 a 50", "50 a 100", "100 a 150", "mais de 150"];
const QUEBRAS = [0, 0.5, 1, 2, 5, 10, 25, 50, 100, 150];
const CHUVA = ["#f6e6cc", "#b6cea2", "#56b5ae", "#0493ad", "#007095", "#014a75"];
const CLASSE_NOME = {3: "Formação florestal", 4: "Formação savânica", 5: "Mangue", 6: "Floresta alagável", 7: "Savana alagada", 9: "Silvicultura", 11: "Campo alagado", 12: "Formação campestre", 15: "Pastagem", 20: "Cana", 21: "Mosaico de usos", 23: "Praia e duna", 24: "Área urbanizada", 25: "Outra área não vegetada", 29: "Afloramento rochoso", 30: "Mineração", 31: "Aquicultura", 32: "Apicum", 33: "Rio, lago e oceano", 35: "Dendê", 39: "Soja", 40: "Arroz", 41: "Outras lavouras temporárias", 46: "Café", 47: "Citrus", 48: "Outras lavouras perenes", 49: "Restinga arbórea", 50: "Restinga herbácea", 62: "Algodão", 75: "Usina fotovoltaica", 77: "Formação herbáceo-arbustiva", 84: "Marisma"};
// regra única do explorador (i18n.js): Gt a partir de 0,1 Gt, milhões de t a partir de 1 milhão, abaixo t
const massa = (t, u) => MBI18N.partesC(t, {gas: u === 't C' ? 'C' : ''});
const eixo = (t, u) => MBI18N.fmtC(t, {gas: '', casasGt: t >= 1e10 ? 1 : 2});
const VARS = {
  c: {tema: 'Carbono', nome: 'carbono acima do solo', hex: '#4f7f31', q: r => r[0], a: r => r[1], mapa: 'mapa_carbono_2024.png?v=0_2_pre',
      tot: t => massa(t, 't C'), totAx: t => eixo(t, 't'), den: (q, a) => a > 0 ? q / a : 0, denU: 't C/ha', denD: 1, qNome: 'estoque', leg: 'Carbono acima do solo'},
  b: {tema: 'Carbono', nome: 'biomassa acima do solo', hex: '#8a6d1f', q: r => r[0] / 0.47, a: r => r[1], mapa: 'mapa_biomassa_2024.png?v=0_2_pre',
      tot: t => massa(t, 't'), totAx: t => eixo(t, 't'), den: (q, a) => a > 0 ? q / a : 0, denU: 't/ha', denD: 1, qNome: 'biomassa', leg: 'Biomassa acima do solo'},
  p: {tema: 'Atmosfera', nome: 'precipitação anual', hex: '#2f6fa8', q: r => r[3], a: r => r[2], mapa: 'mapa_chuva_2024.png',
      tot: t => [nf(t / 1e9, t >= 1e11 ? 0 : 1), 'km³'], totAx: t => nf(t / 1e9, 0) + ' km³', den: (q, a) => a > 0 ? q / (a * 10) : 0, denU: 'mm', denD: 0, qNome: 'volume', leg: 'Precipitação anual'}
};
let VAR = 'c';
const $ = id => document.getElementById(id);

const selT = $('selTerr'), selA = $('ano');
let grp = '';
D.territorios.forEach(t => {
  if (t.tipo !== grp) { grp = t.tipo; const og = document.createElement('optgroup'); og.label = t.tipo; selT.appendChild(og); }
  selT.lastChild.appendChild(new Option(t.nome, t.id));
});

function linha(el, xs, ys, cor, fmtAx, fmtTip, anoSel) {
  const W = Math.max(280, el.clientWidth || 380), H = 140, L = 58, R = 10, T = 8, B = 22;
  const lo = Math.min(...ys), hi = Math.max(...ys), pad = (hi - lo) * 0.15 || hi * 0.05 || 1, y0 = Math.max(0, lo - pad), y1 = hi + pad;
  const X = i => L + i * (W - L - R) / (xs.length - 1), Y = v => T + (H - T - B) * (1 - (v - y0) / (y1 - y0));
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
  for (let k = 0; k <= 3; k++) { const v = y0 + (y1 - y0) * k / 3; s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#eceeee"/><text x="${L - 6}" y="${Y(v) + 4}" font-size="10" fill="#6f777b" text-anchor="end">${fmtAx(v)}</text>`; }
  xs.forEach((x, i) => { if (i % 3 === 0 || i === xs.length - 1) s += `<text x="${X(i)}" y="${H - 5}" font-size="10" fill="#6f777b" text-anchor="middle">${x}</text>`; });
  s += `<polyline fill="none" stroke="${cor}" stroke-width="2" stroke-linejoin="round" points="${ys.map((v, i) => X(i) + ',' + Y(v)).join(' ')}"/>`;
  const iS = xs.indexOf(anoSel);
  s += `<circle cx="${X(iS)}" cy="${Y(ys[iS])}" r="4.5" fill="${cor}" stroke="#fff" stroke-width="2"/>`;
  s += `<line class="xh" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="#9aa3a7" stroke-dasharray="3 3" visibility="hidden"/><rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/></svg><div class="tip"></div>`;
  el.innerHTML = s;
  const svg = el.querySelector('svg'), tip = el.querySelector('.tip'), xh = el.querySelector('.xh');
  const mv = ev => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(xs.length - 1, Math.round((px - L) / ((W - L - R) / (xs.length - 1)))));
    xh.setAttribute('x1', X(i)); xh.setAttribute('x2', X(i)); xh.setAttribute('visibility', 'visible');
    tip.style.display = 'block'; tip.innerHTML = `<b>${xs[i]}</b> · ${fmtTip(ys[i])}`;
    tip.style.left = Math.min(X(i) * r.width / W + 8, r.width - 150) + 'px'; tip.style.top = '2px';
  };
  svg.addEventListener('mousemove', mv); svg.addEventListener('touchstart', e => mv(e.touches[0]), {passive: true});
  svg.addEventListener('mouseleave', () => { tip.style.display = 'none'; xh.setAttribute('visibility', 'hidden'); });
}

// Barras = total (eixo esquerdo, começa em zero); linha = densidade Σq/Σa (eixo direito, ajustado à variação).
function combo(el, xs, tot, den, v, anoSel) {
  const W = Math.max(280, el.clientWidth || 380), H = 190, L = 56, R = 50, T = 10, B = 22;
  const iS = xs.indexOf(anoSel), n = xs.length, passo = (W - L - R) / n, bw = Math.max(4, passo * 0.62);
  const tMax = Math.max(...tot) * 1.08 || 1;
  const dLo = Math.min(...den), dHi = Math.max(...den), dp = (dHi - dLo) * 0.25 || dHi * 0.05 || 1, d0 = Math.max(0, dLo - dp), d1 = dHi + dp;
  const X = i => L + passo * (i + 0.5), YT = t => T + (H - T - B) * (1 - t / tMax), YD = d => T + (H - T - B) * (1 - (d - d0) / (d1 - d0));
  const linhaCor = '#253238';
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Total em barras e densidade em linha, ${xs[0]} a ${xs[n - 1]}">`;
  for (let k = 0; k <= 4; k++) {
    const y = T + (H - T - B) * k / 4, t = tMax * (1 - k / 4), d = d1 - (d1 - d0) * k / 4;
    s += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="#eceeee"/>`;
    s += `<text x="${L - 6}" y="${y + 4}" font-size="10" fill="#6f777b" text-anchor="end">${t === 0 ? '0' : v.totAx(t)}</text>`;
    s += `<text x="${W - R + 6}" y="${y + 4}" font-size="10" fill="#6f777b">${nf(d, v.denD)}</text>`;
  }
  tot.forEach((t, i) => { const y = YT(t); s += `<rect x="${X(i) - bw / 2}" y="${y}" width="${bw}" height="${H - B - y}" rx="2" fill="${v.hex}" fill-opacity="${i === iS ? 1 : 0.38}"/>`; });
  s += `<polyline fill="none" stroke="${linhaCor}" stroke-width="2" stroke-linejoin="round" points="${den.map((d, i) => X(i) + ',' + YD(d)).join(' ')}"/>`;
  den.forEach((d, i) => { s += i === iS ? `<circle cx="${X(i)}" cy="${YD(d)}" r="5.5" fill="${linhaCor}" stroke="${v.hex}" stroke-width="3"/>` : `<circle cx="${X(i)}" cy="${YD(d)}" r="2.5" fill="${linhaCor}"/>`; });
  xs.forEach((x, i) => { if (i % 3 === 0 || i === n - 1) s += `<text x="${X(i)}" y="${H - 5}" font-size="10" fill="#6f777b" text-anchor="middle">${x}</text>`; });
  s += `<text x="${L - 6}" y="${T - 1}" font-size="9" fill="#6f777b" text-anchor="end"></text>`;
  s += `<line class="xh" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="#9aa3a7" stroke-dasharray="3 3" visibility="hidden"/><rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/></svg><div class="tip"></div>`;
  el.innerHTML = s;
  const svg = el.querySelector('svg'), tip = el.querySelector('.tip'), xh = el.querySelector('.xh');
  const mv = ev => {
    const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(n - 1, Math.floor((px - L) / passo)));
    xh.setAttribute('x1', X(i)); xh.setAttribute('x2', X(i)); xh.setAttribute('visibility', 'visible');
    tip.style.display = 'block'; tip.innerHTML = `<b>${xs[i]}</b><br>total: ${v.tot(tot[i]).join(' ')}<br>densidade: ${nf(den[i], v.denD)} ${v.denU}`;
    tip.style.left = Math.min(X(i) * r.width / W + 8, r.width - 160) + 'px'; tip.style.top = '2px';
  };
  svg.addEventListener('mousemove', mv); svg.addEventListener('touchstart', e => mv(e.touches[0]), {passive: true});
  svg.addEventListener('mouseleave', () => { tip.style.display = 'none'; xh.setAttribute('visibility', 'hidden'); });
}

function barras(el, linhas, cor) {
  const W = Math.max(280, el.clientWidth || 380), rowH = 32, L = W < 420 ? 112 : 130, R = 46, nmax = W < 420 ? 17 : 20, H = linhas.length * rowH + 4;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
  linhas.forEach((l, i) => {
    const y = i * rowH + 3, w = W - L - R;
    s += `<text x="0" y="${y + 15}" font-size="11" fill="#253238">${l.nome.length > nmax ? l.nome.slice(0, nmax - 1) + '…' : l.nome}</text>`;
    s += `<rect x="${L}" y="${y + 2}" width="${Math.max(1, w * l.sa)}" height="10" rx="3" fill="#a3abaf"/><rect x="${L}" y="${y + 14}" width="${Math.max(1, w * l.sq)}" height="10" rx="3" fill="${cor}"/>`;
    s += `<text x="${L + w * l.sa + 4}" y="${y + 11}" font-size="10" fill="#6f777b">${pct(l.sa)}</text><text x="${L + w * l.sq + 4}" y="${y + 23}" font-size="10" fill="#253238" font-weight="600">${pct(l.sq)}</text>`;
  });
  el.innerHTML = s + '</svg>';
}

function legenda(v) {
  $('legTit').textContent = v.leg;
  $('legSub').textContent = v.denU + ' · 2024';
  $('legItens').innerHTML = VAR === 'p'
    ? `<div style="display:block;width:180px"><span style="display:block;height:12px;border-radius:3px;background:linear-gradient(90deg,${CHUVA.join(',')})"></span><span style="display:flex;justify-content:space-between;color:#6f777b"><span>500</span><span>1.600</span><span>2.700</span></span></div>`
    : FAIXAS.map((n, i) => `<div><i style="background:${CORES[i]}"></i>${n}</div>`).join('');
}

function render() {
  // a v0_2_pre ainda não tem todos os anos: o controle pula para o ano com dado mais próximo
  if (!ANOS.includes(+selA.value)) selA.value = ANOS.reduce((m, x) => Math.abs(x - selA.value) < Math.abs(m - selA.value) ? x : m);
  $('anoTxt').textContent = selA.value;
  if (window.MODO_MOD) return;   // tema Cobertura/Agricultura: o mapa e o painel são do modulos.js
  const tid = selT.value, ano = +selA.value, iA = ANOS.indexOf(ano), S = D.serie[tid], v = VARS[VAR];
  const tnome = selT.options[selT.selectedIndex].text, tipo = D.territorios.find(t => t.id === tid).tipo;
  $('anoTxt').textContent = ano;
  $('crumb').textContent = (tid === 'BR' ? 'Brasil' : `Brasil › ${tipo} › ${tnome}`) + ` · ${v.tema} › ${v.leg}`;
  $('psub').textContent = `${tnome} · ${ano} · ${v.nome}`;
  $('legCor').style.background = v.hex;
  $('imgMapa').src = v.mapa;
  $('tC').classList.toggle('ativo', VAR !== 'p'); $('tA').classList.toggle('ativo', VAR === 'p');
  document.querySelectorAll('.cam').forEach(l => { const i = l.querySelector('input'); l.classList.toggle('on', !!i && i.value === VAR); });
  legenda(v);
  const soma = i => { let q = 0, a = 0, ac = 0; S[i].forEach(r => { q += v.q(r); a += v.a(r); ac += r[2]; }); return {q, a, ac}; };
  const cur = soma(iA), [tv, tu] = v.tot(cur.q);
  $('kTot').innerHTML = `${tv}<small>${tu}</small>`;
  $('kTotH').textContent = `Σ ${v.qNome}`;
  $('kDen').innerHTML = `${nf(v.den(cur.q, cur.a), v.denD)}<small>${v.denU}</small>`;
  $('kDenH').textContent = `Σ ${v.qNome} ÷ Σ área`;
  $('kArea').innerHTML = `${nf(cur.ac / 1e6, 1)}<small>Mha</small>`;
  $('kCob').textContent = VAR === 'p' ? 'do território' : `${pct(cur.a / cur.ac)} com dado`;
  const tots = ANOS.map((_, i) => soma(i));
  const unT = v.tot(tots[iA].q)[1];
  $('comboLeg').innerHTML = `<span><i style="background:${v.hex};opacity:.55"></i>total (${unT}), eixo esquerdo, a partir de zero</span><span><i style="background:#253238;height:3px;vertical-align:3px"></i>densidade (${v.denU}), eixo direito</span><span style="color:#6f777b;font-size:11px">eixo da densidade não começa em zero</span>`;
  combo($('combo'), ANOS, tots.map(t => t.q), tots.map(t => v.den(t.q, t.a)), v, ano);
  const rows = G.map((g, k) => { const r = S[iA][k]; return {nome: g.nome, cor: g.cor, q: v.q(r), a: v.a(r), ac: r[2]}; }).filter(r => r.ac > 0);
  rows.forEach(r => { r.sa = r.ac / cur.ac; r.sq = cur.q > 0 ? r.q / cur.q : 0; });
  barras($('bars'), rows, v.hex);
  $('tab').innerHTML = `<tr><th>Classe</th><th>Total</th><th>${v.denU}</th><th>% área</th><th>% total</th></tr>` +
    rows.map(r => `<tr><td><span class="sw" style="background:${r.cor}"></span>${r.nome}</td><td>${v.tot(r.q).join(' ')}</td><td>${nf(v.den(r.q, r.a), v.denD)}</td><td>${pct(r.sa)}</td><td>${pct(r.sq)}</td></tr>`).join('');

  const rc = G.map((g, k) => ({q: S[iA][k][0], a: S[iA][k][1], ac: S[iA][k][2], p: S[iA][k][3]}));
  const Q = rc.reduce((s, r) => s + r.q, 0), AC = rc.reduce((s, r) => s + r.ac, 0), A = rc.reduce((s, r) => s + r.a, 0), P = rc.reduce((s, r) => s + r.p, 0), flo = rc[0], pas = rc[2];
  $('why1').innerHTML = `<b>1. Área não diz quanto existe.</b><br>Em ${tnome}, ${ano}: a pastagem ocupa <span class="big">${pct(pas.ac / AC)}</span> da área e guarda <span class="big">${pct(pas.q / Q)}</span> do carbono; as formações florestais e savânicas ocupam <span class="big">${pct(flo.ac / AC)}</span> da área e guardam <span class="big">${pct(flo.q / Q)}</span>.<br><span class="subt">Na chuva, a pastagem recebe ${pct(pas.p / P)} do volume, perto da sua fração da área: a área só parece bastar para variáveis que pouco mudam com a cobertura.</span>`;
  const val = rc.filter(r => r.ac > 0), media = val.reduce((s, r) => s + (r.a > 0 ? r.q / r.a : 0), 0) / val.length, certo = Q / A;
  $('why2').innerHTML = `<b>2. Densidade não é média de médias.</b><br>Média simples das densidades das ${val.length} classes: <span class="bad">${nf(media, 1)} t C/ha</span><br>Σ carbono ÷ Σ área: <span class="good">${nf(certo, 1)} t C/ha</span><br><span class="subt">A diferença (${nf(100 * (media / certo - 1), 0)}%) vem de dar o mesmo peso a classes com áreas muito diferentes.</span>`;
}
selT.onchange = render; selA.oninput = render;
document.querySelectorAll('input[name=cam]').forEach(i => i.addEventListener('change', () => { if (i.checked) { VAR = i.value; render(); } }));
let rz; window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(render, 150); });

// inspetor de pixel (2024, ~5,5 km)
const PW = 800, PH = 786, N = PW * PH; let PIX = null;
fetch('pixels.bin?v=0_2_pre').then(r => r.arrayBuffer()).then(b => { PIX = {c: new Uint16Array(b, 0, N), cl: new Uint8Array(b, 2 * N, N), mm: new Uint16Array(b.slice(3 * N, 5 * N))}; }).catch(() => {});
const mapa = $('mapa'), insp = $('insp'), img = $('imgMapa');
function faixa(t) { if (t === 0) return FAIXAS[0]; let i = 0; while (i < QUEBRAS.length && t > QUEBRAS[i]) i++; return FAIXAS[i]; }
function inspecionar(cx, cy) {
  if (!PIX) return;
  const r = img.getBoundingClientRect(), esc = Math.min(r.width / PW, r.height / PH), ox = r.left + (r.width - PW * esc) / 2, oy = r.top + (r.height - PH * esc) / 2;
  const x = Math.floor((cx - ox) / esc), y = Math.floor((cy - oy) / esc);
  if (x < 0 || y < 0 || x >= PW || y >= PH) { insp.style.display = 'none'; return; }
  const k = y * PW + x; let val, leg = '';
  if (window.MODO_MOD) { const nm = (window.COR_CL || {})[PIX.cl[k]]; if (!nm) { insp.style.display = 'none'; return; }
    const lon = -74 + 0.05 * (x + 0.5), lat = 5.3 - 0.05 * (y + 0.5), m = mapa.getBoundingClientRect();
    insp.innerHTML = `<b>${nm[0]}</b><br><span style="color:#6f777b">${nf(lat, 2)}°, ${nf(lon, 2)}° · 2024</span>`; insp.style.display = 'block';
    insp.style.left = Math.min(cx - m.left + 14, m.width - 220) + 'px'; insp.style.top = Math.max(8, cy - m.top - 20) + 'px'; return; }
  if (VAR === 'p') { if (PIX.mm[k] === 65535) { insp.style.display = 'none'; return; } val = `${nf(PIX.mm[k])} mm`; }
  else {
    if (PIX.c[k] === 65535) { insp.style.display = 'none'; return; }
    const t = PIX.c[k] / 10 * (VAR === 'b' ? 1 / 0.47 : 1); val = `${nf(t, 1)} ${VARS[VAR].denU}`;
    leg = `<br><span style="color:#6f777b">classe da legenda:</span> ${faixa(t)}`;
  }
  const lon = -74 + 0.05 * (x + 0.5), lat = 5.3 - 0.05 * (y + 0.5), m = mapa.getBoundingClientRect();
  insp.innerHTML = `<b>${val}</b> <span class="pin">4</span>${leg}<br><span style="color:#6f777b">cobertura:</span> ${CLASSE_NOME[PIX.cl[k]] || '—'}<br><span style="color:#6f777b">${nf(lat, 2)}°, ${nf(lon, 2)}° · 2024</span>`;
  insp.style.display = 'block';
  insp.style.left = Math.min(cx - m.left + 14, m.width - 220) + 'px'; insp.style.top = Math.max(8, cy - m.top - 20) + 'px';
}
mapa.addEventListener('mousemove', e => inspecionar(e.clientX, e.clientY));
mapa.addEventListener('click', e => inspecionar(e.clientX, e.clientY));
mapa.addEventListener('mouseleave', () => { insp.style.display = 'none'; });

const E = D.m14_exemplo; $('m14').textContent = JSON.stringify(E, null, 1);
$('m14conta').textContent = `Nesta linha: ${nf(E.agb_t, 1)} t ÷ ${nf(E.agb_area_ha, 1)} ha = ${nf(E.agb_t / E.agb_area_ha, 1)} t/ha de biomassa = ${nf(0.47 * E.agb_t / E.agb_area_ha, 1)} t C/ha.`;
$('foot').innerHTML = `<b>De onde vêm os números.</b> Estatísticas de carbono: ${D.fonte}. Cada classe usa a fonte da pré-integração: formações florestais e savânicas pelos GTs de cada bioma (ESA CCI onde ainda falta entrega); pastagem pelo LAPIG v3; campestres pelo GT do Pampa no Pampa e pelo LAPIG nos demais; agricultura e silvicultura pelo GT agricultura; não vegetado e água = 0. Densidade = Σ carbono ÷ Σ área. Mapas: 2024, amostra a ~5,5 km (vizinho mais próximo) da pré-integração alfa v0_2_pre; biomassa = carbono ÷ 0,47. Chuva: média ERA5-Land de cada classe (cobertura de 2024, grade de ~5,5 km) × área da classe a 30 m de cada ano; serve para mostrar a estatística, não é um produto.`;
render();
