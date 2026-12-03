"""Corre el agente SDLC en la terminal, con usted como la persona que aprueba.

    python -m agente_sdlc --repo ../../demo-clase --caso consulta-cupo "Los asesores quieren saber ..."

En cada etapa el grafo se detiene y le muestra el artefacto. Escriba:
    aprobar                     → se sella la aprobación y sigue la etapa siguiente
    cambios: <qué corregir>     → el mismo agente lo rehace con su comentario
    salir                       → se detiene (el estado queda en memoria solo mientras corre)
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from langgraph.types import Command

from .config import AQUI, modelo_groq
from .grafo import construir_grafo
from .herramientas import Contexto
from .rag import construir_indice


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description="Agente SDLC (LangGraph + Groq) con una persona en el loop")
    p.add_argument("idea", help="la necesidad de negocio, en una o dos frases")
    p.add_argument("--repo", type=Path, required=True, help="el repositorio del equipo (su demo-clase): normas y skills")
    p.add_argument("--caso", required=True, help="nombre del caso en minúsculas con guiones, por ejemplo consulta-cupo")
    p.add_argument("--persona", default="Persona del equipo", help="quién aprueba (va en 'Aprobado por')")
    p.add_argument("--salida", type=Path, default=AQUI / "salida")
    a = p.parse_args(argv)

    repo = a.repo.resolve()
    if not (repo / "banco.yaml").exists():
        print(f"{repo} no parece el repositorio del equipo (no tiene banco.yaml).", file=sys.stderr)
        return 1
    indice = construir_indice(repo)
    ctx = Contexto(repo, a.salida / a.caso, indice)
    grafo = construir_grafo(modelo_groq(), ctx)
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    print(f"Normas indexadas: {len(indice.fragmentos)} fragmentos. Artefactos en {ctx.salida}\n")

    entrada: object = {"caso": a.caso, "idea": a.idea, "etapa": 0, "persona": a.persona}
    while True:
        resultado = grafo.invoke(entrada, config)
        pendiente = resultado.get("__interrupt__")
        if not pendiente:
            print("\nCiclo terminado. Aprobados:", ", ".join(resultado.get("aprobados", [])))
            print(f"Bitácora: {ctx.salida / 'bitacora.jsonl'}")
            return 0
        info = pendiente[0].value
        ruta = Path(info["ruta"])
        print("=" * 72)
        print(f"{info['rol'].upper()} terminó {info['artefacto']} (vuelta {info['vuelta']})")
        if ruta.exists():
            lineas = ruta.read_text(encoding="utf-8").splitlines()
            print("\n".join(lineas[:25]) + (f"\n… ({len(lineas) - 25} líneas más en {ruta})" if len(lineas) > 25 else ""))
        else:
            print(f"El agente no escribió {info['artefacto']}. Pídale cambios.")
        decision = input("\n¿aprobar, cambios: <qué corregir> o salir? > ").strip()
        if decision.lower() == "salir":
            return 0
        entrada = Command(resume=decision)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
