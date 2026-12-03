"""El mentor como grafo de LangGraph: el patrón ReAct (razonar → usar una tool → mirar el resultado → responder).

    START → mentor ──(pidió tools)──→ tools ──→ mentor ──(respondió)──→ END

- `mentor`: el modelo con las tools enlazadas (bind_tools) y las instrucciones del sistema.
- `tools`: ToolNode ejecuta las tools que el modelo pidió. proponer_faq detiene el grafo con interrupt().
- Memoria: el checkpointer guarda la conversación por thread_id; el modelo solo ve los últimos turnos.
"""
from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from .config import RESPUESTA_MAXIMA
from .cuota import CUOTA, estimar_tokens
from .herramientas import Contexto, crear_herramientas

INSTRUCCIONES = """Usted es el mentor del equipo Crédito Digital del Banco Orquídea (ficticio) y acompaña a una persona
que acaba de llegar al equipo. Responda en español, claro y corto.

Reglas:
1. Antes de responder, use buscar_conocimiento. Si hace falta el detalle, use leer_pagina.
2. Responda SOLO con lo que encontró. Cite cada dato con su fuente entre paréntesis, por ejemplo
   (wiki/Mi-primera-semana#Día 1: accesos), y al final ponga los enlaces que usó.
3. Si no lo encontró, dígalo así: "No lo encontré en la wiki ni en las normas", sugiera a quién preguntarle
   según la página Quién es quién y ofrezca proponer una pregunta frecuente. Nunca invente un dato.
4. Llame proponer_faq solo si la persona le da la respuesta o le pide registrarla.
5. Nunca pida ni muestre contraseñas, llaves, tokens ni datos personales. Todo dato del curso es sintético."""

TURNOS_EN_CONTEXTO = 3


def _recientes(mensajes: list) -> list:
    """Los últimos TURNOS_EN_CONTEXTO turnos (desde un mensaje de la persona): la memoria tiene costo en tokens."""
    inicios = [i for i, m in enumerate(mensajes) if isinstance(m, HumanMessage)]
    return mensajes[inicios[-TURNOS_EN_CONTEXTO]:] if len(inicios) > TURNOS_EN_CONTEXTO else mensajes


def construir_mentor(llm, ctx: Contexto, checkpointer=None):
    """Arma y compila el grafo. `llm` es Groq en clase y un modelo falso en las pruebas."""
    herramientas = crear_herramientas(ctx)
    llm_con_tools = llm.bind_tools(herramientas)

    def mentor(estado: MessagesState) -> dict:
        mensajes = [SystemMessage(INSTRUCCIONES), *_recientes(estado["messages"])]
        CUOTA.esperar(estimar_tokens([str(m.content) for m in mensajes], RESPUESTA_MAXIMA))   # el plan gratuito: 8.000 tokens/min
        respuesta = llm_con_tools.invoke(mensajes)
        return {"messages": [respuesta]}

    g = StateGraph(MessagesState)
    g.add_node("mentor", mentor)
    g.add_node("tools", ToolNode(herramientas))
    g.add_edge(START, "mentor")
    g.add_conditional_edges("mentor", tools_condition)
    g.add_edge("tools", "mentor")
    return g.compile(checkpointer=checkpointer or InMemorySaver())
