/* Cabeçalho único das páginas do explorador de biomassa (MapBiomas Carbono).
   Gerado por scripts/montar_v2.py a partir de app2/topo_modelo.js; a logo vem da skill mapbiomas-logos
   (mapbiomas_logo.py --tema carbono --layout horizontal --css-vars mb). Não edite topo.js à mão.
   EDIÇÃO MANUAL (11/12/2026): carrega i18n-dict.js e i18n.js (tradução PT · ES · EN) logo depois do topo,
   antes dos scripts da página; 12/12/2026: páginas Integração e Transições no menu; o painel da v1 é a página principal. Ao regenerar pelo montar_v2.py, refazer este trecho (procure "i18n").

   Uso em qualquer página da pasta explorador-biomassa (logo no começo do <body>):
     <div id="mb-topo"></div>
     <script src="../topo.js" data-pagina="herbaceas"></script>      (data-tema="nao" se a página não tiver tema escuro)
   O tema fica em localStorage "carboncal:tema" ("light" | "dark") e em <html data-theme>.
   Ao trocar, o topo dispara o evento "mb:tema" (detail = "light" | "dark") para a página redesenhar. */
(function () {
  "use strict";
  var s = document.currentScript, base = new URL(".", s.src).href;
  var atual = s.getAttribute("data-pagina") || "explorador", comTema = s.getAttribute("data-tema") !== "nao";
  // menu: todas as páginas da pasta explorador-biomassa
  var PAGINAS = [
    ["explorador", "Explorador", "", "Integração v1: filtrar, ver e baixar mapas, gráficos e tabelas"],
    ["integracao", "Integração", "integracao/", "Como a integração v1 foi feita e o que cada filtro mudou"],
    ["transicoes", "Transições", "transicoes/", "Onde a cobertura mudou, queimou ou teve corte, e o que o mapa mostra do carbono"],
    ["comparacao", "Comparação", "comparacao/", "O mapa integrado v1 ao lado dos mapas de referência"],
    ["herbaceas", "Herbáceas", "herbaceas/", "Campos e outras herbáceas nativas: do dado de campo ao mapa"],
    ["florestas", "Florestas", "florestas/", "Florestas e savanas: os mapas contra o GEDI e o inventário de campo"],
    ["pastagem-lapig", "Pastagem", "pastagem-lapig/", "Pastagem e mosaico de usos: da produtividade ao carbono"],
    ["agricultura", "Agricultura", "agricultura/", "Carbono da agricultura e da silvicultura por cultura e bioma"],
    ["massa-volume", "Massa e volume", "massa-volume/", "Uma leitura complementar do carbono acima do solo"],
    ["legenda", "Legenda", "legenda/", "Classes, códigos e cores do mapa de carbono"],
  ];
  // última atualização dos DADOS de cada página (dd/mm/aaaa) e o que ela mostra. Mudar aqui sempre que trocar os dados.
  var V1 = "integração v1 com o filtro FT01; FT02 e FT03 em processamento";
  var DADOS = {
    "explorador": ["12/12/2026", V1], "integracao": ["12/12/2026", V1], "comparacao": ["12/12/2026", V1],
    "transicoes": ["", "em processamento; depende dos filtros FT02 e FT03"],
    "herbaceas": ["12/12/2026", "herbáceas v5; " + V1], "pastagem-lapig": ["12/12/2026", "LAPIG uGPP v1; " + V1],
    "agricultura": ["12/12/2026", "Embrapa v2; " + V1], "florestas": ["11/12/2026", "mapas dos GTs e integração v1, contra GEDI e IFN"],
    "legenda": ["12/12/2026", "paleta usada em todos os mapas do site"]
  };
  var LOGO = "<svg aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 159.63 42\" width=\"159.63\" height=\"42\" role=\"img\" aria-label=\"MapBiomas Carbono\">\n<title>MapBiomas Carbono</title>\n<style>.mb-wm{font-family:'Josefin Sans','Montserrat',system-ui,sans-serif}</style>\n<path d=\"M15 3.424L15 14.576L9.424 9Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M15 3.424L20.576 9L15 14.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M21.424 9L27 3.424L32.576 9Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M21.424 9L32.576 9L27 14.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M39 3.424L39 14.576L33.424 9Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M39 3.424L44.576 9L39 14.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M3.424 15L9 9.424L14.576 15Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M3.424 15L14.576 15L9 20.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M21 9.424L21 20.576L15.424 15Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M21 9.424L26.576 15L21 20.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M27.424 15L33 9.424L38.576 15Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M27.424 15L38.576 15L33 20.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M45 9.424L45 20.576L39.424 15Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M45 9.424L50.576 15L45 20.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M9.424 21L15 15.424L20.576 21Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M9.424 21L20.576 21L15 26.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M27 15.424L27 26.576L21.424 21Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M27 15.424L32.576 21L27 26.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M33.424 21L39 15.424L44.576 21Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M33.424 21L44.576 21L39 26.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M9 21.424L9 32.576L3.424 27Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M9 21.424L14.576 27L9 32.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M15.424 27L21 21.424L26.576 27Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M15.424 27L26.576 27L21 32.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M33 21.424L33 32.576L27.424 27Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M33 21.424L38.576 27L33 32.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M39.424 27L45 21.424L50.576 27Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M39.424 27L50.576 27L45 32.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M15 27.424L15 38.576L9.424 33Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M15 27.424L20.576 33L15 38.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M21.424 33L27 27.424L32.576 33Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M21.424 33L32.576 33L27 38.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<path d=\"M39 27.424L39 38.576L33.424 33Z\" fill=\"var(--mb-claro, #6fcf8c)\"/>\n<path d=\"M39 27.424L44.576 33L39 38.576Z\" fill=\"var(--mb-escuro, #23b14d)\"/>\n<text x=\"55.2\" y=\"20.055\" font-size=\"16.8\" text-anchor=\"start\" textLength=\"101.43\" lengthAdjust=\"spacingAndGlyphs\" class=\"mb-wm\"><tspan font-weight=\"300\" fill=\"var(--mb-map, #797d7f)\">MAP</tspan><tspan font-weight=\"600\" fill=\"var(--mb-texto, #23b14d)\">BIOMAS</tspan></text>\n<text x=\"55.2\" y=\"34.545\" font-size=\"10.08\" text-anchor=\"start\" letter-spacing=\"0.454\" font-weight=\"300\" fill=\"var(--mb-tag, #23b14d)\" class=\"mb-wm\">[CARBONO]</text>\n</svg>\n";
  var css = [
    ".mbt{--mbt-bg:#fbf8f2;--mbt-ink:#2a2119;--mbt-ink2:#5b4a3b;--mbt-line:rgba(70,50,30,.14);--mbt-chip:#ece4d6;--mbt-ac:#1a7f37;--mbt-on:#fbf8f2;",
    "--mb-claro:#6fcf8c;--mb-escuro:#23b14d;--mb-map:#797d7f;--mb-texto:#23b14d;--mb-tag:#23b14d;font-family:'Source Sans 3',system-ui,'Segoe UI',sans-serif}",
    ":root[data-theme=dark] .mbt{--mbt-bg:#201b16;--mbt-ink:#f2ece2;--mbt-ink2:#cdbfac;--mbt-line:rgba(255,240,220,.12);--mbt-chip:#2a231c;--mbt-ac:#5fcf7c;--mbt-on:#16120e;",
    "--mb-claro:#8ed9a4;--mb-escuro:#2ad35c;--mb-map:#b5b0a8;--mb-texto:#2ad35c;--mb-tag:#2ad35c}",
    ".mbt-oficial{background:#7a3a10;color:#fff;font-size:.88rem;line-height:1.4;text-align:center;padding:8px 14px}",
    ".mbt-dados{background:var(--mbt-chip);color:var(--mbt-ink2);font-size:.82rem;text-align:center;padding:5px 12px}.mbt-dados a{color:inherit}",
    ".mbt-bar{background:var(--mbt-bg);border-bottom:1px solid var(--mbt-line)}",
    ".mbt-in{max-width:1400px;margin:0 auto;padding:10px max(16px,env(safe-area-inset-left,0px));display:flex;align-items:center;gap:10px 22px;flex-wrap:wrap}",
    ".mbt-marca{display:flex;align-items:center;gap:14px;min-width:0;text-decoration:none;color:inherit;flex:1 1 auto}",
    ".mbt-marca svg{height:42px;width:auto;flex:none;display:block}",
    ".mbt-txt{border-left:1px solid var(--mbt-line);padding-left:14px;min-width:0}",
    ".mbt-txt b{display:block;font:600 1.05rem/1.2 Fraunces,Georgia,serif;color:var(--mbt-ink)}",
    ".mbt-txt span{display:block;font-size:.8rem;color:var(--mbt-ink2)}",
    ".mbt-nav{display:flex;gap:4px;flex-wrap:wrap;align-items:center}",
    ".mbt-nav a,.mbt-tema{border:1px solid var(--mbt-line);background:var(--mbt-bg);color:var(--mbt-ink2);border-radius:999px;padding:6px 12px;font:600 .8rem 'Source Sans 3',system-ui,sans-serif;text-decoration:none;white-space:nowrap;cursor:pointer}",
    ".mbt-nav a:hover,.mbt-tema:hover{color:var(--mbt-ink);border-color:var(--mbt-ink2)}",
    ".mbt-nav a[aria-current=page]{background:var(--mbt-ac);border-color:var(--mbt-ac);color:var(--mbt-on)}",
    ".mbt :focus-visible{outline:2px solid var(--mbt-ac);outline-offset:2px}",
    "@media (max-width:720px){.mbt-txt{display:none}.mbt-marca svg{height:36px}.mbt-nav{width:100%;flex-wrap:nowrap;overflow-x:auto;padding-bottom:2px}}",
  ].join("\n");
  // fonte do wordmark e favicon (só se a página ainda não tiver)
  function head(tag, attrs) { var e = document.createElement(tag); for (var k in attrs) e.setAttribute(k, attrs[k]); document.head.appendChild(e); }
  if (!document.querySelector('link[href*="Josefin+Sans"]')) head("link", { rel: "stylesheet", href: "https://fonts.googleapis.com/css2?family=Josefin+Sans:wght@300;600&family=Fraunces:opsz,wght@9..144,600&family=Source+Sans+3:wght@600&display=swap" });
  if (!document.querySelector('link[rel="icon"]')) head("link", { rel: "icon", type: "image/svg+xml", href: base + "logo/favicon.svg" });
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  var raiz = document.documentElement;
  function lerTema() { try { return localStorage.getItem("carboncal:tema") || "light"; } catch (e) { return "light"; } }
  function aplicar(t) {
    raiz.dataset.theme = comTema && t === "dark" ? "dark" : "light";
    var b = document.getElementById("mbt-tema");
    if (b) { var esc = raiz.dataset.theme === "dark"; b.setAttribute("aria-pressed", esc); b.textContent = esc ? "◐ Tema claro" : "◐ Tema escuro"; }
  }
  var pg = PAGINAS.filter(function (p) { return p[0] === atual; })[0] || PAGINAS[0];
  var d = DADOS[atual] || ["", ""];
  var html = '<div class="mbt"><div class="mbt-oficial"><b>Plataforma beta, não oficial.</b> Os números são preliminares e podem mudar. Para dados oficiais, use a plataforma do MapBiomas Carbono quando ela for pública.</div>'
    + '<header class="mbt-bar"><div class="mbt-in">'
    + '<a class="mbt-marca" href="' + base + '" title="Explorador do carbono na biomassa">' + LOGO
    + '<span class="mbt-txt"><b>Explorador do carbono na biomassa</b><span>' + pg[3] + "</span></span></a>"
    + '<nav class="mbt-nav" aria-label="Páginas do explorador">'
    + PAGINAS.filter(function (p) { return !p[4]; }).map(function (p) { return '<a href="' + base + p[2] + '"' + (p[0] === atual ? ' aria-current="page"' : "") + ' title="' + p[3] + '">' + p[1] + "</a>"; }).join("")
    + (comTema ? '<button type="button" class="mbt-tema" id="mbt-tema" aria-pressed="false">◐ Tema escuro</button>' : "")
    + "</nav></div></header>"
    + (d[1] ? '<div class="mbt-dados">' + (d[0] ? "<b>Dados atualizados em " + d[0] + "</b> · " : "<b>Dados:</b> ") + d[1] + '. <a href="' + base + 'integracao/#datas">Data de cada dado</a></div>' : "") + "</div>";
  var alvo = document.getElementById("mb-topo");
  if (alvo) alvo.outerHTML = html; else s.insertAdjacentHTML("beforebegin", html);
  aplicar(lerTema());
  var bt = document.getElementById("mbt-tema");
  if (bt) bt.onclick = function () {
    var t = raiz.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("carboncal:tema", t); } catch (e) {}
    aplicar(t); window.dispatchEvent(new CustomEvent("mb:tema", { detail: t }));
  };
  // i18n (edição manual): síncrono, para valer antes dos scripts da página
  if (!window.MBI18N) document.write('<script src="' + base + 'i18n-dict.js?v=10"><\/script><script src="' + base + 'i18n.js?v=9"><\/script>');
})();
