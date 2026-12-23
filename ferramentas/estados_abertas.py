"""Atualiza, em cada estados/xx.html, o bloco "Licitações de frota abertas agora" (roda junto com o mapa).

Uso: python ferramentas/estados_abertas.py
Lê ferramentas/dados/abertas.json (gravado por gerar_mapa.py) e troca o trecho entre <!--ABERTAS--> e <!--/ABERTAS-->.
"""
import json, html, datetime as dt, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from filtrar import eh_frota
from gerar_estados import UFS, PREP, corta

RAIZ = Path(__file__).resolve().parent.parent
INI, FIM = "<!--ABERTAS-->", "<!--/ABERTAS-->"
ANCORA = '<section style="padding-top:24px"><div class="faixa">'
MAX = 8


def _moeda(v):
    return ("R$ " + f"{v:,.0f}".replace(",", ".")) if v else "valor não informado"


def _prazo(s):
    try:
        d = dt.datetime.fromisoformat(s[:19])
        return f"{d:%d/%m} às {d.hour}h{d.minute:02d}".replace("h00", "h")
    except Exception:
        return "prazo não informado"


def bloco(uf, lista, agora):
    p, nome = PREP[uf], UFS[uf]
    tit = f"<h2 style='margin-top:48px'>Licitações de frota abertas agora {p} {nome}</h2>"
    if not lista:
        return (f"{INI}{tit}<p class='suave'>Nenhuma licitação de frota publicada no PNCP nos últimos dias está recebendo propostas "
                f"{p} {nome} neste momento. Elas aparecem quase todo dia: o boletim avisa assim que sair. "
                f"Atualizado em {agora:%d/%m/%Y}.</p>{FIM}")
    itens = "".join(
        f"<li><b>{html.escape(x.get('municipio_nome') or '')}:</b> {html.escape(corta(x.get('description') or '', 120).capitalize())} "
        f"<span class='suave'>· {_moeda(x.get('valor_global'))} · propostas até {_prazo(x.get('data_fim_vigencia') or '')}</span></li>"
        for x in lista[:MAX])
    mais = f" e mais {len(lista) - MAX}" if len(lista) > MAX else ""
    return (f"{INI}{tit}<p class='suave'>{len(lista)} licitaç{'ão' if len(lista) == 1 else 'ões'} recebendo propostas, "
            f"segundo o PNCP. Atualizado em {agora:%d/%m/%Y}.</p><div class='exemplo'><ul>{itens}</ul></div>"
            f"<p class='suave'>No boletim, cada uma chega com o edital resumido.{(' Mostrando as ' + str(MAX) + ' que fecham primeiro.') if mais else ''}</p>{FIM}")


def main():
    agora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=3)  # horário de Brasília
    ab = json.loads((RAIZ / "ferramentas" / "dados" / "abertas.json").read_text())["abertas"].values()
    por = {}
    for x in ab:
        if (x.get("data_fim_vigencia") or "") > agora.isoformat() and eh_frota(x.get("description")):
            por.setdefault(x.get("uf"), []).append(x)
    for uf in UFS:
        arq = RAIZ / "estados" / f"{uf.lower()}.html"
        if not arq.exists():
            continue
        t = arq.read_text()
        lista = sorted(por.get(uf, []), key=lambda x: x.get("data_fim_vigencia") or "")
        novo = bloco(uf, lista, agora)
        if INI in t:
            t = t[:t.index(INI)] + novo + t[t.index(FIM) + len(FIM):]
        elif ANCORA in t:
            t = t.replace(ANCORA, ANCORA + "\n" + novo, 1)
        else:
            print("sem lugar para o bloco:", arq.name)
            continue
        arq.write_text(t)
    print({uf: len(v) for uf, v in sorted(por.items())})


if __name__ == "__main__":
    main()
