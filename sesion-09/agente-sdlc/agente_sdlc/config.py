"""Configuración: la llave de Groq sale de .env (nunca del código) y el modelo es configurable."""
from __future__ import annotations

import os
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
MODELO_POR_DEFECTO = "openai/gpt-oss-20b"
RESPUESTA_MAXIMA = 1200   # tokens: cuentan en la cuota por minuto aunque no se usen


def cargar_env(ruta: Path = AQUI / ".env") -> None:
    """Lee CLAVE=valor de .env sin imprimir nada (la llave no se muestra ni se registra)."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.lstrip().startswith("#"):
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def modelo_groq(temperatura: float = 0.0):
    """El modelo de chat de Groq. Falla con un mensaje claro si falta la llave."""
    cargar_env()
    if not os.environ.get("GROQ_API_KEY"):
        raise SystemExit("Falta GROQ_API_KEY. Copie .env.example como .env y ponga su llave de console.groq.com.")
    from langchain_groq import ChatGroq
    modelo = os.environ.get("GROQ_MODELO") or MODELO_POR_DEFECTO
    extra = {"reasoning_effort": "low"} if modelo.startswith("openai/gpt-oss") else {}   # menos tokens de razonamiento
    return ChatGroq(model=modelo, temperature=temperatura, max_retries=2, max_tokens=RESPUESTA_MAXIMA, **extra)
