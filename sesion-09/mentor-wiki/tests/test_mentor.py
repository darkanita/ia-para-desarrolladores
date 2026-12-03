"""Pruebas del mentor sin red: un modelo falso que sigue un guion hace de Groq."""
from __future__ import annotations

import subprocess
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.types import Command

from mentor.fuentes import _url_base_wiki, cargar_wiki
from mentor.grafo import _recientes, construir_mentor
from mentor.herramientas import Contexto
from mentor.rag import Indice, fragmentar

WIKI = Path(__file__).resolve().parents[2] / "wiki"


class ModeloFalso:
    """Primero llama la tool que se le indique; cuando vuelve el resultado, responde citando la fuente."""

    def __init__(self, tool: str, args: dict) -> None:
        self.tool, self.args = tool, args

    def bind_tools(self, herramientas):
        return self

    def invoke(self, mensajes):
        ultimo = mensajes[-1]
        if isinstance(ultimo, ToolMessage):
            return AIMessage(f"Respuesta basada en: {ultimo.content[:120]}")
        return AIMessage("", tool_calls=[{"name": self.tool, "args": self.args, "id": "t1"}])


def _contexto(tmp_path: Path) -> Contexto:
    documentos = cargar_wiki(str(WIKI))
    return Contexto(documentos, Indice(fragmentar(documentos)), tmp_path / "salida")


def test_la_wiki_se_carga_sin_la_navegacion() -> None:
    fuentes = [d.fuente for d in cargar_wiki(str(WIKI))]
    assert "wiki/Mi-primera-semana" in fuentes and "wiki/_Sidebar" not in fuentes and len(fuentes) == 11


def test_url_de_la_wiki_de_github() -> None:
    assert _url_base_wiki("https://github.com/equipo/credito.wiki.git") == "https://github.com/equipo/credito/wiki"
    assert _url_base_wiki("https://github.com/equipo/credito/wiki") == "https://github.com/equipo/credito/wiki"
    assert _url_base_wiki("/una/carpeta") is None


def test_la_wiki_se_clona_como_repositorio_git(tmp_path: Path) -> None:
    origen = tmp_path / "credito.wiki"
    origen.mkdir()
    (origen / "Home.md").write_text("# Inicio\nLa reunión diaria es a las 9:15.\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "."], ["-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "wiki"]):
        subprocess.run(["git", "-C", str(origen), *cmd], check=True)
    import mentor.fuentes as fuentes
    destino = fuentes.clonar_wiki(origen.as_uri(), cache=tmp_path / "cache")
    assert (destino / "Home.md").exists()


def test_el_titulo_de_la_pagina_va_en_cada_fragmento() -> None:
    fragmentos = fragmentar(cargar_wiki(str(WIKI)))
    congelamiento = next(f for f in fragmentos if f.fuente.endswith("#Congelamientos"))
    assert congelamiento.texto.startswith("Despliegues y guardias > Congelamientos")


def test_el_mentor_busca_antes_de_responder_y_cita(tmp_path: Path) -> None:
    grafo = construir_mentor(ModeloFalso("buscar_conocimiento", {"pregunta": "padrino primeras semanas"}), _contexto(tmp_path))
    r = grafo.invoke({"messages": [HumanMessage("¿Quién me acompaña al llegar?")]}, {"configurable": {"thread_id": "1"}})
    assert "wiki/Mi-primera-semana" in r["messages"][-1].content


def test_una_faq_solo_se_escribe_si_la_persona_aprueba(tmp_path: Path) -> None:
    ctx = _contexto(tmp_path)
    faq = {"pregunta": "¿Dónde está la impresora?", "respuesta": "Piso 3, junto a la sala Orquídea."}
    for decision, existe in (("descartar", False), ("aprobar", True)):
        grafo = construir_mentor(ModeloFalso("proponer_faq", faq), ctx)
        config = {"configurable": {"thread_id": decision}}
        r = grafo.invoke({"messages": [HumanMessage("Registre esto como pregunta frecuente")]}, config)
        assert r["__interrupt__"][0].value["pregunta"] == faq["pregunta"]
        assert not (ctx.salida / "propuestas-faq.md").exists()
        grafo.invoke(Command(resume=decision), config)
        assert (ctx.salida / "propuestas-faq.md").exists() is existe


def test_la_memoria_solo_envia_los_ultimos_turnos() -> None:
    mensajes = []
    for i in range(5):
        mensajes += [HumanMessage(f"pregunta {i}"), AIMessage(f"respuesta {i}")]
    recientes = _recientes(mensajes)
    assert recientes[0].content == "pregunta 2" and len(recientes) == 6
