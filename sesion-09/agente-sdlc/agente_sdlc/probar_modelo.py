"""Alias: python -m agente_sdlc.probar_modelo (Groq u OpenAI)."""
import sys

from .probar_groq import main

if __name__ == "__main__":
    sys.exit(main())
