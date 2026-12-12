"""Gera painel-dados.js (dados do painel de exemplo de preços de pneus) a partir de precos_itens.json do radar-frota.

Uso: python ferramentas/gerar_painel.py CAMINHO/precos_itens.json
"""
import json, sys, statistics as st, datetime as dt, collections
from pathlib import Path

itens = [i for v in json.loads(Path(sys.argv[1]).read_text()).values() for i in v]
corte = (dt.date.today() - dt.timedelta(days=183)).isoformat()
itens = [i for i in itens if (i.get("data") or "")[:10] >= corte and i.get("unit") and i.get("uf")]
por = collections.defaultdict(list)
for i in itens:
    por[i["medida"]].append(i)
top = sorted(por, key=lambda m: -len(por[m]))[:10]
linhas = []
for m in top:
    med = st.median(i["unit"] for i in por[m])
    for i in por[m]:
        if 0.5 * med <= i["unit"] <= 2.5 * med:
            linhas.append([m, i["data"][:10], i["uf"], i["cidade"], round(i.get("qtd") or 0, 2), round(i["unit"], 2),
                           round(i["estimado"], 2) if i.get("estimado") else None, (i.get("fornecedor") or "").title(), (i.get("cnpj") or "")[:8]])
saida = {"gerado": dt.date.today().isoformat(), "medidas": top, "itens": linhas}
Path(__file__).parent.parent.joinpath("painel-dados.js").write_text(
    "window.PAINEL=" + json.dumps(saida, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(linhas), "itens;", top)
