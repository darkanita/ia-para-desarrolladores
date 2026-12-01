# Sesión 8 — Transformar: de la corrección segura a la CI

**Módulo 4 · 2 horas · Hito 4: su reto refactorizado y asegurado**

## Objetivo
Primero se cierra la sesión 7: la corrección de seguridad entra a `main` por un **pull request**, con una prueba por punto y una segunda ronda de seguridad. Después, el **cerebro del equipo** se trata como código: se **versiona** y se **revisa**, y lo que se puede verificar lo verifica una máquina en tres lugares: los hooks del **agente** (sesiones 6 y 7), los **hooks de git** de la persona y la **CI del equipo** en cada pull request. La entrega (`/entrega`, `CAMB-####`) y el empaquetado del cerebro son en la sesión 9, el cierre.

En clase todos trabajan en **`demo-clase`**, siguiendo a la docente. En casa repiten en **`mi-reto`**.

## Agenda

| Tiempo | Bloque | Material |
|---|---|---|
| 0:00 – 0:35 | **Cerrar la sesión 7, todos a la vez:** corrección con los cinco puntos, segunda ronda de seguridad, pull request y merge | [`TAREA.md`](TAREA.md), paso 0 |
| 0:35 – 0:45 | `demo-clase` al día: el cerebro v6 llega **en una rama** | [`TAREA.md`](TAREA.md), paso 1 |
| 0:45 – 1:10 | Gobierno del cerebro; la misma verificación en tres lugares; hola mundo de GitHub Actions; qué es un hook de git | Presentación |
| 1:10 – 1:50 | **Demos, todos a la vez:** el PR del cerebro con la CI · un PR que no cumple · los hooks de git | [`TAREA.md`](TAREA.md), pasos 2 a 4 |
| 1:50 – 2:00 | Tarea y lo que viene en la sesión 9 | Presentación |

## Lo nuevo en el agente del equipo (versión 6)

| Pieza | Dónde |
|---|---|
| CI del equipo en cada pull request: convenciones, pruebas, capas, secretos y skills sincronizadas | `.github/workflows/equipo.yml` |
| Hooks de git: `commit-msg` valida el mensaje; `pre-push` no deja subir a `main` y valida la rama | `.githooks/` (se activan con `git config core.hooksPath .githooks`) |
| Validador de convenciones (rama, commit y título del PR) que usan los hooks y la CI | `herramientas/validar_convenciones.py` |
| Skill `/entrega` y su plantilla `entrega.md` | `.claude/skills/entrega/` · `.github/skills/entrega/` |
| Herramienta `crear_solicitud_cambio`: revisa las aprobaciones y da el `CAMB-####` | servidor MCP `banco` |
| Versión del cerebro, cambios y dueños | `cerebro.version` en `banco.yaml` · `CHANGELOG.md` · `.github/CODEOWNERS` |
| Política de gobierno | `politicas.gobierno` en `banco.yaml` |
| Empaquetar el cerebro como plugin de Claude Code, más la base de cada repositorio | `herramientas/empaquetar_cerebro.py` |

## Antes de la clase
1. En la carpeta del curso: `git pull` (si dice que perdería cambios: `git stash` y otra vez `git pull`).
2. Traiga `demo-clase` como quedó en la sesión 7: no hace falta adelantar nada, lo cerramos juntos en el paso 0.
3. Si usa Copilot, abra en VS Code la carpeta `demo-clase` misma.

## Práctica en clase y tarea
[`TAREA.md`](TAREA.md) tiene el paso a paso: en clase en `demo-clase` (pasos 0 a 4), y al final la sección **En casa**, con `mi-reto` y el Hito 4.
