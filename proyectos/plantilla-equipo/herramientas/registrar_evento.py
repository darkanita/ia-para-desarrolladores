"""Bitácora del ciclo (cerebro 6.1): agrega un evento a docs/sdlc/<caso>/bitacora.jsonl.

La escriben los hooks del equipo en el momento en que pasan las cosas (una sesión que empieza, un
bloqueo, unas pruebas en rojo, un artefacto editado). También la puede escribir una persona desde
la terminal, por ejemplo para anotar que tuvo que corregir al agente. Un evento por línea; solo se
agrega, nunca se edita (politicas.metricas).

Nunca guarda prompts, código, contenidos, rutas de secretos ni nombres de personas: solo el caso,
el tipo de trabajo, la etapa, el evento, el asistente, el modelo, el agente y unos pocos detalles
de una lista cerrada. Si algo falla, no hace nada: medir nunca bloquea el trabajo.

Uso a mano (desde la raíz del repositorio):
    python herramientas/registrar_evento.py correccion_al_agente --detalle causa=se_salto_un_punto
    python herramientas/registrar_evento.py falla_herramienta --detalle herramienta=copilot minutos=15
    python herramientas/registrar_evento.py nota --caso simulador-credito-consumo --detalle etapa=entrega
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

EVENTOS = {
    "sesion_inicio",        # hook SessionStart: asistente y modelo
    "turno_agente",         # hook Stop del agente: qué rol trabajó
    "bloqueo",              # proteger.py bloqueó una acción (regla)
    "pruebas",              # verificar_cambio.py corrió capas y pruebas (verde o rojo)
    "edicion",              # verificar_cambio.py: se editó un artefacto, código o pruebas
    "correccion_al_agente", # una persona tuvo que corregir o repetirle algo al agente
    "falla_herramienta",    # una herramienta falló y costó tiempo (no es culpa de nadie)
    "encuesta",             # /entrega: satisfacción, carga y confianza de la persona (1 a 5)
    "nota",                 # cualquier otra marca que el equipo quiera contar
}
# Los únicos detalles que se guardan: palabras cortas, nunca texto libre largo.
CLAVES_DETALLE = {"regla", "herramienta", "resultado", "capas", "pasaron", "fallaron", "artefacto", "estado",
                  "categoria", "etapa", "origen", "causa", "minutos", "punto", "satisfaccion", "carga", "confianza"}
ARTEFACTOS = {"intent.md": "intencion", "spec.md": "especificacion", "plan.md": "plan", "pruebas.md": "pruebas",
              "revision.md": "revision", "seguridad.md": "seguridad", "entrega.md": "entrega"}
TIPO_POR_RAMA = {"funcionalidad": "feature", "historia": "historia", "correccion": "bug",
                 "pruebas": "pruebas", "documentacion": "documentacion"}
TIPOS_VALIDOS = {"historia", "feature", "bug", "pruebas", "documentacion"}


def _git(raiz: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=raiz, capture_output=True, text=True, timeout=5,
                           encoding="utf-8", errors="replace")
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def casos(raiz: Path) -> list[str]:
    """Los casos del repositorio: las carpetas de docs/sdlc/ (sin las que empiezan por _ o .)."""
    base = raiz / "docs" / "sdlc"
    if not base.is_dir():
        return []
    return sorted(d.name for d in base.iterdir() if d.is_dir() and not d.name.startswith(("_", ".")))


def caso_de_rama(rama: str, conocidos: list[str]) -> str | None:
    """El caso que nombra la rama <tipo>/<caso>-<descripcion>; el más largo que calce."""
    if "/" not in rama:
        return None
    resto = rama.split("/", 1)[1]
    candidatos = [c for c in conocidos if resto == c or resto.startswith(c + "-")]
    return max(candidatos, key=len) if candidatos else None


def campo_encabezado(ruta: Path, campo: str) -> str | None:
    """El valor de una fila '| Campo | Valor |' del encabezado de un artefacto."""
    try:
        for linea in ruta.read_text(encoding="utf-8").splitlines()[:30]:
            m = re.match(r"\|\s*" + re.escape(campo) + r"\s*\|\s*(.*?)\s*\|\s*$", linea, re.IGNORECASE)
            if m:
                return m.group(1).strip("` ")
    except OSError:
        pass
    return None


def tipo_de_trabajo(raiz: Path, caso: str | None, rama: str) -> str:
    """Primero lo que dice intent.md; si no, el prefijo de la rama; si no, 'sin_tipo'."""
    if caso:
        valor = (campo_encabezado(raiz / "docs/sdlc" / caso / "intent.md", "Tipo de trabajo") or "").lower()
        for t in TIPOS_VALIDOS:
            if valor.startswith(t):
                return t
    return TIPO_POR_RAMA.get(rama.split("/", 1)[0], "sin_tipo") if "/" in rama else "sin_tipo"


def asistente_de(evento: dict[str, Any]) -> str:
    """Claude Code pone CLAUDECODE o CLAUDE_PROJECT_DIR en el entorno de sus hooks; Copilot no."""
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_PROJECT_DIR"):
        return "claude-code"
    if any(k in evento for k in ("toolName", "toolArgs", "sessionId", "hookEventName")):
        return "copilot"
    if os.environ.get("TERM_PROGRAM") == "vscode" or os.environ.get("VSCODE_PID"):
        return "copilot"
    return "desconocido"


def modelo_de(evento: dict[str, Any]) -> str | None:
    m = evento.get("model") or evento.get("modelId")
    if isinstance(m, dict):
        m = m.get("id") or m.get("display_name") or m.get("name")
    return str(m)[:60] if m else None


def agente_de(evento: dict[str, Any]) -> str | None:
    for k in ("agent_type", "agentType", "agent_name", "agentName", "agent"):
        v = evento.get(k)
        if isinstance(v, str) and v:
            return v[:40]
    return None


def sesion_de(evento: dict[str, Any]) -> str | None:
    s = evento.get("session_id") or evento.get("sessionId")
    return hashlib.sha256(str(s).encode()).hexdigest()[:10] if s else None


def limpiar(detalle: dict[str, Any]) -> dict[str, Any]:
    """Solo claves de la lista cerrada y valores cortos (nada de texto libre)."""
    limpio: dict[str, Any] = {}
    for k, v in (detalle or {}).items():
        if k not in CLAVES_DETALLE or v is None:
            continue
        if isinstance(v, (int, float, bool)):
            limpio[k] = v
        else:
            limpio[k] = re.sub(r"[^\w.\-:/ ]", "", str(v))[:60]
    return limpio


def registrar(raiz: Path, evento: str, *, detalle: dict[str, Any] | None = None, agente: str | None = None,
              entrada: dict[str, Any] | None = None, caso: str | None = None, asistente: str | None = None) -> Path | None:
    """Agrega un evento a la bitácora del caso. Devuelve la ruta escrita o None si no pudo."""
    try:
        if evento not in EVENTOS:
            return None
        entrada = entrada if isinstance(entrada, dict) else {}
        rama = _git(raiz, "branch", "--show-current")
        conocidos = casos(raiz)
        caso = caso or caso_de_rama(rama, conocidos) or (conocidos[0] if len(conocidos) == 1 else None)
        registro = {
            "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
            "caso": caso,
            "tipo_trabajo": tipo_de_trabajo(raiz, caso, rama),
            "rama": rama or None,
            "evento": evento,
            "asistente": asistente or asistente_de(entrada),
            "modelo": modelo_de(entrada),
            "agente": agente or agente_de(entrada),
            "sesion": sesion_de(entrada),
            "commit": _git(raiz, "rev-parse", "--short", "HEAD") or None,
            "detalle": limpiar(detalle or {}),
        }
        carpeta = raiz / "docs" / "sdlc" / (caso or "_sin_caso")
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / "bitacora.jsonl"
        with ruta.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return ruta
    except Exception:
        return None


def raiz_proyecto() -> Path:
    for candidata in (os.environ.get("CLAUDE_PROJECT_DIR"), os.getcwd(), str(Path(__file__).resolve().parents[1])):
        if candidata and (Path(candidata) / "banco.yaml").exists():
            return Path(candidata).resolve()
    return Path(os.getcwd()).resolve()


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("evento", choices=sorted(EVENTOS))
    p.add_argument("--caso", help="por defecto, el de la rama actual")
    p.add_argument("--agente")
    p.add_argument("--detalle", nargs="*", default=[], metavar="CLAVE=VALOR",
                   help="claves permitidas: " + ", ".join(sorted(CLAVES_DETALLE)))
    a = p.parse_args(argv)
    detalle: dict = {}
    for par in a.detalle:
        if "=" in par:
            clave, valor = par.split("=", 1)
            detalle[clave] = int(valor) if valor.isdigit() else valor
    ruta = registrar(raiz_proyecto(), a.evento, detalle=detalle, agente=a.agente, caso=a.caso, asistente="persona")
    if not ruta:
        print("No se pudo registrar el evento.", file=sys.stderr)
        return 1
    print(f"Evento '{a.evento}' agregado a {ruta.relative_to(raiz_proyecto()).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
