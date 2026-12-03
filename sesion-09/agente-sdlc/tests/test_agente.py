"""Pruebas del agente SDLC sin red: un modelo falso que sigue un guion hace de Groq."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage
from langgraph.types import Command

from agente_sdlc.grafo import construir_grafo
from agente_sdlc.herramientas import Contexto, crear_herramientas
from agente_sdlc.rag import construir_indice

PLANTILLA = Path(__file__).resolve().parents[3] / "proyectos" / "plantilla-equipo"


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    destino = tmp_path / "repo"
    destino.mkdir()
    for nombre in ("banco.yaml", "AGENTS.md"):
        shutil.copy(PLANTILLA / nombre, destino / nombre)
    shutil.copytree(PLANTILLA / ".claude" / "rules", destino / ".claude" / "rules")
    shutil.copytree(PLANTILLA / ".claude" / "skills", destino / ".claude" / "skills")
    return destino


class ModeloFalso:
    """Cada agente: carga su skill, consulta las normas, escribe su artefacto y termina."""

    def __init__(self) -> None:
        self.llamadas = 0

    def bind_tools(self, herramientas):
        self.nombres = [h.name for h in herramientas]
        return self

    def invoke(self, mensajes):
        self.llamadas += 1
        tarea = mensajes[1].content
        artefacto = tarea.split("Su artefacto: ")[1].split(".md")[0] + ".md"
        hechas = sum(1 for m in mensajes if getattr(m, "type", "") == "tool")
        if hechas == 0:
            return AIMessage("", tool_calls=[{"name": "cargar_skill", "args": {"nombre": "intencion"}, "id": "t1"}])
        if hechas == 1:
            return AIMessage("", tool_calls=[{"name": "consultar_normas", "args": {"pregunta": "redondeo del dinero"}, "id": "t2"}])
        if hechas == 2:
            contenido = f"# {artefacto}\n\n| Campo | Valor |\n|---|---|\n| Estado | borrador |\n| Aprobado por | pendiente |\n| Aprobado el | pendiente |\n\nDinero con ROUND_HALF_UP [banco.yaml#convenciones]."
            return AIMessage("", tool_calls=[{"name": "escribir_artefacto", "args": {"nombre": artefacto, "contenido": contenido}, "id": "t3"}])
        return AIMessage(f"Listo {artefacto}.")


def test_rag_encuentra_la_norma_con_su_fuente(repo: Path) -> None:
    indice = construir_indice(repo)
    fuentes = [f.fuente for f, _ in indice.buscar("¿Cómo se redondea el dinero?", 3)]
    assert any(f.startswith("banco.yaml#convenciones") for f in fuentes)


def test_un_rol_no_escribe_el_artefacto_de_otro(repo: Path, tmp_path: Path) -> None:
    ctx = Contexto(repo, tmp_path / "salida" / "caso", construir_indice(repo))
    escribir = {h.name: h for h in crear_herramientas(ctx, {"revision.md"})}["escribir_artefacto"]
    assert escribir.invoke({"nombre": "plan.md", "contenido": "x"}).startswith("BLOQUEADO")
    assert not (ctx.salida / "plan.md").exists()


def test_el_agente_no_puede_aprobar(repo: Path, tmp_path: Path) -> None:
    ctx = Contexto(repo, tmp_path / "salida" / "caso", construir_indice(repo))
    escribir = {h.name: h for h in crear_herramientas(ctx, {"intent.md"})}["escribir_artefacto"]
    escribir.invoke({"nombre": "intent.md", "contenido": "| Estado | aprobado |\nEstado: aprobado"})
    texto = (ctx.salida / "intent.md").read_text(encoding="utf-8")
    assert "aprobado" not in texto and texto.count("borrador") == 2


def test_skill_desconocida_no_se_carga(repo: Path, tmp_path: Path) -> None:
    ctx = Contexto(repo, tmp_path / "salida" / "caso", construir_indice(repo))
    cargar = {h.name: h for h in crear_herramientas(ctx, set())}["cargar_skill"]
    assert "No existe" in cargar.invoke({"nombre": "borrar-todo"})
    assert "intent.md" in cargar.invoke({"nombre": "intencion"})


def test_ciclo_completo_con_persona_en_el_loop(repo: Path, tmp_path: Path) -> None:
    ctx = Contexto(repo, tmp_path / "salida" / "consulta-cupo", construir_indice(repo))
    grafo = construir_grafo(ModeloFalso(), ctx)
    config = {"configurable": {"thread_id": "prueba"}}
    r = grafo.invoke({"caso": "consulta-cupo", "idea": "Consultar el cupo disponible", "etapa": 0, "persona": "Ana"}, config)
    assert r["__interrupt__"][0].value["artefacto"] == "intent.md"
    # La persona pide cambios: el mismo agente rehace intent.md
    r = grafo.invoke(Command(resume="cambios: cite el producto"), config)
    assert r["__interrupt__"][0].value["artefacto"] == "intent.md" and r["__interrupt__"][0].value["vuelta"] == 2
    for esperado in ("spec.md", "plan.md", "revision.md"):
        r = grafo.invoke(Command(resume="aprobar"), config)
        assert r["__interrupt__"][0].value["artefacto"] == esperado
    r = grafo.invoke(Command(resume="aprobar"), config)
    assert "__interrupt__" not in r
    assert r["aprobados"] == ["intent.md", "spec.md", "plan.md", "revision.md"]
    intent = (ctx.salida / "intent.md").read_text(encoding="utf-8")
    assert "| Estado | aprobado |" in intent and "| Aprobado por | Ana |" in intent and "pendiente" not in intent
    eventos = [json.loads(l)["evento"] for l in (ctx.salida / "bitacora.jsonl").read_text(encoding="utf-8").splitlines()]
    assert eventos.count("correccion_al_agente") == 1 and eventos.count("turno_agente") == 5


def test_un_json_roto_del_modelo_se_reintenta_y_se_escribe_por_partes(repo: Path, tmp_path: Path) -> None:
    from agente_sdlc.agentes import ejecutar_agente

    class ModeloQueSeEquivoca:
        def __init__(self) -> None:
            self.vez = 0

        def bind_tools(self, herramientas):
            return self

        def invoke(self, mensajes):
            self.vez += 1
            if self.vez == 1:
                raise RuntimeError("Error code: 400 - {'error': {'code': 'tool_use_failed'}}")
            if self.vez == 2:
                assert "por partes" in mensajes[-1].content
                return AIMessage("", tool_calls=[{"name": "escribir_artefacto", "args": {"nombre": "plan.md", "contenido": "# Plan\nparte 1"}, "id": "a"}])
            if self.vez == 3:
                return AIMessage("", tool_calls=[{"name": "escribir_artefacto", "args": {"nombre": "plan.md", "contenido": "parte 2", "agregar": True}, "id": "b"}])
            return AIMessage("Listo.")

    ctx = Contexto(repo, tmp_path / "salida" / "caso", construir_indice(repo))
    ctx.salida.mkdir(parents=True, exist_ok=True)
    ejecutar_agente(ModeloQueSeEquivoca(), "arquitecto", "plan.md", "plan-tecnico", "Haga el plan", ctx)
    assert (ctx.salida / "plan.md").read_text(encoding="utf-8") == "# Plan\nparte 1\n\nparte 2\n"
