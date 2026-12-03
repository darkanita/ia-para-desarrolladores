"""Configuración: la llave de Groq sale de .env (nunca del código). Sirve el .env del agente SDLC."""
from __future__ import annotations

import os
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
MODELO_POR_DEFECTO = "openai/gpt-oss-20b"
RESPUESTA_MAXIMA = 700   # tokens: cuentan en la cuota por minuto aunque no se usen


def cargar_env() -> None:
    """Lee CLAVE=valor del .env de esta carpeta o, si no hay, del de ../agente-sdlc (sin imprimir nada)."""
    for ruta in (AQUI / ".env", AQUI.parent / "agente-sdlc" / ".env"):
        if ruta.exists():
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                if "=" in linea and not linea.lstrip().startswith("#"):
                    clave, valor = linea.split("=", 1)
                    os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))
            return


def modelo_groq(temperatura: float = 0.0):
    """El modelo de chat de Groq. Falla con un mensaje claro si falta la llave."""
    cargar_env()
    if not os.environ.get("GROQ_API_KEY"):
        raise SystemExit("Falta GROQ_API_KEY. Copie .env.example como .env y ponga su llave de console.groq.com.")
    from langchain_groq import ChatGroq
    modelo = os.environ.get("GROQ_MODELO") or MODELO_POR_DEFECTO
    extra = {"reasoning_effort": "low"} if modelo.startswith("openai/gpt-oss") else {}   # menos tokens de razonamiento
    return ChatGroq(model=modelo, temperature=temperatura, max_retries=2, max_tokens=RESPUESTA_MAXIMA, **extra)
