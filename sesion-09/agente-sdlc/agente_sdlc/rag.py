"""RAG del agente: busca en las normas del equipo para citar la regla en vez de inventarla.

Recuperación con BM25 (por palabras), escrito aquí mismo para que se vea por dentro:
1. Se parten los documentos en fragmentos con su fuente (banco.yaml por sección, AGENTS.md y las reglas
   por título, los artefactos de docs/sdlc por título).
2. Cada pregunta se compara con cada fragmento: pesan más las palabras raras (IDF) y las que se repiten,
   sin premiar los fragmentos largos.
3. Se devuelven los k mejores, con su fuente, para que el agente cite de dónde salió la respuesta.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

VACIAS = set("""a al algo como con cual cuales de del donde el ella en entre es esta este esto la las le lo los
mas mi no o para pero por que qué se si sin sobre su sus tiene un una uno y ya cada debe deben hay ser son
puede pueden se usa usan cómo cuál cuánto cuántos quién dónde""".split())


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes, solo palabras y números (deja _ y . dentro de nombres como ROUND_HALF_UP)."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return [p for p in re.findall(r"[a-z0-9_]+(?:\.[a-z0-9_]+)*", sin_tildes) if p not in VACIAS and len(p) > 1]


@dataclass
class Fragmento:
    fuente: str      # por ejemplo banco.yaml#productos.credito_consumo o AGENTS.md#Código
    texto: str
    palabras: list[str] = field(default_factory=list)


def _por_titulos(ruta: Path, etiqueta: str, tamano: int) -> list[Fragmento]:
    """Un fragmento por título de Markdown (##); si es muy largo, se parte en pedazos de `tamano` caracteres."""
    fragmentos, titulo, lineas = [], "inicio", []

    def cerrar() -> None:
        texto = "\n".join(lineas).strip()
        for i in range(0, len(texto), tamano):
            if texto[i:i + tamano].strip():
                fragmentos.append(Fragmento(f"{etiqueta}#{titulo}", texto[i:i + tamano]))

    for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"^#{1,3} ", linea):
            cerrar()
            titulo, lineas = linea.lstrip("# ").strip(), [linea]
        else:
            lineas.append(linea)
    cerrar()
    return fragmentos


def _banco(ruta: Path, tamano: int) -> list[Fragmento]:
    """banco.yaml por secciones: la clave de primer nivel y, dentro, cada clave de segundo nivel."""
    fragmentos, seccion, sub, lineas = [], None, None, []

    def cerrar() -> None:
        texto = "\n".join(lineas).strip()
        if seccion and texto:
            nombre = f"{seccion}.{sub}" if sub else seccion
            for i in range(0, len(texto), tamano):
                fragmentos.append(Fragmento(f"banco.yaml#{nombre}", texto[i:i + tamano]))

    for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"^[a-z_]+:", linea):
            cerrar()
            seccion, sub, lineas = linea.split(":")[0], None, [linea]
        elif re.match(r"^  [a-z_]+:", linea) and seccion not in ("banco", "cerebro"):
            cerrar()
            sub, lineas = linea.strip().split(":")[0], [f"{seccion}:", linea]
        elif not linea.lstrip().startswith("#"):
            lineas.append(linea)
    cerrar()
    return fragmentos


def fragmentar(repo: Path, tamano: int = 900) -> list[Fragmento]:
    """Las normas del equipo, en fragmentos con su fuente."""
    fragmentos: list[Fragmento] = []
    if (repo / "banco.yaml").exists():
        fragmentos += _banco(repo / "banco.yaml", tamano)
    if (repo / "AGENTS.md").exists():
        fragmentos += _por_titulos(repo / "AGENTS.md", "AGENTS.md", tamano)
    for regla in sorted((repo / ".claude" / "rules").glob("*.md")):
        fragmentos += _por_titulos(regla, f"reglas/{regla.name}", tamano)
    for artefacto in sorted((repo / "docs" / "sdlc").glob("*/*.md")):
        fragmentos += _por_titulos(artefacto, f"{artefacto.parent.name}/{artefacto.name}", tamano)
    for f in fragmentos:
        f.palabras = normalizar(f.fuente.replace("_", " ") + " " + f.texto)
    return fragmentos


class Indice:
    """Índice BM25 en memoria (k1 y b son los valores de siempre)."""

    def __init__(self, fragmentos: list[Fragmento], k1: float = 1.5, b: float = 0.75) -> None:
        self.fragmentos, self.k1, self.b = fragmentos, k1, b
        self.largo_medio = sum(len(f.palabras) for f in fragmentos) / max(len(fragmentos), 1)
        documentos: dict[str, int] = {}
        for f in fragmentos:
            for p in set(f.palabras):
                documentos[p] = documentos.get(p, 0) + 1
        n = len(fragmentos)
        self.idf = {p: math.log(1 + (n - d + 0.5) / (d + 0.5)) for p, d in documentos.items()}

    def puntaje(self, consulta: list[str], f: Fragmento) -> float:
        total = 0.0
        for p in consulta:
            frecuencia = f.palabras.count(p)
            if frecuencia:
                total += self.idf.get(p, 0) * frecuencia * (self.k1 + 1) / (
                    frecuencia + self.k1 * (1 - self.b + self.b * len(f.palabras) / self.largo_medio))
        return total

    def buscar(self, pregunta: str, k: int = 3) -> list[tuple[Fragmento, float]]:
        consulta = normalizar(pregunta)
        resultados = sorted(((f, self.puntaje(consulta, f)) for f in self.fragmentos), key=lambda x: -x[1])
        return [(f, round(s, 3)) for f, s in resultados[:k] if s > 0]


def construir_indice(repo: Path, tamano: int = 900) -> Indice:
    return Indice(fragmentar(repo, tamano))
