"""Gera as páginas por estado (estados/xx.html) a partir da lista de vencedores do PNCP.

Uso: python ferramentas/gerar_estados.py caminho/para/vencedores.json "1 a 10 de dezembro de 2026"
"""
import json, sys, html, collections
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UFS = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
       "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
       "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
       "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
       "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
       "SE": "Sergipe", "TO": "Tocantins"}
PREP = {"AC": "no", "AL": "em", "AP": "no", "AM": "no", "BA": "na", "CE": "no", "DF": "no", "ES": "no",
        "GO": "em", "MA": "no", "MT": "em", "MS": "em", "MG": "em", "PA": "no", "PB": "na", "PR": "no",
        "PE": "em", "PI": "no", "RJ": "no", "RN": "no", "RS": "no", "RO": "em", "RR": "em", "SC": "em",
        "SP": "em", "SE": "em", "TO": "no"}


def corta(t, n=140):
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:(/-") + "…"


def cidade(c):
    return " ".join(w if w in ("de", "do", "da", "dos", "das", "d'oeste") else w.capitalize() for w in c.lower().split())


def cabeca(titulo, desc, prefixo=""):
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="{prefixo}estilo.css?v=8">
</head>
<body>
<header class="topo"><div class="faixa">
<a class="marca" href="{prefixo}./">frotalicita<span class="ponto">.</span></a>
<a class="botao pequeno" href="{prefixo}./#teste">Testar grátis</a>
</div></header>
<main>"""


RODAPE = """</main>
<footer><div class="faixa">
<a class="marca" href="../">frotalicita<span class="ponto">.</span></a>
<p><a href="./">Licitações de frota por estado</a> · <a href="../guias/">Guias</a> · <a href="../privacidade.html">Política de privacidade</a> · <a href="../termos.html">Termos de uso</a></p>
<p>Serviço independente, sem vínculo com o governo ou com o PNCP.</p>
</div></footer>
</body>
</html>
"""


def main(arq, periodo):
    venc = json.loads(Path(arq).read_text())
    empresas = collections.Counter()
    cidades = collections.defaultdict(collections.Counter)
    exemplos = collections.defaultdict(list)
    for e in venc.values():
        for uf in e["ufs"]:
            empresas[uf] += 1
        for o in e["objetos"]:
            local, _, obj = o.partition(": ")
            cid, _, uf = local.rpartition("/")
            if uf in UFS:
                cidades[uf][cid] += 1
                if len(exemplos[uf]) < 4 and obj and all(obj[:40] != x[1][:40] for x in exemplos[uf]):
                    exemplos[uf].append((cid, obj))
    pasta = RAIZ / "estados"
    pasta.mkdir(exist_ok=True)
    for uf, nome in UFS.items():
        p = PREP[uf]
        titulo = f"Licitações de peças, pneus e manutenção de frota {p} {nome} | FrotaLicita"
        desc = (f"Licitações públicas de autopeças, pneus, lubrificantes, baterias e manutenção de veículos {p} {nome}, "
                f"com o edital resumido no seu e-mail todo dia útil. 14 dias grátis.")
        n = empresas.get(uf, 0)
        top = ", ".join(cidade(c) for c, _ in cidades[uf].most_common(8) if c)
        ex = "".join(f"<li><b>{html.escape(cidade(c))}:</b> {html.escape(corta(o).capitalize())}</li>" for c, o in exemplos[uf])
        dados = (f"<div class='numeros' style='margin-top:28px'><div class='bloco'><p class='n'>{f'{n:,}'.replace(',', '.')}</p>"
                 f"<p class='suave'>empresas venceram licitações de frota {p} {nome} entre {periodo}</p></div></div>") if n else ""
        compras = (f"<h2 style='margin-top:48px'>Quem está comprando</h2>"
                   f"<p class='suave'>Cidades {p} {nome} onde órgãos públicos fecharam compras de frota no período: {html.escape(top)}.</p>") if top else ""
        lista = f"<h2 style='margin-top:48px'>Exemplos de compras recentes</h2><div class='exemplo'><ul>{ex}</ul></div>" if ex else ""
        pagina = cabeca(titulo, desc, "../") + f"""
<section class="hero" style="padding-bottom:24px"><div class="faixa">
<p class="etiqueta">{nome}</p>
<h1 style="text-align:left;font-size:clamp(34px,5.6vw,68px);margin-top:18px">Licitações de frota {p} {nome}</h1>
<p class="grande suave" style="max-width:820px;font-size:20px">Prefeituras, governo do estado e órgãos federais {p} {nome} compram peças, pneus, lubrificantes, baterias e serviços de oficina o ano inteiro. O FrotaLicita manda todo dia útil, antes das 7h, as licitações abertas {p} {nome} com o edital resumido.</p>
<a class="botao" href="../#teste">Testar 14 dias grátis <span class="seta">→</span></a>
{dados}
</div></section>
<section style="padding-top:24px"><div class="faixa">
<!--ABERTAS--><!--/ABERTAS-->
{compras}
{lista}
<h2 style="margin-top:48px">O que você recebe</h2>
<div class="passos">
<div class="passo"><span class="num">1</span><div><h3>Só licitações {p} {nome}</h3><p>Ou até 3 estados no plano Pro.</p></div></div>
<div class="passo"><span class="num">2</span><div><h3>Só o que é de frota</h3><p>Peças, pneus, lubrificantes, baterias e manutenção, ainda recebendo propostas.</p></div></div>
<div class="passo"><span class="num">3</span><div><h3>Edital resumido</h3><p>Valor, prazo, quem pode participar, documentos e pontos de atenção. Feito por IA, com link para o edital original.</p></div></div>
</div>
<p class="fonte">Dados públicos do Portal Nacional de Contratações Públicas (PNCP), período entre {periodo}.</p>
</div></section>
""" + RODAPE
        (pasta / f"{uf.lower()}.html").write_text(pagina)
    links = "".join(f"<a class='bloco' style='text-decoration:none;color:inherit' href='{uf.lower()}.html'>"
                    f"<h3 style='margin:0'>{nome}</h3><p class='suave' style='margin:0'>{f'{empresas.get(uf, 0):,}'.replace(',', '.')} empresas vencedoras</p></a>"
                    for uf, nome in sorted(UFS.items(), key=lambda x: x[1]))
    (pasta / "index.html").write_text(
        cabeca("Licitações de frota por estado | FrotaLicita",
               "Licitações de peças, pneus, lubrificantes e manutenção de frota em todos os estados do Brasil.", "../")
        + f"""<section><div class="faixa"><h1 style="font-size:clamp(34px,5.6vw,68px)">Licitações de frota por estado</h1>
<p class="suave">Escolha o seu estado. Empresas vencedoras entre {periodo}, segundo o PNCP.</p>
<div class="cartoes" style="margin-top:28px">{links}</div></div></section>""" + RODAPE)
    print("ok", len(UFS))
    import estados_abertas  # preenche de novo a lista de abertas
    estados_abertas.main()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
