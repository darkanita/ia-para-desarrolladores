# Agente SDLC en LangGraph con Groq

El ciclo AI SDLC del curso (intent → spec → plan → revisión) hecho por un agente propio:

- **Multiagente:** un `supervisor` reparte las etapas entre analista, arquitecto y revisor (`agente_sdlc/grafo.py`).
- **Tools con permisos en el código:** cada rol solo escribe su artefacto y ninguno puede aprobar (`agente_sdlc/herramientas.py`).
- **Skills:** carga las mismas `SKILL.md` del repositorio del equipo (`cargar_skill`).
- **Persona en el loop:** `interrupt()` detiene el grafo en cada artefacto; usted aprueba o pide cambios.
- **Normas:** `consultar_normas` busca en `banco.yaml`, `AGENTS.md`, las reglas y los artefactos (`agente_sdlc/rag.py`).

```bash
# una vez, en sesion-09: python -m venv .venv · actívelo · python -m pip install -r agente-sdlc/requirements.txt
cp .env.example .env                      # pegue GROQ_API_KEY u OPENAI_API_KEY
python -m agente_sdlc.probar_groq         # prueba de humo
python -m agente_sdlc --repo <demo-clase> --caso consulta-cupo --persona "Su nombre" "<la necesidad>"
python -m pytest -q                       # pruebas sin red, con un modelo falso
```

El paso a paso está en [`../TAREA.md`](../TAREA.md), paso 2. El RAG y su evaluación están en el mentor: [`../mentor-wiki/`](../mentor-wiki/).
