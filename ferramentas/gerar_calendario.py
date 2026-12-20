"""Gera calendario-dados.js: atas de frota que vencem e compras planejadas (PCA) mês a mês.

Uso: python ferramentas/gerar_calendario.py [pasta com atas_frota.json e pca.json; padrão ferramentas/dados]
Lê atas_frota.json (src/vencimentos.py) e pca.json (src/pca.py) do radar-frota.
"""
import json, re, sys, datetime as dt, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from filtrar import eh_frota

ORIG = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "dados"
SAIDA = Path(__file__).parent / "dados" / "calendario-dados.js"  # completo: fica fora das páginas públicas
FORA = re.compile(r"bra[cç]ais|extintor|refrigerad|rob[oó]tica|motosserra|ro[cç]adeira|combust[ií]ve|etanol|gasolina|"
                  r"loca[cç][aã]o de m[aá]quinas|elementos construtivos|detergente|usinagem|solda", re.I)


def ramo(obj):
    o = obj.lower()
    if re.search(r"pneu|c[aâ]mara de ar|protetor", o):
        return "pneu"
    if re.search(r"bateria", o):
        return "bateria"
    if re.search(r"lubrific|[oó]leo|graxa|filtro", o):
        return "lubrificante"
    return "pecas"


def limpo(s, n=140):
    s = re.sub(r"^\s*\[[^\]]*\]\s*-?\s*", "", re.sub(r"\s+", " ", s or "")).strip()
    return s[:n] + ("…" if len(s) > n else "")


def gerar():
    hoje = dt.date.today()
    fim_jan = hoje.replace(day=1) + dt.timedelta(days=400)
    atas, vistos = [], set()
    for a in json.loads((ORIG / "atas_frota.json").read_text())["atas"].values():
        try:
            fim = dt.date.fromisoformat(a["fim"][:10])
        except Exception:
            continue
        if not (hoje <= fim < fim_jan) or not a.get("uf") or FORA.search(a["objeto"]) or not eh_frota(a["objeto"]) or a["compra"] in vistos:
            continue
        vistos.add(a["compra"])
        atas.append([ramo(a["objeto"]), a["uf"], (a.get("municipio") or "").title(), (a.get("orgao") or "").title(),
                     limpo(a["objeto"], 110), fim.isoformat(), round(a.get("valor") or 0)])
    p = json.loads((ORIG / "pca.json").read_text())
    agg = collections.defaultdict(lambda: [0.0, 0])
    for i in p["itens"]:
        u = p["unidades"].get(f"{i['cnpj']}/{i['unidade']}") or {}
        if not u.get("uf") or not i.get("quando"):
            continue
        k = (i["ramo"], u["uf"], (u.get("municipio") or "").title(), (i.get("nomeUnidade") or i.get("orgao") or "").title(), i["quando"][:7])
        agg[k][0] += i.get("valor") or 0
        agg[k][1] += 1
    pca = [[*k, round(v[0]), v[1]] for k, v in agg.items()]
    saida = {"gerado": hoje.isoformat(), "atas": sorted(atas, key=lambda x: x[5]), "pca": pca}
    SAIDA.write_text("window.CALENDARIO=" + json.dumps(saida, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(len(atas), "atas;", len(pca), "linhas de PCA;", SAIDA.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    gerar()
    import gerar_inicio
    gerar_inicio.gerar()
