"""Lista de prospecção: empresas que venceram licitações de frota (dados públicos do PNCP).

Uso: python src/vencedores.py AAAAMMDD AAAAMMDD
Lê as compras ATUALIZADAS no período (homologações aparecem como atualização),
fica com as de frota que já têm valor homologado e busca os vencedores de cada item.
Grava data/vencedores.json agregado por CNPJ.
"""
import os, json, sys, time, datetime as dt, urllib.request, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from filtrar import eh_frota

CONSULTA = "https://pncp.gov.br/api/consulta/v1/contratacoes/atualizacao"
PNCP = "https://pncp.gov.br/api/pncp/v1/orgaos"
MODALIDADES = [6, 8]
SAIDA = Path(__file__).parent.parent / "data" / "vencedores.json"


def _json(url, tentativas=4):
    for a in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                b = r.read()
                return json.loads(b) if b else None
        except Exception as e:
            ultimo = e
            time.sleep(5 * (a + 1))
    if os.environ.get("PNCP_DEBUG"):
        print("PNCP falhou:", url, repr(ultimo), flush=True)
    return None


def atualizadas(dia):
    linhas = []
    for m in MODALIDADES:
        base = f"{CONSULTA}?dataInicial={dia}&dataFinal={dia}&codigoModalidadeContratacao={m}&tamanhoPagina=50"
        p1 = _json(base + "&pagina=1") or {}
        linhas += p1.get("data", [])
        with cf.ThreadPoolExecutor(6) as ex:
            for d in ex.map(lambda p: _json(f"{base}&pagina={p}") or {}, range(2, p1.get("totalPaginas", 0) + 1)):
                linhas += d.get("data", [])
    return linhas


def vencedores_da_compra(r):
    c, a, s = r["orgaoEntidade"]["cnpj"], r["anoCompra"], r["sequencialCompra"]
    base = f"{PNCP}/{c}/compras/{a}/{s}"
    itens = []
    for p in range(1, 6):
        lote = _json(f"{base}/itens?pagina={p}&tamanhoPagina=50") or []
        itens += lote
        if len(lote) < 50:
            break
    out = []
    for i in itens:
        if not i.get("temResultado"):
            continue
        for res in _json(f"{base}/itens/{i['numeroItem']}/resultados") or []:
            if res.get("tipoPessoa") != "PJ":
                continue
            out.append({"cnpj": res["niFornecedor"], "nome": res["nomeRazaoSocialFornecedor"],
                        "porte": res.get("porteFornecedorId"), "valor": res.get("valorTotalHomologado") or 0})
    u = r.get("unidadeOrgao") or {}
    return {"ncp": r["numeroControlePNCP"], "uf": u.get("ufSigla"), "municipio": u.get("municipioNome"),
            "objeto": r.get("objetoCompra", "")[:200], "vencedores": out}


def main(ini, fim):
    d0, d1 = (dt.datetime.strptime(x, "%Y%m%d").date() for x in (ini, fim))
    agg = json.loads(SAIDA.read_text()) if SAIDA.exists() else {}
    vistos = {n for e in agg.values() for n in e["compras"]}
    dias_p = SAIDA.parent / "vencedores_dias.json"  # dias já coletados (a máquina pode parar no meio)
    feitos = set(json.loads(dias_p.read_text())) if dias_p.exists() else set()
    dia = d0
    while dia <= d1:
        if dia.weekday() < 5 and dia.strftime("%Y%m%d") not in feitos:
            t = time.time()
            rows = atualizadas(dia.strftime("%Y%m%d"))
            alvo = [r for r in rows if r.get("valorTotalHomologado") and eh_frota(r.get("objetoCompra", ""))
                    and r["numeroControlePNCP"] not in vistos]
            with cf.ThreadPoolExecutor(4) as ex:
                for comp in ex.map(vencedores_da_compra, alvo):
                    for v in comp["vencedores"]:
                        e = agg.setdefault(v["cnpj"], {"nome": v["nome"], "porte": v["porte"], "valor": 0,
                                                       "itens": 0, "compras": [], "ufs": [], "objetos": []})
                        e["valor"] += v["valor"]; e["itens"] += 1
                        if comp["ncp"] not in e["compras"]:
                            e["compras"].append(comp["ncp"])
                            e["objetos"] = (e["objetos"] + [f"{comp['municipio']}/{comp['uf']}: {comp['objeto']}"])[:5]
                        if comp["uf"] not in e["ufs"]:
                            e["ufs"].append(comp["uf"])
                    vistos.add(comp["ncp"])
            SAIDA.parent.mkdir(exist_ok=True)
            SAIDA.write_text(json.dumps(agg, ensure_ascii=False, indent=1))
            feitos.add(dia.strftime("%Y%m%d")); dias_p.write_text(json.dumps(sorted(feitos)))
            print(f"{dia}: {len(rows)} atualizadas, {len(alvo)} de frota homologadas, {len(agg)} empresas no total "
                  f"({time.time()-t:.0f}s)", flush=True)
        dia += dt.timedelta(days=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
