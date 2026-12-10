"""Busca negocios locales de EE. UU. con sitio web usando OpenStreetMap (gratis, licencia ODbL).

Uso:
    python buscar_negocios.py --ciudad "Houston, TX" --tipo dentista --max 200
    python buscar_negocios.py --ciudad "Miami, FL" --tipo todos

Salida: datos/negocios_<ciudad>_<tipo>.csv (nombre, categoría, web, teléfono, dirección).
Después pasa ese CSV por analizar_sitios.py.
"""
import argparse
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "synco-lead-research/1.0"
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# Nichos con mucho trabajo administrativo repetitivo y poca adopción de IA.
TIPOS = {
    "dentista": '["amenity"="dentist"]',
    "clinica": '["amenity"="clinic"]',
    "veterinaria": '["amenity"="veterinary"]',
    "abogado": '["office"="lawyer"]',
    "seguros": '["office"="insurance"]',
    "inmobiliaria": '["office"="estate_agent"]',
    "contador": '["office"="accountant"]',
    "plomero": '["craft"="plumber"]',
    "electricista": '["craft"="electrician"]',
    "climatizacion": '["craft"="hvac"]',
    "techos": '["craft"="roofer"]',
    "taller": '["shop"="car_repair"]',
    "gimnasio": '["leisure"="fitness_centre"]',
    "spa": '["shop"="beauty"]',
}


def http(url, data=None, timeout=200):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def bbox_ciudad(ciudad):
    """Geocodifica con Nominatim (máx. 1 petición/segundo según su política)."""
    q = urllib.parse.urlencode({"q": ciudad, "format": "json", "limit": 1, "countrycodes": "us"})
    res = json.loads(http(f"https://nominatim.openstreetmap.org/search?{q}", timeout=30))
    if not res:
        raise SystemExit(f"No encontré la ciudad: {ciudad}")
    s, n, w, e = map(float, res[0]["boundingbox"])
    time.sleep(1)
    return s, w, n, e


def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    for intento in range(4):
        for url in OVERPASS:
            try:
                txt = http(url, data=data)
                if txt.lstrip().startswith("{"):
                    return json.loads(txt)["elements"]
            except Exception as ex:  # servidores públicos: a veces saturados
                print(f"  {url.split('/')[2]}: {ex}")
        espera = 30 * (intento + 1)
        print(f"  Overpass ocupado, reintento en {espera}s...")
        time.sleep(espera)
    raise SystemExit("Overpass no respondió. Prueba más tarde o con una ciudad más pequeña.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ciudad", required=True, help='p. ej. "Houston, TX"')
    ap.add_argument("--tipo", default="todos", help=", ".join(["todos", *TIPOS]))
    ap.add_argument("--max", type=int, default=300)
    a = ap.parse_args()

    tipos = TIPOS if a.tipo == "todos" else {a.tipo: TIPOS[a.tipo]}
    s, w, n, e = bbox_ciudad(a.ciudad)
    bbox = f"({s},{w},{n},{e})"
    partes = "".join(f'nwr{f}["website"]{bbox};' for f in tipos.values())
    q = f"[out:json][timeout:180];({partes});out tags center {a.max};"
    print(f"Buscando {a.tipo} en {a.ciudad}...")
    elementos = overpass(q)

    filas, vistos = [], set()
    for el in elementos:
        t = el.get("tags", {})
        web = (t.get("website") or t.get("contact:website") or "").strip()
        if not web or web in vistos:
            continue
        vistos.add(web)
        if not web.startswith("http"):
            web = "https://" + web
        # Sucursales de cadenas (página por sede) = no decide un dueño local. Se descartan.
        ruta = urllib.parse.urlparse(web).path.lower()
        if re.search(r"location|/gym/|/clinic/|/office/|/branch|/stores?/|/find-", ruta) or ruta.count("/") > 2:
            continue
        cat = next((k for k, f in tipos.items() if all(
            t.get(m.group(1)) == m.group(2) for m in re.finditer(r'"(\w+)"="([\w_]+)"', f))), "")
        direccion = " ".join(filter(None, [t.get("addr:housenumber"), t.get("addr:street"),
                                           t.get("addr:city"), t.get("addr:state"), t.get("addr:postcode")]))
        filas.append({
            "nombre": t.get("name", ""), "categoria": cat, "web": web,
            "telefono": t.get("phone") or t.get("contact:phone", ""),
            "email_osm": t.get("email") or t.get("contact:email", ""),
            "direccion": direccion, "ciudad": a.ciudad,
        })

    Path("datos").mkdir(exist_ok=True)
    slug = re.sub(r"\W+", "_", a.ciudad.lower()).strip("_")
    out = Path("datos") / f"negocios_{slug}_{a.tipo}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(filas[0]) if filas else ["nombre"])
        wr.writeheader()
        wr.writerows(filas)
    print(f"{len(filas)} negocios con web -> {out}")


if __name__ == "__main__":
    main()
