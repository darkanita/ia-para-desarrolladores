# Repositorio del equipo · Banco Orquídea (ficticio)

Punto de partida de cada persona (y, desde la sesión 5, de cada equipo) en el curso **IA para Desarrolladores**. Trae el agente del equipo, para Claude Code y para GitHub Copilot. Esta es la **versión 6** (sesión 8). Sus cambios están en `CHANGELOG.md`.

| Archivo | Qué es | Lo lee |
|---|---|---|
| `banco.yaml` | Definiciones del banco ficticio: productos, límites, datos, convenciones, glosario, políticas y catálogo de servicios | Las reglas, las skills y el servidor MCP |
| `AGENTS.md` | Reglas del equipo y ciclo de trabajo | Copilot (y Claude Code vía `CLAUDE.md`) |
| `CLAUDE.md` | Entrada de Claude Code: importa `AGENTS.md` | Claude Code |
| `.github/copilot-instructions.md` | Entrada de Copilot | Copilot |
| `.claude/skills/` | Skills del equipo: `intencion`, `spec`, `plan-tecnico`, `pruebas`, `revisar`, `seguridad`, `entrega` (fuente) | Claude Code |
| `.github/skills/` | Copia de las skills para Copilot | Copilot |
| `.claude/rules/` | Reglas por tipo de archivo: capas, pruebas, APIs, ETL, artefactos (fuente) | Claude Code |
| `.claude/agents/` · `.github/agents/` | Agentes por rol: arquitecto, desarrollador, depurador, verificador, revisor y seguridad | Claude Code · Copilot |
| `.github/instructions/` | Copia de las reglas para Copilot | Copilot |
| `.mcp.json` · `.vscode/mcp.json` | Conexión al servidor MCP del banco | Claude Code · Copilot |
| `.claude/settings.json` · `.github/hooks/` | Hooks del equipo: bloqueos de seguridad **antes** de actuar (`proteger.py`) y capas y pruebas **después** de cada edición (`verificar_cambio.py`); permisos denegados en Claude Code | Claude Code · Copilot |
| `.githooks/` | Hooks de git del equipo: mensaje de commit y push a `main` (`git config core.hooksPath .githooks`) | Git |
| `.github/workflows/equipo.yml` | CI del equipo en cada pull request: convenciones, pruebas, capas y secretos | GitHub |
| `.github/CODEOWNERS` · `CHANGELOG.md` | Dueño y versiones del cerebro del equipo | GitHub · ustedes |
| `docs/sdlc/` | Artefactos de cada caso de uso | Todos |
| `herramientas/` | `verificar_equipo.py`, `sincronizar_skills.py`, `configurar_mcp.py`, `crear_estructura.py`, `verificar_capas.py`, `buscar_secretos.py`, `validar_convenciones.py`, `empaquetar_cerebro.py` y el servidor `mcp_banco/` | Ustedes |

## Primeros pasos

Con el entorno del curso activo:

```bash
python herramientas/configurar_mcp.py
python herramientas/verificar_equipo.py
git config core.hooksPath .githooks
```

Luego, en su asistente: `/intencion` con la idea de su reto; con la intención aprobada, `/spec`; con la especificación aprobada, el agente arquitecto y `/plan-tecnico`; y con el plan aprobado, el agente desarrollador en una rama; antes de fusionar, el agente revisor y `/revisar`; si algo falla, el agente depurador; antes de entregar, el agente verificador con `/pruebas`; y para la seguridad, el agente seguridad con `/seguridad` (mejor con el otro asistente: revisión cruzada); y con el cambio en `main`, `/entrega` pide el `CAMB-####`.

Si cambia una skill o una regla en `.claude/`, ejecute `python herramientas/sincronizar_skills.py` para llevarla a Copilot.

> Todo lo que hay aquí es ficticio. Al terminar el curso, el banco reemplaza `banco.yaml` y `AGENTS.md` con sus propias definiciones.
