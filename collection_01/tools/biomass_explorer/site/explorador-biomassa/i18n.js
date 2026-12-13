/* Tradução do explorador de biomassa (PT padrão · ES · EN).
   Carregado pelo topo.js (document.write logo depois do topo) ou direto na página, sempre ANTES dos scripts da página,
   junto com i18n-dict.js (window.MBI18N_DICT = { "frase em português": ["english", "español"], ... }).

   Como funciona
   - Idioma: ?lang=pt|es|en na URL > localStorage "carboncal:lang" > "pt". Trocar de idioma recarrega a página.
   - Em PT nada é alterado.
   - Em ES/EN:
     · números: Intl.NumberFormat / toLocaleString pedidos em pt-BR (ou sem locale) saem no formato do idioma;
     · texto: cada nó de texto e os atributos title, alt, placeholder e aria-label são traduzidos pelo dicionário
       (frase exata > molde com números trocados por {0}, {1}... > pedaços separados por " · ", " — ", ": ");
       um MutationObserver traduz também o que o JS da página gera depois (tabelas, KPIs, tooltips, legendas);
     · gráficos em canvas (Chart.js): fillText/strokeText/measureText passam pelo mesmo dicionário.
   - Valor "=" no dicionário: manter como está (nome próprio, produto, asset).
   - Frase com mais de uma palavra variável (lugar, artigo, número, gênero) NÃO vai por pedaços: a página escreve a frase
     inteira nos três idiomas com L3(pt, en, es). TR(s) traduz um nome ou rótulo solto pelo dicionário.
   - Parágrafo, item, título ou célula com marcação dentro (<b>, <br>, <a>...) também pode estar no dicionário com a chave
     igual ao HTML de dentro: ele é trocado inteiro.
   - MBI18N.col() e MBI18N.arq() traduzem os cabeçalhos de CSV e os nomes de arquivo (listas no fim do i18n-dict.js).
   - O ?lang= acompanha os links internos; os filtros escolhidos voltam depois da troca de idioma (sessionStorage).
   - data-mbi-nao num elemento: não traduzir nada dentro dele (ex.: nomes de municípios).
   - MBI18N.faltando() lista o que ficou sem tradução (para conferir a cobertura); faltando(true) mostra o texto com os números. */
(function () {
  "use strict";
  var IDIOMAS = ["pt", "es", "en"], ROTULO = { pt: "PT", es: "ES", en: "EN" };
  var LOCALE = { es: "es-ES", en: "en-US" };
  function lerIdioma() {
    var q = (new URLSearchParams(location.search).get("lang") || "").toLowerCase().slice(0, 2);
    if (IDIOMAS.indexOf(q) >= 0) { try { localStorage.setItem("carboncal:lang", q); } catch (e) {} return q; }
    try { var s = localStorage.getItem("carboncal:lang"); if (IDIOMAS.indexOf(s) >= 0) return s; } catch (e) {}
    return "pt";
  }
  var lang = lerIdioma(), col = lang === "en" ? 0 : 1;
  function igual(s) { return s; }
  var API = window.MBI18N = { lang: lang, idiomas: IDIOMAS, trocar: trocar, t: igual, col: igual, arq: igual, faltando: function () { return []; } };
  window.LNG = lang;
  window.TR = function (s) { return API.t(s); };
  window.L3 = function (pt, en, es) { return lang === "en" ? en : lang === "es" ? es : pt; };

  function trocar(l) {
    try { localStorage.setItem("carboncal:lang", l); } catch (e) {}
    var u = new URL(location.href);
    if (l === "pt") u.searchParams.delete("lang"); else u.searchParams.set("lang", l);
    guardar();
    location.href = u.toString();
  }
  // ---------- filtros escolhidos: guardados na troca de idioma e refeitos quando a página monta as listas ----------
  var CHAVE = "carboncal:filtros";
  function campos() { return Array.prototype.slice.call(document.querySelectorAll("#pn select[id]:not(#fmt), #pn input[type=checkbox][id], #pn [data-m][aria-pressed=true]")); }
  function guardar() {
    try { if (API.antes) API.antes(); } catch (e) {}
    var v = campos().map(function (c) { return c.id ? [c.id, c.type === "checkbox" ? c.checked : c.value] : ["", c.getAttribute("data-m")]; });
    try { sessionStorage.setItem(CHAVE, JSON.stringify([location.pathname, v])); } catch (e) {}
  }
  function refazer() {
    var g; try { g = JSON.parse(sessionStorage.getItem(CHAVE)); sessionStorage.removeItem(CHAVE); } catch (e) {}
    if (!g || g[0] !== location.pathname) return;
    var i = 0, t0 = Date.now();
    (function passo() {
      for (; i < g[1].length; i++) {
        var id = g[1][i][0], v = g[1][i][1];
        if (!id) { var b = document.querySelector('#pn [data-m="' + v + '"]'); if (b && b.getAttribute("aria-pressed") !== "true") b.click(); continue; }
        var c = document.getElementById(id);
        if (c && c.type === "checkbox") { if (c.checked !== v) { c.checked = v; c.dispatchEvent(new Event("change", { bubbles: true })); } continue; }
        // a lista ainda não foi montada: espera
        if (!c || !c.options.length || (!c.disabled && !Array.prototype.some.call(c.options, function (o) { return o.value === v; }))) {
          if (Date.now() - t0 < 15000) return setTimeout(passo, 60);
          continue;
        }
        if (c.value !== v && !c.disabled) { c.value = v; c.dispatchEvent(new Event("change", { bubbles: true })); }
      }
    })();
  }
  document.addEventListener("DOMContentLoaded", refazer);

  // ---------- seletor PT · ES · EN ----------
  var CSS = ".mbi-sel{display:inline-flex;border:1px solid var(--mbt-line,rgba(70,50,30,.14));border-radius:999px;overflow:hidden;flex:none}"
    + ".mbi-sel button{border:0;background:var(--mbt-bg,#fbf8f2);color:var(--mbt-ink2,#5b4a3b);font:600 .78rem 'Source Sans 3',system-ui,sans-serif;padding:6px 9px;cursor:pointer}"
    + ".mbi-sel button+button{border-left:1px solid var(--mbt-line,rgba(70,50,30,.14))}"
    + ".mbi-sel button[aria-pressed=true]{background:var(--mbt-ac,#1a7f37);color:var(--mbt-on,#fbf8f2)}"
    + ".mbi-sel button:focus-visible{outline:2px solid var(--mbt-ac,#1a7f37);outline-offset:-2px}"
    + "@media (max-width:720px){.mbi-sel button{min-width:44px;min-height:44px;font-size:.9rem}}"
    + ".mbi-flut{position:fixed;right:12px;bottom:12px;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.18)}";
  function seletor() {
    if (document.querySelector(".mbi-sel")) return;
    var st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
    var g = document.createElement("span"); g.className = "mbi-sel"; g.setAttribute("role", "group");
    g.setAttribute("aria-label", "Idioma · Language · Idioma"); g.setAttribute("data-mbi-nao", "");
    IDIOMAS.forEach(function (l) {
      var b = document.createElement("button"); b.type = "button"; b.lang = l; b.textContent = ROTULO[l];
      b.title = { pt: "Português", es: "Español", en: "English" }[l];
      b.setAttribute("aria-pressed", l === lang); b.onclick = function () { if (l !== lang) trocar(l); };
      g.appendChild(b);
    });
    // no topo do site fica ao lado da marca, fora do menu: no celular o menu rola e o esconderia
    var nav = document.querySelector(".mbt-nav"), vaga = document.querySelector("[data-mbi-vaga]");
    if (nav) nav.parentNode.insertBefore(g, nav); else if (vaga) vaga.appendChild(g); else { g.classList.add("mbi-flut"); document.body.appendChild(g); }
  }
  if (document.querySelector(".mbt-nav") || document.body) seletor();
  document.addEventListener("DOMContentLoaded", seletor);

  /* ---------- Unidades de carbono (regra única do explorador) ----------
     ≥ 0,1 Gt C → "X,XX Gt C" (2 ou 3 casas); ≥ 1 milhão de t C → "X,X milhões de t C";
     abaixo → t C com separador de milhar. Nunca Mt, Tg, kt, Pg nem "bilhão". Densidade: t C/ha.
     fmtC(t, {casasGt, gas})   → texto pronto ("1,23 Gt C");  partesC(t) → [número, unidade];
     escalaC(max)              → [divisor, unidade] para eixos, pela escala do maior valor.
     gas: "C" (padrão), "CO₂", "CO₂e" ou "" (massa sem elemento, ex.: biomassa seca). */
  /* O texto sai em português, como o resto das páginas; em en/es o número segue o idioma
     (Intl trocado abaixo) e a unidade é traduzida pelo dicionário ("milhões de t C" → "million t C"). */
  var CACHE_NF = {};
  function nfC(c) { return CACHE_NF[c] || (CACHE_NF[c] = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c })); }
  var MILHOES = "milhões de t";
  function sufixo(base, gas) { return gas ? base + " " + gas : base; }
  function unidadeC(nivel, gas) {
    gas = gas == null ? "C" : gas;
    return nivel === "G" ? sufixo("Gt", gas) : nivel === "M" ? sufixo(MILHOES, gas) : sufixo("t", gas);
  }
  function nivelC(a) { return a >= 1e8 ? "G" : a >= 1e6 ? "M" : "T"; }
  function partesC(t, o) {
    o = o || {}; var a = Math.abs(+t || 0), n = nivelC(a);
    if (n === "G") return [nfC(o.casasGt == null ? (a >= 1e9 ? 2 : 3) : o.casasGt).format(t / 1e9), unidadeC("G", o.gas)];
    if (n === "M") return [nfC(1).format(t / 1e6), unidadeC("M", o.gas)];
    return [nfC(0).format(t), unidadeC("T", o.gas)];
  }
  function fmtC(t, o) { var p = partesC(t, o); return p[0] + " " + p[1]; }
  function escalaC(max, o) { var n = nivelC(Math.abs(+max || 0)); o = o || {}; return [n === "G" ? 1e9 : n === "M" ? 1e6 : 1, unidadeC(n, o.gas)]; }
  /* rótulo de marca de eixo já dividido pela escala: casas conforme o passo */
  function rotEixo(v, passo) { var c = passo >= 1 ? 0 : Math.min(3, Math.ceil(-Math.log10(passo) - 1e-9) + (Math.abs(passo * 10 ** Math.ceil(-Math.log10(passo) - 1e-9) % 1) > 1e-6 ? 1 : 0)); return nfC(c).format(v); }
  API.fmtC = window.fmtC = fmtC; API.partesC = partesC; API.escalaC = escalaC; API.rotEixo = rotEixo;

  if (lang === "pt") return;
  document.documentElement.lang = lang;
  // endereço sempre com ?lang=, para copiar e mandar o link no idioma da tela
  (function () {
    var u = new URL(location.href);
    if (u.searchParams.get("lang") !== lang) { u.searchParams.set("lang", lang); try { history.replaceState(history.state, "", u); } catch (e) {} }
  })();
  // links internos levam o idioma junto
  function ligar(a) {
    var h = a.getAttribute("href"); if (!h || h.charAt(0) === "#" || a.hasAttribute("download")) return;
    var u; try { u = new URL(a.href); } catch (e) { return; }
    if (u.origin !== location.origin || !/(\/|\.html)$/.test(u.pathname) || u.searchParams.get("lang") === lang) return;
    u.searchParams.set("lang", lang); a.setAttribute("href", u.href);
  }

  // ---------- números e datas no formato do idioma ----------
  var alvo = LOCALE[lang];
  function troca(loc) {
    if (loc == null) return alvo;
    var l = Array.isArray(loc) ? loc[0] : loc;
    return typeof l === "string" && /^pt/i.test(l) ? alvo : loc;
  }
  var NFo = Intl.NumberFormat;
  // o espanhol só separa o milhar a partir de 10.000; aqui separa sempre, como em português
  function grupo(op) { return lang === "es" && !(op && op.useGrouping != null) ? Object.assign({}, op, { useGrouping: "always" }) : op; }
  function NF(loc, op) { return new NFo(troca(loc), grupo(op)); }
  NF.prototype = NFo.prototype; NF.supportedLocalesOf = NFo.supportedLocalesOf; Intl.NumberFormat = NF;
  var DFo = Intl.DateTimeFormat;
  function DF(loc, op) { return new DFo(troca(loc), op); }
  DF.prototype = DFo.prototype; DF.supportedLocalesOf = DFo.supportedLocalesOf; Intl.DateTimeFormat = DF;
  var nTLS = Number.prototype.toLocaleString;
  Number.prototype.toLocaleString = function (loc, op) { return nTLS.call(this, troca(loc), grupo(op)); };
  ["toLocaleString", "toLocaleDateString", "toLocaleTimeString"].forEach(function (m) {
    var o = Date.prototype[m]; Date.prototype[m] = function (loc, op) { return o.call(this, troca(loc), op); };
  });

  // ---------- dicionário ----------
  var DIC = window.MBI18N_DICT || {}, EXATO = new Map(), MOLDE = new Map(), REGRAS = [], SAIDA = new Set();   // SAIDA: textos já traduzidos (o observador vê a própria saída)
  var NUM = /\d+(?:[.,]\d+)*/g;
  function norm(s) { return s.replace(/\s+/g, " ").trim(); }
  Object.keys(DIC).forEach(function (k) {
    var v = DIC[k], alvoTxt = v === "=" ? "=" : v[col];
    if (alvoTxt == null || alvoTxt === "") return;
    if (k.charAt(0) === "/" && k.lastIndexOf("/") > 0) {           // regra regex: "/padrão/flags"
      var i = k.lastIndexOf("/"); REGRAS.push([new RegExp(k.slice(1, i), k.slice(i + 1)), alvoTxt]); return;
    }
    var n = norm(k);
    if (n.indexOf("{0}") >= 0) MOLDE.set(n, alvoTxt); else EXATO.set(n, alvoTxt);
    if (alvoTxt !== "=" && alvoTxt.indexOf("{0}") < 0) SAIDA.add(norm(alvoTxt));
  });
  // número de pt-BR para en só quando não há ambiguidade (o JS da página já sai no formato certo)
  function numEn(x) {
    if (lang !== "en") return x;
    if (/^\d{1,3}(\.\d{3})+,\d+$/.test(x)) return x.replace(/\./g, "#").replace(",", ".").replace(/#/g, ",");
    if (/^0,\d+$/.test(x) || /^\d+,(\d{1,2}|\d{4,})$/.test(x)) return x.replace(",", ".");
    return x;
  }
  // frases que a página já escreve no idioma da tela
  window.L3 = function (pt, en, es) { var s = lang === "en" ? en : es; if (typeof s === "string" && SAIDA.size < 5e4) SAIDA.add(norm(s)); return s; };
  // cabeçalhos de CSV e nomes de arquivo
  var COLS = window.MBI18N_COLS || {}, ARQS = null;
  API.col = function (c) { return COLS[c] ? COLS[c][col] : c; };
  function slug(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\w]+/g, "_").toLowerCase().replace(/^_|_$/g, ""); }
  API.arq = function (nome) {
    if (!ARQS) {
      var L = []; (window.MBI18N_ARQ || []).forEach(function (p) { var q = typeof p === "string" ? [slug(p), slug(API.t(p))] : [p[0], p[1 + col]]; if (q[0] !== q[1]) L.push(q); });
      L.sort(function (a, b) { return b[0].length - a[0].length; });
      ARQS = [new RegExp("(^|_)(" + L.map(function (q) { return q[0]; }).join("|") + ")(?=_|$)", "g"), {}]; L.forEach(function (q) { ARQS[1][q[0]] = q[1]; });
    }
    return nome.replace(ARQS[0], function (_, a, p) { return a + ARQS[1][p]; });
  };
  var falta = { m: new Map(), add: function (s) { var k = molde(s); if (!this.m.has(k)) this.m.set(k, s); } }, cache = new Map();
  var SIGLA = /^[A-Z0-9][A-Z0-9_ ×+\-]*$/;           // siglas e códigos (UF, IFN, BAP...) ficam como estão
  function tExato(n) {
    var r = tExato1(n); if (r != null) return r;
    var m = n.match(/^(.*?)([.:,;!?]+)$/);                // tenta sem a pontuação final
    if (m && m[1]) { r = tExato1(m[1]); if (r != null) return r + m[2]; }
    m = n.match(/^\((.*)\)$/);                           // e sem parênteses em volta
    if (m) { r = tExato1(m[1]); if (r != null) return "(" + r + ")"; }
    return null;
  }
  // frase igual à do dicionário, com ou sem números trocados
  function tFixo(n) {
    var v = EXATO.get(n);
    if (v !== undefined) return v === "=" ? n : v;
    if (SAIDA.has(n)) return n;
    var nums = [];
    var m = n.replace(NUM, function (x) { nums.push(x); return "{" + (nums.length - 1) + "}"; });
    if (nums.length) {
      v = MOLDE.get(m);
      if (v !== undefined) {
        if (v === "=") return n.replace(NUM, numEn);
        return v.replace(/\{(\d+)\}/g, function (_, i) { return nums[+i] != null ? numEn(nums[+i]) : ""; });
      }
    }
    return null;
  }
  function tExato1(n) {
    if (SIGLA.test(n) || /^#[0-9a-fA-F]{3,8}$/.test(n)) return n;
    var v = tFixo(n); if (v != null) return v;
    for (var r = 0; r < REGRAS.length; r++) {                 // regras: $1 = grupo como está, $t1 = grupo traduzido
      var mm = n.match(REGRAS[r][0]);
      if (mm) return REGRAS[r][1].replace(/\$(t?)(\d)/g, function (_, t, i) { var g = mm[+i] || ""; return t ? API.t(g) : g.replace(NUM, numEn); });
    }
    return null;
  }
  var SEP = /(\s+[·—–|×=›]\s+|:\s+|\s+\/\s+|;\s+|\.\s+(?=[A-ZÀ-ÝΣ(])|,\s+(?=[A-Z]{2}\b))/;
  function traduzir(s) {
    var n = norm(s);
    if (!n || !/[A-Za-zÀ-ÖØ-öø-ÿ]/.test(n)) return lang === "en" && /\d,\d/.test(n) ? EXATO.get(n) || s.replace(NUM, numEn) : null;
    if (cache.has(n)) { var c = cache.get(n); return c == null ? null : c; }
    var hx = n.match(/^(#[0-9a-fA-F]{3,8})(\s+.+)?$/);          // código de cor + texto
    if (hx) { var rh = hx[2] ? traduzir(hx[2]) : null; return hx[1] + (hx[2] ? " " + (rh == null ? hx[2].trim() : rh) : ""); }
    var r = tExato(n);
    if (r == null && /…$/.test(n)) {                            // rótulo cortado pelo gráfico
      var pre = n.slice(0, -1).trim();
      if (pre.length >= 4) for (var k of EXATO.keys()) if (k.indexOf(pre) === 0) {
        var cheio = EXATO.get(k); cheio = cheio === "=" ? k : cheio;
        r = cheio.length <= pre.length + 1 ? cheio : cheio.slice(0, pre.length).replace(/\s+$/, "") + "…"; break;
      }
      if (r == null && pre.length >= 4) {                       // idem com números: compara o molde
        var nn = []; var mp = pre.replace(NUM, function (x) { nn.push(x); return "{" + (nn.length - 1) + "}"; });
        for (var km of MOLDE.keys()) if (km.indexOf(mp) === 0) {
          var vm = MOLDE.get(km); vm = vm === "=" ? km : vm;
          var cheio2 = vm.replace(/\{(\d+)\}/g, function (_, i) { return nn[+i] != null ? numEn(nn[+i]) : "{" + i + "}"; });
          var corte = cheio2.indexOf("{"); if (corte >= 0) cheio2 = cheio2.slice(0, corte);
          r = cheio2.length <= pre.length + 1 ? cheio2 : cheio2.slice(0, pre.length).replace(/\s+$/, "") + "…"; break;
        }
      }
      if (r != null) { cache.set(n, r); return r; }
    }
    if (r == null && SEP.test(n)) {
      var partes = n.split(SEP), algum = false;
      for (var i = 0; i < partes.length; i += 2) {
        if (!/[A-Za-zÀ-ÖØ-öø-ÿ]/.test(partes[i])) { partes[i] = partes[i].replace(NUM, numEn); continue; }
        var p = tExato(partes[i]); if (p == null) p = tVirgula(partes[i]);
        if (p != null) { partes[i] = p; algum = true; } else falta.add(partes[i]);
      }
      if (algum) r = partes.join("");
    }
    if (r == null) r = tVirgula(n);
    if (r == null) falta.add(n);
    cache.set(n, r);
    return r;
  }
  /* último recurso: frase longa sem tradução inteira → partes separadas por vírgula (só depois das frases e dos separadores) */
  function tVirgula(n) {
    if (!/,\s/.test(n)) return null;
    var ps = n.split(/(,\s+)/), algum = false, faltou = [];
    for (var i = 0; i < ps.length; i += 2) {
      if (!/[A-Za-zÀ-ÖØ-öø-ÿ]/.test(ps[i])) { ps[i] = ps[i].replace(NUM, numEn); continue; }
      var p = tExato(ps[i]); if (p != null) { ps[i] = p; algum = true; } else faltou.push(ps[i]);
    }
    if (!algum) return null;
    faltou.forEach(function (x) { falta.add(x); });
    return ps.join("");
  }
  function molde(n) { var i = 0; return n.replace(NUM, function () { return "{" + i++ + "}"; }); }
  API.t = function (s) { var r = traduzir(String(s)); return r == null ? s : r; };
  API.faltando = function (texto) { return Array.from(texto ? falta.m.values() : falta.m.keys()).filter(function (s) { return /[A-Za-zÀ-ÖØ-öø-ÿ]{2}/.test(s); }).sort(); };

  // ---------- DOM ----------
  var PULA = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, CODE: 1, PRE: 1, KBD: 1 };
  var ATTR = ["title", "alt", "placeholder", "aria-label"], BLOCO = /^(P|LI|H[1-4]|TH|TD|FIGCAPTION|SUMMARY)$/;
  var feito = new WeakMap();
  function pular(el) {
    for (var e = el; e && e.nodeType === 1; e = e.parentNode) {
      if (PULA[e.nodeName.toUpperCase()] || e.hasAttribute("data-mbi-nao") || e.getAttribute("translate") === "no") return true;
    }
    return false;
  }
  function texto(nd) {
    var v = nd.nodeValue; if (!v || feito.get(nd) === v) return;
    if (pular(nd.parentNode)) return;
    var r = traduzir(v);
    if (r != null) {
      var a = v.match(/^\s*/)[0], z = v.match(/\s*$/)[0], novo = a + r + z;
      feito.set(nd, novo); if (novo !== v) nd.nodeValue = novo;
    } else feito.set(nd, v);
  }
  // página ainda carregando: o elemento está aberto (nada depois dele) e pode estar pela metade; espera o DOMContentLoaded
  function aberto(el) {
    if (document.readyState !== "loading") return false;
    for (var e = el; e; e = e.parentNode) if (e.nextSibling) return false;
    return true;
  }
  // bloco com marcação dentro: a chave do dicionário é o HTML inteiro
  function bloco(el) {
    if (!BLOCO.test(el.nodeName)) return false;
    if (aberto(el)) return true;
    if (!el.firstElementChild) return false;
    var h = el.innerHTML; if (h.length > 3000) return false;
    var r = tFixo(norm(h)); if (r == null) return false;
    el.setAttribute("data-mbi-nao", ""); el.innerHTML = r; el.querySelectorAll("a[href]").forEach(ligar); return true;
  }
  function atributos(el) {
    if (el.nodeName === "A") ligar(el);
    for (var i = 0; i < ATTR.length; i++) {
      var k = ATTR[i], v = el.getAttribute(k); if (!v) continue;
      var tag = "mbi" + k; if (el[tag] === v) continue;
      var r = traduzir(v); if (r != null && r !== v) { el[tag] = r; el.setAttribute(k, r); } else el[tag] = v;
    }
    if (el.nodeName === "INPUT" && /^(button|submit|reset)$/i.test(el.type) && el.value) { var t = traduzir(el.value); if (t) el.value = t; }
  }
  function varrer(raiz) {
    if (raiz.nodeType !== 9 && !raiz.isConnected) return;
    var pai = raiz.nodeType === 9 ? null : raiz.parentElement; pai = pai && pai.closest("p,li,h1,h2,h3,h4,th,td,figcaption,summary");
    if (pai && (pular(pai) || bloco(pai))) return;
    if (raiz.nodeType === 3) { texto(raiz); return; }
    if (raiz.nodeType !== 1 && raiz.nodeType !== 9 && raiz.nodeType !== 11) return;
    if (raiz.nodeType === 1) { if (pular(raiz) || bloco(raiz)) return; atributos(raiz); }
    var w = document.createTreeWalker(raiz, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) { return n.nodeType === 1 && (PULA[n.nodeName.toUpperCase()] || n.hasAttribute("data-mbi-nao") || bloco(n)) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT; }
    });
    var n; while ((n = w.nextNode())) { if (n.nodeType === 3) texto(n); else atributos(n); }
  }
  new MutationObserver(function (ms) {
    for (var i = 0; i < ms.length; i++) {
      var m = ms[i];
      if (m.type === "characterData") texto(m.target);
      else if (m.type === "attributes") { if (m.target.nodeType === 1 && !pular(m.target)) atributos(m.target); }
      else for (var j = 0; j < m.addedNodes.length; j++) varrer(m.addedNodes[j]);
    }
  }).observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTR });
  varrer(document.documentElement);
  document.addEventListener("DOMContentLoaded", function () { varrer(document.documentElement); });

  // ---------- canvas (Chart.js) e caixas de diálogo ----------
  var C = window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype;
  if (C) ["fillText", "strokeText", "measureText"].forEach(function (m) {
    var o = C[m]; C[m] = function (t) { var a = Array.prototype.slice.call(arguments); if (typeof t === "string") a[0] = API.t(t); return o.apply(this, a); };
  });
  ["alert", "confirm", "prompt"].forEach(function (m) { var o = window[m]; if (o) window[m] = function (t) { var a = Array.prototype.slice.call(arguments); a[0] = API.t(String(t)); return o.apply(window, a); }; });
})();
