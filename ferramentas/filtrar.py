"""Pré-filtro do nicho frota (peças, pneus, baterias, lubrificantes, manutenção de veículos/máquinas).
Na produção, cada candidato passa ainda por uma classificação pela IA."""
import re, unicodedata
def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()

POS = re.compile(r"""
 pecas?\s+(automotiv|e\s+acessorios|de\s+reposicao|originais|genuin|para\s+(veiculo|maquina|frota|onibus|caminh|motocicl|trator))
|autopecas|auto\s*pecas
|\bpneus?\b|camaras?\s+de\s+ar|recapagem|ressolagem|borracharia
|baterias?\s+(automotiv|para\s+veicul|estacionari)
|lubrificant|oleo(s)?\s+(lubrificant|de\s+motor|hidraulic|para\s+motor)|graxa|filtros?\s+(de\s+oleo|de\s+ar|de\s+combustivel|automotiv)
|manutencao\s+(preventiva\s+e\s+corretiva\s+|corretiva\s+e\s+preventiva\s+)?(mecanica\s+)?(d[aeo]s?\s+)?(veiculos?|frota|maquinas?\s+(pesadas|agricolas|rodoviarias)|onibus|caminho|motocicl|tratores?)
|servicos?\s+mecanic|retifica\s+de\s+motor|funilaria|lanternagem|auto\s*eletric|alinhamento\s+e\s+balanceamento
""", re.X)

NEG = re.compile(r"""
 ar[\s-]+condicionado|climatiza|elevador|predial|informatica|computador|impressora|software|odontolog|hospitalar
|equipamentos?\s+medic|aparelhos\s+de\s+(som|ar)|cartao\s+combustivel|gerenciamento\s+(eletronico\s+)?de\s+frota
|locacao\s+de\s+veiculos|transporte\s+escolar|seguro|pa\s+carregadeira|gerenciamento\s+(\w+\s+){0,2}(da\s+|de\s+)?manutencao|preservativ|lubrificante\s+intimo|gel\s+lubrificante|aquisicao\s+de\s+(\d+\s*(\(\s*\w+\s*\)\s*)?|um\s+|uma\s+)?(novos?\s+)?(maquinas?|veiculos?|caminh|trator|onibus|ambulancia|motoniveladora|retroescavadeira|equipamento|implemento|carreta)
""", re.X)

# fora do ramo, a não ser que o texto fale claramente de veículo (compras mistas com pneus continuam)
NEG2 = re.compile(r"laborat|cozinha|lavanderia|refrigera[cd]|copiadora|eletrodomest|odonto|nobreak|no-break|\bups\b|estacionari"
                  r"|vacina|sapatos|longarina|mobiliario|uniforme|vestuario|grupo\s+gerador|gerador(es)?\s+de\s+energia|combustiveis\s+\(")
FORTE = re.compile(r"pneu|veicul|automotiv|frota|caminh|onibus|motocicl|trator|ambulanc|maquinas?\s+pesad|camaras?\s+de\s+ar")

# peça, componente ou conserto ligado a um veículo ou máquina: "peças mecânicas e elétricas para veículos", "pastilhas de freio para a frota"
VEICULO = (r"(veicul|automotiv|automove|\bfrota|caminh|onibus|motocicl|\bmotos?\b(?!\s*-?\s*(gerador|bomba))|trator|ambulanc|viatura|motoniveladora|patrol|escavadeira"
           r"|carregadeira|rolo\s+compactador|maquinas?\s+(pesad|agricol|rodoviari)|maquinario)")
AMPLO = re.compile(r"\b(pecas?|componentes|manutencao|conserto|reparos?|revisao|reforma|freios?|pastilhas?\s+de\s+freio|lonas?\s+de\s+freio|embreage(m|ns)"
                   r"|amortecedor(es)?|suspensao|radiador(es)?|para-?\s?brisas?|escapamentos?|alternador(es)?|motor(es)?\s+de\s+partida|filtros?"
                   r"|molas?|rolamentos?|correias?|parachoques?|retrovisor(es)?|baterias?|laminas?|mangueiras?\s+hidraulicas?)\b[^.;]{0,90}?" + VEICULO)
FORA = re.compile(r"\b(locacao|aluguel|fretamento|transporte\s+de|motorista|operador|rocadeira|motosserra|esgotamento|iluminacao\s+publica|paviment|embarcac|nautic|lavagem|brinquedo|outsourcing|combustive(l|is)\b(?!.*\bfiltro)"
                  r"|(manutencao|reforma|recuperacao)\s+(d[aeo]s?\s+)?(\w+\s+){0,2}(estrada|vias?\b|predi|escola|praca))")


def eh_frota(objeto: str) -> bool:
    t = norm(objeto)
    if AMPLO.search(t) and not re.search(r"split|\bbtus?\b|predi|aparelho", t):  # ar-condicionado do próprio veículo não tira a oficina da lista
        t = re.sub(r"ar[\s-]+condicionado", "", t)
    if NEG.search(t) or not (POS.search(t) or (AMPLO.search(t) and not FORA.search(t))):
        return False
    return not (NEG2.search(t) and not FORTE.search(t))
