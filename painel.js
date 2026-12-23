// Painel de exemplo: preços vencedores (amostra fixa em painel-amostra.js, gerada por ferramentas/gerar_amostras.py)
(function () {
  const TODOS = window.PAINEL;
  if (!TODOS) return;
  document.querySelectorAll(".prod button").forEach((b) => { const d = TODOS.produtos[b.dataset.p]; if (!d || !d.itens.length) b.hidden = true; });
  const pedido = location.hash.slice(1);
  let prod = TODOS.produtos[pedido] && TODOS.produtos[pedido].itens.length ? pedido : "pneu";
  let D = TODOS.produtos[prod];
  const TXT = {
    pneu: { h1: "Quanto pagaram pelo pneu da sua medida", rot: "Medida", unid: "pneus",
            lead: "Cada ponto é um item de pneu novo homologado em licitação pública nos últimos 6 meses. Escolha a medida e o estado." },
    bateria: { h1: "Quanto pagaram pela bateria da sua amperagem", rot: "Amperagem", unid: "baterias",
               lead: "Cada ponto é um item de bateria automotiva homologado em licitação pública nos últimos 6 meses. Escolha a amperagem e o estado." },
    lubrificante: { h1: "Quanto pagaram pelo litro do óleo de motor", rot: "Viscosidade", unid: "litros",
               lead: "Cada ponto é um item de óleo de motor homologado em licitação pública nos últimos 6 meses, com o preço convertido para o litro (balde de 20 litros, galão e frasco). Escolha a viscosidade e o estado." } };
  const NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  const brl = (v) => "R$ " + v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const brl0 = (v) => "R$ " + Math.round(v).toLocaleString("pt-BR");
  const data = (s) => s.slice(8, 10) + "/" + s.slice(5, 7) + "/" + s.slice(2, 4);
  const mediana = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const el = (tag, at, pai) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (pai) pai.appendChild(e); return e; };
  const txt = (pai, x, y, s, at = {}) => { const t = el("text", { x, y, ...at }, pai); t.textContent = s; return t; };
  // itens: [medida, data, uf, cidade, qtd, unit, estimado, fornecedor]
  const fM = $("f-medida"), fU = $("f-uf");
  function preencherMedidas() {
    fM.textContent = "";
    D.medidas.forEach((m) => { const o = document.createElement("option"); o.value = m; o.textContent = m; fM.appendChild(o); });
    const t = TXT[prod];
    $("titulo").textContent = t.h1; $("lead").textContent = t.lead; $("rot-medida").textContent = t.rot;
    if ($("sub-emp")) $("sub-emp").textContent = `Quantidade de ${t.unid} registrada por empresa vencedora. O número à direita é o preço mediano dela.`;
    document.querySelectorAll(".prod button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.p === prod));
  }
  document.querySelectorAll(".prod button").forEach((b) => b.addEventListener("click", () => {
    prod = b.dataset.p; D = TODOS.produtos[prod]; history.replaceState(null, "", "#" + prod);
    fU.value = ""; preencherMedidas(); preencherUF(); tudo();
  }));

  function preencherUF() {
    const ufs = {};
    D.itens.forEach((i) => { if (i[0] === fM.value) ufs[i[2]] = (ufs[i[2]] || 0) + 1; });
    const atual = fU.value;
    fU.textContent = "";
    if (!TODOS.amostra) { const t = document.createElement("option"); t.value = ""; t.textContent = "Todos os estados"; fU.appendChild(t); }
    Object.keys(ufs).sort().forEach((u) => { const o = document.createElement("option"); o.value = u; o.textContent = `${u} (${ufs[u]})`; fU.appendChild(o); });
    fU.value = ufs[atual] ? atual : (TODOS.amostra && ufs[TODOS.amostra] ? TODOS.amostra : "");
  }

  function sel() { return D.itens.filter((i) => i[0] === fM.value && (!fU.value || i[2] === fU.value)); }

  function kpis(it) {
    const v = it.map((i) => i[5]), e = it.filter((i) => i[6]).map((i) => i[6]);
    const desc = it.filter((i) => i[6]).map((i) => 1 - i[5] / i[6]);
    const mv = mediana(v), me = mediana(e), md = mediana(desc);
    $("k-venc").textContent = mv ? brl(mv) : "–";
    $("k-faixa").textContent = v.length ? `de ${brl0(Math.min(...v))} a ${brl0(Math.max(...v))}` : "";
    $("k-est").textContent = me ? brl(me) : "–";
    $("k-desc").textContent = md != null ? Math.round(md * 100) + "%" : "–";
    $("k-n").textContent = it.length.toLocaleString("pt-BR");
    $("k-cid").textContent = `em ${new Set(it.map((i) => i[3] + i[2])).size} cidades`;
    return { mv, me };
  }

  function tempo(it, med) {
    const svg = $("g-tempo"); svg.textContent = "";
    const W = svg.clientWidth || 800, H = W < 520 ? 260 : 320, m = { t: 14, r: 16, b: 30, l: 62 };
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("height", H);
    if (!it.length) return;
    const ts = it.map((i) => Date.parse(i[1]));
    const x0 = Math.min(...ts) - 864e5 * 3, x1 = Math.max(...ts) + 864e5 * 3;
    const ymax = Math.max(...it.map((i) => i[5]), med.me || 0) * 1.08;
    const passo = [50, 100, 200, 250, 500, 1000, 2000, 2500, 5000].find((p) => ymax / p <= 5) || 10000;
    const X = (t) => m.l + (t - x0) / (x1 - x0) * (W - m.l - m.r);
    const Y = (v) => H - m.b - v / (Math.ceil(ymax / passo) * passo) * (H - m.t - m.b);
    const g = el("g", { class: "grade" }, svg), ax = el("g", { class: "eixo" }, svg);
    for (let v = 0; v <= Math.ceil(ymax / passo) * passo; v += passo) {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, g);
      txt(ax, m.l - 8, Y(v) + 4, brl0(v).replace("R$ ", "R$ "), { "text-anchor": "end" });
    }
    const d0 = new Date(x0); d0.setDate(1); d0.setMonth(d0.getMonth() + 1);
    const meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
    for (let d = d0; d.getTime() < x1; d.setMonth(d.getMonth() + 1)) {
      if (W < 520 && d.getMonth() % 2) continue;
      txt(ax, X(d.getTime()), H - 10, meses[d.getMonth()], { "text-anchor": "middle" });
    }
    const pts = it.map((i, k) => ({ i, x: X(ts[k]), y: Y(i[5]) }));
    pts.forEach((p) => { p.c = el("circle", { class: "pn-ponto", cx: p.x, cy: p.y, r: 4.5 }, svg); });
    const linha = (v, cls, rot, acima) => {
      if (!v) return;
      el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: cls }, svg);
      const t = txt(svg, W - m.r - 4, Y(v) + (acima ? -7 : 16), rot + " " + brl0(v), { class: "rotulo", "text-anchor": "end" });
      const bb = t.getBBox(); const f = el("rect", { x: bb.x - 4, y: bb.y - 1, width: bb.width + 8, height: bb.height + 2, class: "rotulo-fundo", rx: 4 }); svg.insertBefore(f, t);
    };
    const juntas = med.me && med.mv && Math.abs(Y(med.me) - Y(med.mv)) < 26;
    linha(med.mv, "lin-venc", "Vencedor", !juntas || Y(med.mv) < Y(med.me));
    linha(med.me, "lin-est", "Estimado", !(juntas && Y(med.mv) < Y(med.me)));
    // dica: ponto mais próximo do ponteiro
    const dica = $("dica-tempo"); let ativo = null;
    const mostrar = (ev) => {
      const r = svg.getBoundingClientRect(), k = W / r.width;
      const px = (ev.clientX - r.left) * k, py = (ev.clientY - r.top) * k;
      let best = null, bd = 1e9;
      for (const p of pts) { const d = (p.x - px) ** 2 + (p.y - py) ** 2; if (d < bd) { bd = d; best = p; } }
      if (!best || bd > 40 ** 2) return esconder();
      if (ativo) ativo.c.classList.remove("ativo");
      ativo = best; best.c.classList.add("ativo"); svg.appendChild(best.c);
      const i = best.i; dica.textContent = "";
      const b = document.createElement("b"); b.textContent = brl(i[5]); dica.appendChild(b);
      const add = (s, cls) => { const d = document.createElement("div"); if (cls) d.className = cls; d.textContent = s; dica.appendChild(d); };
      if (i[6]) add(`Estimado ${brl(i[6])} (${Math.round((1 - i[5] / i[6]) * 100)}% abaixo)`, "s");
      add(`${i[3]}/${i[2]} · ${data(i[1])} · ${i[4].toLocaleString("pt-BR")} un.`);
      add(i[7], "s");
      const c = $("c-tempo").getBoundingClientRect();
      let lx = best.x / k + r.left - c.left + 12, ly = best.y / k + r.top - c.top - 10;
      dica.style.opacity = 1;
      if (lx + dica.offsetWidth > c.width - 8) lx = best.x / k + r.left - c.left - dica.offsetWidth - 12;
      dica.style.left = lx + "px"; dica.style.top = Math.max(8, ly - dica.offsetHeight) + "px";
    };
    const esconder = () => { dica.style.opacity = 0; if (ativo) ativo.c.classList.remove("ativo"); ativo = null; };
    svg.onpointermove = mostrar; svg.onpointerdown = mostrar; svg.onpointerleave = esconder;
  }

  function empresas(it) {
    const svg = $("g-emp"); if (!svg) return; svg.textContent = "";
    const por = {};
    it.forEach((i) => { const k = i[8] || i[7]; const e = por[k] || (por[k] = { nome: i[7], q: 0, p: [], n: 0 }); e.q += i[4]; e.p.push(i[5]); e.n++; });
    const top = Object.values(por).map((e) => [e.nome, e]).sort((a, b) => b[1].q - a[1].q).slice(0, 8);
    const W = svg.clientWidth || 500, linhaH = 44, H = Math.max(60, top.length * linhaH + 4), dir = 150;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("height", H);
    if (!top.length) return;
    const qmax = top[0][1].q, dica = $("dica-emp");
    top.forEach(([nome, e], k) => {
      const y = k * linhaH;
      const nm = nome.length > 38 ? nome.slice(0, 36) + "…" : nome;
      txt(svg, 0, y + 14, nm, { class: "rotulo" });
      const w = Math.max(4, e.q / qmax * (W - dir - 10));
      const b = el("rect", { class: "barra", x: 0, y: y + 21, width: w, height: 14, rx: 4 }, svg);
      txt(svg, w + 6, y + 32, Math.round(e.q).toLocaleString("pt-BR") + " un.", { class: "eixo" });
      txt(svg, W, y + 32, brl0(mediana(e.p)), { class: "rotulo", "text-anchor": "end" });
      const hit = el("rect", { x: 0, y, width: W, height: linhaH, fill: "transparent", tabindex: 0 }, svg);
      const on = () => {
        b.classList.add("ativo"); dica.textContent = "";
        const t = document.createElement("b"); t.textContent = Math.round(e.q).toLocaleString("pt-BR") + " " + TXT[prod].unid; dica.appendChild(t);
        const d = document.createElement("div"); d.textContent = `${nome} · ${e.n} itens · preço mediano ${brl(mediana(e.p))}`; dica.appendChild(d);
        const r = svg.getBoundingClientRect(), c = $("c-emp").getBoundingClientRect(), k2 = r.width / W;
        dica.style.left = Math.min(c.width - 270, 20) + "px"; dica.style.top = (r.top - c.top + (y + linhaH) * k2 + 4) + "px"; dica.style.opacity = 1;
      };
      const off = () => { b.classList.remove("ativo"); dica.style.opacity = 0; };
      hit.addEventListener("pointerenter", on); hit.addEventListener("pointerleave", off);
      hit.addEventListener("focus", on); hit.addEventListener("blur", off);
    });
  }

  function tabela(it) {
    const tb = $("t-ult"); tb.textContent = "";
    [...it].sort((a, b) => b[1].localeCompare(a[1])).slice(0, 12).forEach((i) => {
      const tr = document.createElement("tr");
      [data(i[1]), `${i[3]}/${i[2]}`, i[4].toLocaleString("pt-BR"), brl(i[5]), i[7]].forEach((v, k) => {
        const td = document.createElement("td"); td.textContent = v; if (k === 2 || k === 3) td.className = "pn-n"; tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  }

  // faixas de preço: em quais valores os itens venceram (barras horizontais)
  function faixas(it) {
    const box = $("g-faixas"); if (!box) return; box.textContent = "";
    const v = it.map((i) => i[5]).sort((a, b) => a - b);
    if (v.length < 3) { $("faixas-nota").textContent = "Poucos itens nesta seleção para mostrar faixas."; return; }
    const lo = v[0], hi = v[v.length - 1], bruto = (hi - lo) / 6 || 1;
    const passo = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find((p) => p >= bruto) || 2000;
    const ini = Math.floor(lo / passo) * passo, cont = [];
    for (let x = ini; x <= hi; x += passo) cont.push([x, v.filter((p) => p >= x && p < x + passo).length]);
    const max = Math.max(...cont.map((c) => c[1])), md = mediana(v);
    cont.forEach(([x, n]) => {
      const l = document.createElement("div"); l.className = "lin" + (md >= x && md < x + passo ? " sel" : ""); l.setAttribute("role", "listitem");
      const a = document.createElement("span"); a.textContent = brl0(x).replace("R$ ", "");
      const tr = document.createElement("span"); tr.className = "tr"; const i = document.createElement("i"); i.style.width = (n / max) * 100 + "%"; tr.appendChild(i);
      const c = document.createElement("span"); c.className = "v"; c.textContent = n + (n === 1 ? " item" : " itens");
      l.append(a, tr, c); box.appendChild(l);
    });
    box.parentElement.querySelectorAll(".ufs-bar .lin").forEach((l) => (l.style.gridTemplateColumns = "64px minmax(0,1fr) auto"));
    $("faixas-nota").textContent = `Faixas de ${brl0(passo)}, a partir do valor à esquerda. Em amarelo, a faixa da mediana (${brl(md)}).`;
  }

  function tudo() { const it = sel(); const med = kpis(it); tempo(it, med); faixas(it); empresas(it); tabela(it); }
  fM.addEventListener("change", () => { preencherUF(); tudo(); });
  fU.addEventListener("change", tudo);
  let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(tudo, 150); });
  $("atualizado").textContent = TODOS.amostra ? `Amostra fixa com dados de ${data(TODOS.gerado)}, com itens dos 6 meses anteriores.` : `Dados atualizados em ${data(TODOS.gerado)}, com itens dos 6 meses anteriores.`;
  preencherMedidas(); preencherUF(); tudo();
})();
