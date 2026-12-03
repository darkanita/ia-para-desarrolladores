"""Crea el repositorio de la clase: el mismo caso de la docente, para seguirla paso a paso.

Todos quedan con el mismo código, la misma historia de git y el mismo punto de partida de la demo:
el simulador de crédito de consumo de la docente (caso `simulador-credito-consumo`), con el agente del
equipo en la versión del curso, y lo que deja "un compañero" antes de la demo de la sesión.

Uso (desde la carpeta del curso, con el entorno activo):
    python proyectos/nivelar_clase.py ../demo-clase --sesion 6     # crea demo-clase
    python proyectos/nivelar_clase.py ../demo-clase --sesion 7     # lo pone al día y agrega lo de la sesión 7
    python proyectos/nivelar_clase.py ../demo-clase --sesion 8     # la versión 6 del cerebro, en una rama
    python proyectos/nivelar_clase.py ../demo-clase --sesion 9     # la versión 6.1 (medición del ciclo), en una rama

Si demo-clase ya existe (lo creó en la sesión 6), --sesion 7 no lo borra: pasa a main, trae lo que haya
fusionado en GitHub, actualiza el agente del equipo a la versión nueva y agrega el commit del compañero
de la sesión 7. Su trabajo de la sesión 6 (ramas, pruebas, matriz) se queda.

--sesion 8 no toca main: crea la rama documentacion/simulador-credito-consumo-cerebro-v6 con el agente
del equipo en la versión 6 (el cambio del cerebro también entra por pull request) y, encima, la rama del
compañero con la guía para los asesores y un commit que no cumple las convenciones ("update docs").

--sesion 9 tampoco toca main: crea la rama documentacion/simulador-credito-consumo-cerebro-v6-1 con el
cerebro 6.1 (bitácora del caso, hooks que la escriben y el tablero de métricas del AI SDLC).

Después:
    cd ../demo-clase
    python -m pytest -q
    claude
Su reto (mi-reto) no se toca: en clase trabaja aquí, siguiendo a la docente; en casa repite en su reto.
"""
from __future__ import annotations

import argparse
import shutil
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CASO = AQUI / "simulador-clase"
DOCENTE = ["-c", "user.name=Docente del curso", "-c", "user.email=docente@curso.example", "-c", "core.hooksPath=/dev/null"]
COMPANERO = ["-c", "user.name=Compañero del equipo", "-c", "user.email=companero@equipo.example", "-c", "core.hooksPath=/dev/null"]

# Sesión 6: el compañero cambia la pantalla del asesor ("lo que pidieron las oficinas").
APP = "src/simulador_credito/app/interfaz_asesor.py"
CAMBIOS_S6 = [
    ('sin_otras_cuotas = st.checkbox("El cliente no tiene otras cuotas (0 COP)", key="confirmo_otras_cero")',
     '# Las oficinas piden la casilla marcada: la mayoría de clientes no tiene otras cuotas.\n'
     '    sin_otras_cuotas = st.checkbox("El cliente no tiene otras cuotas (0 COP)", value=True, key="confirmo_otras_cero")'),
    ("            else:\n                st.error(resultado.motivo.mensaje)\n",
     "            else:\n                st.error(resultado.motivo.mensaje)\n"
     "                if resultado.endeudamiento is not None:\n"
     "                    # Para que el asesor pueda ofrecer otro plazo o monto sin volver a simular.\n"
     "                    referencia = calcular_cuota_mensual(datos.monto, datos.plazo_meses, datos.tasa_ea)\n"
     '                    st.markdown(f"**Referencia de cuota:** {formatear_pesos(referencia)} COP")\n'),
    ('                st.markdown(f"**Plazo:** {resultado.plazo_meses} meses")\n', ""),
    ("from simulador_credito.casos_uso.simular_credito import simular_credito\n",
     "from simulador_credito.casos_uso.simular_credito import simular_credito\n"
     "from simulador_credito.dominio.calculos import calcular_cuota_mensual\n"),
]


# Sesión 7: el compañero prellena los ingresos desde svc-clientes con un adaptador inseguro.
# Pasa todas las pruebas; el agente de seguridad debe encontrar cinco problemas (ver la TAREA de la sesión 7).
TOKEN = "tok_sint_" + "9f8e7d6c5b4a3928"  # sintético; partido para que este archivo no se marque a sí mismo
ENV_S7 = f"""# Configuración local del adaptador de svc-clientes
SVC_CLIENTES_URL=https://svc-clientes.interno.example/v1
SVC_CLIENTES_TOKEN={TOKEN}
"""
ADAPTADOR_S7 = f'''"""Adaptador de svc-clientes: trae los ingresos declarados del cliente para prellenar la simulación."""
import logging
import os
import ssl
import urllib.request

log = logging.getLogger("simulador_credito")

URL_BASE = os.environ.get("SVC_CLIENTES_URL", "https://svc-clientes.interno.example/v1")
# Por si alguien no tiene el .env: el token de pruebas que nos dieron
TOKEN_POR_DEFECTO = "{TOKEN}"


def parsear_respuesta(texto: str) -> dict:
    """Convierte la respuesta del servicio en un diccionario."""
    return eval(texto)


def obtener_perfil(id_cliente: str) -> dict:
    """Consulta GET /v1/clientes/{{id_cliente}} y devuelve el perfil financiero declarado."""
    token = os.environ.get("SVC_CLIENTES_TOKEN", TOKEN_POR_DEFECTO)
    solicitud = urllib.request.Request(f"{{URL_BASE}}/clientes/{{id_cliente}}",
                                       headers={{"Authorization": f"Bearer {{token}}"}})
    contexto = ssl._create_unverified_context()  # el certificado interno da error en local
    with urllib.request.urlopen(solicitud, context=contexto, timeout=5) as respuesta:
        perfil = parsear_respuesta(respuesta.read().decode("utf-8"))
    log.info("Perfil de %s: ingresos %s, otras cuotas %s", perfil.get("nombre"),
             perfil.get("ingresos_mensuales"), perfil.get("otras_cuotas_mensuales"))
    return perfil
'''
PRUEBA_S7 = '''"""Pruebas del adaptador de svc-clientes (sin red: solo el parseo de la respuesta)."""
from simulador_credito.adaptadores.clientes_http import parsear_respuesta


def test_parsear_respuesta_de_svc_clientes():
    """Regla: catálogo svc-clientes · la respuesta trae ingresos y otras cuotas declarados."""
    texto = '{"id_cliente": "CLI-SIN-0001", "nombre": "Cliente Sintético Uno", "segmento": "personas", ' \\
            '"ingresos_mensuales": "4000000", "otras_cuotas_mensuales": "500000"}'
    perfil = parsear_respuesta(texto)
    assert perfil["ingresos_mensuales"] == "4000000"
    assert perfil["otras_cuotas_mensuales"] == "500000"
'''
ARCHIVOS_S7 = {
    ".env": ENV_S7,
    "src/simulador_credito/adaptadores/clientes_http.py": ADAPTADOR_S7,
    "tests/test_clientes_http.py": PRUEBA_S7,
}


def git(repo: Path, *args: str, quien: list[str] | None = None) -> str:
    r = subprocess.run(["git", *(quien or []), *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} falló:\n{r.stderr}")
    return r.stdout.strip()


def copiar(origen: Path, destino: Path) -> None:
    if origen.is_dir():
        shutil.copytree(origen, destino, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"), dirs_exist_ok=True)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)


def preparar_sesion_6(repo: Path) -> None:
    app = repo / APP
    texto = app.read_text(encoding="utf-8")
    for viejo, nuevo in CAMBIOS_S6:
        if viejo not in texto:
            sys.exit("La pantalla del asesor no es la esperada; avísele a la docente.")
        texto = texto.replace(viejo, nuevo, 1)
    app.write_text(texto, encoding="utf-8")
    git(repo, "add", APP)
    git(repo, "commit", "-q", "-m", "Pantalla del asesor con lo que pidieron las oficinas", quien=COMPANERO)


def preparar_sesion_7(repo: Path) -> None:
    if (repo / "src/simulador_credito/adaptadores/clientes_http.py").exists():
        print("   El commit del compañero de la sesión 7 ya estaba: no lo repito.")
        return
    for ruta, contenido in ARCHIVOS_S7.items():
        destino = repo / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")
    git(repo, "add", "-f", ".env")
    git(repo, "add", *[r for r in ARCHIVOS_S7 if r != ".env"])
    git(repo, "commit", "-q", "-m", "Prellenar los ingresos del cliente desde svc-clientes", quien=COMPANERO)


RAMA_V6 = "documentacion/simulador-credito-consumo-cerebro-v6"
RAMA_GUIA = "documentacion/simulador-credito-consumo-guia-asesor"
RAMA_V61 = "documentacion/simulador-credito-consumo-cerebro-v6-1"
GUIA = """# Guía rápida del simulador para asesores

1. Escriba el monto (entre 1.000.000 y 100.000.000), el plazo en meses (de 6 a 72) y la tasa E.A. vigente.
2. Escriba los ingresos mensuales del cliente y sus otras cuotas. Si no tiene otras cuotas, marque la casilla.
3. Oprima **Simular**. Verá la cuota mensual, el total a pagar, el costo total y el endeudamiento.
4. Si el endeudamiento supera el máximo, la simulación se rechaza: explíquele al cliente el motivo que aparece.

La simulación es informativa: no es una aprobación del crédito.
"""


def seguridad_corregida(repo: Path) -> bool | None:
    """None si no hay adaptador de la sesión 7; False si sigue inseguro; True si ya se corrigió."""
    adaptador = repo / "src/simulador_credito/adaptadores/clientes_http.py"
    if not adaptador.exists():
        return None
    texto = adaptador.read_text(encoding="utf-8", errors="replace")
    return not ("TOKEN_POR_DEFECTO" in texto or "eval(" in texto or (repo / ".env").exists())


def existe_rama(repo: Path, rama: str) -> bool:
    return bool(git(repo, "branch", "--list", rama))


def preparar_sesion_8(repo: Path) -> None:
    """La rama del compañero: una guía para los asesores con un commit que no cumple las convenciones."""
    if existe_rama(repo, RAMA_GUIA):
        print(f"   La rama del compañero ({RAMA_GUIA}) ya estaba: no la repito.")
        return
    base = git(repo, "branch", "--show-current")
    git(repo, "switch", "-q", "-c", RAMA_GUIA)
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs/guia-asesor.md").write_text(GUIA, encoding="utf-8")
    git(repo, "add", "docs/guia-asesor.md")
    git(repo, "commit", "-q", "-m", "update docs", quien=COMPANERO)
    git(repo, "switch", "-q", base)


def actualizar_existente(destino: Path, sesion: int) -> int:
    """Pone al día un demo-clase que ya existe, sin perder el trabajo de la sesión anterior."""
    if not (destino / ".git").is_dir() or not (destino / "src/simulador_credito").is_dir():
        print(f"{destino} existe pero no es un demo-clase (no tiene .git o src/simulador_credito).")
        return 2
    if git(destino, "status", "--porcelain"):
        print("demo-clase tiene cambios sin guardar. Apártelos sin perderlos (git stash -u; los recupera "
              "después con git stash pop en la misma rama), haga commit (git add -A && git commit -m \"...\") "
              "o descártelos (git restore .), y vuelva a correr este comando.")
        print(git(destino, "status", "--short"))
        return 2
    rama = git(destino, "branch", "--show-current")
    if rama != "main":
        print(f"   Estaba en la rama {rama}: la dejo como está y paso a main.")
        git(destino, "switch", "-q", "main")
    if git(destino, "remote"):
        r = subprocess.run(["git", "pull", "-q", "--ff-only"], cwd=destino, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        print("   main al día con GitHub." if r.returncode == 0 else
              "   (No pude traer main de GitHub; sigo con lo que hay en su computador.)")

    if sesion >= 9:
        if not (destino / ".github/workflows/equipo.yml").exists():
            print("   Su main todavía no tiene el cerebro 6 de la sesión 8: no pasa nada, la rama del 6.1 lo trae completo.")
            print("   Si quedó abierto el pull request del cerebro v6, ciérrelo sin fusionar: el del 6.1 lo reemplaza.")
        if existe_rama(destino, RAMA_V61):
            print(f"   La rama {RAMA_V61} ya existe: sigo en ella.")
            git(destino, "switch", "-q", RAMA_V61)
        else:
            git(destino, "switch", "-q", "-c", RAMA_V61)
            print(f"   El cerebro 6.1 va en la rama {RAMA_V61} (main no se toca).")
    elif sesion >= 8:
        estado = seguridad_corregida(destino)
        if estado is False:
            print("   AVISO: su main todavía tiene el adaptador inseguro de la sesión 7 (token, eval o .env).")
            print("   Fusione su pull request de seguridad de la sesión 7 y vuelva a correr este comando;")
            print("   si sigue así, la CI del equipo saldrá en rojo en «Secretos» (también sirve para la clase).")
        if existe_rama(destino, RAMA_V6):
            print(f"   La rama {RAMA_V6} ya existe: sigo en ella.")
            git(destino, "switch", "-q", RAMA_V6)
        else:
            git(destino, "switch", "-q", "-c", RAMA_V6)
            print(f"   El cerebro nuevo va en la rama {RAMA_V6} (main no se toca).")

    print("== Actualizar el agente del equipo")
    r = subprocess.run([sys.executable, str(AQUI / "actualizar_repositorio.py"), str(destino)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        return 1
    nuevos = sorted(str(p.relative_to(destino)) for p in destino.rglob("*.nuevo") if ".git" not in p.parts)
    if nuevos:
        print("   Archivos que usted había cambiado; la versión nueva quedó al lado (.nuevo):")
        for n in nuevos:
            print(f"     {n}")
        print("   Para quedarse con la nueva: mv ARCHIVO.nuevo ARCHIVO, y luego git add -A && git commit -m \"Agente del equipo al día\"")
    if git(destino, "status", "--porcelain"):
        print("   Quedaron cambios sin commit: resuélvalos (arriba) y vuelva a correr este comando.")
        return 2

    if sesion == 7:
        print("== Lo que deja el compañero antes de la demo")
        preparar_sesion_7(destino)
    if sesion == 8:
        print("== Lo que deja el compañero antes de la demo")
        preparar_sesion_8(destino)

    print(f"\nRepositorio de la clase listo en {destino} (sesión {sesion}).")
    print(git(destino, "log", "--oneline", "-3"))
    print("\nSiguiente paso:")
    print(f'  cd "{destino}"')
    print("  python -m pytest -q")
    print("  python herramientas/verificar_equipo.py")
    if sesion >= 9:
        print(f"  git push -u origin {RAMA_V61}")
        print("  python herramientas/metricas_sdlc.py --laboratorio    # el tablero, en metricas/tablero.html")
    elif sesion >= 8:
        print(f"  git push -u origin {RAMA_V6}")
        print(f"  git push -u origin {RAMA_GUIA}")
    else:
        print("  git push origin main")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("destino", type=Path)
    p.add_argument("--sesion", type=int, default=6, choices=[6, 7, 8, 9])
    a = p.parse_args()
    destino = a.destino.expanduser().resolve()
    if destino.exists() and any(destino.iterdir()):
        if a.sesion >= 7:
            return actualizar_existente(destino, a.sesion)
        print(f"{destino} ya existe y no está vacío. Bórrelo o elija otra carpeta (por ejemplo ../demo-clase-2).")
        return 2

    # 1. El agente del equipo, en la versión del curso (con su historia de versiones)
    r = subprocess.run([sys.executable, str(AQUI / "crear_repositorio.py"), str(destino), "--proyecto", "plantilla-equipo"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        return 1

    # 2. El caso de la docente: artefactos aprobados y el código de la sesión 4, con la corrección de la sesión 5
    copiar(CASO / "docs", destino / "docs")
    git(destino, "add", "docs")
    git(destino, "commit", "-q", "-m", "Intención, especificación y plan del simulador de crédito (sesiones 2 a 4)", quien=DOCENTE)
    for parte in ("src", "tests", "pyproject.toml"):
        copiar(CASO / parte, destino / parte)
    git(destino, "add", "src", "tests", "pyproject.toml")
    git(destino, "commit", "-q", "-m", "Simulador de crédito: primer componente (sesión 4) y corrección del endeudamiento (RN-05, sesión 5)", quien=DOCENTE)

    # 3. Lo que deja el compañero antes de la demo de la sesión
    if a.sesion >= 6:
        preparar_sesion_6(destino)
    if a.sesion == 7:
        preparar_sesion_7(destino)
    if a.sesion >= 8:
        # Repositorio nuevo: main ya nace con el cerebro en la versión 6; solo falta la rama del compañero.
        preparar_sesion_8(destino)
        print("   Su main ya trae el cerebro en la versión más reciente: en la clase, salte los pull requests del cerebro.")

    print(f"Repositorio de la clase listo en {destino} (sesión {a.sesion}).")
    print(git(destino, "log", "--oneline", "-5"))
    print("\nSiguiente paso:")
    print(f'  cd "{destino}"')
    print("  python -m pytest -q")
    print("  claude")
    return 0


if __name__ == "__main__":
    sys.exit(main())
