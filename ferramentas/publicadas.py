"""Coleta completa das licitações publicadas no PNCP num dia (todas as UFs), por modalidade."""
import json, time, urllib.request, concurrent.futures as cf
API = "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"
MODALIDADES = [6, 8, 4]  # pregão eletrônico, dispensa, concorrência eletrônica

def _get(params, tentativas=5):
    url = API + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    for a in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                b = r.read()
                return json.loads(b) if b else {"data": [], "totalPaginas": 0}
        except Exception:
            time.sleep(min(60, 5 * 2 ** a))  # 5, 10, 20, 40, 60 s
    # Nunca devolver lista vazia em silêncio: um boletim incompleto é pior do que um atraso.
    raise RuntimeError(f"PNCP sem resposta: {url}")

def publicadas(dia_aaaammdd, rodadas=7, espera=600):
    """Tenta a coleta completa do dia; se o PNCP estiver fora, espera e tenta de novo (até ~1h)."""
    for r in range(rodadas):
        try:
            return _publicadas(dia_aaaammdd)
        except RuntimeError as e:
            if r == rodadas - 1:
                raise
            print(f"{e} - nova tentativa em {espera // 60} min", flush=True)
            time.sleep(espera)

def _publicadas(dia_aaaammdd):
    linhas = []
    for m in MODALIDADES:
        base = {"dataInicial": dia_aaaammdd, "dataFinal": dia_aaaammdd,
                "codigoModalidadeContratacao": m, "tamanhoPagina": 50}
        p1 = _get({**base, "pagina": 1})
        linhas += p1.get("data", [])

        def pagina(p):
            try:
                return p, _get({**base, "pagina": p})
            except RuntimeError:
                return p, None
        faltam = list(range(2, p1.get("totalPaginas", 0) + 1))
        # o PNCP às vezes deixa de responder uma página solta: refaz só as que falharam, com calma
        for rodada in range(4):
            if not faltam:
                break
            if rodada:
                time.sleep(30)
            with cf.ThreadPoolExecutor(4 if rodada == 0 else 1) as ex:
                res = list(ex.map(pagina, faltam))
            faltam = [p for p, d in res if d is None]
            for p, d in res:
                if d is not None:
                    linhas += d.get("data", [])
        if faltam:
            raise RuntimeError(f"PNCP sem resposta: modalidade {m}, páginas {faltam} de {dia_aaaammdd}")
    return linhas

def normalizar(r):
    """Converte um registro da API de consulta para o formato usado no restante do sistema."""
    u = r.get("unidadeOrgao") or {}
    return {"numero_controle_pncp": r["numeroControlePNCP"], "uf": u.get("ufSigla"),
            "municipio_nome": u.get("municipioNome"), "orgao_nome": (r.get("orgaoEntidade") or {}).get("razaoSocial"),
            "description": r.get("objetoCompra"), "title": "", "modalidade_licitacao_nome": r.get("modalidadeNome"),
            "data_fim_vigencia": r.get("dataEncerramentoProposta"), "valor_global": r.get("valorTotalEstimado")}
