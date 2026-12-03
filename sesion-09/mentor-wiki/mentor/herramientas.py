"""Las tools del mentor. El modelo decide cuándo llamarlas; el código decide qué devuelven y qué se permite."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from langchain_core.tools import StructuredTool
from langgraph.types import interrupt

from .fuentes import Documento
from .rag import Indice


@dataclass
class Contexto:
    documentos: list[Documento]
    indice: Indice
    salida: Path
    k: int = 4


def crear_herramientas(ctx: Contexto) -> list[StructuredTool]:
    paginas = {d.fuente.split("/", 1)[-1].lower(): d for d in ctx.documentos if d.fuente.startswith("wiki/")}

    def buscar_conocimiento(pregunta: str) -> str:
        """Busca en la wiki del equipo y en las normas. Devuelve los fragmentos más parecidos con su fuente y enlace.
        Úsela siempre antes de responder; reformule la pregunta con otras palabras si no encuentra nada."""
        resultados = ctx.indice.buscar(pregunta, ctx.k)
        if not resultados:
            return "SIN RESULTADOS: no hay nada parecido en la wiki ni en las normas."
        return "\n\n".join(f"[{i}] fuente: {f.fuente}\nenlace: {f.url}\n{f.texto[:450]}" for i, (f, _) in enumerate(resultados, 1))

    def leer_pagina(nombre: str) -> str:
        """Lee una página completa de la wiki por su nombre (por ejemplo Mi-primera-semana)."""
        doc = paginas.get(nombre.removeprefix("wiki/").split("#")[0].replace(" ", "-").lower())
        if not doc:
            return f"No existe la página {nombre}. Páginas: {', '.join(sorted(paginas))}"
        return f"fuente: {doc.fuente}\nenlace: {doc.url}\n{doc.texto[:2000]}"

    def proponer_faq(pregunta: str, respuesta: str) -> str:
        """Propone agregar una pregunta frecuente cuando la wiki no tenía la respuesta y la persona la conoce o la
        consiguió. Una persona debe aprobarla: nada se escribe sin su aprobación."""
        decision = interrupt({"tipo": "faq", "pregunta": pregunta, "respuesta": respuesta})
        if not str(decision).strip().lower().startswith("aprobar"):
            return "La persona no aprobó la propuesta. No se escribió nada."
        ctx.salida.mkdir(parents=True, exist_ok=True)
        archivo = ctx.salida / "propuestas-faq.md"
        with archivo.open("a", encoding="utf-8") as f:
            f.write(f"\n## {pregunta.strip()}\n{respuesta.strip()}\n\n_Propuesta aprobada el {date.today().isoformat()}; falta llevarla a la wiki._\n")
        return f"Aprobada y guardada en {archivo.name}. Para publicarla: pull request a la wiki."

    return [StructuredTool.from_function(f) for f in (buscar_conocimiento, leer_pagina, proponer_faq)]
