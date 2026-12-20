"""Gera inicio-dados.js: resumo pequeno do painel de preços e do calendário para a prévia da página inicial.

Uso: python ferramentas/gerar_inicio.py   (lê painel-dados.js e calendario-dados.js já gerados)
Chamado no fim de gerar_painel.py e de gerar_calendario.py.
"""
import json, statistics as st, datetime as dt, collections
from pathlib import Path

RAIZ = Path(__file__).parent.parent
SAIDA = RAIZ / "inicio-dados.js"


def _ler(nome):
    s = (RAIZ / "ferramentas" / "dados" / nome).read_text()
    return json.loads(s[s.index("=") + 1:].strip().rstrip(";"))


def precos():
    out = {}
    for prod, d in _ler("painel-dados.js")["produtos"].items():
        medidas = []
        for m in d["medidas"][:4]:
            it = [i for i in d["itens"] if i[0] == m]
            if len(it) < 8:
                continue
            est = [i[6] for i in it if i[6]]
            por = collections.defaultdict(list)
            for i in it:
                por[i[2]].append(i[5])
            ufs = sorted(((u, round(st.median(v), 2), len(v)) for u, v in por.items() if len(v) >= 3), key=lambda x: -x[2])[:8]
            desc = [1 - i[5] / i[6] for i in it if i[6]]  # mesma conta do painel: mediana do desconto de cada item
            medidas.append({"m": m, "venc": round(st.median(i[5] for i in it), 2), "est": round(st.median(est), 2) if est else None,
                            "desc": round(st.median(desc), 3) if desc else None,
                            "n": len(it), "cid": len({(i[3], i[2]) for i in it}), "ufs": sorted(ufs, key=lambda x: x[1])})
        if medidas:
            out[prod] = medidas
    return out


def calendario():
    c = _ler("calendario-dados.js")
    hoje = dt.date.today()
    meses = []
    a, m = hoje.year, hoje.month
    for _ in range(6):
        meses.append(f"{a}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    cont = {r: {k: [0, 0] for k in meses} for r in ("pneu", "bateria", "lubrificante", "pecas")}
    for r, uf, cid, org, obj, fim, val in c["atas"]:
        if fim >= hoje.isoformat() and fim[:7] in cont.get(r, {}):
            cont[r][fim[:7]][0] += 1
            cont[r][fim[:7]][1] += val or 0
    return {"meses": meses, "ramos": cont, "gerado": c["gerado"]}


def gerar():
    saida = {"gerado": dt.date.today().isoformat(), "precos": precos(), "calendario": calendario()}
    SAIDA.write_text("window.INICIO=" + json.dumps(saida, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("inicio-dados.js", SAIDA.stat().st_size, "bytes")


if __name__ == "__main__":
    gerar()
