"""Cuota de tokens por minuto del lado del cliente.

El plan gratuito de Groq da 8.000 tokens por minuto por modelo, contando lo que se envía y el máximo que se
pide de respuesta. Si una solicitud no cabe, Groq responde 413 (demasiado grande) o 429 (espere). En vez de
estrellarse contra el límite, el agente estima cuántos tokens va a usar y espera lo justo.
"""
from __future__ import annotations

import os
import time
from collections import deque

CARACTERES_POR_TOKEN = 3.5   # estimación gruesa para español con Markdown


def estimar_tokens(textos: list[str], respuesta_maxima: int) -> int:
    return int(sum(len(t) for t in textos) / CARACTERES_POR_TOKEN) + respuesta_maxima + 600  # 600: definición de las tools


class Cuota:
    def __init__(self, limite: int | None = None) -> None:
        self.limite = limite or int(os.environ.get("GROQ_TPM", "7500"))
        self.usos: deque[tuple[float, int]] = deque()

    def esperar(self, tokens: int) -> None:
        """Duerme hasta que `tokens` quepan en la ventana del último minuto."""
        while True:
            ahora = time.monotonic()
            while self.usos and ahora - self.usos[0][0] > 60:
                self.usos.popleft()
            usados = sum(t for _, t in self.usos)
            if not self.usos or usados + tokens <= self.limite:
                self.usos.append((ahora, tokens))
                return
            espera = 61 - (ahora - self.usos[0][0])
            print(f"   (cuota de Groq: {usados} tokens en el último minuto; espero {espera:.0f} s)", flush=True)
            time.sleep(max(espera, 1))


CUOTA = Cuota()
