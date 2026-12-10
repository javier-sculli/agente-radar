"""Radar de precios: saca una foto de los celulares de deVentas contra Cetrogar, Oncity y Frávega.

Uso: python3 radar.py
Guarda la foto en fotos/AAAA-MM-DD.json y escribe ultimo-resumen.md comparando con la foto anterior.
Todo es cálculo: no usa IA ni claves. Solo librería estándar de Python.
"""
import datetime
import glob
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
TIMEOUT = 30
ACCESORIO = re.compile(r"\b(funda|vidrio|templado|case|protector|cargador|film|cover|lamina)\b", re.I)
COMBO = re.compile(r"combo|\s\+\s*(auricular|smartwatch|havit|parlante)", re.I)


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read().decode()
    except urllib.error.HTTPError as e:
        # El detalle dice quién bloquea: el entorno (dominio no habilitado) o el sitio (su firewall)
        cuerpo = e.read(300).decode(errors="replace").replace("\n", " ")
        raise RuntimeError(f"HTTP {e.code} · servidor: {e.headers.get('Server') or e.headers.get('Via') or '?'} · {cuerpo[:160]}")


def deventas():
    ps = json.loads(_get("https://deventas.com/wp-json/wc/store/v1/products?category=203&per_page=100"))
    for p in ps:
        if not any(c["slug"] == "celulares" for c in p["categories"]):
            continue
        pr = p["prices"]
        k = 10 ** pr["currency_minor_unit"]
        yield dict(titulo=p["name"], sku=p["sku"], precio=int(pr["price"]) / k,
                   precio_lista=int(pr["regular_price"]) / k, en_stock=p["is_in_stock"],
                   vendedor="deVentas", url=p["permalink"])


def _vtex(host, nombre, q):
    """Búsqueda pública de VTEX (Cetrogar y Oncity usan la misma)."""
    d = json.loads(_get(f"https://{host}/api/io/_v/api/intelligent-search/product_search/?count=30&query="
                        + urllib.parse.quote(q)))
    for p in d["products"]:
        for it in p["items"]:
            o = it["sellers"][0]["commertialOffer"]
            if not o["Price"]:
                continue
            yield dict(titulo=p["productName"], sku=(it.get("referenceId") or [{}])[0].get("Value"),
                       precio=o["Price"], precio_lista=o["ListPrice"], en_stock=o["AvailableQuantity"] > 0,
                       vendedor=nombre, url=f"https://{host}/" + p["linkText"] + "/p")


def cetrogar(q):
    return _vtex("www.cetrogar.com.ar", "Cetrogar", q)


def oncity(q):
    return _vtex("www.oncity.com", "Oncity", q)


def fravega(q):
    h = _get("https://www.fravega.com/l/?keyword=" + urllib.parse.quote(q))
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    if not m:
        raise RuntimeError("Frávega: la página de búsqueda no trajo datos (__NEXT_DATA__)")
    st = json.loads(m.group(1))["props"]["pageProps"]["__APOLLO_STATE__"]

    def res(o):
        if isinstance(o, dict) and "__ref" in o:
            return res(st[o["__ref"]])
        if isinstance(o, dict):
            return {k: res(v) for k, v in o.items()}
        if isinstance(o, list):
            return [res(x) for x in o]
        return o

    for k, v in st["ROOT_QUERY"].items():
        if k.startswith("items(") and isinstance(v, dict) and "results" in v:
            for r in map(res, v["results"]):
                p = r.get("pricing") or [{}]
                p = p[0] if isinstance(p, list) else p
                if not p.get("salePrice"):
                    continue
                vend = r["seller"]["commercialName"]
                yield dict(titulo=r["item"]["title"], sku=r.get("code"), precio=p["salePrice"],
                           precio_lista=p.get("listPrice"), en_stock=True,
                           vendedor="Frávega" if vend == "Fravega" else vend,
                           url="https://www.fravega.com/p/" + r["item"]["slug"] + "-" + str(r.get("code")) + "/")
            return


def modelo_gb(t):
    n = re.sub(r"\s+", " ", t.lower().replace("galaxy", "").replace("samsung", ""))
    n = re.sub(r"z\s*fold\s*(\d)", r"zfold\1", n)
    n = re.sub(r"z\s*flip\s*(\d)", r"zflip\1", n)
    n = re.sub(r"(s\d+)\s*fe\b", r"\1fe", n)
    m = re.search(r"\b(zfold\d|zflip\d|s\d+fe|s\d+\+|s\d+ ultra|s\d+|a\d+|m\d+)", n)
    caps = [int(x) for x in re.findall(r"(\d{2,4})\s*gb", n) if int(x) >= 32]
    caps += [int(x) for x in re.findall(r"(\d{2,4})\s*/\s*\d+\s*gb", n) if int(x) >= 32]
    return (m.group(1).replace(" ", "") if m else None), (str(max(caps)) if caps else None)


def _consulta(modelo):
    q = re.sub(r"(\d)fe$", r"\1 fe", modelo).replace("zfold", "z fold ").replace("zflip", "z flip ")
    return "galaxy " + q


def hoy_ar():
    """Fecha de hoy en Argentina (la máquina de la nube está en UTC)."""
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat()


def relevar():
    """Releva todo y devuelve (ofertas, errores). Un sitio caído no frena el resto."""
    hoy = hoy_ar()
    ofertas, errores = [], []
    for dv in deventas():
        mod, gb = modelo_gb(dv["titulo"])
        if not mod or not gb:
            errores.append("No pude leer modelo/GB de: " + dv["titulo"])
            continue
        ofertas.append(dict(fecha=hoy, modelo=mod, gb=gb, sitio="deVentas", es_propio=True, es_combo=False, **dv))
        for sitio, fn in (("Cetrogar", cetrogar), ("Oncity", oncity), ("Frávega", fravega)):
            vistos = set()
            try:
                for o in fn(_consulta(mod)):
                    if ACCESORIO.search(o["titulo"]):
                        continue
                    if modelo_gb(o["titulo"]) != (mod, gb) or o["url"] in vistos:
                        continue
                    vistos.add(o["url"])
                    ofertas.append(dict(fecha=hoy, modelo=mod, gb=gb, sitio=sitio,
                                        es_propio=o["vendedor"] == sitio,
                                        es_combo=bool(COMBO.search(o["titulo"])), **o))
            except Exception as e:
                errores.append(f"{sitio} / {mod} {gb}GB: {e}")
    return ofertas, errores


def minimos(ofertas):
    """Por modelo: precio de deVentas y mínimo de cada competidor (sin combos, Cetrogar y Oncity con stock,
    marketplace de Frávega sin lo que vende deVentas)."""
    t = {}
    for o in ofertas:
        if o["es_combo"]:
            continue
        k = f'{o["modelo"]} {o["gb"]}GB'
        if o["sitio"] == "deVentas":
            col = "deVentas"
        elif o["sitio"] in ("Cetrogar", "Oncity"):
            if not o["en_stock"]:
                continue
            col = o["sitio"]
        elif o["es_propio"]:
            col = "Frávega"
        elif o["vendedor"] == "deVentas":
            continue
        else:
            col = "Marketplace"
        fila = t.setdefault(k, {})
        fila[col] = min(fila.get(col, o["precio"]), o["precio"])
    return t


def pesos(x):
    return "—" if x is None else "$" + f"{x:,.0f}".replace(",", ".")


def pct(a, b):
    return "—" if a is None or b is None else f"{(a / b - 1) * 100:+.1f}%".replace(".", ",")


def resumen(hoy, t, previo, errores):
    cols = ["Cetrogar", "Oncity", "Frávega", "Marketplace"]
    lineas = [f"# Radar de precios · {hoy}", "",
              "Diferencia = deVentas contra el competidor. Negativo: deVentas más barato.", "",
              "| Modelo | deVentas | vs ayer | " + " | ".join(cols) + " | Gana |",
              "|---|---|---|" + "---|" * len(cols) + "---|"]
    gana = con = 0
    for k in sorted(t):
        f = t[k]
        dv = f.get("deVentas")
        ant = (previo.get(k) or {}).get("deVentas") if previo else None
        comp = [f.get(c) for c in cols]
        mejor = min([c for c in comp if c is not None], default=None)
        if mejor is None:
            quien = "sin competencia"
        else:
            quien = "deVentas" if dv is not None and dv <= mejor else cols[comp.index(mejor)]
            con += 1
        gana += quien == "deVentas"
        celdas = [f"{pesos(f.get(c))} ({pct(dv, f.get(c))})" if f.get(c) else "—" for c in cols]
        lineas.append(f"| {k} | {pesos(dv)} | {pct(dv, ant)} | " + " | ".join(celdas) + f" | {quien} |")
    lineas += ["", f"deVentas tiene el precio más bajo en {gana} de {con} modelos con competencia ({len(t)} en total)."]
    if not previo:
        lineas.append("Primera foto: no hay foto anterior para comparar.")
    if errores:
        lineas += ["", "Errores de esta corrida:"] + [f"- {e}" for e in errores]
    return "\n".join(lineas) + "\n"


def main():
    aqui = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(aqui, "fotos"), exist_ok=True)
    hoy = hoy_ar()
    ofertas, errores = relevar()
    anteriores = sorted(p for p in glob.glob(os.path.join(aqui, "fotos", "*.json"))
                        if not p.endswith(hoy + ".json"))
    previo = None
    if anteriores:
        with open(anteriores[-1], encoding="utf-8") as fh:
            previo = minimos(json.load(fh)["ofertas"])
    with open(os.path.join(aqui, "fotos", hoy + ".json"), "w", encoding="utf-8") as fh:
        json.dump({"fecha": hoy, "errores": errores, "ofertas": ofertas}, fh, ensure_ascii=False, indent=1)
    texto = resumen(hoy, minimos(ofertas), previo, errores)
    with open(os.path.join(aqui, "ultimo-resumen.md"), "w", encoding="utf-8") as fh:
        fh.write(texto)
    print(texto)
    print(f"{len(ofertas)} publicaciones, {len(errores)} errores. Foto: fotos/{hoy}.json")


if __name__ == "__main__":
    main()
