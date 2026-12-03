"""Valida las convenciones del equipo: nombre de rama, mensaje de commit y título del pull request.

Lee las reglas de banco.yaml (`convenciones.tipos_rama`, `convenciones.longitud_maxima_titulo`,
`convenciones.palabras_en_ingles`, `proteccion.ramas_protegidas`). La usan:
  - el hook de git commit-msg (.githooks/commit-msg), antes de cada commit;
  - el hook de git pre-push (.githooks/pre-push), antes de cada push;
  - la CI del equipo (.github/workflows/equipo.yml), en cada pull request.

Uso (desde la raíz del repositorio):
    python herramientas/validar_convenciones.py --rama correccion/simulador-credito-consumo-endeudamiento
    python herramientas/validar_convenciones.py --titulo "Corrige el veredicto de endeudamiento (RN-05)"
    python herramientas/validar_convenciones.py --mensaje-archivo .git/COMMIT_EDITMSG

Termina en 1 si algo no cumple y dice por qué. Las advertencias (por ejemplo, no citar RF/RN) no bloquean.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

GENERICOS = {"cambios", "cambio", "arreglos", "arreglo", "ajustes", "ajuste", "prueba", "pruebas", "wip", "fix",
             "update", "updates", "changes", "test", "temp", "commit", "varios", "listo", "asdf"}
INGLES_EXTRA = {"fix", "fixes", "add", "adds", "added", "remove", "removed", "refactor", "change", "changed", "bump",
                "improve", "use", "make", "implement", "initial", "merge", "revert"}
GENERADOS_POR_GIT = ("Merge ", "Revert \"", "fixup! ", "squash! ")


def _raiz_proyecto() -> Path:
    propia = Path(__file__).resolve().parents[1]
    if (propia / "banco.yaml").exists():
        return propia
    for candidata in (os.environ.get("CLAUDE_PROJECT_DIR"), os.getcwd()):
        if candidata and (Path(candidata) / "banco.yaml").exists():
            return Path(candidata).resolve()
    return Path(os.getcwd()).resolve()


RAIZ = _raiz_proyecto()


def reglas() -> dict:
    por_defecto = {"tipos_rama": ["funcionalidad", "correccion", "pruebas", "documentacion"],
                   "longitud_maxima_titulo": 100, "palabras_en_ingles": [], "ramas_protegidas": ["main"]}
    try:
        import yaml  # PyYAML

        banco = yaml.safe_load((RAIZ / "banco.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        return por_defecto
    conv = banco.get("convenciones") or {}
    return {
        "tipos_rama": conv.get("tipos_rama") or por_defecto["tipos_rama"],
        "longitud_maxima_titulo": int(conv.get("longitud_maxima_titulo") or 100),
        "palabras_en_ingles": [str(p).lower() for p in conv.get("palabras_en_ingles") or []],
        "ramas_protegidas": (banco.get("proteccion") or {}).get("ramas_protegidas") or ["main"],
    }


def validar_rama(rama: str, r: dict) -> list[str]:
    if rama in r["ramas_protegidas"]:
        return []  # main existe; lo que se bloquea es trabajar directo en ella (pre-push y hook del agente)
    tipos = "|".join(map(re.escape, r["tipos_rama"]))
    if re.fullmatch(rf"({tipos})/[a-z0-9]+(-[a-z0-9]+)*", rama):
        return []
    return [f"La rama '{rama}' no cumple convenciones.ramas: <tipo>/<caso>-<descripcion>, en minúsculas con "
            f"guiones; tipos: {', '.join(r['tipos_rama'])}. Ejemplo: correccion/simulador-credito-consumo-endeudamiento"]


def validar_titulo(texto: str, r: dict, que: str, rama: str = "") -> tuple[list[str], list[str]]:
    """Valida un mensaje de commit o un título de PR. Devuelve (errores, advertencias)."""
    lineas = [l for l in texto.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lineas:
        return [f"El {que} está vacío."], []
    primera = lineas[0].strip()
    if primera.startswith(GENERADOS_POR_GIT):
        return [], []
    errores: list[str] = []
    avisos: list[str] = []
    palabras = re.findall(r"[\wáéíóúñü]+", primera.lower())
    if len(primera) > r["longitud_maxima_titulo"]:
        errores.append(f"El {que} tiene {len(primera)} caracteres; el máximo es {r['longitud_maxima_titulo']}.")
    if len(palabras) < 3 or primera.lower().strip(" .!") in GENERICOS:
        errores.append(f"El {que} '{primera}' no dice qué cambió y por qué (convenciones.commits).")
    elif palabras[0] in INGLES_EXTRA or palabras[0] in r["palabras_en_ingles"]:
        errores.append(f"El {que} empieza con '{palabras[0]}', en inglés: escríbalo en español (convenciones.commits).")
    if not primera[0].isupper():
        errores.append(f"El {que} debe empezar con mayúscula: '{primera}'.")
    if rama and primera.replace(" ", "").lower() in (rama.lower().replace("/", ""), rama.lower()):
        errores.append(f"El {que} es el nombre de la rama: diga qué entra y por qué (convenciones.pull_requests).")
    if rama and re.sub(r"[^a-z0-9]", "", primera.lower()) == re.sub(r"[^a-z0-9]", "", rama.lower()):
        errores.append(f"El {que} es el nombre de la rama: diga qué entra y por qué (convenciones.pull_requests).")
    if not re.search(r"\b(RF|RN)-\d+|\b(politicas|convenciones|datos|proteccion)\.", primera):
        avisos.append(f"El {que} no cita RF/RN ni una política; cítela si aplica.")
    if que == "mensaje de commit" and not any(re.match(r"(?i)asistido-por:\s*\S", l.strip()) for l in lineas[1:]):
        avisos.append("Agregue al final la línea 'Asistido-por: <asistente y modelo, o ninguno>' "
                      "(ej. 'Asistido-por: claude-code sonnet'): así el equipo mide dónde ayuda la IA (politicas.metricas).")
    return list(dict.fromkeys(errores)), avisos


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Valida rama, commit y título de pull request contra banco.yaml.")
    p.add_argument("--rama")
    p.add_argument("--titulo", help="título del pull request")
    p.add_argument("--mensaje", help="mensaje de commit")
    p.add_argument("--mensaje-archivo", help="archivo con el mensaje de commit (lo pasa git a commit-msg)")
    a = p.parse_args(argv)
    r = reglas()
    errores: list[str] = []
    avisos: list[str] = []
    if a.rama:
        errores += validar_rama(a.rama, r)
    if a.titulo is not None:
        e, w = validar_titulo(a.titulo, r, "título del pull request", a.rama or "")
        errores += e
        avisos += w
    mensaje = a.mensaje
    if a.mensaje_archivo:
        mensaje = Path(a.mensaje_archivo).read_text(encoding="utf-8", errors="replace")
    if mensaje is not None:
        e, w = validar_titulo(mensaje, r, "mensaje de commit")
        errores += e
        avisos += w
    for w in avisos:
        print(f"  aviso: {w}")
    if errores:
        print("Convenciones del equipo: NO cumple")
        for e in errores:
            print(f"  ✗ {e}")
        return 1
    print("Convenciones del equipo: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
