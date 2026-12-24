// FrotaLicita, página inicial: mapa ao vivo na capa, filtros das licitações abertas
// (dados em mapa.js) e o botão Básico/Pro/Completo do boletim de exemplo.
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // boletim de exemplo
  var NOTAS = {
    basico: "No Básico, você recebe o resumo de cada licitação do seu estado.",
    pro: "No Pro, cada licitação também traz a lista de documentos exigidos, em até 3 estados.",
    completo: "No Completo, você recebe tudo do Pro em todos os estados e, toda semana, a lista das atas que estão vencendo."
  };
  document.querySelectorAll(".plano-troca button").forEach(function (b, _, todos) {
    b.addEventListener("click", function () {
      var k = b.dataset.plano;
      todos.forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      $("email").classList.toggle("essencial", k === "basico");
      $("email").classList.toggle("completo", k === "completo");
      $("plano-nota").textContent = NOTAS[k];
    });
  });

  // o conteúdo surge ao rolar
  if (!calmo && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); e.target.classList.add("visto"); } });
    }, { threshold: .08 });
    [".boletim .lado", ".email", ".plano", ".estrada li", "#como .grande", ".previa", ".fatos > div", ".cadastro > *", "#perguntas details"].forEach(function (sel) {
      document.querySelectorAll(sel).forEach(function (el, i) { el.classList.add("surge"); el.style.setProperty("--atraso", (i % 4) * .08 + "s"); io.observe(el); });
    });
  }

  var M = window.MAPA, sUf = $("s-uf"), botoes = document.querySelectorAll("#ramos button"), ramo = "";
  if (!M || !M.lista) { $("resposta").textContent = "Não deu para carregar a lista agora. Atualize a página para tentar de novo."; return; }

  // nome no texto; "base": produto que quase nunca tem licitação só dele e vem dentro das gerais
  var RAMO = {
    "": { nome: "frota" }, pecas: { nome: "peças" }, pneus: { nome: "pneus e câmaras" }, baterias: { nome: "baterias" }, oleo: { nome: "óleo e graxa" },
    oficina: { nome: "oficina e manutenção" }, pesadas: { nome: "máquinas pesadas" },
    freios: { nome: "freios e suspensão", base: ["pecas", "oficina"] }, motor: { nome: "motor, câmbio e embreagem", base: ["pecas", "oficina"] },
    filtros: { nome: "filtros", base: ["pecas"] }, eletrica: { nome: "elétrica", base: ["pecas", "oficina"] }, funilaria: { nome: "funilaria e pintura", base: ["oficina"] }
  };
  var PREP = { AC: "no", AP: "no", AM: "no", BA: "na", CE: "no", DF: "no", ES: "no", MA: "no", MT: "no", MS: "no", PA: "no", PB: "na", PR: "no", PI: "no", RJ: "no", RN: "no", RS: "no", TO: "no" };
  var RAMOS_AVISO = { "Pneus": "Pneus", "Peças": "Peças", "Lubrificantes": "Óleo e graxa", "Baterias": "Baterias", "Manutenção": "Manutenção", "Frota": "Frota" };
  var QTD = 6, svgNS = "http://www.w3.org/2000/svg", paths = {};
  function num(n) { return n.toLocaleString("pt-BR"); }
  function onde(uf) { return uf ? (PREP[uf] || "em") + " " + M.estados[uf].nome : "em todo o Brasil"; }
  function moeda(v) {
    if (!v) return "Não informado";
    if (v >= 1e6) return "R$ " + (v / 1e6).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " mi";
    return v >= 1e3 ? "R$ " + num(Math.round(v / 1e3)) + " mil" : "R$ " + num(v);
  }
  // prazos vêm no horário de Brasília; comparar assim funciona em qualquer fuso
  function fim(l) { return new Date(l.fim + ":00-03:00"); }
  function diaBr(d) { return Math.floor((d.getTime() - 3 * 36e5) / 864e5); }
  function dias(l) { return diaBr(fim(l)) - diaBr(new Date()); }
  function plural(n, a, b) { return n === 1 ? a : b; }
  function cria(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }

  Object.keys(M.estados).sort(function (a, b) { return M.estados[a].nome.localeCompare(M.estados[b].nome, "pt-BR"); }).forEach(function (uf) {
    sUf.appendChild(new Option(M.estados[uf].nome, uf));
  });

  // mapa: cada ponto é uma licitação aberta
  var mapa = $("mapa"), agora0 = new Date(), abertas = M.lista.filter(function (l) { return fim(l) > agora0; });
  function svg(tag, attrs) { var e = document.createElementNS(svgNS, tag); Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); }); return e; }
  mapa.setAttribute("viewBox", "0 0 " + M.w + " " + M.h);
  var chao = mapa.appendChild(svg("g", { "class": "estados" }));
  Object.keys(M.estados).forEach(function (uf, i) {
    var p = svg("path", { d: M.estados[uf].d, "class": "uf", role: "button", tabindex: "0" });
    p.style.setProperty("--i", i);
    p.appendChild(svg("title", {}));
    function escolhe() {
      sUf.value = sUf.value === uf ? "" : uf; mostra();
      if (sUf.value) $("abertas").scrollIntoView({ behavior: calmo ? "auto" : "smooth" });
    }
    p.addEventListener("click", escolhe);
    p.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolhe(); } });
    chao.appendChild(p); paths[uf] = p;
  });
  var noMapa = abertas.filter(function (l) { return l.x != null; });
  noMapa.forEach(function (l, i) {
    l.ponto = svg("circle", { cx: l.x, cy: l.y, r: 6.5, "class": "ponto-lic" });
    l.ponto.style.setProperty("--i", i);
    mapa.appendChild(l.ponto);
  });
  $("mapa-leg").textContent = "licitações de frota abertas agora. Cada ponto é uma delas, e o verde é mais forte onde há mais. Toque no seu estado. Fonte: PNCP, " + M.atualizado + ".";
  $("total").textContent = num(abertas.length);

  // uma licitação de cada vez chama a atenção no mapa e aparece no aviso
  var aviso = $("aviso"), parado = false, naTela = true, vez = 0;
  var fila = noMapa.filter(function (l) { return dias(l) > 1; }).sort(function () { return Math.random() - .5; });
  function anuncia() {
    if (parado || !naTela || document.hidden || !fila.length) return;
    var l = fila[vez++ % fila.length], o = svg("circle", { cx: l.x, cy: l.y, r: 12, "class": "onda" });
    mapa.appendChild(o); setTimeout(function () { o.remove(); }, 1900);
    aviso.hidden = false;
    aviso.children[0].textContent = l.cid + "/" + l.uf;
    aviso.children[1].textContent = RAMOS_AVISO[l.ramo] + (l.valor ? ", " + moeda(l.valor) : "") + ". Fecha em " + dias(l) + " dias.";
    aviso.classList.remove("troca"); void aviso.offsetWidth; aviso.classList.add("troca");
  }
  function onda() { // ondas menores, sem aviso, para o mapa todo ficar vivo
    if (parado || !naTela || document.hidden || !noMapa.length) return;
    var l = noMapa[Math.floor(Math.random() * noMapa.length)], o = svg("circle", { cx: l.x, cy: l.y, r: 7, "class": "onda" });
    o.style.stroke = "var(--y)"; mapa.appendChild(o); setTimeout(function () { o.remove(); }, 1900);
  }
  if (!calmo) {
    var t0 = null, total = $("total");
    (function conta(t) {
      if (t && !t0) t0 = t;
      var k = t ? Math.min(1, (t - t0) / 1500) : 0;
      total.textContent = num(Math.round(abertas.length * (1 - Math.pow(1 - k, 3))));
      if (k < 1) requestAnimationFrame(conta);
    })();
    if ("IntersectionObserver" in window) new IntersectionObserver(function (es) { naTela = es[0].isIntersecting; }).observe(mapa);
    setTimeout(anuncia, 1800); setInterval(anuncia, 4200); setInterval(onda, 520);
    $("pausa").hidden = false;
    $("pausa").addEventListener("click", function () {
      parado = !parado; document.querySelector(".capa").classList.toggle("parado", parado);
      this.textContent = parado ? "Retomar movimento" : "Pausar movimento";
    });
  }

  function linha(l, i) {
    var li = cria("li"), d = dias(l), pl = cria("div", "placa" + (d <= 1 ? " ja" : "")), n = cria("span");
    li.style.setProperty("--i", i);
    if (d <= 0) n.textContent = "hoje";
    else if (d === 1) n.textContent = "amanhã";
    else { n.textContent = d; n.appendChild(cria("small", "", "dias")); }
    if (d === 1) n.style.fontSize = "13px";
    pl.appendChild(n);
    pl.setAttribute("role", "img");
    pl.setAttribute("aria-label", d <= 0 ? "Fecha hoje" : d === 1 ? "Fecha amanhã" : "Fecha em " + d + " dias");
    var meio = cria("div");
    meio.appendChild(cria("div", "onde", l.cid + "/" + l.uf));
    meio.appendChild(cria("div", "oq", l.obj));
    var v = cria("div", "val", moeda(l.valor));
    v.appendChild(cria("small", "", "até " + l.fim.slice(8, 10) + "/" + l.fim.slice(5, 7) + ", " + +l.fim.slice(11, 13) + "h" + l.fim.slice(14, 16).replace("00", "")));
    li.appendChild(pl); li.appendChild(meio); li.appendChild(v);
    return li;
  }

  function tem(l, k) { return !k || l.t.indexOf(k) >= 0; }
  function mostra() {
    var uf = sUf.value, agora = new Date(), R = RAMO[ramo];
    function geral(l) { return !tem(l, ramo) && (R.base || []).some(function (b) { return tem(l, b); }); }
    var doRamo = abertas.filter(function (l) { return fim(l) > agora && (tem(l, ramo) || geral(l)); });
    var itens = doRamo.filter(function (l) { return !uf || l.uf === uf; }), exatas = itens.filter(function (l) { return tem(l, ramo); });
    var porUf = {}, max = 1;
    doRamo.forEach(function (l) { porUf[l.uf] = (porUf[l.uf] || 0) + 1; max = Math.max(max, porUf[l.uf]); });
    Object.keys(paths).forEach(function (u) {
      var n = porUf[u] || 0, txt = M.estados[u].nome + ": " + n + plural(n, " licitação aberta", " licitações abertas");
      paths[u].style.setProperty("--f", Math.round(100 * Math.sqrt(n / max)) + "%"); // quanto mais licitações, mais forte o verde
      paths[u].classList.toggle("ativo", u === uf);
      paths[u].setAttribute("aria-pressed", u === uf);
      paths[u].setAttribute("aria-label", txt);
      paths[u].firstChild.textContent = txt;
    });
    noMapa.forEach(function (l) { l.ponto.classList.toggle("sel", !!uf && l.uf === uf); });

    var r = $("resposta"), lista = $("lista"), mais = $("mais");
    r.textContent = ""; lista.textContent = ""; mais.textContent = "";
    if (itens.length) {
      var urg = itens.filter(function (l) { return dias(l) <= 1; }).length, vistos = {};
      // primeiro as que citam o produto e ainda dão tempo de preparar; as que fecham hoje ou amanhã vão para o fim.
      // O mesmo aviso publicado duas vezes aparece uma vez só
      function peso(l) { return (dias(l) <= 1 ? 2 : 0) + (tem(l, ramo) ? 0 : 1); }
      var ordem = itens.map(function (l, i) { return [peso(l), i, l]; }).sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).map(function (x) { return x[2]; })
        .filter(function (l) { var k = l.uf + l.cid + l.valor + l.fim; return l.valor && vistos[k] ? false : (vistos[k] = true); });
      if (R.base) {
        r.appendChild(cria("b", "", num(itens.length) + plural(itens.length, " licitação", " licitações")));
        r.appendChild(document.createTextNode(" de peças e manutenção " + plural(itens.length, "aberta ", "abertas ") + onde(uf) + ". " +
          (exatas.length ? num(exatas.length) + plural(exatas.length, " cita ", " citam ") + R.nome + " já no título; nas outras" : "Nenhuma cita " + R.nome + " no título") +
          (exatas.length ? ", o item pode estar na lista do edital." : ", mas o item pode estar na lista do edital, junto com outras peças.")));
      } else {
        r.appendChild(cria("b", "", num(itens.length) + plural(itens.length, " licitação", " licitações")));
        r.appendChild(document.createTextNode(" de " + R.nome + plural(itens.length, " aberta agora ", " abertas agora ") + onde(uf) + "." +
          (urg ? " " + num(urg) + plural(urg, " fecha", " fecham") + " até amanhã." : "")));
      }
      ordem.slice(0, QTD).forEach(function (l, i) { lista.appendChild(linha(l, i)); });
      if (ordem.length > QTD) mais.appendChild(document.createTextNode("E mais " + num(ordem.length - QTD) + ". No boletim, cada uma chega com o edital resumido. "));
    } else {
      r.textContent = "Nenhuma licitação de " + R.nome + " aberta " + onde(uf) + " entre as publicadas nos últimos dias. Quando sair, o boletim avisa.";
      lista.appendChild(cria("li", "vazio", "Nada aberto aqui neste momento. Escolha outro estado ou veja o Brasil todo."));
    }
    if (uf) { var a = cria("a", "", "Ver a página " + (PREP[uf] === "na" ? "da " : PREP[uf] ? "do " : "de ") + M.estados[uf].nome); a.href = "estados/" + uf.toLowerCase() + ".html"; mais.appendChild(a); }
  }

  botoes.forEach(function (b) {
    b.addEventListener("click", function () {
      ramo = b.dataset.t;
      botoes.forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      mostra();
    });
  });
  sUf.addEventListener("change", mostra);
  document.querySelector("[data-leva-uf]").addEventListener("click", function () { if (sUf.value) $("uf-form").value = sUf.value; });
  mostra();
})();
