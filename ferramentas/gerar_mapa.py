"""Gera mapa.js: contorno dos estados (SVG simplificado) + licitações de frota abertas na semana + números por estado.

Uso:
  python ferramentas/gerar_mapa.py preparar GEOJSON_ESTADOS VENCEDORES_JSON   # contornos e empresas por estado (raro)
  python ferramentas/gerar_mapa.py atualizar                                  # busca no PNCP as abertas e grava mapa.js
  python ferramentas/gerar_mapa.py gerar ABERTAS_JSON                         # grava mapa.js a partir de um arquivo
  GEOJSON_ESTADOS: brazil-states.geojson (Code for America, licença MIT)
  dados/municipios.csv: kelvins/municipios-brasileiros (licença MIT)
"""
import csv, json, math, re, sys, unicodedata, datetime as dt
from pathlib import Path

W = 1000
LON0, LON1, LAT0, LAT1 = -74.2, -34.6, -33.9, 5.4
KX = math.cos(math.radians(15))
ESC = W / ((LON1 - LON0) * KX)
H = round((LAT1 - LAT0) * ESC)

RAMOS = [("Pneus", r"pneu|camaras?\s+de\s+ar|recapag|borracharia"),
         ("Lubrificantes", r"lubrific|oleos?\s+(lubr|de\s+motor|para\s+motor|hidraul)|graxa"),
         ("Baterias", r"bateria"),
         ("Manutenção", r"manutencao|mecanic|oficina|funilaria|retifica"),
         ("Peças", r"peca|acessorio|filtro")]


# filtros da página inicial: uma licitação pode entrar em vários
TAGS = [("pecas", r"\bpecas?\b|autopeca|acessorio"),
        ("freios", r"\bfreio|pastilha|amortecedor|suspensao"),
        ("motor", r"retifica|embreage|\bcambio|(?<!oleo de )(?<!oleo para )(?<!oleos de )(?<!oleos para )\bmotor(es)?\b"),
        ("filtros", r"\bfiltros?\b"),
        ("pneus", r"pneu|camaras?\s+de\s+ar|recapag|borracharia"),
        ("baterias", r"\bbaterias?\b"),
        ("oleo", r"lubrific|\boleos?\b|graxa"),
        ("eletrica", r"eletric|alternador"),
        ("oficina", r"manutencao|mecanic|oficina|conserto|revisao|reparo"),
        ("funilaria", r"funilaria|lanternagem|lataria|pintura"),
        ("pesadas", r"maquinas?\s+(pesad|agricol|rodoviari)|maquinario|trator|motoniveladora|patrol|escavadeira|carregadeira")]


def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def xy(lon, lat):
    return ((lon - LON0) * KX * ESC, (LAT1 - lat) * ESC)


def dp(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-9
    i, dmax = 0, 0
    for k in range(1, len(pts) - 1):
        d = abs(dy * (pts[k][0] - a[0]) - dx * (pts[k][1] - a[1])) / n
        if d > dmax:
            i, dmax = k, d
    if dmax <= tol:
        return [a, b]
    return dp(pts[:i + 1], tol)[:-1] + dp(pts[i:], tol)


def caminho(geom, tol=1.1):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    partes = []
    for poly in polys:
        anel = [xy(*p) for p in poly[0]]
        meio = len(anel) // 2  # anel fechado: simplifica as duas metades (início e fim são o mesmo ponto)
        s = dp(anel[:meio + 1], tol)[:-1] + dp(anel[meio:], tol)
        if len(s) < 4:
            continue
        partes.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in s) + "Z")
    return "".join(partes)


DADOS = Path(__file__).parent / "dados"
RAIZ = Path(__file__).parent.parent
COD_UF = {"12": "AC", "27": "AL", "16": "AP", "13": "AM", "29": "BA", "23": "CE", "53": "DF", "32": "ES", "52": "GO",
          "21": "MA", "51": "MT", "50": "MS", "31": "MG", "15": "PA", "25": "PB", "41": "PR", "26": "PE", "22": "PI",
          "33": "RJ", "24": "RN", "43": "RS", "11": "RO", "14": "RR", "42": "SC", "35": "SP", "28": "SE", "17": "TO"}


def preparar(geo, venc):
    g = json.loads(Path(geo).read_text())
    estados = {f["properties"]["sigla"]: {"nome": f["properties"]["name"], "d": caminho(f["geometry"])} for f in g["features"]}
    (DADOS / "estados_svg.json").write_text(json.dumps(estados, ensure_ascii=False, separators=(",", ":")))
    empresas = {}
    for e in json.loads(Path(venc).read_text()).values():
        for uf in e["ufs"]:
            empresas[uf] = empresas.get(uf, 0) + 1
    (DADOS / "empresas_uf.json").write_text(json.dumps(empresas, sort_keys=True))
    print("dados preparados")


def nome_cidade(c):
    t = c.title()
    for p in ("De", "Do", "Da", "Dos", "Das", "E"):
        t = t.replace(f" {p} ", f" {p.lower()} ")
    return t


def objeto_limpo(s, n=150):
    """Texto do objeto para mostrar: sem o nome da plataforma, sem TUDO MAIÚSCULO e sem o começo burocrático."""
    t = re.sub(r"^\s*\[[^\]]*\]\s*-?\s*", "", s or "")
    t = " ".join(t.split())
    letras = [c for c in t if c.isalpha()]
    maiusculas = sum(c.isupper() for c in letras) / max(1, len(letras))
    if .25 < maiusculas <= .6:  # trechos gritados no meio do texto
        t = re.sub(r"\b[A-ZÀ-Ú]{3,}(?: [A-ZÀ-Ú]+)+\b", lambda m: m.group(0).lower(), t)
    elif maiusculas > .6:
        t = t.lower()
        t = re.sub(r"\b(me|epp|mei|srp|sus|smo|pr|sp|mg|rs|sc|rj|ba|go)\b(?=[\s/,.)]|$)",
                   lambda m: m.group(1).upper() if m.group(1) in ("epp", "mei", "srp", "sus") else m.group(1), t)
    t = re.sub(r"^(o objeto d[aeo] presente licita[cç][aã]o [eé] o?\s*|(o |a )?(presente )?licita[cç][aã]o tem por objeto [oa]?\s*)", "", t, flags=re.I)
    t = t.strip(" .,-") or "Objeto não informado"
    t = t[0].upper() + t[1:]
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,.;-") + "…"


def gerar(abertas):
    sys.path.insert(0, str(Path(__file__).parent))
    from filtrar import eh_frota  # o mesmo filtro das páginas de estado, para os números baterem
    estados = json.loads((DADOS / "estados_svg.json").read_text())
    empresas = json.loads((DADOS / "empresas_uf.json").read_text())
    agora = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=3)).isoformat()  # horário de Brasília
    onde = {(COD_UF.get(r["codigo_uf"]), norm(r["nome"])): (float(r["longitude"]), float(r["latitude"]))
            for r in csv.DictReader(open(DADOS / "municipios.csv", encoding="utf-8-sig"))}
    lista, por_uf = [], {}
    for a in abertas.values():
        uf, cid = a.get("uf"), a.get("municipio_nome") or ""
        if not uf or (a.get("data_fim_vigencia") or "") < agora or not eh_frota(a.get("description")):
            continue
        por_uf[uf] = por_uf.get(uf, 0) + 1
        t = norm(a.get("description"))
        ramo = next((n for n, rx in RAMOS if re.search(rx, t)), "Frota")
        c = onde.get((uf, norm(cid)))
        x, y = xy(*c) if c else (None, None)
        lista.append({"uf": uf, "cid": nome_cidade(cid), "ramo": ramo, "t": [k for k, rx in TAGS if re.search(rx, t)],
                      "x": x and round(x), "y": y and round(y), "obj": objeto_limpo(a.get("description")),
                      "valor": round(a.get("valor_global") or 0), "fim": a["data_fim_vigencia"][:16]})
    lista.sort(key=lambda p: p["fim"])
    if not lista:
        raise SystemExit("nenhuma licitação aberta encontrada: mapa.js mantido como estava")
    dados = {"w": W, "h": H, "estados": estados, "lista": lista,
             "abertas": por_uf, "empresas": empresas, "total_abertas": sum(por_uf.values()),
             "atualizado": (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=3)).strftime("%d/%m/%Y")}
    (RAIZ / "mapa.js").write_text("window.MAPA=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("mapa.js:", len(lista), "na lista,", dados["total_abertas"], "abertas")


CACHE = DADOS / "abertas.json"


def atualizar(max_dias=3):
    """Mantém um arquivo com as licitações de frota abertas e busca só os dias que ainda faltam
    (no máximo 3 por execução: no GitHub cada dia leva vários minutos). Tira as que passaram do prazo."""
    sys.path.insert(0, str(Path(__file__).parent))
    from publicadas import publicadas, normalizar
    from filtrar import eh_frota
    agora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=3)
    hoje = agora.date()
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {"dias": [], "abertas": {}}
    feitos = 0
    for n in range(1, 8):
        dia = hoje - dt.timedelta(days=n)
        ds = dia.strftime("%Y%m%d")
        if dia.weekday() >= 5 or ds in cache["dias"] or feitos >= max_dias:
            continue
        try:
            lista = publicadas(ds, rodadas=2, espera=120)
        except RuntimeError as e:
            print(dia, "não coletado agora, fica para a próxima:", e, flush=True)
            continue
        for r in lista:
            if eh_frota(r.get("objetoCompra")):
                it = normalizar(r)
                cache["abertas"][it["numero_controle_pncp"]] = it
        feitos += 1
        if n >= 2:  # o de ontem é lido de novo amanhã: o PNCP às vezes libera as publicações com horas de atraso
            cache["dias"].append(ds)
        print(dia, len(cache["abertas"]), flush=True)
    limite = (hoje - dt.timedelta(days=10)).strftime("%Y%m%d")
    cache["dias"] = sorted(d for d in cache["dias"] if d >= limite)
    cache["abertas"] = {k: v for k, v in cache["abertas"].items() if (v.get("data_fim_vigencia") or "") > agora.isoformat()}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")))
    gerar(cache["abertas"])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "preparar":
        preparar(sys.argv[2], sys.argv[3])
    elif cmd == "gerar":
        gerar(json.loads(Path(sys.argv[2]).read_text()))
    elif cmd == "semear":  # inicia o arquivo de abertas a partir de uma coleta local
        ab = json.loads(Path(sys.argv[2]).read_text())
        CACHE.write_text(json.dumps({"dias": sys.argv[3].split(","), "abertas": ab}, ensure_ascii=False, separators=(",", ":")))
        gerar(ab)
    else:
        atualizar()
