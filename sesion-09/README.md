# Sesión 9 — Cierre: entregar, construir su propio agente y medir el impacto

**Módulo 4 · 2 horas · Cierre del curso**

## Objetivo
Se cierra el ciclo AI SDLC del simulador con la **solicitud de cambio** (`/entrega`, `CAMB-####`). Después se abre la caja: el mismo ciclo, construido por ustedes como un **agente propio en LangGraph** con Groq, con **varios agentes**, **tools**, **skills** y una **persona en el loop**. Luego, otro caso de uso pro-code: un **mentor** para la persona que llega al equipo, que responde con el conocimiento que ya existe (una wiki de GitHub que emula SharePoint), cita la página y se **evalúa** con un conjunto de oro. Al final, la pregunta que todo líder recibe: **¿el AI SDLC nos está ayudando?** Se responde con el tablero de métricas del cerebro 6.1, que también muestra lo que falta registrar.

En clase todos trabajan en **`demo-clase`** y en las carpetas [`agente-sdlc/`](agente-sdlc/) y [`mentor-wiki/`](mentor-wiki/). En casa repiten en **`mi-reto`**.

## Agenda

| Tiempo | Bloque | Material |
|---|---|---|
| 0:00 – 0:10 | `demo-clase` al día: el cerebro 6.1 por pull request | [`TAREA.md`](TAREA.md), paso 0 |
| 0:10 – 0:30 | **La entrega se frena:** `/entrega` → falta `revision.md` → `/revisar` → bloqueantes → decisiones del dueño (el `CAMB` sale en casa) | [`TAREA.md`](TAREA.md), paso 1 |
| 0:30 – 1:15 | **Su propio agente SDLC en LangGraph:** supervisor y agentes por rol, tools, skills, persona en el loop | [`TAREA.md`](TAREA.md), paso 2 · [`agente-sdlc/`](agente-sdlc/) |
| 1:15 – 1:45 | **El mentor:** un agente RAG sobre la wiki del equipo (como SharePoint) y su evaluación | [`TAREA.md`](TAREA.md), paso 3 · [`mentor-wiki/`](mentor-wiki/) · [`wiki/`](wiki/) |
| 1:45 – 2:00 | **¿El AI SDLC nos está ayudando?** El tablero de su `demo-clase` · cierre del curso | [`TAREA.md`](TAREA.md), paso 4 |

## Lo nuevo

| Pieza | Dónde |
|---|---|
| Cerebro **6.1**: bitácora del caso que escriben los hooks, `Aprobado el` y `Tipo de trabajo` en los encabezados, línea `Asistido-por:` en los commits, `politicas.metricas` | `docs/sdlc/<caso>/bitacora.jsonl` · `herramientas/registrar_evento.py` · `herramientas/hooks/registrar_sesion.py` |
| Tablero de métricas del AI SDLC (git, artefactos, bitácora, pull requests y, si quiere, las transcripciones de su computador) | `python herramientas/metricas_sdlc.py --transcripciones` → `metricas/tablero.html` |
| Agente SDLC en LangGraph + Groq: supervisor, analista, arquitecto y revisor; tools con permisos en el código; las mismas skills del equipo; `interrupt()` para la persona | [`agente-sdlc/`](agente-sdlc/) |
| Wiki sintética del equipo Crédito Digital (emula SharePoint): primera semana, entorno, servicios, proyectos, ADR, despliegues | [`wiki/`](wiki/) |
| Mentor: agente ReAct con RAG sobre la wiki, cita la página, se abstiene si no sabe y propone preguntas frecuentes que una persona aprueba; evaluación con 21 preguntas de oro | [`mentor-wiki/`](mentor-wiki/) |

## Antes de la clase
1. En la carpeta del curso: `git pull` (si dice que perdería cambios: `git stash` y otra vez `git pull`).
2. Cree su cuenta gratis en **[console.groq.com](https://console.groq.com)** (con GitHub o Google, sin tarjeta) y una **API key** en *API Keys*. Guárdela: solo se muestra una vez. Si no puede crear la cuenta, en clase la docente comparte una llave de **OpenAI** (`OPENAI_API_KEY` en `.env`).
3. Si no terminó los pasos de la sesión 8, no importa: el pull request del cerebro 6.1 trae también la versión 6.

## Práctica en clase y tarea
[`TAREA.md`](TAREA.md) tiene el paso a paso, y al final la sección **En casa** con `mi-reto` y el entregable final del curso.
