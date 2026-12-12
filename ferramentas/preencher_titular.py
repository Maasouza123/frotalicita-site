"""Troca os campos provisórios do site pelos dados reais do titular, em todas as páginas.

Uso: python ferramentas/preencher_titular.py "Nome ou razão social" "00.000.000/0001-00" "contato@dominio.com.br"
"""
import sys, datetime as dt
from pathlib import Path

RAIZ = Path(__file__).parent.parent
nome, cnpj, contato = sys.argv[1:4]
trocas = {"[NOME DO TITULAR]": nome, "[__.___.___/____-__]": cnpj, "[contato@frotalicita.com.br]": contato,
          "Última atualização: [DATA]": f"Última atualização: {dt.date.today():%d/%m/%Y}"}
for f in RAIZ.rglob("*.html"):
    t = f.read_text()
    novo = t
    for a, b in trocas.items():
        novo = novo.replace(a, b)
    if novo != t:
        f.write_text(novo)
        print("atualizado:", f.relative_to(RAIZ))
resto = [str(f.relative_to(RAIZ)) for f in RAIZ.rglob("*.html") if "[NOME DO TITULAR]" in f.read_text() or "[__." in f.read_text()]
print("ainda com campo provisório:", resto or "nenhum")
