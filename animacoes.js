// FrotaLicita: animações da página inicial. Com "reduzir movimento" ligado, só esmaece (sem deslocar).
(function () {
  var raiz = document.documentElement;
  var calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  raiz.classList.add("js-anim");
  if (calmo) raiz.classList.add("calmo");
  var M = window.MAPA;

  function quandoVisivel(el, fn, limiar) {
    if (!el) return;
    if (!("IntersectionObserver" in window)) { fn(); return; }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.disconnect(); fn(); } });
    }, { threshold: limiar || 0.25 });
    io.observe(el);
  }

  // 1. contador do topo: conta de 0 até o total
  function contar(el, fim, ms, fmt) {
    var t0 = null;
    function f(t) {
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / ms), v = fim * (1 - Math.pow(1 - k, 3));
      el.textContent = fmt(v);
      if (k < 1) requestAnimationFrame(f);
    }
    requestAnimationFrame(f);
  }
  var milhar = function (v) { return String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); };
  var total = document.getElementById("total");
  if (total && M) contar(total, M.total_abertas, 1600, milhar);

  // 2. faixa "abertas agora": licitações reais do mapa
  var trilho = document.getElementById("ticker");
  if (trilho && M && M.pings.length) {
    var lista = M.pings.slice().sort(function () { return Math.random() - .5; }).slice(0, 24);
    var moeda = function (v) {
      if (!v) return "";
      if (v >= 1e6) return "R$ " + (v / 1e6).toFixed(1).replace(".", ",") + " mi";
      if (v >= 1e3) return "R$ " + Math.round(v / 1e3) + " mil";
      return "R$ " + Math.round(v);
    };
    var html = lista.map(function (p) {
      return "<span><b>" + p.ramo + "</b> · " + p.cid + "/" + p.uf + (p.valor ? " · <em>" + moeda(p.valor) + "</em>" : "") +
        (p.prazo ? " · até " + p.prazo : "") + "</span>";
    }).join("");
    trilho.innerHTML = html + html; // duas cópias: o laço fica contínuo
    trilho.style.setProperty("--dur", Math.max(40, lista.length * 4.5) + "s");
  }

  // 3. surgir ao rolar
  var grupos = [".ramos li", "section h2", ".boletim .lado > p", ".passo", ".madrugada", ".grande", ".servico", ".plano",
                ".cadastro", "#perguntas details", ".ver-painel"];
  grupos.forEach(function (sel) {
    document.querySelectorAll(sel).forEach(function (el, i) {
      if (el.closest(".hero")) return;
      el.classList.add("revela");
      el.style.setProperty("--atraso", (i % 4) * 0.09 + "s");
      quandoVisivel(el, function () { el.classList.add("visto"); }, 0.12);
    });
  });

  // 4. boletim chegando: notificação, depois o e-mail
  var notif = document.getElementById("notif"), email = document.getElementById("email");
  quandoVisivel(email, function () {
    if (notif) notif.classList.add("chegou");
    setTimeout(function () { email.classList.add("chegou"); }, calmo ? 0 : 250);
  }, 0.2);

  // 5. madrugada: o relógio anda de 04:07 a 06:58 e acende os passos
  var hora = document.getElementById("hora"), txt = document.getElementById("hora-txt"),
      prog = document.getElementById("prog"), passos = document.querySelectorAll(".passo");
  var fases = [ // minuto desde 04:00, texto, passo aceso
    [7, "o robô começa a coletar", 0], [25, "lendo as publicações do PNCP", 0], [70, "separando as licitações de frota", 1],
    [100, "a IA está lendo os editais", 2], [165, "montando o boletim de cada estado", 3], [178, "boletim enviado ✓", 3]];
  function rodaMadrugada() {
    var ini = 7, fim = 178, dur = calmo ? 1 : 7000, t0 = null, visivel = true;
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (es) { visivel = es[0].isIntersecting; }).observe(hora);
    }
    function quadro(t) {
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / dur), m = Math.round(ini + (fim - ini) * k);
      hora.textContent = "0" + (4 + Math.floor(m / 60)) + ":" + ("0" + (m % 60)).slice(-2);
      prog.style.width = (k * 100) + "%";
      var f = fases[0];
      fases.forEach(function (x) { if (m >= x[0]) f = x; });
      if (txt.textContent !== f[1]) txt.textContent = f[1];
      passos.forEach(function (p, i) { p.classList.toggle("aceso", i <= f[2] && m >= 10); });
      if (k < 1) { requestAnimationFrame(quadro); return; }
      // recomeça depois de uma pausa, se a seção ainda estiver na tela
      if (calmo) return;
      setTimeout(function espera() {
        if (!visivel || document.hidden) { setTimeout(espera, 800); return; }
        t0 = null; requestAnimationFrame(quadro);
      }, 3500);
    }
    requestAnimationFrame(quadro);
  }
  if (hora && prog) quandoVisivel(document.querySelector(".madrugada"), rodaMadrugada, 0.4);

  // 6. números dos relatórios: contam ao aparecer
  document.querySelectorAll(".servico .dado b").forEach(function (b) {
    var m = b.textContent.match(/^(.*?)([\d.]+(?:,\d+)?)(.*)$/);
    if (!m) return;
    var dec = (m[2].split(",")[1] || "").length, alvo = parseFloat(m[2].replace(/\./g, "").replace(",", "."));
    var fmt = function (v) {
      var s = v.toFixed(dec).split("."), int = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".");
      return m[1] + int + (dec ? "," + s[1] : "") + m[3];
    };
    b.style.fontVariantNumeric = "tabular-nums";
    b.textContent = fmt(0);
    quandoVisivel(b, function () { contar(b, alvo, 1400, fmt); }, 0.6);
  });
})();
