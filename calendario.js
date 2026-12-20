// Calendário de oportunidades (amostra fixa em calendario-amostra.js, gerada por ferramentas/gerar_amostras.py)
// atas: [ramo, uf, cidade, orgao, objeto, fim(AAAA-MM-DD), valor]
// pca:  [ramo, uf, cidade, orgao, mes(AAAA-MM), valor, itens]
(function () {
  const C = window.CALENDARIO;
  if (!C) return;
  const $ = (id) => document.getElementById(id);
  const RAMO = { pneu: "Pneus", bateria: "Baterias", lubrificante: "Lubrificantes", pecas: "Peças" };
  const NOMES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  const nomeMes = (m) => NOMES[+m.slice(5, 7) - 1] + " " + m.slice(0, 4);
  const curto = (m) => NOMES[+m.slice(5, 7) - 1].slice(0, 3) + "/" + m.slice(2, 4);
  const num = (v) => v.toLocaleString("pt-BR");
  const brlC = (v) => v >= 1e6 ? "R$ " + (v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " mi"
    : v >= 1e3 ? "R$ " + Math.round(v / 1e3).toLocaleString("pt-BR") + " mil" : "R$ " + Math.round(v).toLocaleString("pt-BR");
  const brl0 = (v) => "R$ " + Math.round(v).toLocaleString("pt-BR");
  const dataBR = (s) => s.slice(8, 10) + "/" + s.slice(5, 7) + "/" + s.slice(0, 4);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // meses: do mês atual até dezembro do ano do PCA
  const ini = C.gerado.slice(0, 7);
  const meses = [];
  for (let d = new Date(+ini.slice(0, 4), +ini.slice(5, 7) - 1, 1); meses.length < 14; d.setMonth(d.getMonth() + 1)) {
    const m = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
    meses.push(m);
    if (m.endsWith("-12") && m > ini) break;
  }

  let uf = C.inicial !== undefined ? C.inicial : "PR", ramo = "", mes = null, todosA = false, todosP = false;
  const fU = $("f-uf");
  const ufs = {};
  C.atas.forEach((a) => (ufs[a[1]] = (ufs[a[1]] || 0) + 1));
  C.pca.forEach((p) => (ufs[p[1]] = (ufs[p[1]] || 0) + 1));
  if (!C.amostra) { const o0 = document.createElement("option"); o0.value = ""; o0.textContent = "Todos os estados"; fU.appendChild(o0); }
  Object.keys(ufs).sort().forEach((u) => { const o = document.createElement("option"); o.value = u; o.textContent = u; fU.appendChild(o); });
  const q = new URLSearchParams(location.search);
  if (q.has("uf") && (ufs[q.get("uf")] || (q.get("uf") === "" && !C.amostra))) uf = q.get("uf");
  if (C.amostra) uf = C.amostra;
  if (RAMO[q.get("ramo")]) ramo = q.get("ramo");
  fU.value = uf;

  const filtroA = () => C.atas.filter((a) => (!uf || a[1] === uf) && (!ramo || a[0] === ramo));
  const filtroP = () => C.pca.filter((p) => (!uf || p[1] === uf) && (!ramo || p[0] === ramo));

  function tudo() {
    document.querySelectorAll(".prod button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.r === ramo));
    history.replaceState(null, "", "?" + new URLSearchParams({ uf, ...(ramo ? { ramo } : {}) }));
    const A = filtroA(), P = filtroP();
    const orgs = new Set(P.map((p) => p[1] + p[3]));
    $("k-atas").textContent = num(A.length);
    $("k-atas-d").textContent = `até ${nomeMes(meses[meses.length - 1])}`;
    $("k-atas-v").textContent = brlC(A.reduce((s, a) => s + a[6], 0));
    $("k-pca").textContent = num(orgs.size);
    $("k-pca-v").textContent = brlC(P.reduce((s, p) => s + p[5], 0));

    const porA = {}, porP = {};
    A.forEach((a) => (porA[a[5].slice(0, 7)] = (porA[a[5].slice(0, 7)] || 0) + 1));
    P.forEach((p) => (porP[p[4]] = (porP[p[4]] || 0) + p[5]));
    const maxA = Math.max(1, ...meses.map((m) => porA[m] || 0)), maxP = Math.max(1, ...meses.map((m) => porP[m] || 0));
    if (!mes) mes = meses.find((m) => porA[m] || porP[m]) || meses[0];
    const box = $("meses");
    box.textContent = "";
    meses.forEach((m) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "mes"; b.setAttribute("aria-pressed", m === mes);
      const na = porA[m] || 0, vp = porP[m] || 0;
      b.setAttribute("aria-label", `${nomeMes(m)}: ${na} atas vencem, ${brlC(vp)} planejados`);
      b.innerHTML = `<span class="nome">${curto(m)}</span>
        <span class="lin"><span class="${na ? "" : "zero"}">${na} ${na === 1 ? "ata" : "atas"}</span><span class="tr a"><b></b></span></span>
        <span class="lin"><span class="${vp ? "" : "zero"}">${vp ? brlC(vp) : "R$ 0"}</span><span class="tr p"><b></b></span></span>`;
      b.addEventListener("click", () => { mes = m; todosA = todosP = false; tudo(); $("detalhe").scrollIntoView({ behavior: "smooth", block: "start" }); });
      box.appendChild(b);
      requestAnimationFrame(() => {
        b.querySelector(".tr.a b").style.width = (na / maxA) * 100 + "%";
        b.querySelector(".tr.p b").style.width = (vp / maxP) * 100 + "%";
      });
    });
    detalhe(A, P);
  }

  function detalhe(A, P) {
    const a = A.filter((x) => x[5].startsWith(mes)).sort((x, y) => x[5].localeCompare(y[5]));
    const pAgg = {};
    P.filter((x) => x[4] === mes).forEach((x) => {
      const k = x[1] + "|" + x[3];
      const r = (pAgg[k] ||= { orgao: x[3], cidade: x[2], uf: x[1], ramos: new Set(), itens: 0, valor: 0 });
      r.ramos.add(x[0]); r.itens += x[6]; r.valor += x[5];
    });
    const p = Object.values(pAgg).sort((x, y) => y.valor - x.valor);
    $("det-tit").textContent = nomeMes(mes).replace(/^./, (c) => c.toUpperCase());
    $("det-sub").textContent = `${(uf || "todos os estados")} · ${ramo ? RAMO[ramo].toLowerCase() : "todos os ramos"}`;
    const LIM = 15;
    $("t-atas").innerHTML = (todosA ? a : a.slice(0, LIM)).map((x) =>
      `<tr><td>${dataBR(x[5])}</td><td>${esc(x[3])}</td><td>${esc(x[2])}/${x[1]}</td><td class="obj">${esc(x[4])}</td><td class="pn-n" data-r="Valor da ata:">${x[6] ? brl0(x[6]) : "–"}</td></tr>`).join("");
    $("v-atas").hidden = a.length > 0;
    $("v-atas").textContent = "Nenhuma ata deste filtro vence neste mês.";
    $("m-atas").hidden = todosA || a.length <= LIM;
    $("m-atas").textContent = `Ver todas as ${a.length}`;
    $("t-pca").innerHTML = (todosP ? p : p.slice(0, LIM)).map((x) =>
      `<tr><td>${esc(x.orgao)}</td><td>${esc(x.cidade)}/${x.uf}</td><td>${[...x.ramos].map((r) => `<span class="ramo-tag">${RAMO[r]}</span>`).join(" ")}</td><td class="pn-n" data-r="Itens:">${x.itens}</td><td class="pn-n" data-r="Valor planejado:">${brl0(x.valor)}</td></tr>`).join("");
    $("v-pca").hidden = p.length > 0;
    $("v-pca").textContent = "Nenhuma compra planejada deste filtro para este mês.";
    $("m-pca").hidden = todosP || p.length <= LIM;
    $("m-pca").textContent = `Ver todos os ${p.length} órgãos`;
  }

  $("m-atas").addEventListener("click", () => { todosA = true; detalhe(filtroA(), filtroP()); });
  $("m-pca").addEventListener("click", () => { todosP = true; detalhe(filtroA(), filtroP()); });
  fU.addEventListener("change", () => { uf = fU.value; mes = null; tudo(); });
  document.querySelectorAll(".prod button").forEach((b) => b.addEventListener("click", () => { ramo = b.dataset.r; mes = null; tudo(); }));
  $("atualizado").textContent = C.amostra ? `Amostra fixa gerada em ${dataBR(C.gerado)}.` : `Gerado em ${dataBR(C.gerado)}.`;
  tudo();
})();
