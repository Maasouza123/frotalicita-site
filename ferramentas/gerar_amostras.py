"""Gera as amostras FIXAS das páginas públicas (painel-amostra.js e calendario-amostra.js).

Uso: python ferramentas/gerar_amostras.py [UF=PR]
Roda só quando quisermos trocar a amostra; NÃO entra nas atualizações automáticas.
Fica só um estado, e os nomes de empresas e de órgãos saem (eles vão só para assinantes, por e-mail).
"""
import json, sys, datetime as dt
from pathlib import Path

RAIZ = Path(__file__).parent.parent
DADOS = Path(__file__).parent / "dados"
OCULTO = "Nome só para assinantes"


def _ler(arq):
    s = arq.read_text()
    return json.loads(s[s.index("=") + 1:].strip().rstrip(";"))


def gerar(uf="PR"):
    p = _ler(DADOS / "painel-dados.js")
    for prod, d in p["produtos"].items():
        itens = [i[:7] + [OCULTO, ""] for i in d["itens"] if i[2] == uf]
        d["itens"] = itens
        d["medidas"] = [m for m in d["medidas"] if sum(1 for i in itens if i[0] == m) >= 3]
    p["amostra"] = uf
    (RAIZ / "painel-amostra.js").write_text("window.PAINEL=" + json.dumps(p, ensure_ascii=False, separators=(",", ":")) + ";\n")
    c = _ler(DADOS / "calendario-dados.js")
    c["atas"] = [[a[0], a[1], "Município", OCULTO] + a[4:] for a in c["atas"] if a[1] == uf]
    c["pca"] = [[x[0], x[1], "Município", OCULTO] + x[4:] for x in c["pca"] if x[1] == uf]
    c["amostra"] = uf
    (RAIZ / "calendario-amostra.js").write_text("window.CALENDARIO=" + json.dumps(c, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("amostras de", uf, "geradas com dados de", p["gerado"], "e", c["gerado"])


if __name__ == "__main__":
    gerar(sys.argv[1] if len(sys.argv) > 1 else "PR")
