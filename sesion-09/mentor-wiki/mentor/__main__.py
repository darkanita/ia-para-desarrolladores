"""Chat con el mentor del equipo.

    python -m mentor                                    # la wiki de la carpeta ../wiki
    python -m mentor --wiki https://github.com/<dueño>/<repo>.wiki.git --repo <demo-clase>
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from .config import AQUI, modelo_groq
from .fuentes import cargar_normas, cargar_wiki
from .grafo import construir_mentor
from .herramientas import Contexto
from .rag import Indice, fragmentar


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description="Mentor del equipo: responde con la wiki y las normas, y cita la fuente")
    p.add_argument("--wiki", default=str(AQUI.parent / "wiki"), help="carpeta o URL de la wiki de GitHub")
    p.add_argument("--repo", type=Path, help="repositorio del equipo (suma banco.yaml y AGENTS.md)")
    p.add_argument("--k", type=int, default=4)
    p.add_argument("--tamano", type=int, default=800)
    a = p.parse_args(argv)

    try:
        wiki = cargar_wiki(a.wiki)
    except Exception as error:  # sin red, wiki privada sin credenciales o wiki vacía
        carpeta = str(AQUI.parent / "wiki")
        print(f"No pude leer la wiki {a.wiki} ({type(error).__name__}). Uso la copia local: {carpeta}")
        wiki = cargar_wiki(carpeta)
    documentos = wiki + (cargar_normas(a.repo.resolve()) if a.repo else [])
    indice = Indice(fragmentar(documentos, a.tamano))
    ctx = Contexto(documentos, indice, AQUI / "salida", a.k)
    grafo = construir_mentor(modelo_groq(), ctx)
    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 12}
    print(f"Mentor listo: {len(documentos)} documentos, {len(indice.fragmentos)} fragmentos. Escriba 'salir' para terminar.\n")

    while True:
        try:
            pregunta = input("Usted > ").strip()
        except EOFError:
            break
        if pregunta.lower() in {"salir", "exit", "quit"}:
            break
        if not pregunta:
            continue
        resultado = grafo.invoke({"messages": [HumanMessage(pregunta)]}, config)
        while "__interrupt__" in resultado:
            propuesta = resultado["__interrupt__"][0].value
            print(f"\n--- Propuesta de pregunta frecuente ---\n## {propuesta['pregunta']}\n{propuesta['respuesta']}\n")
            try:
                decision = input("¿aprobar o descartar? > ").strip() or "descartar"
            except EOFError:
                decision = "descartar"
            resultado = grafo.invoke(Command(resume=decision), config)
        print(f"\nMentor > {resultado['messages'][-1].content}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
