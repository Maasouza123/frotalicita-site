"""Atas de registro de preço de frota que vencem em breve (dados públicos do PNCP).

Quando uma ata vence, o órgão costuma abrir licitação nova para o mesmo item:
avisar com antecedência ajuda o fornecedor a se preparar (preço, documentos, estoque).

Uso:
  python ferramentas/vencimentos.py coletar AAAAMMDD AAAAMMDD   # atas atualizadas no período (retoma de onde parou)
  python ferramentas/vencimentos.py relatorio [UF] [dias=120]   # atas vigentes que vencem nos próximos N dias
"""
import json, re, sys, time, datetime as dt, urllib.request, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from filtrar import eh_frota

URL = "https://pncp.gov.br/api/consulta/v1/atas/atualizacao"
PNCP = "https://pncp.gov.br/api/pncp/v1/orgaos"
ARQ = Path(__file__).parent / "dados" / "atas_frota.json"
# objetos que passam no filtro geral mas não interessam a fornecedor de frota
FORA = re.compile(r"bra[cç]ais|extintor|refrigerad|rob[oó]tica|motosserra|ro[cç]adeira|combust[ií]ve|etanol|gasolina|"
                  r"loca[cç][aã]o de m[aá]quinas|elementos construtivos|detergente|usinagem|solda", re.I)


def _json(url, tentativas=5):
    for a in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                b = r.read()
                return json.loads(b) if b else None
        except Exception:
            time.sleep(min(60, 5 * 2 ** a))
    raise RuntimeError(f"PNCP sem resposta: {url}")


def carregar():
    return json.loads(ARQ.read_text()) if ARQ.exists() else {"dias": [], "atas": {}}


def local_da_compra(ctrl):
    # ctrl = "CNPJ-1-SEQ/ANO"
    m = re.match(r"(\d{14})-\d-(\d+)/(\d{4})", ctrl or "")
    if not m:
        return {}
    try:
        c = _json(f"https://pncp.gov.br/api/consulta/v1/orgaos/{m[1]}/compras/{m[3]}/{int(m[2])}", 3) or {}
    except RuntimeError:
        return {}
    u = c.get("unidadeOrgao") or {}
    return {"uf": u.get("ufSigla"), "municipio": u.get("municipioNome"),
            "valor": c.get("valorTotalHomologado") or c.get("valorTotalEstimado")}


def coletar(ini, fim):
    base = carregar()
    feitos = set(base["dias"])
    d = dt.datetime.strptime(ini, "%Y%m%d").date()
    f = dt.datetime.strptime(fim, "%Y%m%d").date()
    while d <= f:
        ds = d.strftime("%Y%m%d")
        d += dt.timedelta(days=1)
        if ds in feitos or dt.date.fromisoformat(f"{ds[:4]}-{ds[4:6]}-{ds[6:]}").weekday() > 4:
            continue
        q = f"{URL}?dataInicial={ds}&dataFinal={ds}&tamanhoPagina=500"
        p1 = _json(q + "&pagina=1") or {}
        linhas = p1.get("data", [])
        for p in range(2, (p1.get("totalPaginas") or 1) + 1):
            linhas += (_json(f"{q}&pagina={p}") or {}).get("data", [])
        novas = [x for x in linhas if not x.get("cancelado") and eh_frota(x.get("objetoContratacao") or "")
                 and x["numeroControlePNCPAta"] not in base["atas"]]
        with cf.ThreadPoolExecutor(4) as ex:
            locais = list(ex.map(lambda x: local_da_compra(x.get("numeroControlePNCPCompra")), novas))
        for x, loc in zip(novas, locais):
            base["atas"][x["numeroControlePNCPAta"]] = {
                "compra": x["numeroControlePNCPCompra"], "numero": x.get("numeroAtaRegistroPreco"),
                "orgao": x.get("nomeOrgao"), "objeto": " ".join((x.get("objetoContratacao") or "").split()),
                "inicio": x.get("vigenciaInicio"), "fim": x.get("vigenciaFim"), **loc}
        base["dias"].append(ds)
        ARQ.write_text(json.dumps(base, ensure_ascii=False))
        print(ds, len(linhas), "atas no dia,", len(novas), "de frota; total", len(base["atas"]), flush=True)


def relatorio(uf=None, dias=120, hoje=None):
    hoje = hoje or dt.date.today()
    limite = hoje + dt.timedelta(days=dias)
    vistos, lin = set(), []
    for k, a in carregar()["atas"].items():
        try:
            fim = dt.date.fromisoformat(a["fim"][:10])
        except Exception:
            continue
        if not (hoje <= fim <= limite) or (uf and a.get("uf") != uf) or FORA.search(a["objeto"]):
            continue
        chave = a["compra"]  # várias atas da mesma compra = um aviso só
        if chave in vistos:
            continue
        vistos.add(chave)
        lin.append((fim, a))
    lin.sort(key=lambda t: t[0])
    tit = f"Atas de frota que vencem nos próximos {dias} dias" + (f" — {uf}" if uf else "")
    out = [f"# {tit}", "",
           f"Gerado em {hoje:%d/%m/%Y} com dados públicos do PNCP. {len(lin)} compras com ata vigente "
           "terminando no período.", "",
           "Quando a ata vence, o órgão normalmente precisa abrir licitação nova. É a hora de olhar o "
           "preço que ganhou da última vez e deixar os documentos em dia.", "",
           "| Vence em | Órgão | Cidade/UF | Objeto |", "|---|---|---|---|"]
    for fim, a in lin:
        obj = a["objeto"][:110] + ("…" if len(a["objeto"]) > 110 else "")
        cid = f"{(a.get('municipio') or '').title()}/{a.get('uf') or '?'}"
        out.append(f"| {fim:%d/%m/%Y} | {(a.get('orgao') or '').title()} | {cid} | {obj} |")
    out += ["", "Observações honestas:",
            "- A data é a do fim da vigência informada pelo órgão no PNCP; atas podem ser prorrogadas ou "
            "substituídas antes, e nem todo órgão publica tudo no PNCP.",
            "- Licitação nova não é garantida: o órgão pode aderir a ata de outro ou deixar de comprar."]
    return "\n".join(out)


if __name__ == "__main__":
    if sys.argv[1] == "coletar":
        coletar(sys.argv[2], sys.argv[3])
    else:
        a = sys.argv[2:]
        print(relatorio(a[0] if a and not a[0].isdigit() else None,
                        int(next((x for x in a if x.isdigit()), 120))))
