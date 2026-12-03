"""Fuentes de conocimiento: de dónde sale lo que el equipo ya sabe.

Es la única pieza que cambia entre una wiki de GitHub, una carpeta, SharePoint o Confluence: todas
devuelven la misma lista de `Documento`. El resto del agente (fragmentar, buscar, responder, citar) no cambia.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

CACHE = Path(__file__).resolve().parents[1] / ".cache"


@dataclass
class Documento:
    fuente: str   # nombre corto para citar: wiki/Mi-primera-semana o banco.yaml
    titulo: str   # título legible: Mi primera semana
    url: str      # enlace para que la persona abra la página
    texto: str


def _url_base_wiki(origen: str) -> str | None:
    """https://github.com/o/r.wiki.git o https://github.com/o/r/wiki → https://github.com/o/r/wiki"""
    m = re.match(r"https://github\.com/([^/]+)/([^/.]+)(?:\.wiki\.git|/wiki/?)$", origen.strip())
    return f"https://github.com/{m.group(1)}/{m.group(2)}/wiki" if m else None


def clonar_wiki(origen: str, cache: Path = CACHE) -> Path:
    """Clona (o actualiza) la wiki: una wiki de GitHub es un repositorio git aparte, <repo>.wiki.git.

    Usa las credenciales de git que ya tiene configuradas: una wiki privada se clona igual que su repositorio.
    """
    url = origen
    base = _url_base_wiki(origen)
    if base:
        url = base[: -len("/wiki")] + ".wiki.git"
    destino = cache / re.sub(r"[^A-Za-z0-9_.-]+", "_", url.split("://")[-1])
    if (destino / ".git").exists():
        subprocess.run(["git", "-C", str(destino), "pull", "-q", "--ff-only"], check=False)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", url, str(destino)], check=True)
    return destino


def cargar_wiki(origen: str) -> list[Documento]:
    """Páginas de la wiki desde una carpeta local o desde una URL de wiki de GitHub (se clona)."""
    carpeta = Path(origen)
    base = _url_base_wiki(origen)
    if not carpeta.is_dir():
        if "://" not in origen and not origen.startswith("git@"):
            raise SystemExit(f"No encuentro la carpeta de la wiki: {origen}")
        carpeta = clonar_wiki(origen)
    documentos = []
    for ruta in sorted(carpeta.glob("*.md")):
        if ruta.stem.startswith("_"):          # _Sidebar, _Footer: navegación, no conocimiento
            continue
        url = f"{base}/{ruta.stem}" if base else ruta.resolve().as_uri()
        documentos.append(Documento(f"wiki/{ruta.stem}", ruta.stem.replace("-", " "), url,
                                    ruta.read_text(encoding="utf-8", errors="replace")))
    return documentos


def cargar_normas(repo: Path) -> list[Documento]:
    """Las normas del repositorio del equipo (opcional): banco.yaml y AGENTS.md."""
    documentos = []
    for nombre in ("AGENTS.md", "banco.yaml"):
        ruta = repo / nombre
        if ruta.exists():
            documentos.append(Documento(nombre, nombre, ruta.resolve().as_uri(), ruta.read_text(encoding="utf-8", errors="replace")))
    return documentos


def cargar_sharepoint(sitio: str, biblioteca: str = "Documentos") -> list[Documento]:
    """Así se vería con SharePoint (no se usa en clase): solo cambia de dónde salen los Documento.

    1. Una aplicación registrada en Entra ID con el permiso Sites.Selected, aprobado por el administrador,
       y acceso de solo lectura a ESE sitio (nunca Sites.Read.All para un piloto).
    2. Microsoft Graph: GET /sites/{host}:/sites/{sitio} → id del sitio;
       GET /sites/{id}/drives → la biblioteca; GET /drives/{id}/root/children (recursivo) → archivos;
       GET /drives/{id}/items/{item}/content → el archivo. Las páginas del sitio: GET /sites/{id}/pages.
    3. Convertir a texto (.docx, .pdf, .pptx, páginas) y devolver Documento(fuente, titulo, webUrl, texto).
    4. Permisos: el agente solo debe responder con lo que la persona que pregunta puede ver. Un índice
       único con todo SharePoint le muestra a cualquiera lo que no debería: filtre por permisos o indexe por grupo.
    """
    raise NotImplementedError("En el curso SharePoint se emula con la wiki. Vea la docstring para el camino real.")
