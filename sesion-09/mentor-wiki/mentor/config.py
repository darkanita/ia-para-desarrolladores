"""Configuración: la llave de Groq sale de .env (nunca del código). Sirve el .env del agente SDLC."""
from __future__ import annotations

import os
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
MODELO_POR_DEFECTO = "openai/gpt-oss-20b"
MODELO_OPENAI = "gpt-4.1-mini"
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


def proveedor() -> str:
    """groq u openai. PROVEEDOR en .env manda; si no, Groq si hay llave de Groq y si no, OpenAI."""
    cargar_env()
    elegido = os.environ.get("PROVEEDOR", "").strip().lower()
    if elegido in {"groq", "openai"}:
        return elegido
    return "groq" if os.environ.get("GROQ_API_KEY") else "openai"


def modelo_groq(temperatura: float = 0.0):
    """El modelo de chat: Groq (gratis, 8.000 tokens/min) u OpenAI (llave que comparte la docente).
    Falla con un mensaje claro si falta la llave. Se llama modelo_groq por historia; sirve para los dos."""
    if proveedor() == "openai":
        if not os.environ.get("OPENAI_API_KEY"):
            raise SystemExit("Falta la llave. En .env ponga GROQ_API_KEY (console.groq.com) u OPENAI_API_KEY (la que comparte la docente).")
        from langchain_openai import ChatOpenAI
        from .cuota import CUOTA
        CUOTA.limite = int(os.environ.get("OPENAI_TPM", "1000000"))   # la cuota de OpenAI es mucho más amplia
        modelo = os.environ.get("OPENAI_MODELO") or MODELO_OPENAI
        if modelo.startswith(("gpt-5", "o1", "o3", "o4")):          # modelos de razonamiento: sin temperatura
            return ChatOpenAI(model=modelo, reasoning_effort="low", max_retries=3)
        return ChatOpenAI(model=modelo, temperature=temperatura, max_retries=3)
    if not os.environ.get("GROQ_API_KEY"):
        raise SystemExit("Falta GROQ_API_KEY. Copie .env.example como .env y ponga su llave de console.groq.com (o la de OpenAI).")
    from langchain_groq import ChatGroq
    modelo = os.environ.get("GROQ_MODELO") or MODELO_POR_DEFECTO
    extra = {"reasoning_effort": "low"} if modelo.startswith("openai/gpt-oss") else {}   # menos tokens de razonamiento
    return ChatGroq(model=modelo, temperature=temperatura, max_retries=2, max_tokens=RESPUESTA_MAXIMA, **extra)
