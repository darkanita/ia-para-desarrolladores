"""Las herramientas (tools) que el agente puede llamar. Cada rol recibe solo las suyas.

Una tool es una función de Python con nombre, descripción y parámetros: el modelo decide cuándo llamarla
y con qué; el código decide qué se permite. Aquí el permiso vive en el código, no en el prompt:
escribir_artefacto solo deja escribir el archivo que le toca al rol, dentro de la carpeta del caso.
"""
from __future__ import annotations

import re

from pathlib import Path

from langchain_core.tools import StructuredTool

from .rag import Indice

SKILLS_PERMITIDAS = {"intencion", "spec", "plan-tecnico", "revisar"}
MAX_SKILL = 1600      # caracteres: el plan gratuito de Groq da 8.000 tokens por minuto
MAX_NORMAS = 1200


class Contexto:
    """Lo que comparten las tools en una corrida: el repositorio, la carpeta del caso y el índice del RAG."""

    def __init__(self, repo: Path, salida: Path, indice: Indice) -> None:
        self.repo, self.salida, self.indice = repo, salida, indice
        self.salida.mkdir(parents=True, exist_ok=True)
        self.citas: list[str] = []          # fuentes que el agente consultó (para la bitácora y la evaluación)


def crear_herramientas(ctx: Contexto, puede_escribir: set[str]) -> list[StructuredTool]:
    """Las tools de un rol. `puede_escribir` son los artefactos que ese rol tiene permitido escribir."""

    def consultar_normas(pregunta: str) -> str:
        """Busca en las normas del equipo (banco.yaml, AGENTS.md, reglas y artefactos aprobados) y devuelve los fragmentos con su fuente. Úsela antes de escribir una regla, un valor o un límite."""
        resultados = ctx.indice.buscar(pregunta, k=3)
        if not resultados:
            return "No encontré nada sobre eso en las normas del equipo. No lo invente: márquelo como pregunta abierta."
        ctx.citas += [f.fuente for f, _ in resultados]
        texto = "\n\n".join(f"[{f.fuente}]\n{f.texto}" for f, _ in resultados)
        return texto[:MAX_NORMAS]

    def cargar_skill(nombre: str) -> str:
        """Carga las instrucciones de una skill del equipo (intencion, spec, plan-tecnico o revisar) cuando las necesita para escribir su artefacto."""
        if nombre not in SKILLS_PERMITIDAS:
            return f"No existe la skill '{nombre}'. Disponibles: {', '.join(sorted(SKILLS_PERMITIDAS))}."
        ruta = ctx.repo / ".claude" / "skills" / nombre / "SKILL.md"
        if not ruta.exists():
            return f"El repositorio no tiene la skill {nombre}."
        texto = ruta.read_text(encoding="utf-8")
        cuerpo = texto.split("---", 2)[-1] if texto.startswith("---") else texto
        return cuerpo.strip()[:MAX_SKILL]

    def leer_artefacto(nombre: str) -> str:
        """Lee un artefacto ya escrito del caso (intent.md, spec.md, plan.md o revision.md)."""
        ruta = ctx.salida / Path(nombre).name
        return ruta.read_text(encoding="utf-8")[:2500] if ruta.exists() else f"Todavía no existe {nombre}."

    def escribir_artefacto(nombre: str, contenido: str, agregar: bool = False) -> str:
        """Escribe el artefacto de su etapa en la carpeta del caso. Solo puede escribir el que le toca a su rol.
        Si es largo, escríbalo por partes de máximo 1500 caracteres: la primera con agregar=false y las
        siguientes con agregar=true (se pegan al final)."""
        nombre = Path(nombre).name
        if nombre not in puede_escribir:
            return (f"BLOQUEADO: su rol no puede escribir {nombre}; solo {', '.join(sorted(puede_escribir))}. "
                    "Es la misma regla de los agentes por rol del equipo.")
        # Un agente no aprueba: si el modelo escribió "aprobado", el código lo deja en borrador.
        contenido = re.sub(r"(\|\s*Estado\s*\|)\s*aprobado\s*(\|)", r"\1 borrador \2", contenido, flags=re.I)
        contenido = re.sub(r"(?im)^(\**Estado\**\s*:\s*)aprobado\b", r"\g<1>borrador", contenido)
        ruta = ctx.salida / nombre
        if agregar and ruta.exists():
            with ruta.open("a", encoding="utf-8") as f:
                f.write("\n" + contenido.strip() + "\n")
            return f"Agregué {len(contenido)} caracteres a {nombre}. Siga con la parte que falte o termine."
        ruta.write_text(contenido.strip() + "\n", encoding="utf-8")
        return f"Escribí {nombre} ({len(contenido)} caracteres). Queda en borrador: lo aprueba la persona."

    funciones = [consultar_normas, cargar_skill, leer_artefacto]
    if puede_escribir:
        funciones.append(escribir_artefacto)
    return [StructuredTool.from_function(f) for f in funciones]
