// FrotaLicita, página inicial: a frase ("vendo pneus... no Paraná") filtra as licitações abertas
// (dados em mapa.js), e o botão Básico/Pro muda o boletim de exemplo.
(function () {
  var $ = function (id) { return document.getElementById(id); };

  // boletim de exemplo
  document.querySelectorAll(".plano-troca button").forEach(function (b, _, todos) {
    b.addEventListener("click", function () {
      var pro = b.dataset.plano === "pro";
      todos.forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
      $("email").classList.toggle("essencial", !pro);
      $("plano-nota").textContent = pro ? "No Pro, cada licitação também traz a lista de documentos exigidos."
                                        : "No Básico, você recebe o resumo de cada licitação do seu estado.";
    });
  });

  var M = window.MAPA, sRamo = $("s-ramo"), sUf = $("s-uf");
  if (!M || !M.lista) { $("resposta").textContent = "Não deu para carregar a lista agora. Atualize a página para tentar de novo."; return; }

  var NOMES = { "Pneus": "pneus", "Peças": "peças", "Lubrificantes": "óleo e graxa", "Baterias": "baterias", "Manutenção": "manutenção" };
  var PREP = { AC: "no", AP: "no", AM: "no", BA: "na", CE: "no", DF: "no", ES: "no", MA: "no", MT: "no", MS: "no", PA: "no", PB: "na", PR: "no", PI: "no", RJ: "no", RN: "no", RS: "no", TO: "no" };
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
    sUf.appendChild(new Option(onde(uf), uf));
  });

  // mapa: quanto mais amarelo, mais licitações do ramo escolhido
  var mapa = $("mapa");
  mapa.setAttribute("viewBox", "0 0 " + M.w + " " + M.h);
  Object.keys(M.estados).forEach(function (uf) {
    var chao = document.createElementNS(svgNS, "path"), p = document.createElementNS(svgNS, "path");
    [chao, p].forEach(function (x) { x.setAttribute("d", M.estados[uf].d); });
    chao.setAttribute("class", "chao"); p.setAttribute("class", "uf");
    p.setAttribute("role", "button"); p.setAttribute("tabindex", "0");
    p.appendChild(document.createElementNS(svgNS, "title"));
    function escolhe() { sUf.value = sUf.value === uf ? "" : uf; mostra(); }
    p.addEventListener("click", escolhe);
    p.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolhe(); } });
    mapa.appendChild(chao); mapa.appendChild(p); paths[uf] = p;
  });

  // navegadores sem "field-sizing": ajusta a largura do campo ao texto escolhido
  var mede = document.createElement("canvas").getContext("2d");
  function largura(s) {
    if (window.CSS && CSS.supports("field-sizing", "content")) return;
    var c = getComputedStyle(s), px = parseFloat(c.fontSize);
    mede.font = c.fontWeight + " " + px + "px " + c.fontFamily;
    var t = s.options[s.selectedIndex].text;
    s.style.width = Math.ceil(mede.measureText(t).width - t.length * px * .035 + px * .86) + "px";
  }
  function ajusta() { largura(sRamo); largura(sUf); }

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

  function mostra() {
    var ramo = sRamo.value, uf = sUf.value, agora = new Date();
    var doRamo = M.lista.filter(function (l) { return l.ramo === ramo && fim(l) > agora; });
    var itens = doRamo.filter(function (l) { return !uf || l.uf === uf; });
    var porUf = {}, max = 1;
    doRamo.forEach(function (l) { porUf[l.uf] = (porUf[l.uf] || 0) + 1; max = Math.max(max, porUf[l.uf]); });
    Object.keys(paths).forEach(function (u) {
      var n = porUf[u] || 0, txt = M.estados[u].nome + ": " + n + plural(n, " licitação aberta", " licitações abertas");
      paths[u].style.setProperty("--f", n ? .22 + .78 * n / max : 0);
      paths[u].classList.toggle("ativo", u === uf);
      paths[u].setAttribute("aria-pressed", u === uf);
      paths[u].setAttribute("aria-label", txt);
      paths[u].firstChild.textContent = txt;
    });

    var r = $("resposta"), nome = NOMES[ramo], lista = $("lista"), mais = $("mais");
    r.textContent = ""; lista.textContent = ""; mais.textContent = "";
    if (itens.length) {
      var urg = itens.filter(function (l) { return dias(l) <= 1; }).length, vistos = {};
      // primeiro as que ainda dão tempo de preparar; as que fecham hoje ou amanhã vão para o fim. O mesmo aviso publicado duas vezes aparece uma vez só
      var ordem = itens.filter(function (l) { return dias(l) > 1; }).concat(itens.filter(function (l) { return dias(l) <= 1; }))
        .filter(function (l) { var k = l.uf + l.cid + l.valor + l.fim; return l.valor && vistos[k] ? false : (vistos[k] = true); });
      r.appendChild(cria("b", "", num(itens.length) + plural(itens.length, " licitação", " licitações")));
      r.appendChild(document.createTextNode(" de " + nome + plural(itens.length, " aberta agora ", " abertas agora ") + onde(uf) + "." +
        (urg ? " " + num(urg) + plural(urg, " fecha", " fecham") + " até amanhã." : "")));
      ordem.slice(0, QTD).forEach(function (l, i) { lista.appendChild(linha(l, i)); });
    } else {
      r.textContent = "Nenhuma licitação de " + nome + " aberta " + onde(uf) + " entre as publicadas nos últimos dias. Quando sair, o boletim avisa.";
      lista.appendChild(cria("li", "vazio", "Nada aberto aqui neste momento. Escolha outro estado no mapa ou veja o Brasil todo."));
    }
    if (itens.length > QTD) mais.appendChild(document.createTextNode("E mais " + num(itens.length - QTD) + ". No boletim, cada uma chega com o edital resumido. "));
    if (uf) { var a = cria("a", "", "Ver a página " + (PREP[uf] === "na" ? "da " : PREP[uf] ? "do " : "de ") + M.estados[uf].nome); a.href = "estados/" + uf.toLowerCase() + ".html"; mais.appendChild(a); }
    $("mapa-leg").textContent = "Quanto mais amarelo, mais licitações de " + nome + ". Toque num estado para filtrar. Fonte: PNCP, atualizado em " + M.atualizado + ".";
    ajusta();
  }

  sRamo.addEventListener("change", mostra);
  sUf.addEventListener("change", mostra);
  $("monta").addEventListener("submit", function (e) { e.preventDefault(); });
  document.querySelector("[data-leva-uf]").addEventListener("click", function () { if (sUf.value) $("uf-form").value = sUf.value; });
  window.addEventListener("resize", ajusta);
  if (document.fonts) document.fonts.ready.then(ajusta);
  mostra();
})();
