"""El grafo del ciclo AI SDLC en LangGraph: supervisor, agentes por rol y una persona en el loop.

    supervisor ──► trabajar (el agente del rol escribe su artefacto) ──► revision_humana (interrupt)
        ▲                                                                   │
        └──────────── aprobar: siguiente etapa · cambios: otra vuelta ◄─────┘

- Multiagente: el supervisor decide qué rol trabaja según la etapa (analista, arquitecto, revisor).
- Humano en el loop: revision_humana detiene el grafo con interrupt() y espera la decisión de la persona.
  El estado queda guardado en el checkpointer: se puede retomar después con el mismo thread_id.
- La aprobación la escribe el código, no el modelo: Estado, Aprobado por y Aprobado el.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .agentes import ETAPAS, ejecutar_agente
from .herramientas import Contexto


class Estado(TypedDict, total=False):
    caso: str
    idea: str
    etapa: int                 # índice en ETAPAS
    comentarios: str           # lo que pidió la persona en la última revisión
    vueltas: int               # cuántas veces se rehízo la etapa actual
    aprobados: list[str]
    persona: str


def anotar(ctx: Contexto, evento: str, **detalle: object) -> None:
    """La misma bitácora del cerebro 6.1: un evento por línea, sin contenidos."""
    linea = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"), "caso": ctx.salida.name,
             "evento": evento, "asistente": "agente-langgraph", "detalle": detalle}
    with (ctx.salida / "bitacora.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(linea, ensure_ascii=False) + "\n")


def sellar_aprobacion(ruta, persona: str) -> None:
    """Pone Estado: aprobado, Aprobado por y Aprobado el en el encabezado (tabla o líneas sueltas)."""
    texto = ruta.read_text(encoding="utf-8")
    hoy = date.today().isoformat()
    reemplazos = [(r"(\|\s*Estado\s*\|)[^|\n]*(\|)", rf"\1 aprobado \2"),
                  (r"(\|\s*Aprobado por\s*\|)[^|\n]*(\|)", rf"\1 {persona} \2"),
                  (r"(\|\s*Aprobado el\s*\|)[^|\n]*(\|)", rf"\1 {hoy} \2"),
                  (r"(?im)^(\**Estado\**\s*:\s*).*$", rf"\g<1>aprobado"),
                  (r"(?im)^(\**Aprobado por\**\s*:\s*).*$", rf"\g<1>{persona}")]
    for patron, nuevo in reemplazos:
        texto = re.sub(patron, nuevo, texto, count=1)
    if "Aprobado el" not in texto:
        texto = texto.replace("\n", f"\n\nAprobado el: {hoy}\n", 1)
    ruta.write_text(texto, encoding="utf-8")


def construir_grafo(llm, ctx: Contexto, checkpointer=None):
    """Arma y compila el grafo. `llm` es cualquier modelo de chat con tools (Groq en clase, uno falso en las pruebas)."""

    def supervisor(estado: Estado) -> Command:
        etapa = estado.get("etapa", 0)
        if etapa >= len(ETAPAS):
            anotar(ctx, "nota", etapa="ciclo_terminado")
            return Command(goto=END)
        return Command(goto="trabajar")

    def trabajar(estado: Estado) -> dict:
        artefacto, rol, skill = ETAPAS[estado.get("etapa", 0)]
        tarea = f"Caso: {estado['caso']}. Necesidad: {estado['idea']}."
        if estado.get("comentarios"):
            tarea += (f"\n\nLa persona revisó su versión anterior de {artefacto} y pidió estos cambios: "
                      f"{estado['comentarios']}. Lea el artefacto actual con leer_artefacto y corríjalo.")
        anotar(ctx, "turno_agente", etapa=artefacto, agente=rol, vuelta=estado.get("vueltas", 0) + 1)
        ejecutar_agente(llm, rol, artefacto, skill, tarea, ctx)
        return {}

    def revision_humana(estado: Estado) -> Command:
        artefacto, rol, _ = ETAPAS[estado.get("etapa", 0)]
        ruta = ctx.salida / artefacto
        decision = interrupt({"artefacto": artefacto, "rol": rol, "ruta": str(ruta),
                              "existe": ruta.exists(), "vuelta": estado.get("vueltas", 0) + 1})
        texto = str(decision).strip()
        if texto.lower().startswith("aprobar") and ruta.exists():
            sellar_aprobacion(ruta, estado.get("persona", "persona del equipo"))
            anotar(ctx, "nota", etapa=artefacto, resultado="aprobado", vueltas=estado.get("vueltas", 0) + 1)
            return Command(goto="supervisor", update={"etapa": estado.get("etapa", 0) + 1, "comentarios": "",
                                                      "vueltas": 0, "aprobados": estado.get("aprobados", []) + [artefacto]})
        comentarios = texto.split(":", 1)[1].strip() if ":" in texto else texto or "Complete el artefacto."
        anotar(ctx, "correccion_al_agente", etapa=artefacto, agente=rol)
        return Command(goto="trabajar", update={"comentarios": comentarios, "vueltas": estado.get("vueltas", 0) + 1})

    grafo = StateGraph(Estado)
    grafo.add_node("supervisor", supervisor)
    grafo.add_node("trabajar", trabajar)
    grafo.add_node("revision_humana", revision_humana)
    grafo.add_edge(START, "supervisor")
    grafo.add_edge("trabajar", "revision_humana")
    return grafo.compile(checkpointer=checkpointer or InMemorySaver())
