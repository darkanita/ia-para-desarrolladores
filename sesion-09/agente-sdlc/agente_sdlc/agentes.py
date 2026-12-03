"""Los agentes por rol y el ciclo de un agente con herramientas, escrito a mano para verlo por dentro.

Un agente = un modelo + un prompt de sistema (su rol) + sus tools + un ciclo:
  1. el modelo responde; si pide tools, el código las ejecuta y le devuelve el resultado;
  2. se repite hasta que el modelo ya no pide tools o se acaban los pasos.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from .config import RESPUESTA_MAXIMA
from .cuota import CUOTA, estimar_tokens
from .herramientas import Contexto, crear_herramientas


@dataclass(frozen=True)
class Rol:
    nombre: str
    artefacto: str
    skill: str
    sistema: str


ROLES = {
    "analista": Rol("analista", "", "", (
        "Usted es el analista del equipo de desarrollo de un banco ficticio. Convierte una necesidad en "
        "intent.md o spec.md siguiendo la skill del equipo. Antes de escribir un valor, límite o regla, "
        "use consultar_normas y cite la fuente entre corchetes. Lo que no esté en las normas va como "
        "pregunta abierta: nunca lo invente. Deje 'Estado: borrador' y 'Aprobado por: pendiente'. "
        "Escriba en español, breve.")),
    "arquitecto": Rol("arquitecto", "plan.md", "plan-tecnico", (
        "Usted es el arquitecto del equipo. Lee spec.md con leer_artefacto y escribe plan.md con la skill "
        "plan-tecnico: capas (dominio, puertos, casos_uso, adaptadores, app), nombres en español, una prueba "
        "por criterio y pasos con la prueba primero. Consulte las normas antes de proponer nombres o "
        "dependencias. No escribe código. Deje 'Estado: borrador'.")),
    "revisor": Rol("revisor", "revision.md", "revisar", (
        "Usted es el revisor del equipo. Lee intent.md, spec.md y plan.md y escribe revision.md con hallazgos "
        "por severidad (bloqueante, importante, sugerencia). Cada hallazgo cita la norma que incumple "
        "(use consultar_normas). No corrige ni aprueba: señala. Deje 'Estado: borrador'.")),
}

# Las etapas del ciclo: artefacto, rol que lo escribe y skill que usa
ETAPAS = [("intent.md", "analista", "intencion"), ("spec.md", "analista", "spec"),
          ("plan.md", "arquitecto", "plan-tecnico"), ("revision.md", "revisor", "revisar")]


AVISO_JSON = ("Su última llamada a una herramienta no se pudo leer: el JSON de los argumentos quedó mal "
              "(pasa cuando el texto es muy largo). Repítala escribiendo el artefacto por partes de máximo "
              "1500 caracteres: la primera con agregar=false y las siguientes con agregar=true.")


def compactar(mensajes: list[BaseMessage], recorte: int) -> list[BaseMessage]:
    """Lo que el modelo ya leyó (resultados de tools anteriores) se recorta: la memoria cuesta tokens.
    Solo quedan completos los resultados de la última ronda de tools."""
    ultima_ai = max((i for i, m in enumerate(mensajes) if isinstance(m, AIMessage)), default=-1)
    salida = []
    for i, m in enumerate(mensajes):
        if isinstance(m, ToolMessage) and i < ultima_ai and len(str(m.content)) > recorte:
            m = ToolMessage(str(m.content)[:recorte] + " …(recortado: ya lo leyó)", tool_call_id=m.tool_call_id)
        salida.append(m)
    return salida


def invocar_con_reintento(modelo, mensajes: list[BaseMessage], intentos: int = 4) -> AIMessage:
    """Llama al modelo cuidando la cuota y reintenta los errores que no son del programa:
    - JSON roto en una llamada a tool (400 tool_use_failed): se le explica al modelo y se repite;
    - solicitud demasiado grande o cuota agotada (413/429): se recorta más el contexto y se espera."""
    recorte = 400
    for intento in range(intentos):
        vista = compactar(mensajes, recorte)
        CUOTA.esperar(estimar_tokens([str(m.content) for m in vista], RESPUESTA_MAXIMA))
        try:
            return modelo.invoke(vista)
        except Exception as error:  # el SDK de Groq lanza BadRequestError o APIStatusError
            texto = str(error)
            if intento == intentos - 1:
                raise
            if "tool_use_failed" in texto:
                mensajes.append(HumanMessage(AVISO_JSON))
            elif "rate_limit_exceeded" in texto or "Request too large" in texto or "413" in texto or "429" in texto:
                recorte = max(recorte // 2, 120)
                print("   (Groq pidió bajar el ritmo: recorto el contexto y espero 20 s)", flush=True)
                time.sleep(20)
            else:
                raise
    raise RuntimeError("inalcanzable")


def ejecutar_agente(llm, rol: str, artefacto: str, skill: str, tarea: str, ctx: Contexto,
                    max_pasos: int = 14) -> list[BaseMessage]:
    """Corre un agente hasta que deje de pedir tools. Devuelve la conversación (para mostrarla o depurar)."""
    herramientas = crear_herramientas(ctx, {artefacto})
    por_nombre = {h.name: h for h in herramientas}
    modelo = llm.bind_tools(herramientas)
    mensajes: list[BaseMessage] = [
        SystemMessage(ROLES[rol].sistema),
        HumanMessage(f"{tarea}\n\nSu artefacto: {artefacto}. Cargue primero la skill '{skill}' con cargar_skill, "
                     f"consulte las normas que necesite y termine escribiéndolo con escribir_artefacto. Si pasa de "
                     f"1500 caracteres, escríbalo por partes (agregar=true desde la segunda)."),
    ]
    for _ in range(max_pasos):
        respuesta: AIMessage = invocar_con_reintento(modelo, mensajes)
        mensajes.append(respuesta)
        if not respuesta.tool_calls:
            break
        for llamada in respuesta.tool_calls:
            herramienta = por_nombre.get(llamada["name"])
            resultado = herramienta.invoke(llamada["args"]) if herramienta else f"No existe la tool {llamada['name']}."
            mensajes.append(ToolMessage(str(resultado), tool_call_id=llamada["id"]))
    return mensajes
