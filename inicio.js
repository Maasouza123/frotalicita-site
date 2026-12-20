// Prévia do painel de preços e do calendário na página inicial (dados em inicio-dados.js)
(function () {
  const D = window.INICIO;
  if (!D) return;
  const $ = (id) => document.getElementById(id);
  const brl = (v) => "R$ " + v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const mi = (v) => v >= 1e6 ? "R$ " + (v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " mi" : "R$ " + Math.round(v / 1e3).toLocaleString("pt-BR") + " mil";
  const NOME = { pneu: "Pneus", bateria: "Baterias", lubrificante: "Óleo de motor", pecas: "Peças e manutenção" };
  const ROT = { pneu: "Medida", bateria: "Amperagem", lubrificante: "Viscosidade" };
  const MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

  function troca(caixa, opcoes, atual, aoMudar) {
    caixa.textContent = "";
    opcoes.forEach((k) => {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = NOME[k] || k; b.setAttribute("aria-pressed", k === atual);
      b.addEventListener("click", () => { caixa.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b)); aoMudar(k); });
      caixa.appendChild(b);
    });
  }

  // preços
  const P = D.precos, prods = Object.keys(P);
  let prod = prods[0];
  const fM = $("pp-medida");
  function medidas() {
    fM.textContent = "";
    P[prod].forEach((m, i) => { const o = document.createElement("option"); o.value = i; o.textContent = m.m; fM.appendChild(o); });
    fM.parentElement.querySelector("span").textContent = ROT[prod] || "Medida";
    precos();
  }
  function precos() {
    const m = P[prod][+fM.value || 0], litro = prod === "lubrificante";
    const suf = litro ? " /litro" : "";
    $("pp-venc").textContent = brl(m.venc) + suf;
    $("pp-est").textContent = m.est ? brl(m.est) + suf : "–";
    $("pp-desc").textContent = m.est ? Math.round((1 - m.venc / m.est) * 100) + "%" : "–";
    $("pp-sub").textContent = `Preço mediano que venceu, por estado (${m.m})`;
    $("pp-n").textContent = `${m.n.toLocaleString("pt-BR")} itens homologados em ${m.cid} cidades.`;
    $("pp-link").href = "painel-exemplo.html#" + prod;
    const caixa = $("pp-barras"); caixa.textContent = "";
    const max = Math.max(...m.ufs.map((u) => u[1]));
    m.ufs.forEach(([uf, v, n]) => {
      const l = document.createElement("div"); l.className = "barra"; l.setAttribute("role", "listitem");
      l.setAttribute("aria-label", `${uf}: ${brl(v)}${suf}, ${n} itens`);
      l.innerHTML = `<span class="uf">${uf}</span><span class="trilho"><i style="width:${(v / max) * 100}%"></i></span><span class="valor">${brl(v)}</span>`;
      caixa.appendChild(l);
    });
  }
  if (prods.length) {
    troca($("pp-prod"), prods, prod, (k) => { prod = k; medidas(); });
    fM.addEventListener("change", precos);
    medidas();
  } else $("previa-precos").hidden = true;

  // calendário
  const C = D.calendario, ramos = ["todos", "pneu", "bateria", "lubrificante", "pecas"];
  NOME.todos = "Todos";
  function cal(r) {
    const lista = r === "todos" ? Object.keys(C.ramos) : [r];
    const porMes = C.meses.map((k) => lista.reduce((a, x) => [a[0] + C.ramos[x][k][0], a[1] + C.ramos[x][k][1]], [0, 0]));
    const tot = porMes.reduce((a, x) => [a[0] + x[0], a[1] + x[1]], [0, 0]);
    $("pc-n").textContent = tot[0].toLocaleString("pt-BR");
    $("pc-v").textContent = mi(tot[1]);
    const caixa = $("pc-colunas"); caixa.textContent = "";
    const max = Math.max(1, ...porMes.map((x) => x[0]));
    C.meses.forEach((k, i) => {
      const n = porMes[i][0], mes = MES[+k.slice(5) - 1] + (i === 0 ? " (do dia " + new Date().getDate() + " em diante)" : "");
      const c = document.createElement("div"); c.className = "coluna"; c.setAttribute("role", "listitem");
      c.setAttribute("aria-label", `${mes}: ${n} atas`);
      c.innerHTML = `<span class="qtd">${n}</span><span class="poste"><i style="height:${(n / max) * 100}%"></i></span><span class="mes">${MES[+k.slice(5) - 1]}</span>`;
      caixa.appendChild(c);
    });
  }
  troca($("pc-ramo"), ramos, "todos", cal);
  cal("todos");
})();
