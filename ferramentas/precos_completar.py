"""Preenche o histórico de um produto novo do painel (ex.: lubrificante) a partir de uma lista de compras.

Uso: python ferramentas/precos_completar.py lubrificante [minutos=80]
Lê ferramentas/dados/compras_<produto>.json ({ncp: "Cidade/UF: objeto"}, compras de frota já homologadas),
busca no PNCP os itens com preço e grava em ferramentas/dados/precos_<produto>.json.
Retoma de onde parou: rode de novo até dizer "faltam 0".
"""
import json, sys, time, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from precos import itens_da_compra
from precos_diario import enxuto, _arq

DADOS = Path(__file__).parent / "dados"


def completar(produto, minutos=80):
    lista = json.loads((DADOS / f"compras_{produto}.json").read_text())
    arq = _arq(produto)
    feitos = json.loads(arq.read_text()) if arq.exists() else {}
    alvo = [n for n in lista if n not in feitos]
    print(len(alvo), "compras para ler", flush=True)
    fim = time.time() + minutos * 60
    ex = cf.ThreadPoolExecutor(6)
    futs = {}
    it = iter(alvo)
    def mais():
        for n in it:
            futs[ex.submit(itens_da_compra, n, lista[n], produto)] = n
            if len(futs) >= 12:
                return
    mais()
    k = 0
    erros = []
    while futs and time.time() < fim:
        pronto, _ = cf.wait(list(futs), return_when=cf.FIRST_COMPLETED)
        for f in pronto:
            n = futs.pop(f)
            try:
                feitos[n] = [enxuto(i) for i in f.result()]
            except Exception as e:
                erros.append(n)  # fica para a próxima rodada
                if len(erros) <= 3:
                    print("falhou", n, repr(e), flush=True)
            k += 1
            if k % 25 == 0:
                arq.write_text(json.dumps(feitos, ensure_ascii=False, separators=(",", ":")))
                print(f"{k}/{len(alvo)} · {sum(len(x) for x in feitos.values())} itens com preço", flush=True)
        mais()
    ex.shutdown(wait=False, cancel_futures=True)
    arq.write_text(json.dumps(feitos, ensure_ascii=False, separators=(",", ":")))
    print("faltam", len([n for n in lista if n not in feitos]), "·", sum(len(x) for x in feitos.values()), "itens", flush=True)


if __name__ == "__main__":
    completar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 80)
    import gerar_painel
    gerar_painel.gerar()
    import gerar_inicio
    gerar_inicio.gerar()
