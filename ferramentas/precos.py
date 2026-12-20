"""Preços vencedores item a item (dados públicos do PNCP), para o relatório de preços do plano Pro.

Uso:
  python src/precos.py coletar pneu|bateria       # lê itens e resultados das compras já conhecidas
  python src/precos.py relatorio pneu|bateria [UF]   # monta amostras/relatorio_precos_<produto>[_UF].md

As compras vêm de data/vencedores.json (cada empresa guarda as compras que venceu e o objeto de cada uma).
Grava data/precos_itens.json {ncp: [itens]} e retoma de onde parou (a máquina pode parar a qualquer momento).
"""
import json, re, sys, statistics, datetime as dt, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from vencedores import _json, PNCP

DADOS = Path(__file__).parent.parent / "data"
ARQ = {"pneu": DADOS / "precos_itens.json", "bateria": DADOS / "precos_bateria.json"}
AMOSTRAS = Path(__file__).parent.parent / "amostras"

# medida de pneu: 275/80 R22.5, 175/65R14, 1000x20, 9.00-20, 12.4-24 (agrícola)
MEDIDA_ARO = re.compile(r"(\d{3})\s*/\s*(\d{2})\s*[-\s]*(?:z?r|r\s*-)?\s*[-\s]*(\d{2}(?:[.,]5)?)\b", re.I)
MEDIDA_POL = re.compile(r"\b(\d{1,2}[.,]\d{1,2}|\d{3,4})\s*[x×-]\s*(\d{2}(?:[.,]5)?)\b")
NAO_PNEU_NOVO = re.compile(r"c[aâ]mara\s+de\s+ar|protetor|recap|remold|recauchut|vulcaniz|servi[cç]o|conserto|"
                           r"montagem|balanceamento|alinhamento|carca[cç]a\s+usada|bico", re.I)


def medida(desc):
    m = MEDIDA_ARO.search(desc or "")
    if m:
        return f"{m.group(1)}/{m.group(2)} R{m.group(3).replace(',', '.')}"
    m = MEDIDA_POL.search(desc or "")
    if m:
        a = m.group(1).replace(",", ".")
        return f"{a}-{m.group(2).replace(',', '.')}"
    return None


AMPERE = re.compile(r"(\d{2,3})\s*a\s*/?\s*h\b", re.I)
NAO_BATERIA = re.compile(r"servi[cç]o|carregador|recarga|instala|nobreak|no-break|celular|r[aá]dio|lanterna|controle|"
                         r"rel[oó]gio|notebook|computador|alarme|balan[cç]a|cerca|solar|placa|pilha|estacion[aá]ria|selada\s+12v\s*7", re.I)


def amperagem(desc):
    m = AMPERE.search(desc or "")
    return f"{int(m.group(1))}Ah" if m and 30 <= int(m.group(1)) <= 250 else None


# óleo de motor multigrau: 15W40, 5W-30, 20W50. O preço vira R$ por litro.
VISCOSIDADE = re.compile(r"\b(0|5|10|15|20|25)\s*w\s*-?\s*(20|30|40|50|60)\b", re.I)
VOLUME = re.compile(r"(\d{1,3}(?:[.,]\d{1,3})?)\s*(?:l|lts?|litros?)\b", re.I)
NAO_OLEO = re.compile(r"servi[cç]o|troca\s+de|m[aã]o\s+de\s+obra|graxa|filtro|fluido|freio|aditivo|arla|"
                      r"arrefec|hidr[aá]ulic|transmiss|c[aâ]mbio|diferencial|atf|2\s*t\b|dois\s+tempos|motosserra", re.I)


def viscosidade(desc):
    m = VISCOSIDADE.search(desc or "")
    return f"{m.group(1)}W{m.group(2)}" if m else None


def litros(desc, unidade):
    """Litros por unidade comprada. None quando não dá para saber (o item fica de fora)."""
    u = (unidade or "").strip().lower()
    if u in ("l", "lt", "lts", "litro", "litros") or u.startswith("litro"):
        return 1.0
    m = VOLUME.search(desc or "")
    if m:
        v = float(m.group(1).replace(",", "."))
        return v if 0.5 <= v <= 210 else None
    return None


PRODUTO = {"pneu": (r"pneu", NAO_PNEU_NOVO, medida), "bateria": (r"bateria", NAO_BATERIA, amperagem),
           "lubrificante": (r"[oó]leo|lubrific", NAO_OLEO, viscosidade)}
POR_LITRO = {"lubrificante"}


def compras_de(palavra):
    v = json.loads((DADOS / "vencedores.json").read_text())
    out = {}
    for e in v.values():
        for n, o in zip(e["compras"], e["objetos"]):
            if re.search(palavra, o, re.I):
                out[n] = o
    return out


def itens_da_compra(ncp, objeto, produto="pneu"):
    palavra, exclui, spec = PRODUTO[produto]
    m = re.match(r"(\d{14})-\d-(\d+)/(\d{4})", ncp)
    c, s, a = m.group(1), int(m.group(2)), m.group(3)
    base = f"{PNCP}/{c}/compras/{a}/{s}"
    loc, _, _ = objeto.partition(": ")
    cid, _, uf = loc.rpartition("/")
    itens = []
    for p in range(1, 9):
        lote = _json(f"{base}/itens?pagina={p}&tamanhoPagina=50")
        if lote is None:
            raise RuntimeError("PNCP sem resposta")
        itens += lote
        if len(lote) < 50:
            break
    out = []
    for i in itens:
        d = i.get("descricao") or ""
        if not i.get("temResultado") or not re.search(palavra, d, re.I) or exclui.search(d):
            continue
        med = spec(d)
        if not med:
            continue
        lt = litros(d, i.get("unidadeMedida")) if produto in POR_LITRO else 1.0
        if not lt:
            continue
        for r in _json(f"{base}/itens/{i['numeroItem']}/resultados") or []:
            vu = r.get("valorUnitarioHomologado")
            if not vu:
                continue
            q = r.get("quantidadeHomologada") or i.get("quantidade")
            est = i.get("valorUnitarioEstimado")
            out.append({"medida": med, "desc": d[:160], "qtd": q * lt if q else q,
                        "unit": vu / lt, "estimado": est / lt if est else est, "data": r.get("dataResultado"),
                        "fornecedor": r.get("nomeRazaoSocialFornecedor"), "cnpj": r.get("niFornecedor"),
                        "cidade": cid, "uf": uf, "ncp": ncp})
    return out


def coletar(produto="pneu"):
    SAIDA = ARQ[produto]
    feitos = json.loads(SAIDA.read_text()) if SAIDA.exists() else {}
    alvo = {n: o for n, o in compras_de(PRODUTO[produto][0]).items() if n not in feitos}
    print(len(alvo), "compras para ler", flush=True)
    with cf.ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(itens_da_compra, n, o, produto): n for n, o in alvo.items()}
        for k, f in enumerate(cf.as_completed(futs), 1):
            try:
                feitos[futs[f]] = f.result()
            except Exception:
                pass  # fica para a próxima rodada
            if k % 25 == 0:
                SAIDA.write_text(json.dumps(feitos, ensure_ascii=False))
                print(f"{k}/{len(alvo)} · {sum(len(x) for x in feitos.values())} itens com preço", flush=True)
    SAIDA.write_text(json.dumps(feitos, ensure_ascii=False))
    print("fim", len(feitos), sum(len(x) for x in feitos.values()), flush=True)


def _r(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def relatorio(produto="pneu", uf=None, top=15):
    dados = json.loads(ARQ[produto].read_text())
    pn = produto == "pneu"
    hoje = dt.date.today().isoformat()
    # só resultados dos últimos 6 meses com data válida (há datas digitadas errado no PNCP)
    desde = (dt.date.today() - dt.timedelta(days=183)).isoformat()
    itens = [i for x in dados.values() for i in x if (not uf or i["uf"] == uf)
             and desde <= (i.get("data") or "") <= hoje]
    por = {}
    for i in itens:
        por.setdefault(i["medida"], []).append(i)
    # descarta valores absurdos (erro de digitação do órgão, preço de lote no lugar do unitário)
    linhas = []
    for med, xs in por.items():
        vs = sorted(i["unit"] for i in xs)
        if len(vs) < 3:
            continue
        mid = statistics.median(vs)
        ok = [i for i in xs if mid * 0.5 <= i["unit"] <= mid * 2.5]
        linhas.append((len(ok), med, ok))
    linhas.sort(reverse=True)
    datas = sorted(i["data"] for i in itens if i.get("data"))
    onde = f"em {uf}" if uf else "no Brasil"
    nome_p = "pneus" if pn else "baterias"
    md = [f"# Preços vencedores de {nome_p} {onde}: amostra do relatório de preços\n",
          "Fonte: resultados homologados no PNCP, " + f"{len(itens):,}".replace(",", ".") + (" itens de pneu novo" if pn else " itens de bateria automotiva")
          + (f", com resultado entre {dt.date.fromisoformat(datas[0]):%d/%m/%Y} e {dt.date.fromisoformat(datas[-1]):%d/%m/%Y}." if datas else "."),
          "O preço é o unitário do vencedor, em reais. " + ("Não inclui pneus recapados, câmaras nem serviços." if pn else "Não inclui baterias estacionárias, de nobreak nem serviços."),
          "Valores abaixo da metade ou acima de 2,5 vezes a mediana foram retirados, porque costumam ser erro de cadastro" + (" ou pneu remold." if pn else " ou preço com troca de casco.") + "\n",
          ("| Medida" if pn else "| Amperagem") + " | Itens | Menor | Mediana | Maior | Estimado pelo órgão (mediana) |", "|---|---|---|---|---|---|"]
    for n, med, ok in linhas[:top]:
        vs = sorted(i["unit"] for i in ok)
        est = [i["estimado"] for i in ok if i.get("estimado")]
        md.append(f"| {med} | {n} | {_r(vs[0])} | {_r(statistics.median(vs))} | {_r(vs[-1])} | "
                  f"{_r(statistics.median(est)) if est else '-'} |")
    if linhas:
        n, med, ok = linhas[0]
        md += [f"\n## Detalhe da {'medida' if pn else 'amperagem'} mais comprada: {med}\n", "| Cidade | Data | Qtd | Preço unitário | Vencedor |", "|---|---|---|---|---|"]
        for i in sorted(ok, key=lambda i: i["unit"])[:20]:
            md.append(f"| {i['cidade']}/{i['uf']} | {dt.date.fromisoformat(i['data']):%d/%m/%y} | {i['qtd']:g} | {_r(i['unit'])} | {i['fornecedor'].title()} |")
        desconto = [1 - i["unit"] / i["estimado"] for i in ok if i.get("estimado")]
        if desconto:
            if pn: md.append("\nAlguns dos menores preços são de empresas de recapagem. Mesmo com o item descrito como pneu novo, vale conferir a ata antes de usar esse valor como referência.")
            md.append(f"\nNessa medida, o vencedor ficou em média {statistics.mean(desconto):.0%} abaixo do preço estimado pelo órgão.")
    md.append("\nAtenção: " + ("marca, índice de carga e garantia mudam o preço." if pn else "marca, garantia e entrega do casco usado mudam o preço.") + " Compare sempre com a descrição do edital.")
    AMOSTRAS.mkdir(exist_ok=True)
    nome = AMOSTRAS / f"relatorio_precos_{nome_p}{'_' + uf if uf else ''}.md"
    nome.write_text("\n".join(md))
    print(nome, len(linhas), "medidas")


if __name__ == "__main__":
    if sys.argv[1] == "coletar":
        coletar(sys.argv[2] if len(sys.argv) > 2 else "pneu")
    else:
        relatorio(sys.argv[2] if len(sys.argv) > 2 else "pneu", sys.argv[3] if len(sys.argv) > 3 else None)
