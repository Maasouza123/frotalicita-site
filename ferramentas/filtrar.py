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

def eh_frota(objeto: str) -> bool:
    t = norm(objeto)
    return bool(POS.search(t)) and not NEG.search(t)
