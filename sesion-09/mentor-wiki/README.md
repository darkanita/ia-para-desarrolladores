# Mentor del equipo: un agente pro-code sobre el conocimiento que ya existe

Muchos equipos tienen lo que saben en SharePoint, Confluence o una wiki: cómo pedir accesos, qué servicio hace qué, cuándo se despliega. Una persona nueva no sabe dónde buscar. El mentor responde **con esa información y citando la página**, y dice «no lo encontré» en vez de inventar.

En el curso SharePoint se emula con una **wiki de GitHub** (carpeta [`../wiki/`](../wiki/), datos sintéticos). Una wiki de GitHub es un repositorio git aparte (`<repo>.wiki.git`): el mentor la clona y la lee.

| Pieza | Archivo | Qué enseña |
|---|---|---|
| Fuentes | `mentor/fuentes.py` | Lo único que cambia entre wiki, carpeta y SharePoint (`cargar_sharepoint` documenta el camino con Microsoft Graph) |
| Recuperación | `mentor/rag.py` | Fragmentos por sección, con el título de la página delante; BM25 |
| Tools | `mentor/herramientas.py` | `buscar_conocimiento`, `leer_pagina`, `proponer_faq` (con `interrupt()`: la persona aprueba) |
| Agente | `mentor/grafo.py` | ReAct en LangGraph: `ToolNode`, `tools_condition`, memoria por conversación con límite de turnos |
| Evaluación | `evaluacion/` | 17 preguntas con respuesta y 4 sin respuesta: acierto@k, contexto suficiente@k, correcta, fiel y **se abstiene** |

```bash
# una vez, en sesion-09: python -m venv .venv · actívelo · python -m pip install -r agente-sdlc/requirements.txt
python -m mentor                                # usa ../agente-sdlc/.env si aquí no hay .env
python -m mentor --repo <demo-clase>            # suma banco.yaml y AGENTS.md
python -m mentor --wiki https://github.com/<dueño>/<repo>.wiki.git
python -m evaluacion.evaluar [--tamano 300] [--sin-titulo] [--juez]
python -m pytest -q                             # sin red, con un modelo falso
```

## Subir la wiki a GitHub
1. En el repositorio: *Settings → Features → Wikis* activado y, si el repositorio es público, **«Restrict editing to collaborators only»** marcado; en la pestaña **Wiki**, **Create the first page** y guárdela (GitHub no acepta un push a una wiki vacía).
2. `git clone https://github.com/<dueño>/<repo>.wiki.git` · copie los `.md` de `sesion-09/wiki/` · `git add -A` · `git commit -m "Wiki del equipo"` · `git push`.
