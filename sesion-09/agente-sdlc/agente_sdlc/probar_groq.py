"""Prueba de humo: ¿la llave (Groq u OpenAI) funciona y el modelo sabe llamar tools? (2 solicitudes)

    python -m agente_sdlc.probar_groq
"""
from __future__ import annotations

import os
import sys

from langchain_core.tools import tool

from .config import modelo_groq, proveedor


@tool
def sumar(a: int, b: int) -> int:
    """Suma dos números enteros."""
    return a + b


def main() -> int:
    llm = modelo_groq()
    print("Proveedor:", proveedor(), "· modelo:", getattr(llm, "model_name", "?"))
    print("1) Respuesta:", llm.invoke("Responda solo: hola, equipo").content.strip()[:80])
    llamada = llm.bind_tools([sumar]).invoke("¿Cuánto es 19 + 23? Use la herramienta sumar.")
    if llamada.tool_calls:
        print("2) El modelo pidió la tool:", llamada.tool_calls[0]["name"], llamada.tool_calls[0]["args"], "→ OK")
        return 0
    print("2) El modelo NO pidió la tool. Pruebe otro modelo en GROQ_MODELO u OPENAI_MODELO.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
