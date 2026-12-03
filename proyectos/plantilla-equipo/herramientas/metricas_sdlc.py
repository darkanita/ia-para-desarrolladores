"""Métricas del AI SDLC (cerebro 6.1): junta git, artefactos, bitácora y pull requests y arma el tablero.

Lee, sin cambiar nada:
  - git: commits de la rama actual y su línea `Asistido-por:`; la fecha en que cada artefacto se creó y
    se aprobó (el commit que puso `| Estado | aprobado`), si el encabezado no trae `Aprobado el`.
  - docs/sdlc/<caso>/: encabezados de los artefactos y las rondas de revision.md y seguridad.md.
  - docs/sdlc/<caso>/bitacora.jsonl: lo que anotaron los hooks (sesiones, bloqueos, pruebas, ediciones).
  - GitHub (si hay `gh` con sesión, GITHUB_TOKEN o el repositorio es público): pull requests y corridas de la CI.

Escribe metricas/metricas.json y metricas/tablero.html (un archivo, sin servidor ni red).
Reglas (politicas.metricas): por equipo y tipo de trabajo, nunca por persona; medianas; «no concluyente»
con menos de 8 casos por grupo; «no disponible» cuando falta el dato, nunca cero.

Uso (desde la raíz del repositorio):
    python herramientas/metricas_sdlc.py                    # con GitHub si se puede
    python herramientas/metricas_sdlc.py --sin-github       # solo lo local
    python herramientas/metricas_sdlc.py --laboratorio      # agrega casos SINTÉTICOS marcados, para enseñar la comparación
    python herramientas/metricas_sdlc.py --transcripciones  # además, lo que se pueda reconstruir de los registros
                                                            # locales de Claude Code y Copilot CLI de ESTE computador

Las transcripciones se leen solo en este computador y solo se guardan conteos (sesiones, herramientas, modelos,
agentes, bloqueos): nunca prompts, respuestas, comandos ni rutas. Se marcan como «reconstruido después»: sirven
para mirar atrás, pero lo confiable hacia adelante es la bitácora.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ARTEFACTOS = [("intent.md", "Intención"), ("spec.md", "Especificación"), ("plan.md", "Plan"),
              ("pruebas.md", "Pruebas"), ("revision.md", "Revisión"), ("seguridad.md", "Seguridad"),
              ("entrega.md", "Entrega")]
TIPO_POR_RAMA = {"funcionalidad": "feature", "historia": "historia", "correccion": "bug",
                 "pruebas": "pruebas", "documentacion": "documentacion"}
MINIMO_CONCLUYENTE = 8


def raiz_proyecto() -> Path:
    for candidata in (os.getcwd(), str(Path(__file__).resolve().parents[1])):
        if (Path(candidata) / "banco.yaml").exists():
            return Path(candidata).resolve()
    return Path(os.getcwd()).resolve()


RAIZ = raiz_proyecto()


def git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def fecha(texto: str | None) -> datetime | None:
    if not texto:
        return None
    texto = texto.strip().replace("Z", "+00:00")
    for formato in (None, "%Y-%m-%d"):
        try:
            d = datetime.fromisoformat(texto) if formato is None else datetime.strptime(texto[:10], formato)
            return d if d.tzinfo else d.astimezone()
        except ValueError:
            continue
    return None


def dias(a: datetime | None, b: datetime | None) -> float | None:
    return round((b - a).total_seconds() / 86400, 2) if a and b else None


def mediana(valores: list[float | None]) -> float | None:
    v = [x for x in valores if isinstance(x, (int, float))]
    return round(statistics.median(v), 2) if v else None


# --------------------------------------------------------------------------- artefactos

def encabezado(ruta: Path) -> dict[str, str]:
    campos: dict[str, str] = {}
    try:
        for linea in ruta.read_text(encoding="utf-8").splitlines()[:30]:
            m = re.match(r"\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", linea)
            if m and m.group(1) not in ("Campo", "---") and m.group(1) not in campos:
                campos[m.group(1)] = m.group(2).strip("` ")
    except OSError:
        pass
    return campos


def estados_en(ruta: Path) -> list[str]:
    """Todos los 'Estado' que dice el archivo (para detectar contradicciones)."""
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return []
    return [m.group(1).split()[0].lower() for m in re.finditer(r"^\|\s*Estado\s*\|\s*(\S[^|]*?)\s*\|", texto, re.M)] + \
        [m.group(1).lower() for m in re.finditer(r"(?im)^[*_ ]*estado\s*:\s*\**(borrador|aprobad[oa])", texto)]


def rondas(ruta: Path) -> list[dict[str, int]]:
    """Cada tabla '| Bloqueantes | Importantes | Sugerencias |' del archivo es una ronda."""
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    resultado = []
    for i, linea in enumerate(lineas):
        if re.match(r"\|\s*Bloqueantes\s*\|\s*Importantes\s*\|\s*Sugerencias", linea) and i + 2 < len(lineas):
            celdas = [c.strip() for c in lineas[i + 2].strip().strip("|").split("|")]
            numeros = [int(m.group()) if (m := re.search(r"\d+", c)) else 0 for c in celdas[:3]]
            if len(numeros) == 3:
                resultado.append(dict(zip(("bloqueantes", "importantes", "sugerencias"), numeros)))
    return resultado


def fechas_git(ruta: Path) -> tuple[datetime | None, datetime | None, str | None]:
    """(creado, aprobado, commit de la aprobación) según la historia de git."""
    rel = ruta.relative_to(RAIZ).as_posix()
    creado = git("log", "--diff-filter=A", "--follow", "--format=%aI", "--", rel).splitlines()
    aprobado = git("log", "--reverse", "-G", r"\|\s*Estado\s*\|\s*aprobad", "--format=%aI %h", "--", rel).splitlines()
    fecha_ap, commit_ap = (aprobado[0].split() + [None])[:2] if aprobado else (None, None)
    return fecha(creado[-1] if creado else None), fecha(fecha_ap), commit_ap


def leer_caso(carpeta: Path) -> dict[str, Any]:
    caso: dict[str, Any] = {"caso": carpeta.name, "artefactos": [], "datos_faltantes": []}
    intent = encabezado(carpeta / "intent.md")
    tipo = (intent.get("Tipo de trabajo") or "").split()[0].lower() if intent.get("Tipo de trabajo") else ""
    caso["tipo_trabajo"] = tipo if tipo in {"historia", "feature", "bug", "pruebas", "documentacion"} else None
    commits_aprobacion: dict[str, list[str]] = {}
    for nombre, etiqueta in ARTEFACTOS:
        ruta = carpeta / nombre
        if not ruta.exists():
            caso["artefactos"].append({"artefacto": nombre, "etapa": etiqueta, "existe": False})
            continue
        h = encabezado(ruta)
        estado = (h.get("Estado") or "").split()[0].lower() if h.get("Estado") else None
        creado, aprobado_git, commit_ap = fechas_git(ruta)
        aprobado_el = fecha(h.get("Aprobado el")) if re.match(r"\d{4}-\d{2}-\d{2}", h.get("Aprobado el", "")) else None
        aprobado = aprobado_el or (aprobado_git if estado and estado.startswith("aprobad") else None)
        distintos = sorted(set(e.rstrip(".") for e in estados_en(ruta)))
        item = {"artefacto": nombre, "etapa": etiqueta, "existe": True, "estado": estado,
                "creado": creado.isoformat() if creado else None,
                "aprobado": aprobado.isoformat() if aprobado else None,
                "fuente_aprobacion": "encabezado" if aprobado_el else ("git" if aprobado else None),
                "espera_aprobacion_dias": dias(creado, aprobado),
                "rondas": rondas(ruta) if nombre in ("revision.md", "seguridad.md") else None}
        caso["artefactos"].append(item)
        if estado and estado.startswith("aprobad"):
            if not aprobado_el:
                caso["datos_faltantes"].append(f"{nombre}: aprobado sin 'Aprobado el' (se usó la fecha del commit)")
            if commit_ap:
                commits_aprobacion.setdefault(commit_ap, []).append(nombre)
        if len({d[:7] for d in distintos}) > 1:
            caso["datos_faltantes"].append(f"{nombre}: dice estados distintos ({', '.join(distintos)})")
    for commit, nombres in commits_aprobacion.items():
        if len(nombres) > 1:
            caso["datos_faltantes"].append(f"{', '.join(nombres)} se aprobaron en el mismo commit ({commit}): "
                                           "no se puede medir cuánto tardó cada etapa")
    if not caso["tipo_trabajo"]:
        caso["datos_faltantes"].append("intent.md sin 'Tipo de trabajo': no se puede comparar con casos parecidos")
    # Bitácora
    eventos = []
    ruta_b = carpeta / "bitacora.jsonl"
    if ruta_b.exists():
        for linea in ruta_b.read_text(encoding="utf-8").splitlines():
            try:
                eventos.append(json.loads(linea))
            except json.JSONDecodeError:
                continue
    else:
        caso["datos_faltantes"].append("sin bitácora: no hay sesiones, bloqueos ni pruebas registrados en el momento")
    caso["bitacora"] = resumir_bitacora(eventos)
    if not caso["tipo_trabajo"] and eventos:
        tipos = [e.get("tipo_trabajo") for e in eventos if e.get("tipo_trabajo") not in (None, "sin_tipo")]
        caso["tipo_trabajo"] = max(set(tipos), key=tipos.count) if tipos else None
    # Flujo
    ap = {a["artefacto"]: fecha(a.get("aprobado")) for a in caso["artefactos"] if a.get("existe")}
    inicio = ap.get("intent.md")
    fin = ap.get("entrega.md")
    caso["lead_time_dias"] = dias(inicio, fin)
    return caso


def contar(valores: list[Any]) -> dict[str, int]:
    resultado: dict[str, int] = {}
    for v in valores:
        if v:
            resultado[str(v)] = resultado.get(str(v), 0) + 1
    return dict(sorted(resultado.items(), key=lambda kv: -kv[1]))


def resumir_bitacora(eventos: list[dict[str, Any]]) -> dict[str, Any]:
    por = lambda nombre: [e for e in eventos if e.get("evento") == nombre]  # noqa: E731
    pruebas = por("pruebas")
    encuestas = por("encuesta")
    return {
        "eventos": len(eventos),
        "primera": min((e["fecha"] for e in eventos if e.get("fecha")), default=None),
        "ultima": max((e["fecha"] for e in eventos if e.get("fecha")), default=None),
        "sesiones_por_asistente": contar([e.get("asistente") for e in por("sesion_inicio")]),
        "sesiones_por_modelo": contar([e.get("modelo") for e in por("sesion_inicio")]),
        "turnos_por_agente": contar([e.get("agente") for e in por("turno_agente")]),
        "bloqueos_por_regla": contar([(e.get("detalle") or {}).get("regla") for e in por("bloqueo")]),
        "pruebas": {"verde": sum(1 for e in pruebas if (e.get("detalle") or {}).get("resultado") == "verde"),
                    "rojo": sum(1 for e in pruebas if (e.get("detalle") or {}).get("resultado") == "rojo")},
        "ediciones_por_categoria": contar([(e.get("detalle") or {}).get("categoria") for e in por("edicion")]),
        "correcciones_al_agente": len(por("correccion_al_agente")),
        "fallas_de_herramienta": len(por("falla_herramienta")),
        "minutos_perdidos": sum(int((e.get("detalle") or {}).get("minutos") or 0) for e in por("falla_herramienta")),
        "encuesta": {k: mediana([(e.get("detalle") or {}).get(k) for e in encuestas])
                     for k in ("satisfaccion", "carga", "confianza")} if encuestas else None,
    }


# --------------------------------------------------------------------------- git y GitHub

def asistente_de_coautor(coautores: str) -> str | None:
    """Claude Code y Copilot firman sus commits con Co-Authored-By: es la otra huella de la IA en git."""
    texto = coautores.lower()
    if "anthropic" in texto or "claude" in texto:
        m = re.search(r"claude[ -]?([a-z]+[ -]?[\d.]*)", texto)
        return "claude" + (" " + m.group(1).strip() if m else "")
    if "copilot" in texto or "github" in texto:
        return "copilot"
    return None


def commits() -> dict[str, Any]:
    """Commits de la rama actual, del más nuevo al más viejo. El autor de git es la persona (no se muestra);
    la IA se ve en la línea Asistido-por: o en el Co-Authored-By: que agregan los asistentes."""
    salida = git("log", "--no-merges", "--format=%h%x1f%aI%x1f%s%x1f%(trailers:key=Asistido-por,valueonly,separator=%x2C)"
                 "%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x2C)%x1e")
    lista = []
    for bloque in salida.split("\x1e"):
        partes = bloque.strip().split("\x1f")
        if len(partes) >= 3:
            asistido = (partes[3] if len(partes) > 3 else "").strip()
            coautor = asistente_de_coautor(partes[4] if len(partes) > 4 else "")
            lista.append({"commit": partes[0], "fecha": partes[1], "titulo": partes[2][:90],
                          "asistido_por": asistido or (coautor + " (co-autor)" if coautor else None)})
    for actual, anterior in zip(lista, lista[1:]):
        actual["dias_desde_anterior"] = dias(fecha(anterior["fecha"]), fecha(actual["fecha"]))
    con_linea = [c for c in lista if c["asistido_por"]]
    con_ia = [c for c in con_linea if c["asistido_por"].lower() not in ("ninguno", "no", "nadie")]
    return {"total": len(lista), "con_linea_asistido": len(con_linea), "con_ia": len(con_ia),
            "por_asistente": contar([c["asistido_por"].split()[0].lower() for c in con_ia]),
            "mediana_dias_entre_commits": mediana([c.get("dias_desde_anterior") for c in lista]), "lista": lista[:60]}


def repo_github() -> str | None:
    url = git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
    return m.group(1) if m else None


def api(ruta: str) -> Any:
    """GitHub REST: con gh si está, si no con GITHUB_TOKEN o sin token (repositorios públicos)."""
    try:
        r = subprocess.run(["gh", "api", ruta], capture_output=True, text=True, timeout=30, encoding="utf-8")
        if r.returncode == 0:
            return json.loads(r.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        pass
    pedido = urllib.request.Request("https://api.github.com/" + ruta.lstrip("/"),
                                    headers={"Accept": "application/vnd.github+json", "User-Agent": "metricas-sdlc"})
    if os.environ.get("GITHUB_TOKEN"):
        pedido.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(pedido, timeout=30) as respuesta:  # noqa: S310 (URL fija de la API)
        return json.loads(respuesta.read().decode("utf-8"))


def pull_requests(repo: str, casos_conocidos: list[str]) -> tuple[list[dict[str, Any]], str | None]:
    try:
        datos = api(f"repos/{repo}/pulls?state=all&per_page=100")
    except Exception as e:  # sin red, sin permiso o sin sesión
        return [], f"GitHub no disponible ({type(e).__name__})"
    resultado = []
    for pr in datos:
        rama = pr["head"]["ref"]
        prefijo, _, resto = rama.partition("/")
        caso = max((c for c in casos_conocidos if resto == c or resto.startswith(c + "-")), key=len, default=None)
        primer_commit = None
        try:
            fechas_pr = [c["commit"]["author"]["date"] for c in api(f"repos/{repo}/pulls/{pr['number']}/commits?per_page=100")]
            primer_commit = min(fechas_pr) if fechas_pr else None
        except Exception:
            pass
        corridas = {"total": None, "fallidas": None}
        try:
            runs = api(f"repos/{repo}/actions/runs?branch={rama}&per_page=100").get("workflow_runs", [])
            runs = [r for r in runs if r.get("event") == "pull_request"] or runs
            corridas = {"total": len(runs), "fallidas": sum(1 for r in runs if r.get("conclusion") == "failure")}
        except Exception:
            pass
        resultado.append({
            "numero": pr["number"], "titulo": pr["title"][:90], "rama": rama, "caso": caso,
            "tipo_trabajo": TIPO_POR_RAMA.get(prefijo, "sin_tipo"),
            "abierto": pr["created_at"], "fusionado": pr.get("merged_at"),
            "primer_commit": primer_commit,
            "dias_codificando": dias(fecha(primer_commit), fecha(pr["created_at"])),
            "dias_abierto_a_merge": dias(fecha(pr["created_at"]), fecha(pr.get("merged_at"))),
            "ci_corridas": corridas["total"], "ci_fallidas": corridas["fallidas"],
        })
    return sorted(resultado, key=lambda p: p["numero"]), None


# --------------------------------------------------------------------------- Copilot en git (mirar atrás)

def checkpoints_copilot() -> dict[str, Any]:
    """El agente de Copilot (agent host) guarda un commit por turno en refs/agents/<sesión>/checkpoints/turn/<n>.

    Es la huella de Copilot que sí queda en el repositorio: cuándo terminó cada turno y qué tipo de archivos
    cambió. Solo se guardan conteos y nombres de artefactos, nunca el contenido.
    """
    refs = git("for-each-ref", "--format=%(refname)%09%(objectname)%09%(committerdate:iso-strict)", "refs/agents/")
    por_sesion: dict[str, list[tuple[int, str, str]]] = {}
    for linea in refs.splitlines():
        m = re.match(r"refs/agents/([^/]+)/checkpoints/turn/(\d+)\t(\w+)\t(\S+)", linea)
        if m:
            por_sesion.setdefault(m.group(1), []).append((int(m.group(2)), m.group(3), m.group(4)))
    sesiones = []
    for i, (sid, turnos) in enumerate(sorted(por_sesion.items(), key=lambda kv: min(t[2] for t in kv[1])), start=1):
        turnos.sort()
        detalle = []
        for (n0, c0, f0), (n1, c1, f1) in zip(turnos, turnos[1:]):
            nombres = git("diff", "--name-only", c0, c1).splitlines()
            artefactos = sorted({Path(x).name for x in nombres if x.startswith("docs/sdlc/") and x.endswith(".md")})
            detalle.append({"turno": n1, "fin": f1, "minutos_desde_anterior": round((fecha(f1) - fecha(f0)).total_seconds() / 60, 1),
                            "archivos": len(nombres),
                            "codigo": sum(1 for x in nombres if x.startswith("src/")),
                            "pruebas": sum(1 for x in nombres if x.startswith("tests/")),
                            "artefactos": artefactos,
                            "casos": sorted({x.split("/")[2] for x in nombres if x.startswith("docs/sdlc/") and x.count("/") >= 3})})
        sesiones.append({"sesion": f"P-{i:02d}", "asistente": "copilot (agent host)", "turnos": len(detalle),
                         "inicio": turnos[0][2], "fin": turnos[-1][2],
                         "duracion_min": round((fecha(turnos[-1][2]) - fecha(turnos[0][2])).total_seconds() / 60),
                         "archivos_tocados": len(set(git("diff", "--name-only", turnos[0][1], turnos[-1][1]).splitlines())) if len(turnos) > 1 else 0,
                         "detalle": detalle})
    return {"disponible": bool(sesiones), "fuente": "Copilot · checkpoints del agente en git (refs/agents)", "sesiones": sesiones}


GENERICOS = {"fix", "fixes", "update", "update docs", "wip", "cambios", "arreglo", "arreglos", "changes", "test", "prueba"}


# --------------------------------------------------------------------------- transcripciones (mirar atrás)

MARCA_BLOQUEO = "Hook de seguridad del equipo: BLOQUEADO"
MARCA_ROJO = "Hook del equipo: el cambio rompe"


def _nombre_proyecto_claude(ruta: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(ruta))


def _carpetas_claude(directorio: Path | None) -> list[Path]:
    if directorio:
        return [directorio] if directorio.is_dir() else []
    base = Path.home() / ".claude" / "projects"
    if not base.is_dir():
        return []
    exacto = _nombre_proyecto_claude(RAIZ).lower()
    sufijo = "-" + _nombre_proyecto_claude(Path(RAIZ.name)).lower()
    return [d for d in base.iterdir() if d.is_dir() and (d.name.lower() == exacto or d.name.lower().endswith(sufijo))]


def _texto(valor: Any) -> str:
    if isinstance(valor, str):
        return valor
    if isinstance(valor, list):
        return " ".join(_texto(v.get("text", "") if isinstance(v, dict) else v) for v in valor)
    return ""


def transcripciones_claude(directorio: Path | None, casos_conocidos: list[str]) -> dict[str, Any]:
    """Resume las transcripciones de Claude Code de este repositorio: solo conteos, nunca contenido."""
    carpetas = _carpetas_claude(directorio)
    if not carpetas:
        return {"disponible": False, "motivo": "no encontré ~/.claude/projects de este repositorio en este computador"}
    sesiones: dict[str, dict[str, Any]] = {}
    llamadas_vistas: set[str] = set()
    resultados_vistos: set[str] = set()
    apariciones = 0
    raiz_txt = str(RAIZ).lower().replace("\\", "/")
    for archivo in sorted(p for c in carpetas for p in c.rglob("*.jsonl")):
        try:
            lineas = archivo.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for linea in lineas:
            try:
                r = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if not isinstance(r, dict) or not r.get("sessionId"):
                continue
            cwd = str(r.get("cwd") or "").lower().replace("\\", "/")
            if cwd and not (cwd == raiz_txt or cwd.endswith("/" + RAIZ.name.lower()) or raiz_txt.startswith(cwd)):
                continue
            s = sesiones.setdefault(r["sessionId"], {"inicio": None, "fin": None, "ramas": set(), "modelos": set(),
                                                     "agentes": set(), "herramientas": {}, "bloqueos": {}, "errores": 0,
                                                     "pruebas_rojo": 0, "subagente": False, "costo": None,
                                                     "activo_ms": 0, "pedidos": 0, "vistos": set()})
            t = r.get("timestamp")
            if t:
                s["inicio"] = min(filter(None, [s["inicio"], t]))
                s["fin"] = max(filter(None, [s["fin"], t]))
            if r.get("gitBranch") and r["gitBranch"] != "HEAD":
                s["ramas"].add(r["gitBranch"])
            if r.get("isSidechain"):
                s["subagente"] = True
            tipo = r.get("type")
            if tipo == "cost-state" and isinstance(r.get("totalCostUSD"), (int, float)):
                s["costo"] = max(s["costo"] or 0, float(r["totalCostUSD"]))
            if tipo == "system" and r.get("subtype") == "turn_duration" and isinstance(r.get("durationMs"), (int, float)):
                s["activo_ms"] += r["durationMs"]
            if tipo == "user" and isinstance((r.get("message") or {}).get("content"), str) and not r.get("isMeta") \
                    and ((r.get("origin") or {}).get("kind") == "human" or r.get("promptSource") == "typed"):
                s["pedidos"] += 1
            adjunto = r.get("attachment") if isinstance(r.get("attachment"), dict) else {}
            if adjunto.get("type") == "model" and isinstance(adjunto.get("identity"), dict) and adjunto["identity"].get("modelId"):
                s["modelos"].add(str(adjunto["identity"]["modelId"])[:60])
            if adjunto.get("type") == "hook_blocking_error":
                texto = str(adjunto.get("blockingError") or "")
                clave = adjunto.get("toolUseID")
                if MARCA_ROJO in texto and ("rojo", clave) not in s["vistos"]:
                    s["vistos"].add(("rojo", clave))
                    s["pruebas_rojo"] += 1
                if MARCA_BLOQUEO in texto and ("bloqueo", clave) not in s["vistos"]:
                    s["vistos"].add(("bloqueo", clave))
                    m = re.search(r"\(([a-z_]+\.[a-z_]+)\)", texto)
                    regla = m.group(1) if m else "otra"
                    s["bloqueos"][regla] = s["bloqueos"].get(regla, 0) + 1
            if tipo in ("agent-setting", "agent_setting"):
                agente = r.get("agentSetting") or r.get("agent") or r.get("agentName")
                if isinstance(agente, dict):
                    agente = agente.get("name") or agente.get("agentType")
                if isinstance(agente, str) and agente:
                    s["agentes"].add(agente[:40])
            mensaje = r.get("message") if isinstance(r.get("message"), dict) else {}
            if tipo == "assistant":
                if mensaje.get("model") and not str(mensaje["model"]).startswith("<"):
                    s["modelos"].add(str(mensaje["model"])[:60])
                for parte in mensaje.get("content") or []:
                    if isinstance(parte, dict) and parte.get("type") == "tool_use":
                        apariciones += 1
                        if parte.get("id") in llamadas_vistas:
                            continue
                        llamadas_vistas.add(parte.get("id"))
                        nombre = str(parte.get("name") or "?")[:50]
                        s["herramientas"][nombre] = s["herramientas"].get(nombre, 0) + 1
                        if nombre in ("Task", "Agent") and isinstance(parte.get("input"), dict):
                            sub = parte["input"].get("subagent_type")
                            if isinstance(sub, str):
                                s["agentes"].add(sub[:40])
            if tipo == "user":
                for parte in mensaje.get("content") or [] if isinstance(mensaje.get("content"), list) else []:
                    if not (isinstance(parte, dict) and parte.get("type") == "tool_result"):
                        continue
                    if parte.get("tool_use_id") in resultados_vistos:
                        continue
                    resultados_vistos.add(parte.get("tool_use_id"))
                    texto = _texto(parte.get("content"))
                    if parte.get("is_error"):
                        s["errores"] += 1
                    clave = parte.get("tool_use_id")
                    if MARCA_BLOQUEO in texto and ("bloqueo", clave) not in s["vistos"]:
                        s["vistos"].add(("bloqueo", clave))
                        m = re.search(r"\(([a-z_]+\.[a-z_]+)\)", texto)
                        regla = m.group(1) if m else "otra"
                        s["bloqueos"][regla] = s["bloqueos"].get(regla, 0) + 1
                    if MARCA_ROJO in texto and ("rojo", clave) not in s["vistos"]:
                        s["vistos"].add(("rojo", clave))
                        s["pruebas_rojo"] += 1
    lista = []
    utiles = [(sid, s) for sid, s in sorted(sesiones.items(), key=lambda kv: kv[1]["inicio"] or "")
              if s["herramientas"] or s["pedidos"]]
    for i, (sid, s) in enumerate(utiles, start=1):
        rama = sorted(s["ramas"])[-1] if s["ramas"] else None
        caso = max((c for c in casos_conocidos if rama and "/" in rama and (rama.split("/", 1)[1] == c or rama.split("/", 1)[1].startswith(c + "-"))), key=len, default=None)
        lista.append({"sesion": f"C-{i:02d}", "asistente": "claude-code", "inicio": s["inicio"], "fin": s["fin"],
                      "duracion_min": round((fecha(s["fin"]) - fecha(s["inicio"])).total_seconds() / 60) if s["inicio"] and s["fin"] else None,
                      "rama": rama, "caso": caso, "tipo_trabajo": TIPO_POR_RAMA.get(rama.split("/", 1)[0], "sin_tipo") if rama and "/" in rama else "sin_tipo",
                      "modelos": sorted(s["modelos"]), "agentes": sorted(s["agentes"]),
                      "llamadas": sum(s["herramientas"].values()), "herramientas": dict(sorted(s["herramientas"].items(), key=lambda kv: -kv[1])[:8]),
                      "bloqueos": s["bloqueos"], "errores": s["errores"], "pruebas_rojo": s["pruebas_rojo"],
                      "pedidos": s["pedidos"], "activo_min": round(s["activo_ms"] / 60000, 1) if s["activo_ms"] else None,
                      "costo_usd": round(s["costo"], 4) if s["costo"] is not None else None})
    return {"disponible": True, "fuente": "Claude Code · transcripciones locales (reconstruido después)",
            "archivos": sum(1 for c in carpetas for _ in c.rglob("*.jsonl")), "sesiones": lista,
            "apariciones_de_llamadas": apariciones, "llamadas_unicas": len(llamadas_vistas),
            "costo_total_usd": round(sum(x["costo_usd"] or 0 for x in lista), 4),
            "activo_total_min": round(sum(x["activo_min"] or 0 for x in lista), 1)}


def _ruta_normal(texto: str) -> str:
    return texto.strip().strip("'\"").lower().replace("\\", "/").rstrip("/")


def transcripciones_copilot(directorio: Path | None, casos_conocidos: list[str] | None = None) -> dict[str, Any]:
    """Copilot (CLI y el agente de VS Code) guarda cada sesión en ~/.copilot/session-state/<id>/:
    workspace.yaml (carpeta, rama, repositorio) y events.jsonl (turnos, herramientas, hooks, permisos, uso).
    Solo se guardan conteos: nunca mensajes, argumentos ni resultados."""
    base = directorio or Path.home() / ".copilot" / "session-state"
    if not base.is_dir():
        return {"disponible": False, "motivo": "no encontré ~/.copilot/session-state en este computador"}
    propia = _ruta_normal(str(RAIZ))
    lista = []
    for carpeta in sorted(d for d in base.iterdir() if d.is_dir()):
        try:
            campos = {}
            for linea in (carpeta / "workspace.yaml").read_text(encoding="utf-8", errors="replace").splitlines():
                clave, _, valor = linea.partition(":")
                if valor:
                    campos[clave.strip()] = valor.strip()
        except OSError:
            continue
        rutas = [_ruta_normal(campos[k]) for k in ("git_root", "cwd") if campos.get(k)]
        if not any(r == propia or r.rsplit("/", 1)[-1] == RAIZ.name.lower() for r in rutas):
            continue
        eventos = []
        try:
            for linea in (carpeta / "events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    eventos.append(json.loads(linea))
                except json.JSONDecodeError:
                    continue
        except OSError:
            continue
        datos = lambda tipo: [e.get("data") or {} for e in eventos if e.get("type") == tipo]  # noqa: E731
        tiempos = [e["timestamp"] for e in eventos if isinstance(e.get("timestamp"), str)]
        herramientas: dict[str, int] = {}
        for d in datos("tool.execution_start"):
            nombre = str(d.get("toolName") or "?")[:50]
            herramientas[nombre] = herramientas.get(nombre, 0) + 1
        modelos = {str(d.get("selectedModel"))[:60] for d in datos("session.start") if d.get("selectedModel")} | \
                  {str(d.get("model"))[:60] for d in datos("tool.execution_start") if d.get("model")}
        cierres = datos("session.shutdown") + datos("session.usage_checkpoint")
        bloqueos: dict[str, int] = {}
        for d in datos("hook.end"):
            texto = json.dumps(d.get("output"), ensure_ascii=False)
            if MARCA_BLOQUEO in texto:
                m = re.search(r"\(([a-z_]+\.[a-z_]+)\)", texto)
                bloqueos[m.group(1) if m else "otra"] = bloqueos.get(m.group(1) if m else "otra", 0) + 1
        permisos = [str((d.get("result") or {}).get("kind")) for d in datos("permission.completed")]
        rama = campos.get("branch")
        caso = max((c for c in (casos_conocidos or []) if rama and "/" in rama and (rama.split("/", 1)[1] == c or rama.split("/", 1)[1].startswith(c + "-"))), key=len, default=None)
        lista.append({
            "sesion": f"P-{len(lista) + 1:02d}", "asistente": "copilot · " + campos.get("client_name", "?")[:30],
            "inicio": min(tiempos) if tiempos else None, "fin": max(tiempos) if tiempos else None,
            "rama": rama, "caso": caso, "modelos": sorted(modelos),
            "pedidos": len(datos("user.message")), "turnos": len(datos("assistant.turn_start")),
            "llamadas": sum(herramientas.values()), "fallidas": sum(1 for d in datos("tool.execution_complete") if d.get("success") is False),
            "herramientas": dict(sorted(herramientas.items(), key=lambda kv: -kv[1])[:8]),
            "hooks": len(datos("hook.end")), "bloqueos": bloqueos,
            "permisos_aprobados": permisos.count("approved"), "permisos_otros": len(permisos) - permisos.count("approved"),
            "subagentes": sorted({str(d.get("agentName"))[:60] for d in datos("subagent.started") if d.get("agentName")}),
            "skills": sorted({str(d.get("name"))[:40] for d in datos("skill.invoked") if d.get("name")}),
            "cancelados_por_persona": sum(1 for d in datos("abort") if d.get("reason") == "user_initiated"),
            "activo_min": round(max([d.get("totalApiDurationMs") or 0 for d in cierres] or [0]) / 60000, 1) or None,
            "solicitudes_premium": max([d.get("totalPremiumRequests") or 0 for d in cierres] or [0]) or None,
            "tokens_entrada": sum(int((d.get("usage") or {}).get("inputTokens") or 0) for d in datos("session.usage_record")) or None,
            "tokens_salida": sum(int((d.get("usage") or {}).get("outputTokens") or 0) for d in datos("session.usage_record")) or None,
        })
    return {"disponible": bool(lista), "fuente": "Copilot · session-state local (reconstruido después)", "sesiones": lista,
            "motivo": None if lista else "ninguna sesión de Copilot de este repositorio"}


# --------------------------------------------------------------------------- comparación

def laboratorio(semilla: int = 7) -> list[dict[str, Any]]:
    """Casos INVENTADOS, marcados como sintéticos, para enseñar cómo se vería la comparación."""
    azar = random.Random(semilla)
    casos = []
    for i in range(60):
        tipo = azar.choice(["historia", "feature", "bug"])
        con_ia = i % 2 == 0
        base = {"historia": 9, "feature": 14, "bug": 4}[tipo]
        factor = azar.uniform(0.55, 0.95) if con_ia else azar.uniform(0.85, 1.25)
        casos.append({"caso": f"sintetico-{i:02d}", "tipo_trabajo": tipo, "con_ia": con_ia, "sintetico": True,
                      "lead_time_dias": round(base * factor, 1),
                      "escapado": azar.random() < (0.12 if con_ia else 0.10),
                      "rondas_seguridad": azar.choice([1, 1, 2] if con_ia else [1, 2, 2])})
    return casos


def comparar(casos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grupos: dict[tuple[str, bool], list[dict[str, Any]]] = {}
    for c in casos:
        grupos.setdefault((c.get("tipo_trabajo") or "sin_tipo", bool(c.get("con_ia"))), []).append(c)
    filas = []
    for tipo in sorted({t for t, _ in grupos}):
        con, sin = grupos.get((tipo, True), []), grupos.get((tipo, False), [])
        mc, ms = mediana([c.get("lead_time_dias") for c in con]), mediana([c.get("lead_time_dias") for c in sin])
        n = min(len(con), len(sin))
        filas.append({
            "tipo_trabajo": tipo, "n_con_ia": len(con), "n_sin_ia": len(sin),
            "mediana_con_ia": mc, "mediana_sin_ia": ms,
            "escapados_con_ia": sum(1 for c in con if c.get("escapado")), "escapados_sin_ia": sum(1 for c in sin if c.get("escapado")),
            "lectura": ("no disponible" if mc is None or ms is None else
                        "no concluyente" if n < MINIMO_CONCLUYENTE else
                        ("más rápido con IA" if mc < ms else "más lento con IA" if mc > ms else "igual")),
        })
    return filas


# --------------------------------------------------------------------------- informe

def tiempos_del_caso(caso: dict[str, Any], prs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Los hitos del ciclo en orden y cuántos días hubo entre cada uno. Sin dato: no disponible."""
    arts = {a["artefacto"]: a for a in caso["artefactos"] if a.get("existe")}
    hitos: list[tuple[str, str | None]] = [("Intención creada", (arts.get("intent.md") or {}).get("creado"))]
    for nombre, etapa in ARTEFACTOS:
        if nombre in arts and nombre not in ("pruebas.md",):
            hitos.append((f"{etapa} aprobada" if nombre in ("spec.md", "intent.md", "revision.md", "seguridad.md", "entrega.md") else f"{etapa} aprobado",
                          arts[nombre].get("aprobado")))
    plan = fecha((arts.get("plan.md") or {}).get("aprobado"))
    codigo = git("log", "--reverse", "--format=%aI", "--", "src").splitlines()
    despues = [x for x in codigo if plan and fecha(x) and fecha(x) >= plan]
    hitos.append(("Primer commit de código después del plan", despues[0] if despues else None))
    propios = [p for p in prs if p.get("caso") == caso["caso"]]
    hitos.append(("Primer pull request abierto", min((p["abierto"] for p in propios), default=None)))
    hitos.append(("Último pull request fusionado", max((p["fusionado"] for p in propios if p.get("fusionado")), default=None)))
    con_fecha = sorted(((n, f) for n, f in hitos if fecha(f)), key=lambda h: fecha(h[1]))
    resultado, anterior = [], None
    for nombre, f in con_fecha:
        resultado.append({"hito": nombre, "fecha": f, "dias_desde_anterior": dias(fecha(anterior), fecha(f)) if anterior else None})
        anterior = f
    for nombre, f in hitos:
        if not fecha(f):
            resultado.append({"hito": nombre, "fecha": None, "dias_desde_anterior": None})
    return resultado


def informe(sin_github: bool, con_laboratorio: bool, transcripciones: bool = False,
            dir_claude: Path | None = None, dir_copilot: Path | None = None) -> dict[str, Any]:
    base = RAIZ / "docs" / "sdlc"
    carpetas = sorted(d for d in base.iterdir() if d.is_dir() and not d.name.startswith((".", "_"))) if base.is_dir() else []
    casos = [leer_caso(c) for c in carpetas]
    nombres = [c["caso"] for c in casos]
    repo = None if sin_github else repo_github()
    prs, aviso_github = (pull_requests(repo, nombres) if repo else ([], "sin GitHub (--sin-github o sin remoto)"))
    historial = commits()
    for c in casos:
        c["con_ia"] = bool(c["bitacora"]["sesiones_por_asistente"]) or None
        c["pull_requests"] = [p["numero"] for p in prs if p["caso"] == c["caso"]]
        entrega = next((fecha(a.get("aprobado")) for a in c["artefactos"] if a["artefacto"] == "entrega.md" and a.get("aprobado")), None)
        c["tiempos"] = tiempos_del_caso(c, prs)
        c["escapado"] = bool(entrega and any(p["caso"] == c["caso"] and p["tipo_trabajo"] == "bug" and fecha(p["abierto"]) and fecha(p["abierto"]) > entrega for p in prs))
    datos_generales = []
    genericos = [c for c in historial["lista"] if c["titulo"].strip().lower().strip(".!") in GENERICOS or len(c["titulo"].split()) < 3]
    if genericos:
        datos_generales.append(f"{len(genericos)} commit(s) con un mensaje que no dice qué cambió ni por qué "
                               f"({', '.join(sorted({c['titulo'] for c in genericos})[:3])}): no se pueden ligar a un caso ni a una etapa")
    if historial["total"] and not historial["con_linea_asistido"]:
        datos_generales.append(f"Ninguno de los {historial['total']} commits dice 'Asistido-por:': no se sabe qué hizo la IA")
    if aviso_github:
        datos_generales.append(aviso_github + ": faltan pull requests y CI")
    return {
        "generado": datetime.now().astimezone().isoformat(timespec="seconds"),
        "repositorio": repo or RAIZ.name,
        "cerebro": cerebro_version(),
        "casos": casos,
        "pull_requests": prs,
        "commits": historial,
        "comparacion_observada": comparar([c for c in casos if c.get("con_ia") is not None]),
        "laboratorio": comparar(laboratorio()) if con_laboratorio else None,
        "copilot_en_git": checkpoints_copilot(),
        "transcripciones": {"claude": transcripciones_claude(dir_claude, nombres),
                            "copilot": transcripciones_copilot(dir_copilot, nombres)} if transcripciones else None,
        "datos_faltantes_generales": datos_generales,
        "reglas": {"minimo_concluyente": MINIMO_CONCLUYENTE, "politica": "politicas.metricas"},
    }


def cerebro_version() -> str | None:
    try:
        m = re.search(r'^\s*version:\s*"?([\d.]+)', (RAIZ / "banco.yaml").read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else None
    except OSError:
        return None


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sin-github", action="store_true", help="no consultar pull requests ni la CI")
    p.add_argument("--laboratorio", action="store_true", help="agregar casos SINTÉTICOS para enseñar la comparación")
    p.add_argument("--salida", type=Path, default=RAIZ / "metricas")
    p.add_argument("--transcripciones", action="store_true",
                   help="resumir también las transcripciones locales de Claude Code y Copilot CLI (solo conteos)")
    p.add_argument("--dir-claude", type=Path, help="carpeta de ~/.claude/projects de este repositorio, si no la encuentra")
    p.add_argument("--dir-copilot", type=Path, help="carpeta ~/.copilot/session-state, si está en otro lugar")
    a = p.parse_args(argv)
    datos = informe(a.sin_github, a.laboratorio, a.transcripciones, a.dir_claude, a.dir_copilot)
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / "metricas.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    plantilla = (Path(__file__).resolve().parent / "tablero_plantilla.html").read_text(encoding="utf-8")
    incrustado = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    (a.salida / "tablero.html").write_text(plantilla.replace("/*__DATOS__*/null", incrustado), encoding="utf-8")
    faltan = sum(len(c["datos_faltantes"]) for c in datos["casos"]) + len(datos["datos_faltantes_generales"])
    print(f"Métricas del AI SDLC: {len(datos['casos'])} caso(s), {len(datos['pull_requests'])} pull request(s), "
          f"{datos['commits']['total']} commit(s). Datos que faltan para medir bien: {faltan}.")
    print(f"Tablero: {(a.salida / 'tablero.html').relative_to(RAIZ).as_posix() if a.salida.is_relative_to(RAIZ) else a.salida / 'tablero.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
