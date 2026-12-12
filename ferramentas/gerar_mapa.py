"""Gera mapa.js: contorno dos estados (SVG simplificado) + licitações de frota abertas na semana + números por estado.

Uso: python ferramentas/gerar_mapa.py GEOJSON_ESTADOS MUNICIPIOS_CSV ABERTAS_JSON VENCEDORES_JSON
  GEOJSON_ESTADOS: brazil-states.geojson (Code for America, licença MIT)
  MUNICIPIOS_CSV: municipios.csv (kelvins/municipios-brasileiros, licença MIT)
"""
import csv, json, math, re, sys, unicodedata, datetime as dt
from pathlib import Path

W = 1000
LON0, LON1, LAT0, LAT1 = -74.2, -34.6, -33.9, 5.4
KX = math.cos(math.radians(15))
ESC = W / ((LON1 - LON0) * KX)
H = round((LAT1 - LAT0) * ESC)

RAMOS = [("Pneus", r"pneu|camaras?\s+de\s+ar|recapag|borracharia"),
         ("Lubrificantes", r"lubrific|oleos?\s+(lubr|de\s+motor|para\s+motor|hidraul)|graxa"),
         ("Baterias", r"bateria"),
         ("Manutenção", r"manutencao|mecanic|oficina|funilaria|retifica"),
         ("Peças", r"peca|acessorio|filtro")]


def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def xy(lon, lat):
    return ((lon - LON0) * KX * ESC, (LAT1 - lat) * ESC)


def dp(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-9
    i, dmax = 0, 0
    for k in range(1, len(pts) - 1):
        d = abs(dy * (pts[k][0] - a[0]) - dx * (pts[k][1] - a[1])) / n
        if d > dmax:
            i, dmax = k, d
    if dmax <= tol:
        return [a, b]
    return dp(pts[:i + 1], tol)[:-1] + dp(pts[i:], tol)


def caminho(geom, tol=1.1):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    partes = []
    for poly in polys:
        anel = [xy(*p) for p in poly[0]]
        meio = len(anel) // 2  # anel fechado: simplifica as duas metades (início e fim são o mesmo ponto)
        s = dp(anel[:meio + 1], tol)[:-1] + dp(anel[meio:], tol)
        if len(s) < 4:
            continue
        partes.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in s) + "Z")
    return "".join(partes)


def main(geo, mun, abertas, venc):
    g = json.loads(Path(geo).read_text())
    estados = {f["properties"]["sigla"]: {"nome": f["properties"]["name"], "d": caminho(f["geometry"])} for f in g["features"]}
    cod_uf = {"12": "AC", "27": "AL", "16": "AP", "13": "AM", "29": "BA", "23": "CE", "53": "DF", "32": "ES", "52": "GO",
              "21": "MA", "51": "MT", "50": "MS", "31": "MG", "15": "PA", "25": "PB", "41": "PR", "26": "PE", "22": "PI",
              "33": "RJ", "24": "RN", "43": "RS", "11": "RO", "14": "RR", "42": "SC", "35": "SP", "28": "SE", "17": "TO"}
    coords = {}
    for r in csv.DictReader(open(mun, encoding="utf-8")):
        coords[(norm(r["nome"]), cod_uf[r["codigo_uf"]])] = (float(r["longitude"]), float(r["latitude"]))
    agora = dt.datetime.now().isoformat()
    pings, por_uf = [], {}
    for a in json.loads(Path(abertas).read_text()).values():
        uf, cid = a.get("uf"), a.get("municipio_nome") or ""
        if not uf or (a.get("data_fim_vigencia") or "") < agora:
            continue
        por_uf[uf] = por_uf.get(uf, 0) + 1
        c = coords.get((norm(cid), uf))
        if not c:
            continue
        t = norm(a.get("description"))
        ramo = next((n for n, rx in RAMOS if re.search(rx, t)), "Frota")
        x, y = xy(*c)
        fim = a.get("data_fim_vigencia") or ""
        pings.append({"x": round(x, 1), "y": round(y, 1), "uf": uf, "cid": cid.title().replace(" De ", " de ").replace(" Do ", " do ").replace(" Da ", " da ").replace(" Dos ", " dos ").replace(" Das ", " das "),
                      "ramo": ramo, "valor": a.get("valor_global") or 0,
                      "prazo": f"{fim[8:10]}/{fim[5:7]}" if len(fim) >= 10 else ""})
    empresas = {}
    for e in json.loads(Path(venc).read_text()).values():
        for uf in e["ufs"]:
            empresas[uf] = empresas.get(uf, 0) + 1
    # ordem de entrada na animação: alterna estados, maiores valores primeiro dentro de cada estado
    pings.sort(key=lambda p: -p["valor"])
    dados = {"w": W, "h": H, "estados": estados, "pings": pings[:160],
             "abertas": por_uf, "empresas": empresas, "total_abertas": sum(por_uf.values()),
             "atualizado": dt.date.today().strftime("%d/%m/%Y")}
    Path("mapa.js").write_text("window.MAPA=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("mapa.js", round(Path("mapa.js").stat().st_size / 1024), "KB,", len(pings), "pings,", dados["total_abertas"], "abertas")


if __name__ == "__main__":
    main(*sys.argv[1:5])
