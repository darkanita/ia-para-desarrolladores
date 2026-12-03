"""Empaqueta el cerebro del equipo para usarlo en otros repositorios (sesión 8).

Separa dos cosas:
  - CÓMO TRABAJAMOS (igual en todos los repositorios): agentes, skills y hooks. Va como **plugin de Claude Code**,
    dentro de un **marketplace** (un repositorio de git que lista plugins). Tiene versión: cerebro.version.
  - LO QUE CADA REPOSITORIO PONE: banco.yaml, AGENTS.md, las herramientas de verificación, la CI, los hooks de git
    y la configuración de Copilot. Va en la carpeta repo-base/, para copiarla a un repositorio nuevo.

Uso (desde la raíz del repositorio del equipo):
    python herramientas/empaquetar_cerebro.py ../cerebro-equipo

Crea:
    ../cerebro-equipo/
      .claude-plugin/marketplace.json           el catálogo (un plugin: cerebro-equipo)
      plugins/cerebro-equipo/
        .claude-plugin/plugin.json              nombre, versión, descripción
        agents/  skills/                        de .claude/
        hooks/hooks.json  scripts/              proteger.py antes de actuar, verificar_cambio.py después
      repo-base/                                para copiar a cada repositorio nuevo
      README.md                                 cómo instalarlo

Solo librería estándar y PyYAML. No modifica este repositorio.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Lo que cada repositorio pone (repo-base/). Las carpetas se copian completas.
REPO_BASE = [
    "banco.yaml", "AGENTS.md", "CLAUDE.md", "CHANGELOG.md", ".gitignore", ".gitattributes", ".githooks",
    ".github/copilot-instructions.md", ".github/pull_request_template.md", ".github/CODEOWNERS", ".github/workflows",
    ".github/agents", ".github/skills", ".github/instructions", ".github/hooks", ".vscode/settings.json",
    ".claude/rules", "docs/sdlc/README.md", "herramientas",
]
NO_COPIAR = {"__pycache__", ".pytest_cache"}


def leer_cerebro() -> dict:
    import yaml  # PyYAML

    banco = yaml.safe_load((RAIZ / "banco.yaml").read_text(encoding="utf-8")) or {}
    cerebro = banco.get("cerebro") or {}
    return {"nombre": cerebro.get("nombre", "cerebro-equipo"), "version": str(cerebro.get("version", "0.0.0")),
            "dueno": cerebro.get("dueno", "Equipo de desarrollo"),
            "banco": (banco.get("banco") or {}).get("nombre", "el banco")}


def copiar(origen: Path, destino: Path) -> None:
    if origen.is_dir():
        shutil.copytree(origen, destino, ignore=shutil.ignore_patterns(*NO_COPIAR), dirs_exist_ok=True)
    elif origen.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)


def escribir_json(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def empaquetar(destino: Path) -> Path:
    c = leer_cerebro()
    nombre = c["nombre"]
    plugin = destino / "plugins" / nombre

    # 1. El plugin: agentes, skills y hooks (cómo trabajamos)
    for agente in sorted((RAIZ / ".claude" / "agents").glob("*.md")):
        texto = re.sub(r'python -m herramientas\.hooks\.(\w+)', r'python "${CLAUDE_PLUGIN_ROOT}/scripts/\1.py"',
                       agente.read_text(encoding="utf-8"))
        (plugin / "agents").mkdir(parents=True, exist_ok=True)
        (plugin / "agents" / agente.name).write_text(texto, encoding="utf-8")
    copiar(RAIZ / ".claude" / "skills", plugin / "skills")
    for script in ("proteger.py", "verificar_cambio.py", "registrar_sesion.py"):
        copiar(RAIZ / "herramientas" / "hooks" / script, plugin / "scripts" / script)
    copiar(RAIZ / "herramientas" / "registrar_evento.py", plugin / "scripts" / "registrar_evento.py")  # la bitácora
    escribir_json(plugin / "hooks" / "hooks.json", {"hooks": {
        "PreToolUse": [{"matcher": "Bash|Read|Edit|Write|MultiEdit|NotebookEdit|Grep", "hooks": [
            {"type": "command", "command": 'python "${CLAUDE_PLUGIN_ROOT}/scripts/proteger.py"', "timeout": 30}]}],
        "PostToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [
            {"type": "command", "command": 'python "${CLAUDE_PLUGIN_ROOT}/scripts/verificar_cambio.py"', "timeout": 120}]}],
        "SessionStart": [{"hooks": [
            {"type": "command", "command": 'python "${CLAUDE_PLUGIN_ROOT}/scripts/registrar_sesion.py" --evento sesion_inicio', "timeout": 10}]}],
    }})
    descripcion = (f"Cerebro del equipo de desarrollo de {c['banco']}: agentes por rol (arquitecto, desarrollador, "
                   "depurador, verificador, revisor, seguridad), skills del ciclo AI SDLC (/intencion a /entrega) y "
                   "hooks de seguridad, verificación y medición del ciclo.")
    escribir_json(plugin / ".claude-plugin" / "plugin.json", {
        "name": nombre, "version": c["version"], "description": descripcion, "author": {"name": c["dueno"]},
    })
    escribir_json(destino / ".claude-plugin" / "marketplace.json", {
        "name": nombre, "owner": {"name": c["dueno"]},
        "plugins": [{"name": nombre, "source": f"./plugins/{nombre}", "description": descripcion, "version": c["version"]}],
    })

    # 2. Lo que cada repositorio pone
    base = destino / "repo-base"
    for ruta in REPO_BASE:
        copiar(RAIZ / ruta, base / ruta)
    ajustes = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8"))
    escribir_json(base / ".claude" / "settings.json", {  # los hooks vienen del plugin; los permisos, del repositorio
        "permissions": ajustes.get("permissions", {}),
        "enabledPlugins": {f"{nombre}@{nombre}": True},
    })

    # 3. Cómo instalarlo
    (destino / "README.md").write_text(f"""# {nombre} · versión {c['version']}

El cerebro del equipo empaquetado con `herramientas/empaquetar_cerebro.py`. Dueño: {c['dueno']}.

| Carpeta | Qué es | Para quién |
|---|---|---|
| `plugins/{nombre}/` | Agentes, skills y hooks: **cómo trabajamos** | Claude Code (plugin); VS Code lo puede cargar como agent plugin (vista previa) |
| `repo-base/` | `banco.yaml`, `AGENTS.md`, herramientas, CI, hooks de git y la configuración de Copilot: **lo que cada repositorio pone** | Copiar a cada repositorio |
| `.claude-plugin/marketplace.json` | El catálogo de plugins de este repositorio | Claude Code |

## Usarlo en un repositorio nuevo

```bash
cp -r repo-base/. ../mi-repo-nuevo/          # lo que cada repositorio pone
cd ../mi-repo-nuevo
python herramientas/configurar_mcp.py        # el servidor MCP del banco, con su Python
git config core.hooksPath .githooks          # los hooks de git del equipo
```

**Claude Code** (dentro de `claude`, en el repositorio nuevo):

```text
/plugin marketplace add <ruta o usuario/repositorio de este marketplace>
/plugin install {nombre}@{nombre}
```

Los agentes quedan con el prefijo del plugin (`/agents` los lista) y las skills también (`/{nombre}:spec`). Para que todo el equipo lo tenga al abrir el repositorio, declare el marketplace y el plugin en `.claude/settings.json` (`extraKnownMarketplaces` y `enabledPlugins`).

**Copilot**: `repo-base/` ya trae `.github/agents`, `.github/skills`, `.github/instructions` y `.github/hooks`. En VS Code también puede probar el plugin (vista previa) con el ajuste `chat.pluginLocations` apuntando a `plugins/{nombre}`.

## Versiones
`plugin.json` dice la versión ({c['version']}). Cada cambio del cerebro sube `cerebro.version` en `banco.yaml` y se anota en `CHANGELOG.md` (`politicas.gobierno`). Publique este marketplace como un repositorio de git y etiquete cada versión: `git tag v{c['version']}`.
""", encoding="utf-8")
    return plugin


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    destino = Path(sys.argv[1]).expanduser().resolve()
    if destino == RAIZ or RAIZ in destino.parents:
        print("El destino debe estar fuera de este repositorio, por ejemplo ../cerebro-equipo")
        return 2
    if destino.exists() and any(destino.iterdir()):
        print(f"{destino} ya existe y no está vacío. Bórrelo o elija otra carpeta.")
        return 2
    plugin = empaquetar(destino)
    c = leer_cerebro()
    print(f"Cerebro empaquetado: {c['nombre']} {c['version']}")
    print(f"  plugin:      {plugin}")
    print(f"  repo-base:   {destino / 'repo-base'}")
    print(f"  catálogo:    {destino / '.claude-plugin' / 'marketplace.json'}")
    print(f"\nSiguiente paso: lea {destino / 'README.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
