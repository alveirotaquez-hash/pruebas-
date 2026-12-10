# Synco: conseguir clientes y empleo de forma virtual

Herramientas y mensajes para dos objetivos:
1. **Clientes de automatización en EE. UU.** para Synco (somossynco.com), sobre todo negocios pequeños que todavía no usan IA.
2. **Empleo remoto como asistente virtual con IA**, pagado en dólares.

```
prospeccion/
  buscar_negocios.py   negocios de una ciudad de EE. UU. con web (OpenStreetMap, gratis)
  analizar_sitios.py   visita cada web con Scrapling: email, ¿tiene reservas?, ¿chat?, ¿habla español? → puntaje
  buscar_empleos.py    empleos remotos de asistente/automatización abiertos a LATAM (Remotive, RemoteOK, Himalayas)
  datos/               resultados en CSV (NO se suben a GitHub: el repo es público)
mensajes/
  correos_en.md            secuencia de 3 correos en inglés
  correos_es_hispanos.md   secuencia en español para dueños latinos en EE. UU. (empieza por aquí)
  postulacion_asistente.md perfil y carta para empleos de asistente
contenido/
  guiones.md           guiones de Reels/TikTok para tu marca personal
```

## Instalación (una vez)

```bash
python3 -m venv ~/.venvs/scrapling
```

```bash
~/.venvs/scrapling/bin/pip install "scrapling[all]>=0.5.3"
```

## Uso

```bash
cd prospeccion
```

```bash
python3 buscar_negocios.py --ciudad "Houston, TX" --tipo todos
```

```bash
~/.venvs/scrapling/bin/python analizar_sitios.py datos/negocios_houston_tx_todos.csv
```

```bash
python3 buscar_empleos.py
```

Tipos de negocio: `dentista, clinica, veterinaria, abogado, seguros, inmobiliaria, contador, plomero, electricista, climatizacion, techos, taller, gimnasio, spa` o `todos`.
Ciudades con muchos negocios latinos para probar después: Miami FL, San Antonio TX, El Paso TX, Phoenix AZ, Los Angeles CA, Orlando FL.
OpenStreetMap a veces está saturado; el script reintenta solo. Si falla, prueba con otra ciudad o más tarde.

## La rutina semanal (unas 5 horas)

| Día | Qué hacer |
|---|---|
| Lunes | Correr `buscar_empleos.py` y postularte a 5 empleos con la carta de `mensajes/postulacion_asistente.md`. |
| Martes | Correr búsqueda y análisis de una ciudad nueva. Revisar a mano los 20 con más puntaje (abrir la web, confirmar que es un negocio local). |
| Miércoles a viernes | 20 a 30 correos al día de la secuencia. Primero los de `habla_espanol = sí`. Seguimiento a los de días anteriores. |
| Todos los días | Contestar respuestas en menos de 4 horas. Publicar 1 video de `contenido/guiones.md`. |

## Herramientas que faltan conectar

| Para qué | Herramienta | Costo | ¿Urgente? |
|---|---|---|---|
| Dominio aparte para enviar en frío (así no quemas somossynco.com) | p. ej. `synco-team.com` o `trysynco.com` | ~USD 12/año | **Sí**, antes de enviar en volumen |
| Buzón en ese dominio | Google Workspace o Zoho Mail (Zoho tiene plan gratis) | 0–7 USD/mes | Sí |
| Calentar el buzón y enviar con límites | Instantly o Smartlead. Para empezar: Gmail + 20/día a mano con la extensión gratis de GMass | 0–37 USD/mes | Cuando ya envíes más de 30 al día |
| Verificar correos antes de enviar | Hunter o NeverBounce (traen créditos gratis) | 0–15 USD | Recomendado |
| Agendar llamadas | Cal.com (gratis), con tu horario en hora del este de EE. UU. | 0 | Sí |
| Página en inglés | Una sección `/en` en somossynco.com con la misma oferta en dólares | 0 | Sí: tu web dice "Pasto e Ipiales" y un dueño de Houston lo va a notar |

**Lo que no hacemos:** bots de LinkedIn ni de WhatsApp (bloquean la cuenta), SMS o llamadas automáticas (la ley TCPA de EE. UU. tiene multas de 500 a 1.500 USD por mensaje), listas compradas ni correos sin opción de darse de baja (ley CAN-SPAM).

## Skills de Claude instaladas
- **Scrapling** (licencia BSD-3, incluida en `.claude/skills/scrapling`): busca y extrae información de webs.
- **content-principles** (de aiwithremy): guía para guiones cortos. No se sube a este repo porque el original no tiene licencia. Para instalarla en otra sesión, pídele a Claude: *"Install this skill: https://github.com/aiwithremy/content-principles"*.
