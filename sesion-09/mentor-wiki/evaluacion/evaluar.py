"""Evalúa el mentor: un RAG se mide, no se adivina.

1. Recuperación (sin modelo, determinista):
   - acierto@k: ¿llegó un fragmento de la página esperada entre los k primeros?
   - contexto suficiente@k: ¿los k fragmentos traen el dato que responde?
   - puntaje del mejor fragmento en las preguntas SIN respuesta: ¿se distinguen de las que sí la tienen?
2. Respuestas (con Groq, --juez):
   - correcta: contiene el dato esperado;
   - se abstiene: en las preguntas sin respuesta dice "No lo encontré" en vez de inventar;
   - fiel: un modelo juez decide si cada afirmación sale del contexto recuperado.

    python -m evaluacion.evaluar                       # recuperación con k = 1, 3, 5
    python -m evaluacion.evaluar --tamano 300          # otro tamaño de fragmento
    python -m evaluacion.evaluar --sin-titulo          # sin el título de la página en cada fragmento
    python -m evaluacion.evaluar --juez                # además respuestas, abstención y juez (Groq)
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

from mentor.config import AQUI, RESPUESTA_MAXIMA
from mentor.cuota import CUOTA, estimar_tokens
from mentor.fuentes import cargar_normas, cargar_wiki
from mentor.grafo import INSTRUCCIONES
from mentor.rag import Indice, fragmentar

PREGUNTAS = Path(__file__).resolve().parent / "preguntas.json"
NO_ENCONTRE = "no lo encontr"


def cargar_preguntas() -> list[dict]:
    return json.loads(PREGUNTAS.read_text(encoding="utf-8"))


def recuperacion(indice: Indice, preguntas: list[dict], k: int) -> tuple[float, float, list[str]]:
    """(acierto@k, contexto suficiente@k, preguntas sin el dato) sobre las preguntas que tienen respuesta."""
    con = [p for p in preguntas if not p.get("sin_respuesta")]
    aciertos = suficientes = 0
    fallos = []
    for p in con:
        recuperados = indice.buscar(p["pregunta"], k)
        fuentes = [f.fuente for f, _ in recuperados]
        texto = " ".join(f.texto for f, _ in recuperados).lower()
        aciertos += any(f.startswith(e) for f in fuentes for e in p["fuente"])
        ok = all(d.lower() in texto for d in p["respuesta"])
        suficientes += ok
        if not ok:
            fallos.append(f"{p['id']} {p['pregunta']} → {fuentes[:2] or 'nada'}")
    return round(aciertos / len(con), 2), round(suficientes / len(con), 2), fallos


def mejor_puntaje(indice: Indice, preguntas: list[dict], sin_respuesta: bool) -> float:
    grupo = [p for p in preguntas if bool(p.get("sin_respuesta")) == sin_respuesta]
    return round(statistics.median([(indice.buscar(p["pregunta"], 1) or [(None, 0.0)])[0][1] for p in grupo]), 2)


def responder_y_juzgar(llm, indice: Indice, preguntas: list[dict], k: int) -> list[dict]:
    filas = []
    for p in preguntas:
        contexto = "\n\n".join(f"[{f.fuente}]\n{f.texto}" for f, _ in indice.buscar(p["pregunta"], k))[:1800] or "(nada)"
        CUOTA.esperar(estimar_tokens([INSTRUCCIONES, contexto], RESPUESTA_MAXIMA))
        respuesta = llm.invoke(f"{INSTRUCCIONES}\n\nContexto recuperado:\n{contexto}\n\nPregunta: {p['pregunta']}").content
        abstiene = NO_ENCONTRE in respuesta.lower()
        fila = {"id": p["id"], "respuesta": respuesta[:160], "sin_respuesta": bool(p.get("sin_respuesta"))}
        if fila["sin_respuesta"]:
            fila["ok"] = abstiene
        else:
            fila["ok"] = all(d.lower() in respuesta.lower() for d in p["respuesta"])
            CUOTA.esperar(estimar_tokens([contexto, respuesta], RESPUESTA_MAXIMA))
            veredicto = llm.invoke("Usted es un juez. Responda solo SI o NO: ¿cada afirmación de la RESPUESTA está "
                                   f"respaldada por el CONTEXTO?\n\nCONTEXTO:\n{contexto}\n\nRESPUESTA:\n{respuesta}").content
            fila["fiel"] = veredicto.strip().upper().startswith(("SI", "SÍ"))
        filas.append(fila)
    return filas


def main(argv: list[str]) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description="Evaluación del mentor (RAG sobre la wiki)")
    p.add_argument("--wiki", default=str(AQUI.parent / "wiki"))
    p.add_argument("--repo", type=Path, help="suma banco.yaml y AGENTS.md, como el mentor")
    p.add_argument("--tamano", type=int, default=800)
    p.add_argument("--sin-titulo", action="store_true", help="fragmentos sin el título de su página")
    p.add_argument("--juez", action="store_true")
    p.add_argument("--k", type=int, default=3, help="k para las respuestas con --juez")
    p.add_argument("--n", type=int, default=0, help="con --juez, solo las primeras n con respuesta y todas las sin respuesta (0 = todas)")
    a = p.parse_args(argv)
    preguntas = cargar_preguntas()
    documentos = cargar_wiki(a.wiki) + (cargar_normas(a.repo.resolve()) if a.repo else [])
    indice = Indice(fragmentar(documentos, a.tamano, con_titulo=not a.sin_titulo))
    con = sum(not q.get("sin_respuesta") for q in preguntas)
    print(f"Conjunto de oro: {con} con respuesta + {len(preguntas) - con} sin respuesta · "
          f"{len(indice.fragmentos)} fragmentos de {a.tamano} caracteres{' sin título' if a.sin_titulo else ''}\n")
    print("Recuperación     acierto@k   contexto suficiente@k")
    fallos_3: list[str] = []
    for k in (1, 3, 5):
        ac, su, fallos = recuperacion(indice, preguntas, k)
        print(f"  k = {k}            {ac:>4.0%}          {su:>4.0%}")
        if k == 3:
            fallos_3 = fallos
    for f in fallos_3:
        print(f"  con k = 3 no llegó el dato: {f}")
    print(f"\nPuntaje BM25 del mejor fragmento (mediana): con respuesta {mejor_puntaje(indice, preguntas, False)} · "
          f"sin respuesta {mejor_puntaje(indice, preguntas, True)}")
    if a.juez:
        from mentor.config import modelo_groq
        elegidas = preguntas
        if a.n:
            elegidas = [q for q in preguntas if not q.get("sin_respuesta")][:a.n] + [q for q in preguntas if q.get("sin_respuesta")]
        print(f"\nJuez sobre {len(elegidas)} preguntas (unas {2 * len(elegidas)} solicitudes; respeta la cuota de Groq)…")
        filas = responder_y_juzgar(modelo_groq(), indice, elegidas, a.k)
        con_r = [f for f in filas if not f["sin_respuesta"]]
        sin_r = [f for f in filas if f["sin_respuesta"]]
        print(f"\nRespuestas (k={a.k}): correctas {sum(f['ok'] for f in con_r) / len(con_r):.0%} · "
              f"fieles {sum(f['fiel'] for f in con_r) / len(con_r):.0%} · "
              f"se abstiene cuando no sabe {sum(f['ok'] for f in sin_r) / len(sin_r):.0%}")
        for f in filas:
            if not f["ok"] or not f.get("fiel", True):
                print(f"  {f['id']}: {f['respuesta']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
