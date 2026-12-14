/* Cabeçalho único das páginas do explorador de biomassa (MapBiomas Carbono).
   Gerado por scripts/montar_v2.py a partir de app2/topo_modelo.js; a logo vem da skill mapbiomas-logos
   (mapbiomas_logo.py --tema carbono --layout horizontal --css-vars mb). Não edite topo.js à mão.
   EDIÇÃO MANUAL (11/12/2026): carrega i18n-dict.js e i18n.js (tradução PT · ES · EN) logo depois do topo,
   antes dos scripts da página; 12/12/2026: páginas Integração e Transições no menu; página Destaques da série no menu; o painel da v1 é a página principal. Ao regenerar pelo montar_v2.py, refazer este trecho (procure "i18n").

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
    ["destaques", "Destaques", "destaques/", "As principais leituras do mapa, por ano e na série, prontas para baixar"],
    ["destaques-serie", "Destaques da série", "destaques-serie/", "Tendências e variação do carbono de 2013 a 2025: Brasil, biomas e coberturas"],
    ["municipios", "Municípios", "municipios/", "Cada município com uma cor só: carbono total e carbono por hectare"],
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
  var V1 = "integração v1 completa, com os três filtros";
  var DADOS = {
    "explorador": ["14/12/2026", V1], "integracao": ["14/12/2026", V1], "comparacao": ["14/12/2026", V1],
    "transicoes": ["14/12/2026", V1], "destaques": ["14/12/2026", V1], "destaques-serie": ["14/12/2026", V1], "municipios": ["14/12/2026", V1],
    "herbaceas": ["14/12/2026", "herbáceas v5; " + V1], "pastagem-lapig": ["14/12/2026", "LAPIG v5 e Global Pasture Watch; " + V1],
    "agricultura": ["14/12/2026", "Embrapa v2; " + V1], "florestas": ["11/12/2026", "mapas dos GTs e integração v1, contra GEDI e IFN"],
    "legenda": ["12/12/2026", "paleta usada em todos os mapas do site"]
  };
  // logo MapBiomas Carbono, Coleção Beta (modelo do usuário, 12/12/2026). Fica sobre branco no tema escuro.
  var MOS = ["M242 235L331 235L286.5 190ZM184 192L184 282L139 237ZM386 193L386 282L340 237.5ZM91 286L180 286L135.5 240ZM292 286L381 286L336.5 241ZM234 243L234 332L189 287.5ZM436 243L436 332L390 287.5ZM141 336L231 336L186 291ZM342 336L432 336L387 291ZM285 293L285 383L240 338ZM192 386L281 386L236.5 341ZM393 387L482 387L437.5 341ZM335 343L335 433L290 388ZM133 344L133 433L88 388.5ZM242 437L331 437L286.5 391ZM184 394L184 484L139 439ZM386 394L386 483L340 438.5Z", "M389 192L389 282L435 237ZM188 193L188 282L233 237.5ZM243 239L331 239L287 285ZM238 243L238 333L284 288ZM440 243L440 332L485 287.5ZM91 290L180 290L135.5 335ZM292 290L381 290L336.5 335ZM289 293L289 382L334 337.5ZM141 340L231 340L186 385ZM343 340L432 340L387.5 385ZM137 343L137 433L183 388ZM339 343L339 433L384 388ZM192 390L281 390L236.5 435ZM394 390L482 390L438 436ZM188 394L188 484L233 439ZM389 394L389 484L434 439ZM242 441L331 441L286.5 486Z"];
  var LOGO = "<svg class=\"mb-logo\" data-mbi-nao xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"80 182 992 312\" role=\"img\" aria-label=\"MapBiomas Carbono, Coleção Beta\"><path d=\"M242 235L331 235L286.5 190ZM184 192L184 282L139 237ZM386 193L386 282L340 237.5ZM91 286L180 286L135.5 240ZM292 286L381 286L336.5 241ZM234 243L234 332L189 287.5ZM436 243L436 332L390 287.5ZM141 336L231 336L186 291ZM342 336L432 336L387 291ZM285 293L285 383L240 338ZM192 386L281 386L236.5 341ZM393 387L482 387L437.5 341ZM335 343L335 433L290 388ZM133 344L133 433L88 388.5ZM242 437L331 437L286.5 391ZM184 394L184 484L139 439ZM386 394L386 483L340 438.5Z\" fill=\"#7fa99b\"/><path d=\"M389 192L389 282L435 237ZM188 193L188 282L233 237.5ZM243 239L331 239L287 285ZM238 243L238 333L284 288ZM440 243L440 332L485 287.5ZM91 290L180 290L135.5 335ZM292 290L381 290L336.5 335ZM289 293L289 382L334 337.5ZM141 340L231 340L186 385ZM343 340L432 340L387.5 385ZM137 343L137 433L183 388ZM339 343L339 433L384 388ZM192 390L281 390L236.5 435ZM394 390L482 390L438 436ZM188 394L188 484L233 439ZM389 394L389 484L434 439ZM242 441L331 441L286.5 486Z\" fill=\"#3b332e\"/><g fill=\"#3b332e\" font-family=\"Jost,Josefin Sans,sans-serif\"><text x=\"515\" y=\"341\" font-size=\"78\" font-weight=\"200\" fill=\"#797d7f\" textLength=\"158\">MAP</text><text x=\"677\" y=\"341\" font-size=\"78\" font-weight=\"450\" textLength=\"299\">BIOMAS</text><text x=\"517\" y=\"395\" font-size=\"36\" font-weight=\"400\" textLength=\"247\">[CARBONO]</text><path d=\"M792 360h272v43H792z\"/><text x=\"814\" y=\"390.5\" font-size=\"26\" font-weight=\"500\" fill=\"#fff\" textLength=\"228\">COLEÇÃO BETA</text></g></svg>";
  // a mesma logo no canvas, para as figuras baixadas: canto superior esquerdo (X, Y) e largura W
  window.MBLOGO = function (x, X, Y, W) {
    var e = W / 977; x.save(); x.translate(X - 88 * e, Y - 190 * e); x.scale(e, e); x.textAlign = "left";
    x.fillStyle = "#7fa99b"; x.fill(new Path2D(MOS[0])); x.fillStyle = "#3b332e"; x.fill(new Path2D(MOS[1])); x.fillRect(792, 360, 272, 43);
    [["MAP", 515, 341, 78, 200, "#797d7f", 158], ["BIOMAS", 677, 341, 78, 450, "#3b332e", 299], ["[CARBONO]", 517, 395, 36, 400, "#3b332e", 247], ["COLEÇÃO BETA", 814, 390.5, 26, 500, "#fff", 228]].forEach(function (t) {
      x.save(); x.font = t[4] + " " + t[3] + "px Jost,'Josefin Sans',sans-serif"; x.fillStyle = t[5]; var w = x.measureText(t[0]).width, g = (t[6] - w) / (t[0].length - 1);
      if ("letterSpacing" in x) { x.letterSpacing = g + "px"; x.fillText(t[0], t[1], t[2]); } else { x.translate(t[1], t[2]); x.scale(t[6] / w, 1); x.fillText(t[0], 0, 0); }
      x.restore(); });
    x.restore();
  };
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
    ".mbt-marca svg{height:68px;width:auto;flex:none;display:block}",
    ":root[data-theme=dark] .mb-logo{background:#fff;border-radius:8px}",
    ".mbt-pe{background:#fff;border-top:1px solid rgba(70,50,30,.14);color:#5b4a3b;font:400 .88rem/1.5 'Source Sans 3',system-ui,sans-serif;padding:22px 16px;display:flex;flex-wrap:wrap;gap:12px 32px;align-items:center;justify-content:center}.mbt-pe svg{width:300px;max-width:100%;height:auto;display:block}.mbt-pe p{margin:0;max-width:440px}.mbt-pe a{color:#1a7f37}",
    ".mbt-txt{border-left:1px solid var(--mbt-line);padding-left:14px;min-width:0}",
    ".mbt-txt b{display:block;font:600 1.05rem/1.2 Fraunces,Georgia,serif;color:var(--mbt-ink)}",
    ".mbt-txt span{display:block;font-size:.8rem;color:var(--mbt-ink2)}",
    ".mbt-nav{display:flex;gap:4px;flex-wrap:wrap;align-items:center}",
    ".mbt-nav a,.mbt-tema{border:1px solid var(--mbt-line);background:var(--mbt-bg);color:var(--mbt-ink2);border-radius:999px;padding:6px 12px;font:600 .8rem 'Source Sans 3',system-ui,sans-serif;text-decoration:none;white-space:nowrap;cursor:pointer}",
    ".mbt-nav a:hover,.mbt-tema:hover{color:var(--mbt-ink);border-color:var(--mbt-ink2)}",
    ".mbt-nav a[aria-current=page]{background:var(--mbt-ac);border-color:var(--mbt-ac);color:var(--mbt-on)}",
    ".mbt :focus-visible{outline:2px solid var(--mbt-ac);outline-offset:2px}",
    "@media (max-width:720px){.mbt-txt{display:none}.mbt-marca svg{height:60px}.mbt-nav{width:100%;flex-wrap:nowrap;overflow-x:auto;padding-bottom:2px}}",
  ].join("\n");
  // fonte do wordmark e favicon (só se a página ainda não tiver)
  function head(tag, attrs) { var e = document.createElement(tag); for (var k in attrs) e.setAttribute(k, attrs[k]); document.head.appendChild(e); }
  head("link", { rel: "stylesheet", href: "https://fonts.googleapis.com/css2?family=Jost:wght@200;400;450;500&family=Fraunces:opsz,wght@9..144,600&family=Source+Sans+3:wght@600&display=swap" });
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
  // rodapé com a logo, igual em todas as páginas
  document.addEventListener("DOMContentLoaded", function () {
    var f = document.createElement("footer"); f.className = "mbt-pe";
    f.innerHTML = LOGO + '<p>Plataforma beta, não oficial. Números preliminares do GT Carbono do MapBiomas. <a href="' + base + 'integracao/#datas">Data de cada dado</a></p>';
    document.body.appendChild(f);
    if (document.fonts) ["200", "400", "450", "500"].forEach(function (p) { document.fonts.load(p + " 20px Jost", "MAPBIOMAS[]ÇÃ"); });
  });
  var bt = document.getElementById("mbt-tema");
  if (bt) bt.onclick = function () {
    var t = raiz.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("carboncal:tema", t); } catch (e) {}
    aplicar(t); window.dispatchEvent(new CustomEvent("mb:tema", { detail: t }));
  };
  // i18n (edição manual): síncrono, para valer antes dos scripts da página
  // o dicionário é grande e só é baixado em espanhol ou inglês
  var lg = (new URLSearchParams(location.search).get("lang") || "").toLowerCase().slice(0, 2);
  if (!/^(pt|es|en)$/.test(lg)) { try { lg = localStorage.getItem("carboncal:lang"); } catch (e) {} }
  if (!window.MBI18N) document.write((/^(es|en)$/.test(lg) ? '<script src="' + base + 'i18n-dict.js?v=14"><\/script>' : "") + '<script src="' + base + 'i18n.js?v=12"><\/script>');
})();
