"""Hook del equipo: después de que el agente edita código, corre la regla de capas y las pruebas.

Lo llaman Claude Code (.claude/settings.json) y Copilot (.github/hooks/verificar-cambio.json)
después de cada edición. Recibe por la entrada estándar el JSON del evento (PostToolUse).

- Si el archivo editado no es .py de src/ o tests/, no hace nada.
- Si la regla de capas o las pruebas fallan, escribe el resumen en la salida de error y termina
  con código 2: el agente lo lee y debe corregir antes de seguir.
- Si no puede correr (no hay pytest en este Python), avisa y no bloquea.
- Cerebro 6.1: anota en la bitácora del caso qué se editó (artefacto, código o pruebas, sin la ruta
  ni el contenido) y el resultado de las pruebas (verde o rojo). Medir nunca bloquea.

Probarlo a mano (desde la raíz del repositorio):
    echo '{"tool_input": {"file_path": "src/x.py"}}' | python herramientas/hooks/verificar_cambio.py
"""
from __future__ import annotations

import importlib.util
import json
import re
import os
import subprocess
import sys
from pathlib import Path

def _raiz_proyecto() -> Path:
    """La raíz del repositorio: la de este archivo si tiene banco.yaml; si no (empaquetado en un plugin), la del proyecto."""
    propia = Path(__file__).resolve().parents[2]
    if (propia / "banco.yaml").exists():
        return propia
    for candidata in (os.environ.get("CLAUDE_PROJECT_DIR"), os.getcwd()):
        if candidata and (Path(candidata) / "banco.yaml").exists():
            return Path(candidata).resolve()
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


RAIZ = _raiz_proyecto()
LIMITE_LINEAS = 25


def rutas_editadas(evento: object) -> list[str]:
    """Busca rutas de archivo en el JSON del evento, venga de Claude Code o de Copilot."""
    encontradas: list[str] = []

    def recorrer(valor: object, clave: str = "") -> None:
        if isinstance(valor, dict):
            for k, v in valor.items():
                recorrer(v, k)
        elif isinstance(valor, list):
            for v in valor:
                recorrer(v, clave)
        elif isinstance(valor, str) and valor.endswith((".py", ".md")) and ("path" in clave.lower() or "file" in clave.lower()):
            encontradas.append(valor)

    if isinstance(evento, dict):
        recorrer(evento.get("tool_input") or evento.get("toolArgs") or evento)
    return encontradas


def relativa(ruta: str) -> Path | None:
    p = Path(ruta)
    try:
        return (p if p.is_absolute() else RAIZ / p).resolve().relative_to(RAIZ)
    except (ValueError, OSError):
        return None


def es_codigo(ruta: str) -> bool:
    """True si la ruta es un .py de src/ o tests/ de este repositorio."""
    rel = relativa(ruta)
    return rel is not None and rel.suffix == ".py" and rel.parts[:1] in (("src",), ("tests",))


ARTEFACTOS = {"intent.md", "spec.md", "plan.md", "pruebas.md", "revision.md", "seguridad.md", "entrega.md"}


def categoria(ruta: str) -> tuple[str, str | None, str | None] | None:
    """('artefacto', caso, nombre) | ('codigo'|'pruebas', None, None) | None si no se cuenta."""
    rel = relativa(ruta)
    if rel is None:
        return None
    partes = rel.parts
    if len(partes) == 4 and partes[:2] == ("docs", "sdlc") and partes[3] in ARTEFACTOS:
        return "artefacto", partes[2], partes[3]
    if rel.suffix == ".py" and partes[:1] == ("src",):
        return "codigo", None, None
    if rel.suffix == ".py" and partes[:1] == ("tests",):
        return "pruebas", None, None
    return None


def bitacora(evento: str, **datos: object) -> None:
    """Anota el evento con herramientas/registrar_evento.py; si no está (o falla), no hace nada."""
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


def estado_de(caso: str, nombre: str) -> str | None:
    try:
        for linea in (RAIZ / "docs/sdlc" / caso / nombre).read_text(encoding="utf-8").splitlines()[:30]:
            m = re.match(r"\|\s*Estado\s*\|\s*(.*?)\s*\|", linea)
            if m:
                return m.group(1).split()[0].lower() if m.group(1).split() else None
    except OSError:
        pass
    return None


def correr(*args: str) -> tuple[int, str]:
    r = subprocess.run([sys.executable, *args], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, (r.stdout + r.stderr).strip()


def main() -> int:
    try:
        evento = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return 0
    rutas = rutas_editadas(evento)
    entrada = evento if isinstance(evento, dict) else {}
    vistas: set[tuple] = set()
    for ruta in rutas:
        cat = categoria(ruta)
        if cat and cat not in vistas:
            vistas.add(cat)
            tipo, caso, nombre = cat
            detalle = {"categoria": tipo}
            if tipo == "artefacto":
                detalle.update(artefacto=nombre, estado=estado_de(caso, nombre))
            bitacora("edicion", entrada=entrada, caso=caso, detalle=detalle)
    if not any(es_codigo(r) for r in rutas):
        return 0
    if not (RAIZ / "src").exists():
        return 0

    problemas: list[str] = []
    codigo, salida = correr("herramientas/verificar_capas.py")
    if codigo != 0:
        problemas.append("Regla de capas:\n" + salida)

    codigo, salida = correr("-c", "import pytest")
    if codigo != 0:
        print("Hook del equipo: este Python no tiene pytest; no se corrieron las pruebas. "
              "Abra el asistente con el entorno del curso activo.", file=sys.stderr)
        return 1  # aviso para la persona, no bloquea
    codigo, salida = correr("-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider")
    if codigo not in (0, 5):  # 5 = no hay pruebas todavía
        lineas = salida.splitlines()
        problemas.append("Pruebas (python -m pytest -q):\n" + "\n".join(lineas[-LIMITE_LINEAS:]))

    pasaron = re.search(r"(\d+) passed", salida)
    fallaron = re.search(r"(\d+) (failed|error)", salida)
    bitacora("pruebas", entrada=entrada, detalle={
        "resultado": "rojo" if problemas else "verde", "capas": "falla" if any(p.startswith("Regla") for p in problemas) else "ok",
        "pasaron": int(pasaron.group(1)) if pasaron else 0, "fallaron": int(fallaron.group(1)) if fallaron else 0})
    if problemas:
        print("Hook del equipo: el cambio rompe una verificación. Corríjalo antes de seguir "
              "(no cambie el valor esperado de una prueba para que pase). Si es una prueba nueva que "
              "descubre un posible defecto, márquela con @pytest.mark.xfail(strict=True, reason=...) "
              "y repórtela.\n\n" + "\n\n".join(problemas),
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.exit(main())
