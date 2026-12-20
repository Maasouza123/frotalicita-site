"""Gera painel-dados.js (painel de preços vencedores) a partir de ferramentas/dados/precos_<produto>.json.

Uso: python ferramentas/gerar_painel.py
Fica com os últimos 6 meses, as medidas mais compradas de cada produto e retira valores fora de
0,5 a 2,5 vezes a mediana da medida (costumam ser erro de cadastro ou outro produto).
"""
import json, statistics as st, datetime as dt, collections
from pathlib import Path

DADOS = Path(__file__).parent / "dados"
SAIDA = Path(__file__).parent / "dados" / "painel-dados.js"  # completo: fica fora das páginas públicas
TOP = {"pneu": 10, "bateria": 8, "lubrificante": 6}


def _titulo(nome):
    if "omitido" in nome:
        return "MEI ou pessoa física (nome omitido)"
    return nome.title()


def produto(nome):
    arq = DADOS / f"precos_{nome}.json"
    if not arq.exists():
        return {"medidas": [], "itens": []}
    itens = [i for v in json.loads(arq.read_text()).values() for i in v]
    corte = (dt.date.today() - dt.timedelta(days=183)).isoformat()
    itens = [i for i in itens if (i.get("data") or "")[:10] >= corte and i.get("unit") and i.get("uf") and i.get("medida")]
    por = collections.defaultdict(list)
    for i in itens:
        por[i["medida"]].append(i)
    top = [m for m in sorted(por, key=lambda m: -len(por[m])) if len(por[m]) >= 8][:TOP[nome]]
    linhas = []
    for m in top:
        med = st.median(i["unit"] for i in por[m])
        for i in por[m]:
            if 0.5 * med <= i["unit"] <= 2.5 * med:
                linhas.append([m, i["data"][:10], i["uf"], i.get("cidade") or "", round(i.get("qtd") or 0, 2),
                               round(i["unit"], 2), round(i["estimado"], 2) if i.get("estimado") else None,
                               _titulo(i.get("fornecedor") or ""),
                               i.get("raiz") or ""])
    return {"medidas": top, "itens": linhas}


def gerar():
    saida = {"gerado": dt.date.today().isoformat(), "produtos": {p: produto(p) for p in TOP}}
    SAIDA.write_text("window.PAINEL=" + json.dumps(saida, ensure_ascii=False, separators=(",", ":")) + ";\n")
    for p, d in saida["produtos"].items():
        print(p, len(d["itens"]), "itens;", d["medidas"])


if __name__ == "__main__":
    gerar()
    import gerar_inicio
    gerar_inicio.gerar()
