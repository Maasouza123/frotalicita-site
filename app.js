// FrotaLicita: mapa das licitações abertas (dados em mapa.js) e troca de plano no boletim de exemplo.
(function () {
  var M = window.MAPA;
  var svgNS = "http://www.w3.org/2000/svg";
  var calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var mapa = document.getElementById("mapa");
  var feed = document.getElementById("feed");
  var painel = document.getElementById("painel");

  function moeda(v) {
    if (!v) return "valor não informado";
    if (v >= 1e6) return "R$ " + (v / 1e6).toFixed(1).replace(".", ",") + " mi";
    if (v >= 1e3) return "R$ " + Math.round(v / 1e3) + " mil";
    return "R$ " + Math.round(v);
  }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function el(tag, attrs) {
    var e = document.createElementNS(svgNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  // plano Essencial x Pro no boletim de exemplo
  var email = document.getElementById("email");
  var nota = document.getElementById("plano-nota");
  document.querySelectorAll(".plano-troca button").forEach(function (b) {
    b.addEventListener("click", function () {
      var pro = b.dataset.plano === "pro";
      document.querySelectorAll(".plano-troca button").forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      email.classList.toggle("essencial", !pro);
      nota.textContent = pro ? "No Pro, cada licitação também traz a lista de documentos exigidos."
                             : "No Essencial, você recebe o resumo de cada licitação do seu estado.";
    });
  });

  if (!M || !mapa) return;
  document.getElementById("total").textContent = num(M.total_abertas);
  document.getElementById("total-txt").textContent =
    "licitações de frota abertas nesta semana no Brasil, segundo o PNCP (atualizado em " + M.atualizado + ")";

  mapa.setAttribute("viewBox", "0 0 " + M.w + " " + M.h);
  var gEstados = el("g", {}), gPings = el("g", {});
  mapa.appendChild(gEstados); mapa.appendChild(gPings);

  var ativo = null;
  function mostrar(uf, path) {
    if (ativo) ativo.classList.remove("ativo");
    ativo = path; path.classList.add("ativo");
    var e = M.estados[uf], ab = M.abertas[uf] || 0, emp = M.empresas[uf] || 0;
    painel.innerHTML = "<h3>" + e.nome + "</h3>" +
      "<p><b>" + num(ab) + "</b> " + (ab === 1 ? "licitação de frota aberta" : "licitações de frota abertas") + " nesta semana</p>" +
      "<p><b>" + num(emp) + "</b> empresas venceram compras de frota desde setembro</p>" +
      "<p><a href=\"estados/" + uf.toLowerCase() + ".html\">Ver a página do estado</a></p>" +
      "<p><a href=\"#teste\" data-uf=\"" + uf + "\">Testar grátis com " + uf + "</a></p>";
    painel.hidden = false;
    painel.querySelector("[data-uf]").addEventListener("click", function () {
      var s = document.getElementById("uf-form"); if (s) s.value = uf;
    });
  }
  Object.keys(M.estados).forEach(function (uf) {
    var p = el("path", { d: M.estados[uf].d, "class": "uf", tabindex: "0", role: "button",
                         "aria-label": M.estados[uf].nome + ": " + (M.abertas[uf] || 0) + " licitações abertas" });
    p.addEventListener("click", function () { mostrar(uf, p); });
    p.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); mostrar(uf, p); } });
    gEstados.appendChild(p);
  });

  // ordem de entrada: alterna estados para o mapa acender pelo país todo
  var porUf = {}, fila = [];
  M.pings.forEach(function (p) { (porUf[p.uf] = porUf[p.uf] || []).push(p); });
  var ufs = Object.keys(porUf), algum = true;
  while (algum) {
    algum = false;
    ufs.forEach(function (u) { var x = porUf[u].shift(); if (x) { fila.push(x); algum = true; } });
  }

  function ponto(p, onda) {
    gPings.appendChild(el("circle", { cx: p.x, cy: p.y, r: 4.2, "class": "ping" }));
    if (onda) {
      var o = el("circle", { cx: p.x, cy: p.y, r: 4.2, "class": "onda" });
      gPings.appendChild(o);
      setTimeout(function () { o.remove(); }, 1700);
    }
  }
  function noFeed(p) {
    var d = document.createElement("div");
    d.className = "lic";
    d.innerHTML = "<b>" + p.ramo + ", " + p.cid + "/" + p.uf + "</b><span>" + moeda(p.valor) +
      (p.prazo ? ", propostas até " + p.prazo : "") + "</span>";
    feed.insertBefore(d, feed.firstChild);
    while (feed.children.length > 3) feed.lastChild.remove();
  }

  if (calmo) {
    fila.forEach(function (p) { ponto(p, false); });
    fila.slice(0, 3).reverse().forEach(noFeed);
    return;
  }

  // uma sequência só: o mapa acende rápido no começo e depois segue no ritmo de um feed
  var i = 0, visivel = true, timer = null;
  function passo() {
    if (!visivel || document.hidden) { timer = setTimeout(passo, 600); return; }
    if (i < fila.length) {
      ponto(fila[i], true);
      if (i % 8 === 0) noFeed(fila[i]);
      i++;
      timer = setTimeout(passo, 70);
    } else {
      var p = fila[Math.floor(Math.random() * fila.length)];
      var o = el("circle", { cx: p.x, cy: p.y, r: 4.2, "class": "onda" });
      gPings.appendChild(o); setTimeout(function () { o.remove(); }, 1700);
      noFeed(p);
      timer = setTimeout(passo, 3200);
    }
  }
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (es) { visivel = es[0].isIntersecting; }).observe(mapa);
  }
  setTimeout(passo, 400);
})();
