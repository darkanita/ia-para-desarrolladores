"""Hook del equipo (cerebro 6.1): anota en la bitácora del caso quién trabajó, con qué asistente y modelo.

- `--evento sesion_inicio`: lo llaman Claude Code (.claude/settings.json, SessionStart) y Copilot
  (.github/hooks/registrar-sesion.json) al empezar una sesión.
- `--evento turno_agente --agente <rol>`: lo llama el hook Stop de cada agente por rol cuando termina su turno.

Nunca bloquea ni escribe en la salida: siempre termina en 0. Guarda solo el caso, el tipo de trabajo,
el asistente, el modelo, el agente y una huella corta de la sesión (politicas.metricas).

Probarlo a mano (desde la raíz del repositorio):
    echo '{"session_id": "abc", "source": "startup", "model": "sonnet"}' | python -m herramientas.hooks.registrar_sesion --evento sesion_inicio
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path


def raiz_proyecto() -> Path:
    for candidata in (os.environ.get("CLAUDE_PROJECT_DIR"), os.getcwd(), str(Path(__file__).resolve().parents[2])):
        if candidata and (Path(candidata) / "banco.yaml").exists():
            return Path(candidata).resolve()
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


RAIZ = raiz_proyecto()


def bitacora(evento: str, **datos: object) -> None:
    """Escribe en la bitácora con herramientas/registrar_evento.py; si no está, no hace nada."""
    try:
        aqui = Path(__file__).resolve().parent
        for candidato in (aqui.parent / "registrar_evento.py", aqui / "registrar_evento.py",
                          RAIZ / "herramientas" / "registrar_evento.py"):
            if candidato.exists():
                spec = importlib.util.spec_from_file_location("registrar_evento", candidato)
                modulo = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modulo)  # type: ignore[union-attr]
                modulo.registrar(RAIZ, evento, **datos)
                return
    except Exception:
        pass


def main(argv: list[str]) -> int:
    evento = argv[argv.index("--evento") + 1] if "--evento" in argv and argv.index("--evento") + 1 < len(argv) else "sesion_inicio"
    agente = argv[argv.index("--agente") + 1] if "--agente" in argv and argv.index("--agente") + 1 < len(argv) else None
    try:
        entrada = json.loads(sys.stdin.read() or "{}")
    except (json.JSONDecodeError, ValueError):
        entrada = {}
    entrada = entrada if isinstance(entrada, dict) else {}
    origen = entrada.get("source") or entrada.get("trigger")
    bitacora(evento if evento in {"sesion_inicio", "turno_agente"} else "sesion_inicio",
             agente=agente, entrada=entrada, detalle={"origen": origen} if origen else None)
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.exit(main(sys.argv[1:]))
