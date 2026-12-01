# Cambios del cerebro del equipo

Cada cambio del cerebro (agentes, skills, reglas, hooks, `banco.yaml`, herramientas) sube `cerebro.version` en `banco.yaml` y se anota aquí (`politicas.gobierno`). Versión semántica: **mayor** si cambia la forma de trabajar, **menor** si suma una pieza, **parche** si corrige.

## 6.0.0 · sesión 8 — gobierno y empaquetado
- CI del equipo en cada pull request (`.github/workflows/equipo.yml`): convenciones, pruebas, capas, secretos y skills sincronizadas.
- Hooks de git (`.githooks/`): `commit-msg` valida el mensaje y `pre-push` no deja subir a `main` y valida la rama. Se activan con `git config core.hooksPath .githooks`.
- `herramientas/validar_convenciones.py`: rama, commit y título del PR contra `banco.yaml`.
- Skill `/entrega` y herramienta `crear_solicitud_cambio`: el número CAMB-#### cierra el ciclo.
- `herramientas/empaquetar_cerebro.py`: el cerebro como plugin con versión, para otros repositorios.
- `politicas.gobierno`, `cerebro.version` y `.github/CODEOWNERS`.

## 5.0.0 · sesión 7 — seguridad
- Agente `seguridad` y skill `/seguridad` (OWASP Top 10). Revisión cruzada.
- Hook `proteger.py` antes de actuar y permisos denegados; hooks por rol en los agentes que solo escriben documentos o pruebas.
- `herramientas/buscar_secretos.py`.

## 4.0.0 · sesión 6 — pruebas y hooks
- Agente `verificador`, skill `/pruebas`, herramienta `datos_sinteticos`, hook `verificar_cambio.py` después de cada edición.

## 3.0.0 · sesión 5 — depuración y revisión
- Agentes `depurador` y `revisor`, skill `/revisar`, plantilla de pull request y convenciones de ramas, commits y títulos.

## 2.0.0 · sesión 4 — plan y construcción
- Agentes `arquitecto` y `desarrollador`, skill `/plan-tecnico`, regla de capas.

## 1.0.0 · sesión 3 — especificación
- Skill `/spec`, reglas por tipo de archivo y servidor MCP del banco.

## 0.1.0 · sesión 2 — intención
- `AGENTS.md`, `banco.yaml` y skill `/intencion`.
