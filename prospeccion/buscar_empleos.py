"""Busca empleos remotos de asistente virtual / automatización abiertos a Latinoamérica.

Fuentes (APIs públicas y gratuitas): Remotive, Remote OK, Himalayas.
Uso:
    python buscar_empleos.py
    python buscar_empleos.py --palabras "virtual assistant,executive assistant,automation,zapier,make.com,n8n"

Salida: datos/empleos_<fecha>.csv con los que aceptan candidatos de cualquier país o de LATAM.
"""
import argparse
import csv
import json
import re
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

UA = "synco-job-search/1.0"
ABIERTO = re.compile(r"worldwide|anywhere|global|latam|latin|americas|colombia|south america", re.I)
# El título tiene que parecerse a un puesto de asistente / operaciones / automatización.
TITULO_OK = re.compile(
    r"assistant|asistente|admin|operations|coordinator|automation|zapier|no-code|virtual|support|"
    r"customer|client|success|service|bookkeep|data entry|scheduler|appointment|setter|ai |"
    r"spanish|bilingual|biling|translat|interpret|transcri|content|social media|community|copywrit|writer|"
    r"moderat|recruit|sourc|lead gen|sdr|sales develop|sales rep|inside sales|chat|call center|"
    r"research|annotat|data|marketing assistant|e-?commerce|shopify|amazon|executive", re.I)
TITULO_NO = re.compile(r"senior|sr\.|engineer|developer|director|head of|principal|scientist|architect|\bvp\b|phd|"
                       r"burmese|german|french|portuguese|japanese|korean|chinese|mandarin|arabic|russian|italian|dutch|polish|turkish|hindi|vietnamese|tagalog", re.I)
PALABRAS = ("virtual assistant,executive assistant,administrative assistant,customer support,customer service,"
            "spanish,bilingual,appointment setter,sales development,lead generation,data entry,social media,"
            "community manager,content writer,translator,transcription,recruiting coordinator,automation,"
            "zapier,n8n,make.com,ai trainer,data annotation,ecommerce assistant,shopify,bookkeeping,chat support")


def fecha_unix(v):
    try:
        return datetime.fromtimestamp(int(v), timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return str(v or "")[:10]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def remotive(p):
    d = get("https://remotive.com/api/remote-jobs?" + urllib.parse.urlencode({"search": p, "limit": 100}))
    for j in d.get("jobs", []):
        yield {"fuente": "Remotive", "titulo": j["title"], "empresa": j["company_name"],
               "ubicacion": j.get("candidate_required_location", ""), "salario": j.get("salary", ""),
               "fecha": j.get("publication_date", "")[:10], "url": j["url"]}


def remoteok(p):
    d = get("https://remoteok.com/api?" + urllib.parse.urlencode({"tag": p.split()[0]}))
    for j in d[1:] if isinstance(d, list) else []:
        if p.lower() not in (j.get("position", "") + " " + " ".join(j.get("tags", []))).lower():
            continue
        yield {"fuente": "RemoteOK", "titulo": j.get("position", ""), "empresa": j.get("company", ""),
               "ubicacion": j.get("location", "") or "Worldwide",
               "salario": f"{j.get('salary_min') or ''}-{j.get('salary_max') or ''}".strip("-"),
               "fecha": j.get("date", "")[:10], "url": j.get("url", "")}


def himalayas(p):
    d = get("https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode({"q": p}))
    for j in d.get("jobs", []):
        loc = ", ".join(j.get("locationRestrictions") or []) or "Worldwide"
        yield {"fuente": "Himalayas", "titulo": j.get("title", ""), "empresa": j.get("companyName", ""),
               "ubicacion": loc, "salario": f"{j.get('minSalary') or ''}-{j.get('maxSalary') or ''}".strip("-"),
               "fecha": fecha_unix(j.get("pubDate")), "url": j.get("applicationLink") or j.get("guid", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--palabras", default=PALABRAS)
    a = ap.parse_args()
    vistos, filas = set(), []
    for p in [x.strip() for x in a.palabras.split(",") if x.strip()]:
        for fuente in (remotive, remoteok, himalayas):
            try:
                for j in fuente(p):
                    clave = (j["titulo"].lower(), j["empresa"].lower())
                    if (clave in vistos or not ABIERTO.search(j["ubicacion"] or "Worldwide")
                            or not TITULO_OK.search(j["titulo"]) or TITULO_NO.search(j["titulo"])):
                        continue
                    vistos.add(clave)
                    j["palabra"] = p
                    filas.append(j)
            except Exception as ex:
                print(f"  {fuente.__name__} '{p}': {ex}")
    filas.sort(key=lambda j: j["fecha"], reverse=True)
    Path("datos").mkdir(exist_ok=True)
    out = Path("datos") / f"empleos_{date.today()}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["fecha", "titulo", "empresa", "ubicacion", "salario", "fuente", "palabra", "url"])
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} empleos abiertos a LATAM/mundo -> {out}")
    for j in filas[:15]:
        print(f"- {j['fecha']} | {j['titulo']} @ {j['empresa']} ({j['ubicacion'][:40]})")


if __name__ == "__main__":
    main()
