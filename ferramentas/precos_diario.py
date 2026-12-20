"""Atualiza os preços vencedores de pneus e baterias do painel (dados públicos do PNCP).

Uso: python ferramentas/precos_diario.py [max_dias=2]
Lê as compras de frota homologadas nos dias úteis recentes que ainda não foram lidos, guarda os itens
de pneu e de bateria em ferramentas/dados/precos_<produto>.json e gera painel-dados.js.
Nome de MEI e de pessoa física (que costumam trazer nome e CPF de uma pessoa) é omitido.
"""
import json, re, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from vencedores import atualizadas
from filtrar import eh_frota
from precos import itens_da_compra, PRODUTO

DADOS = Path(__file__).parent / "dados"
DIAS = DADOS / "precos_dias.json"
MEI = re.compile(r"^\d{2}\.?\d{3}\.?\d{3}\s|\d{11}|\d{3}\.\d{3}\.\d{3}-?\d{2}")
EMPRESA = re.compile(r"\b(ltda|eireli|s\.?\s?/?\s?a|me|epp|cia|comercio|com[eé]rcio|com\.|servi[cç]|industria|ind[uú]stria|distribui|"
                     r"pneu|pe[cç]as|auto|bateri|import|represent|atacad|varej|mec[aâ]nica|empreend|solu[cç]|center|centro|posto|"
                     r"loja|grupo|companhia|lubrific|transport|ve[ií]culos|tratores|motores|el[eé]trica|acess[oó]rios|express|"
                     r"magazine|brasil|nacional|&)\b", re.I)


def nome_publico(nome):
    """Nome do fornecedor para o site: omite MEI e pessoa física (costumam trazer nome e CPF de uma pessoa)."""
    if not nome or MEI.search(nome) or not EMPRESA.search(nome):
        return "MEI ou pessoa física (nome omitido)"
    return nome


def _arq(produto):
    return DADOS / f"precos_{produto}.json"


def enxuto(i):
    nome = nome_publico(i.get("fornecedor") or "")
    return {k: i.get(k) for k in ("medida", "qtd", "unit", "estimado", "data", "cidade", "uf", "ncp")} | {
        "fornecedor": nome, "raiz": (i.get("cnpj") or "")[:8]}


def atualizar(max_dias=2):
    feitos = set(json.loads(DIAS.read_text())) if DIAS.exists() else set()
    base = {p: (json.loads(_arq(p).read_text()) if _arq(p).exists() else {}) for p in PRODUTO}
    hoje = dt.date.today()
    pend = [d for d in ((hoje - dt.timedelta(days=k)) for k in range(1, 15))
            if d.weekday() < 5 and d.strftime("%Y%m%d") not in feitos][:max_dias]
    for d in pend:
        ds = d.strftime("%Y%m%d")
        try:
            rows = atualizadas(ds)
        except Exception as e:
            print(ds, "PNCP falhou:", e, flush=True)
            continue
        if not rows:
            print(ds, "sem dados do PNCP; tenta de novo amanhã", flush=True)
            continue
        n = 0
        for r in rows:
            obj = r.get("objetoCompra") or ""
            if not r.get("valorTotalHomologado") or not eh_frota(obj):
                continue
            u = r.get("unidadeOrgao") or {}
            objeto = f"{u.get('municipioNome')}/{u.get('ufSigla')}: {obj}"
            for p, (palavra, _, _) in PRODUTO.items():
                if not re.search(palavra, obj, re.I) or r["numeroControlePNCP"] in base[p]:
                    continue
                try:
                    base[p][r["numeroControlePNCP"]] = [enxuto(i) for i in itens_da_compra(r["numeroControlePNCP"], objeto, p)]
                    n += len(base[p][r["numeroControlePNCP"]])
                except Exception as e:
                    print("  falhou", r["numeroControlePNCP"], e, flush=True)
        feitos.add(ds)
        for p in PRODUTO:
            _arq(p).write_text(json.dumps(base[p], ensure_ascii=False, separators=(",", ":")))
        DIAS.write_text(json.dumps(sorted(feitos)))
        print(ds, len(rows), "compras atualizadas;", n, "itens com preço", flush=True)


if __name__ == "__main__":
    atualizar(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
    import gerar_painel
    gerar_painel.gerar()
    import gerar_inicio
    gerar_inicio.gerar()
