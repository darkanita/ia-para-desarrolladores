"""Verifica que el repositorio del equipo y su máquina están listos para trabajar con el agente.

Uso (desde la raíz del repositorio del equipo):
    python herramientas/verificar_equipo.py

Solo usa la librería estándar. No modifica nada.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
OK, FALTA, AVISO = "OK", "FALTA", "AVISO"
resultados: list[tuple[str, str]] = []


def reportar(estado: str, nombre: str, detalle: str = "", ayuda: str = "") -> None:
    resultados.append((estado, nombre))
    print(f"  [{estado:<5}] {nombre:<34} {detalle}")
    if ayuda and estado != OK:
        print(f"          → {ayuda}")


def comando(*cmd: str) -> str | None:
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=20, cwd=RAIZ,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (r.stdout + r.stderr).strip() if r.returncode == 0 else None


def main() -> int:
    print("Repositorio del equipo · verificación\n")
    print("1. Máquina")
    v = sys.version_info
    reportar(OK if v >= (3, 10) else FALTA, "Python", f"{v.major}.{v.minor}.{v.micro}", "Instale Python 3.12.")
    git = comando("git", "--version")
    reportar(OK if git else FALTA, "Git", git or "no encontrado", "Instale Git (ver guía de preparación).")
    claude = comando("claude", "--version")
    copilot = comando("copilot", "version")
    code = shutil.which("code")
    if claude or copilot:
        reportar(OK, "Asistente en la terminal", ", ".join(x for x in ("Claude Code" if claude else "", "Copilot CLI" if copilot else "") if x))
    elif code:
        reportar(AVISO, "Asistente en la terminal", "no encontrado; use el panel de VS Code",
                 "Claude Code: irm https://claude.ai/install.ps1 | iex · Copilot CLI: winget install GitHub.Copilot")
    else:
        reportar(FALTA, "Asistente", "no se encontró Claude Code, Copilot CLI ni VS Code")

    try:
        activados = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8")).get("enabledPlugins") or {}
    except (OSError, ValueError):
        activados = {}
    plugin = next((n for n, si in activados.items() if si and n.startswith("cerebro")), "")

    print("\n2. Repositorio")
    reportar(OK if (RAIZ / ".git").exists() else FALTA, "Repositorio git", "",
             "Ejecute: git init && git add . && git commit -m \"Inicio\"")
    for archivo, para in [("banco.yaml", "definiciones del banco"), ("AGENTS.md", "reglas del equipo"),
                          ("CLAUDE.md", "entrada de Claude Code"), (".github/copilot-instructions.md", "entrada de Copilot"),
                          (".claude/skills/intencion/SKILL.md", "skill /intencion"),
                          (".claude/skills/spec/SKILL.md", "skill /spec (sesión 3)"),
                          (".claude/rules", "reglas por tipo de archivo (sesión 3)"),
                          (".claude/skills/plan-tecnico/SKILL.md", "skill /plan-tecnico (sesión 4)"),
                          (".claude/agents/arquitecto.md", "agente arquitecto (sesión 4)"),
                          (".github/agents/arquitecto.agent.md", "agente Arquitecto para Copilot"),
                          ("herramientas/verificar_capas.py", "regla de capas (sesión 4)"),
                          (".claude/agents/depurador.md", "agente depurador (sesión 5)"),
                          (".claude/agents/revisor.md", "agente revisor (sesión 5)"),
                          (".claude/skills/revisar/SKILL.md", "skill /revisar (sesión 5)"),
                          (".claude/agents/verificador.md", "agente verificador (sesión 6)"),
                          (".claude/skills/pruebas/SKILL.md", "skill /pruebas (sesión 6)"),
                          (".claude/settings.json", "hook de Claude Code (sesión 6)"),
                          (".github/hooks/verificar-cambio.json", "hook de Copilot (sesión 6)"),
                          (".claude/agents/seguridad.md", "agente seguridad (sesión 7)"),
                          (".claude/skills/seguridad/SKILL.md", "skill /seguridad (sesión 7)"),
                          ("herramientas/hooks/proteger.py", "hook de seguridad (sesión 7)"),
                          (".github/hooks/proteger.json", "hook de seguridad de Copilot (sesión 7)"),
                          ("herramientas/buscar_secretos.py", "búsqueda de secretos (sesión 7)"),
                          ("herramientas/validar_convenciones.py", "convenciones de rama y commit (sesión 8)"),
                          (".githooks/commit-msg", "hook de git del equipo (sesión 8)"),
                          (".github/workflows/equipo.yml", "CI del equipo (sesión 8)"),
                          (".claude/skills/entrega/SKILL.md", "skill /entrega (sesión 8)"),
                          ("CHANGELOG.md", "versiones del cerebro (sesión 8)"),
                          ("herramientas/registrar_evento.py", "bitácora del caso (sesión 9)"),
                          ("herramientas/hooks/registrar_sesion.py", "hook de sesiones y agentes (sesión 9)"),
                          ("herramientas/metricas_sdlc.py", "métricas y tablero del AI SDLC (sesión 9)")]:
        existe = (RAIZ / archivo).exists()
        if not existe and plugin and archivo.startswith((".claude/agents/", ".claude/skills/", ".claude/settings.json")):
            reportar(AVISO, archivo, f"lo trae el plugin {plugin}", "Compruebe en claude con /plugin que está instalado")
            continue
        reportar(OK if existe else FALTA, archivo, para if existe else "no existe",
                 "Actualice el repositorio: desde la carpeta del curso, bash proyectos/poner_al_dia.sh <su repo>")
    ganchos = comando("git", "config", "core.hooksPath")
    reportar(OK if ganchos == ".githooks" else AVISO, "Hooks de git activos (sesión 8)", ganchos or "no activados",
             "Actívelos una vez: git config core.hooksPath .githooks")
    remoto = comando("git", "remote", "get-url", "origin")
    reportar(OK if remoto else AVISO, "Remoto en GitHub (sesión 5)", remoto or "sin remoto 'origin'",
             "Cree un repositorio privado en GitHub y ejecute: git remote add origin <url> && git push -u origin main")
    rama = comando("git", "branch", "--show-current")
    reportar(OK if rama and rama != "main" else AVISO, "Rama de trabajo", rama or "?",
             "Trabaje en una rama: git switch -c funcionalidad/<caso>-<descripcion>")
    if plugin and not (RAIZ / ".claude" / "skills").exists():
        sincronizadas = True
    else:
        sincronizadas = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "sincronizar_skills.py"), "--verificar"],
                                       capture_output=True, text=True).returncode == 0
    reportar(OK if sincronizadas else FALTA, "Skills y reglas para Copilot", ".github/skills e instructions",
             "Ejecute: python herramientas/sincronizar_skills.py")
    casos = sorted(p.parent.name for p in (RAIZ / "docs" / "sdlc").glob("*/intent.md"))
    reportar(OK if casos else AVISO, "Casos con intent.md", ", ".join(casos) if casos else "ninguno todavía",
             "Use /intencion en su asistente para crear el primero.")

    if (RAIZ / "src").is_dir():
        capas = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "verificar_capas.py")], capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
        reportar(OK if capas.returncode == 0 else FALTA, "Regla de capas en src/", "OK" if capas.returncode == 0 else "con violaciones",
                 "Ejecute: python herramientas/verificar_capas.py y corrija lo que reporte")

    try:
        ajustes = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8"))
        antes = json.dumps(ajustes.get("hooks", {}).get("PreToolUse", []))
        protegido = ("proteger" in antes or bool(plugin)) and bool(ajustes.get("permissions", {}).get("deny"))
    except (OSError, ValueError):
        protegido = False
    reportar(OK if protegido else FALTA, "Bloqueos de seguridad (sesión 7)", "hook proteger.py y permisos denegados" if protegido else "no configurados",
             "Actualice el repositorio: bash proyectos/poner_al_dia.sh <su repo>")
    if (RAIZ / "herramientas" / "buscar_secretos.py").exists():
        secretos = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "buscar_secretos.py")], capture_output=True,
                                  text=True, encoding="utf-8", errors="replace")
        reportar(OK if secretos.returncode == 0 else AVISO, "Secretos en el repositorio", "ninguno" if secretos.returncode == 0 else "hay hallazgos",
                 "Ejecute: python herramientas/buscar_secretos.py y saque los secretos (y rótelos)")

    print("\n3. Herramientas del banco (servidor MCP)")
    try:
        import yaml  # noqa: F401
        reportar(OK, "PyYAML", "instalado")
    except ImportError:
        reportar(FALTA, "PyYAML", "no instalado", "Con el entorno del curso activo: pip install pyyaml")
    servidor = RAIZ / "herramientas" / "mcp_banco" / "servidor.py"
    if servidor.exists():
        prueba = subprocess.run([sys.executable, str(servidor), "--probar"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=30)
        reportar(OK if prueba.returncode == 0 else FALTA, "Servidor MCP del banco", "responde" if prueba.returncode == 0 else "no responde",
                 "Ejecute: python herramientas/mcp_banco/servidor.py --probar y lea el error")
    else:
        reportar(FALTA, "Servidor MCP del banco", "no existe", "Actualice el repositorio a la versión de la sesión 3")
    for config, quien, clave in [(".mcp.json", "Claude Code", "mcpServers"), (".vscode/mcp.json", "Copilot", "servers")]:
        ruta = RAIZ / config
        try:
            comando_mcp = json.loads(ruta.read_text(encoding="utf-8"))[clave]["banco"]["command"]
        except (OSError, ValueError, KeyError, TypeError):
            reportar(FALTA, f"{config} ({quien})", "no existe o no tiene el servidor banco", "Ejecute: python herramientas/configurar_mcp.py")
            continue
        existe = Path(comando_mcp).exists() if ("/" in comando_mcp or "\\" in comando_mcp) else bool(shutil.which(comando_mcp))
        mismo = existe and ("/" in comando_mcp or "\\" in comando_mcp) and Path(comando_mcp).resolve() == Path(sys.executable).resolve()
        if mismo:
            reportar(OK, f"{config} ({quien})", "usa el Python de este entorno")
        else:
            reportar(AVISO, f"{config} ({quien})", f"usa '{comando_mcp}'",
                     "Para usar el Python del curso (con PyYAML), ejecute: python herramientas/configurar_mcp.py")

    faltan = [n for e, n in resultados if e == FALTA]
    print("\n" + ("Listo para trabajar con el agente." if not faltan else f"Faltan {len(faltan)}: " + ", ".join(faltan)))
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
