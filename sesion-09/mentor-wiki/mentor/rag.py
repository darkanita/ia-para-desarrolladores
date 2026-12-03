"""Recuperación: partir los documentos, indexarlos con BM25 y devolver los k fragmentos más parecidos.

Cada fragmento lleva el título de su página delante: "Despliegues y guardias > Congelamientos". Sin eso,
un fragmento que solo dice "Del 15 de diciembre al 10 de enero" no se encuentra con la pregunta
"¿cuándo es el congelamiento?" ni el modelo sabe de qué habla.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field

from .fuentes import Documento

VACIAS = set("""a al algo como con cual cuales de del donde el ella en entre es esta este esto la las le lo los
mas mi mis me no o para pero por que se si sin sobre su sus tiene tengo un una uno y ya cada debe deben hay ser
son puede pueden puedo usa usan yo quien cuando cuanto cuantos cuantas hago tiempo""".split())


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes; separa también por guiones y _ (svc-tarjetas → svc, tarjetas)."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return [p for p in re.findall(r"[a-z0-9]+", sin_tildes) if p not in VACIAS and len(p) > 1]


@dataclass
class Fragmento:
    fuente: str      # wiki/Despliegues-y-guardias#Congelamientos
    url: str
    texto: str
    palabras: list[str] = field(default_factory=list)


def fragmentar(documentos: list[Documento], tamano: int = 800, con_titulo: bool = True) -> list[Fragmento]:
    """Un fragmento por sección (títulos # a ###); las secciones largas se parten en pedazos de `tamano`."""
    fragmentos = []
    for doc in documentos:
        es_yaml = doc.fuente.endswith(".yaml")
        patron = r"^(\S[^:#\n]*):\s*$" if es_yaml else r"^#{1,3} (.+)$"
        seccion, lineas = "inicio", []

        def cerrar() -> None:
            texto = "\n".join(lineas).strip()
            for i in range(0, len(texto), tamano):
                trozo = texto[i:i + tamano].strip()
                if trozo:
                    encabezado = f"{doc.titulo} > {seccion}\n" if con_titulo else ""
                    fragmentos.append(Fragmento(f"{doc.fuente}#{seccion}", doc.url, encabezado + trozo))

        for linea in doc.texto.splitlines():
            m = re.match(patron, linea)
            if m:
                cerrar()
                seccion, lineas = m.group(1).strip(), []
            else:
                lineas.append(linea)
        cerrar()
    return fragmentos


class Indice:
    """BM25: pesan las palabras raras (IDF) y las repetidas, sin premiar los fragmentos largos."""

    def __init__(self, fragmentos: list[Fragmento], k1: float = 1.5, b: float = 0.75) -> None:
        self.fragmentos, self.k1, self.b = fragmentos, k1, b
        for f in fragmentos:
            f.palabras = normalizar(f.texto)
        self.promedio = sum(len(f.palabras) for f in fragmentos) / max(len(fragmentos), 1)
        df: dict[str, int] = {}
        for f in fragmentos:
            for p in set(f.palabras):
                df[p] = df.get(p, 0) + 1
        n = len(fragmentos)
        self.idf = {p: math.log(1 + (n - d + 0.5) / (d + 0.5)) for p, d in df.items()}

    def buscar(self, pregunta: str, k: int = 4) -> list[tuple[Fragmento, float]]:
        terminos = normalizar(pregunta)
        puntajes = []
        for f in self.fragmentos:
            s = 0.0
            for t in terminos:
                tf = f.palabras.count(t)
                if tf:
                    s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(f.palabras) / self.promedio))
            if s > 0:
                puntajes.append((f, s))
        return sorted(puntajes, key=lambda x: -x[1])[:k]
