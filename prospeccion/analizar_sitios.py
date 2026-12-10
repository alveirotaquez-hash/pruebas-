"""Visita la web de cada negocio con Scrapling y detecta señales de que le falta automatización.

Uso:
    python analizar_sitios.py datos/negocios_houston_tx_dentista.csv

Salida: el mismo CSV con columnas nuevas, ordenado por "puntaje" (más alto = mejor prospecto):
  email, telefono_web, habla_espanol, tiene_reservas_online, tiene_chat, tiene_formulario,
  copyright, señales, puntaje, gancho (una idea para la primera línea del correo).

Es educado con los sitios: una petición por negocio (y la página de contacto si hace falta),
pausa entre negocios y sin evadir bloqueos.
"""
import csv
import re
import sys
import time
from datetime import date
from pathlib import Path
import html as htmllib
from urllib.parse import unquote, urljoin, urlparse

from scrapling.fetchers import FetcherSession

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEL_RE = re.compile(r"\(?\b\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")
# Buzones que nadie de ventas/atención lee: se descartan.
EMAIL_ROL_MALO = re.compile(r"^(compliance|privacy|hipaa|careers?|jobs|hr|recruit\w*|legal|billing|accounts?|"
                            r"webmaster|abuse|accessibility|ada|noreply|no-reply|donotreply|press|media|records)@")
EMAIL_BASURA = ("example.", "sentry", "wixpress", "domain.com", "yourname", "email.com",
                ".png", ".jpg", ".gif", ".webp", "godaddy", "squarespace")

RESERVAS = ["calendly", "acuityscheduling", "zocdoc", "booksy", "vagaro", "squareup.com/appointments",
            "schedulicity", "setmore", "nexhealth", "localmed", "housecallpro", "servicetitan",
            "jobber", "book online", "book now", "schedule online", "request appointment online",
            "online booking", "opentable", "mindbody", "fresha", "clio grow"]
CHAT = ["intercom", "tidio", "drift.com", "livechatinc", "tawk.to", "crisp.chat", "zendesk",
        "hubspot", "podium", "birdeye", "olark", "freshchat", "manychat", "chatbot", "smith.ai"]
# Fuertes: el negocio dice que atiende en español. Débiles: solo una pista (traducción automática, "bilingual").
ESPANOL = ["se habla español", "hablamos español", "habla español", "atendemos en español",
           "spanish spoken", "we speak spanish", "hablamos espanol", "se habla espanol"]
ESPANOL_DEBIL = ["bilingual", "bilingüe", "en español", 'lang="es', "hreflang=\"es"]


GRATIS = ("gmail.", "yahoo.", "outlook.", "hotmail.", "aol.", "icloud.", "live.", "msn.",
          "sbcglobal.", "att.net", "comcast.", "verizon.", "bellsouth.", "protonmail.")


def email_valido(e, dominio):
    """Solo correos del dominio del negocio o de un proveedor gratuito (los demás suelen ser de plantillas/proveedores)."""
    raiz = dominio.split(".")[-2] if dominio.count(".") >= 1 else dominio
    dom_e = e.split("@")[-1]
    raiz_e = dom_e.split(".")[-2] if dom_e.count(".") >= 1 else dom_e
    # Mismo dominio, o uno contiene al otro (rubymed.org <-> clinicahispanarubymed.com),
    # o comparten las primeras 6 letras (newsmilesbellaire <-> newsmilestexas).
    parecido = raiz in raiz_e or raiz_e in raiz or (len(raiz) >= 6 and raiz[:6] == raiz_e[:6])
    return parecido or any(g in dom_e for g in GRATIS)


def limpiar_emails(texto, dominio):
    out = []
    for e in EMAIL_RE.findall(htmllib.unescape(unquote(texto))):
        e = e.lower().strip(".")
        if any(b in e for b in EMAIL_BASURA) or e in out:
            continue
        out.append(e)
    # Prioriza correos del propio dominio del negocio.
    out.sort(key=lambda e: (dominio not in e, e.startswith(("noreply", "no-reply"))))
    return out


def analizar(session, url):
    r = {"email": "", "telefono_web": "", "habla_espanol": "", "tiene_reservas_online": "",
         "tiene_chat": "", "tiene_formulario": "", "copyright": "", "señales": "", "estado": ""}
    try:
        page = session.get(url, timeout=20, stealthy_headers=True)
    except Exception as ex:
        r["estado"] = f"error: {type(ex).__name__}"
        return r
    r["estado"] = str(page.status)
    if page.status >= 400:
        return r

    html = str(page.html_content).lower()
    texto = str(page.get_all_text())
    dominio = urlparse(url).netloc.replace("www.", "")
    hrefs = [str(h) for h in page.css("a::attr(href)").getall()]

    correos = [h[7:].split("?")[0] for h in hrefs if h.lower().startswith("mailto:")]
    correos += limpiar_emails(texto + " " + html, dominio)
    # Si no hay correo en la portada, prueba la página de contacto.
    if not correos:
        contacto = next((h for h in hrefs if re.search(r"contact", h, re.I)), None)
        if contacto:
            try:
                time.sleep(1)
                c = session.get(urljoin(url, contacto), timeout=20, stealthy_headers=True)
                correos = [h[7:].split("?")[0] for h in map(str, c.css("a::attr(href)").getall())
                           if h.lower().startswith("mailto:")]
                correos += limpiar_emails(str(c.get_all_text()) + str(c.html_content), dominio)
                html += str(c.html_content).lower()
            except Exception:
                pass
    correos = [htmllib.unescape(unquote(e)).lower().strip() for e in correos]
    correos = list(dict.fromkeys(e for e in correos if EMAIL_RE.fullmatch(e) and not EMAIL_ROL_MALO.match(e)
                                  and email_valido(e, dominio)))
    r["email"] = correos[0] if correos else ""

    tel = TEL_RE.search(texto)
    r["telefono_web"] = tel.group(0) if tel else ""
    r["habla_espanol"] = ("sí" if any(k in html for k in ESPANOL)
                          else "posible" if any(k in html for k in ESPANOL_DEBIL) else "no")
    r["tiene_reservas_online"] = "sí" if any(k in html for k in RESERVAS) else "no"
    r["tiene_chat"] = "sí" if any(k in html for k in CHAT) else "no"
    r["tiene_formulario"] = "sí" if "<form" in html else "no"
    anios = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d{2})", html)]
    r["copyright"] = str(max(anios)) if anios else ""
    return r


def puntuar(r):
    """Más puntos = más oportunidad de aportar valor con automatización."""
    p, señales, gancho = 0, [], ""
    if r["tiene_reservas_online"] == "no":
        p += 3; señales.append("sin reservas online")
        gancho = "noticed there's no way to book online on your site, so every appointment still goes through a phone call"
    if r["tiene_chat"] == "no":
        p += 2; señales.append("sin chat/respuesta automática")
        gancho = gancho or "noticed that after hours, a visitor on your site has no way to get an answer until someone calls back"
    if r["copyright"] and int(r["copyright"]) <= date.today().year - 3:
        p += 1; señales.append(f"web sin actualizar desde {r['copyright']}")
    if r["habla_espanol"] == "sí":
        p += 2; señales.append("atiende en español (ventaja para ti)")
    if r["email"]:
        p += 2
    else:
        señales.append("sin email: contactar por formulario o teléfono")
    if not r["estado"].isdigit() or int(r["estado"]) >= 400:
        return 0, "web bloqueada o caída: revisar a mano en el navegador", ""
    return p, "; ".join(señales), gancho


def main():
    entrada = Path(sys.argv[1])
    filas = list(csv.DictReader(open(entrada, encoding="utf-8")))
    # --solo-sin-email: vuelve a visitar solo las webs que cargaron pero no dieron correo.
    if "--solo-sin-email" in sys.argv:
        todas = filas
        filas = [f for f in todas if not f.get("email") and f.get("estado", "").isdigit() and int(f["estado"]) < 400]
        resto = [f for f in todas if f not in filas]
    print(f"Analizando {len(filas)} sitios...")
    with FetcherSession(impersonate="chrome") as s:
        for i, f in enumerate(filas, 1):
            r = analizar(s, f["web"])
            f.update(r)
            f["puntaje"], f["señales"], f["gancho"] = puntuar(r)
            if not f.get("email") and f.get("email_osm"):
                f["email"] = f["email_osm"]
            print(f"[{i}/{len(filas)}] {f['nombre'][:40]:40} {r['estado']:>6} pts={f['puntaje']} {f['email']}")
            time.sleep(1.5)
    if "--solo-sin-email" in sys.argv:
        filas = resto + filas
    filas.sort(key=lambda f: -int(f["puntaje"]))
    salida = entrada if "--solo-sin-email" in sys.argv else entrada.with_name(entrada.stem + "_analizado.csv")
    with open(salida, "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(f"Listo -> {salida}")


if __name__ == "__main__":
    main()
