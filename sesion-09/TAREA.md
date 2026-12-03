# Sesión 9 · Paso a paso

Los comandos sirven en PowerShell y en Git Bash, salvo donde se indica. `<curso>` es la carpeta del curso y `<demo-clase>` la ruta de su `demo-clase` (por ejemplo `../demo-clase` o `~/Downloads/demo-clase`).

## Paso 0 · El cerebro 6.1 por pull request · 10 min

En la carpeta del curso:

```bash
git switch main
git pull
python proyectos/nivelar_clase.py <demo-clase> --sesion 9
```

`nivelar` **no toca `main`**: deja el cerebro 6.1 en la rama `documentacion/simulador-credito-consumo-cerebro-v6-1`. Si no terminó la sesión 8, esa rama trae también la versión 6.

En `demo-clase`:

```bash
cd <demo-clase>
git branch --show-current        # documentacion/simulador-credito-consumo-cerebro-v6-1
python -m pytest -q              # en verde
git push -u origin documentacion/simulador-credito-consumo-cerebro-v6-1
```

En GitHub: **Compare & pull request** → título `Actualiza el cerebro del equipo a la versión 6.1 (politicas.metricas)` → espere la CI en verde → **Merge pull request**. Si quedó abierto el pull request del cerebro v6 de la sesión 8, ciérrelo: el 6.1 lo incluye.

```bash
git switch main
git pull
git config core.hooksPath .githooks      # los hooks de git (si no lo hizo en la sesión 8)
python herramientas/verificar_equipo.py  # todo OK, con las tres líneas de "sesión 9"
```

> Desde ahora los hooks del agente **escriben la bitácora** del caso (`docs/sdlc/<caso>/bitacora.jsonl`): cada sesión, cada bloqueo, cada prueba en rojo o en verde. Nadie la edita a mano. Al final de la clase la usamos.

## Paso 1 · La entrega se frena: nadie se salta una aprobación · 20 min

El ciclo se cierra con un número `CAMB-####`, que se pide sobre un pull request **ya fusionado**, con los artefactos aprobados (`ciclo.requisitos_entrega`: `intent.md`, `spec.md`, `plan.md`, `revision.md`, `seguridad.md`) y **sin hallazgos bloqueantes abiertos**. Hoy lo pedimos… y vemos por qué todavía no se puede. Busque en GitHub el **número** de su pull request de seguridad de la sesión 7 (por ejemplo `#1`).

```bash
git switch -c documentacion/simulador-credito-consumo-entrega
claude
```

```text
/entrega simulador-credito-consumo <número del pull request de seguridad>
```

En Copilot: `/entrega simulador-credito-consumo <número>` en el chat.

1. Responde **qué falta**: como mínimo `revision.md`, porque nadie ha revisado el caso completo. Si además dice que `spec.md` tiene dos `Estado` distintos, vale el del encabezado: borre la otra línea.
2. **Pida la revisión** (salga con `/exit`):

```bash
claude --agent revisor
```

```text
/revisar simulador-credito-consumo
```

3. Lea `docs/sdlc/simulador-credito-consumo/revision.md`. Lo más probable es que encuentre **bloqueantes**, por ejemplo:
   - el adaptador de `svc-clientes` del compañero está en `main` y el plan no lo incluye;
   - el secreto de la sesión 7 sigue en la historia de git y falta **confirmar la rotación** con la persona dueña del servicio.

   **No apruebe `revision.md` con un bloqueante abierto** (`politicas.revision`). Usted es el dueño del código: deje escrita su **decisión** al final de `revision.md`, en una sección `## Decisiones del dueño`, por ejemplo:
   - `H-01: el caso no consulta svc-clientes; el agente desarrollador quita el adaptador en correccion/simulador-credito-consumo-sin-svc-clientes.`
   - `H-02: pido a la persona dueña de svc-clientes que rote SVC_CLIENTES_TOKEN y lo confirme en el pull request.`

```bash
git add docs/sdlc
git commit -m "Revisión del simulador de crédito con las decisiones del dueño sobre los bloqueantes"
```

> **Lo que acaba de pasar:** la herramienta `crear_solicitud_cambio` no da número sin los artefactos aprobados, y el revisor no deja aprobar con bloqueantes. El agente no puede rotar un secreto ni comprobarlo: lo firma una persona. Así se ve un ciclo que protege a producción. El `CAMB` sale en casa, cuando los bloqueantes estén cerrados.

Si su revisión sale **sin bloqueantes**: apruébela (`Estado`, `Aprobado por`, `Aprobado el`), haga commit y vuelva a correr `/entrega`. Recibirá `CAMB-1001`, el asistente escribe `entrega.md` con el plan de **reversa** (léalo: ¿es real?) y le hace **tres preguntas de 1 a 5** que van a las métricas del equipo.

## Paso 2 · Su propio agente SDLC en LangGraph · 45 min

Hasta ahora el ciclo lo corrían Claude Code y Copilot. Ahora lo construye usted, en unas 300 líneas de Python que se leen en clase:

| Concepto | Dónde se ve | Qué mirar |
|---|---|---|
| **Multiagente** | `agente_sdlc/grafo.py` | El `supervisor` decide qué rol trabaja: analista (intent, spec), arquitecto (plan), revisor (revisión) |
| **Agente con tools** | `agente_sdlc/agentes.py` | El ciclo: el modelo pide una tool, el código la ejecuta, le devuelve el resultado, y otra vez |
| **Tools con permisos en el código** | `agente_sdlc/herramientas.py` | `escribir_artefacto` solo deja escribir el archivo del rol: no depende del prompt |
| **Skills** | `cargar_skill` | Lee las **mismas** `SKILL.md` de su `demo-clase` (`/intencion`, `/spec`, `/plan-tecnico`, `/revisar`) solo cuando se necesitan |
| **Persona en el loop** | `revision_humana` en `grafo.py` | `interrupt()` detiene el grafo; usted aprueba o pide cambios; el código sella `Aprobado por` y `Aprobado el` |
| **Normas** | `agente_sdlc/rag.py` · `consultar_normas` | Busca en `banco.yaml`, `AGENTS.md`, las reglas y los artefactos: el agente cita la norma en vez de inventarla (el RAG se ve a fondo en el paso 3) |

### 2.1 Preparar (una vez)

Los agentes de hoy usan `langgraph` y `langchain-groq`, que no están en `convenciones.dependencias_aprobadas`. Por eso van en un **entorno aparte**, `sesion-09/.venv`, y no se mezclan con el del curso ni con su `demo-clase`: si algo se rompe, se borra la carpeta y listo.

```bash
cd <curso>/sesion-09
python -m venv .venv
.venv\Scripts\Activate.ps1          # PowerShell · Git Bash: source .venv/Scripts/activate · macOS/Linux: source .venv/bin/activate
python -m pip install -r agente-sdlc/requirements.txt
cd agente-sdlc
cp .env.example .env                 # PowerShell: copy .env.example .env
```

Si PowerShell no deja activar (*running scripts is disabled*): `Set-ExecutionPolicy -Scope Process Bypass` y otra vez `.venv\Scripts\Activate.ps1`. El prompt debe empezar con `(.venv)`. **Cada terminal nueva:** active otra vez el entorno antes de `python -m agente_sdlc` o `python -m mentor`.

Abra `.env` en VS Code y pegue **una** llave:

- **Groq (gratis):** su llave de console.groq.com en `GROQ_API_KEY=`.
- **OpenAI:** si no pudo crear la cuenta de Groq, la docente comparte una llave de OpenAI para la clase: péguela en `OPENAI_API_KEY=` y deje `GROQ_API_KEY=` vacío. Es una llave compartida: no la copie en otro lugar, no la suba a git y no la use fuera de la clase; se revoca al terminar.

 El archivo `.env` está en `.gitignore`: la llave nunca se sube (es lo mismo que corregimos en la sesión 7). Si no tiene llave: [console.groq.com](https://console.groq.com) → *API Keys* → *Create API Key*.

```bash
python -m agente_sdlc.probar_groq
```

Debe decir qué proveedor usa (`groq` u `openai`), responder y decir `El modelo pidió la tool: sumar … → OK`. Con OpenAI no hay esperas por cuota: el ciclo va mucho más rápido. La **excepción documentada** está en `requirements.txt`: así se pide una dependencia nueva en un equipo, y por eso vive en un entorno aparte.

### 2.2 Correr el ciclo con usted en el loop

```bash
python -m agente_sdlc --repo <demo-clase> --caso consulta-cupo --persona "Su nombre" "Los asesores necesitan ver el cupo disponible de la tarjeta de crédito de un cliente antes de ofrecerle un crédito de consumo"
```

En cada etapa el grafo se detiene y le muestra el artefacto:

1. En **`intent.md`** pida un cambio a propósito, para ver el loop: `cambios: cite la tasa máxima y el endeudamiento máximo del crédito de consumo con su fuente`.
2. Lea la segunda versión: ¿citó `[banco.yaml#productos...]`? Si está bien: `aprobar`.
3. Siga con `spec.md`, `plan.md` y `revision.md`: apruebe o pida cambios.

Los artefactos quedan en `agente-sdlc/salida/consulta-cupo/`, con su `bitacora.jsonl` (los turnos de cada agente, las correcciones y las aprobaciones). Ábrala: es el mismo formato del cerebro 6.1.

> **Va despacio a propósito.** El plan gratuito de Groq da **8.000 tokens por minuto** por modelo. El agente estima cuánto va a gastar cada llamada y, si no cabe, **espera** y lo dice: `(cuota de Groq: … espero 40 s)`. Es *rate limiting* del lado del cliente: mejor esperar que estrellarse contra un error 429. También recorta lo que el modelo ya leyó, porque la memoria cuesta tokens. Si quiere más ritmo, `GROQ_MODELO=openai/gpt-oss-120b` en `.env` tiene su propia cuota.

### 2.3 Cambiar una cosa (elija una)

- **Otro modelo:** `GROQ_MODELO=openai/gpt-oss-120b` en `.env`. ¿Cita mejor las normas? ¿Cuántas vueltas necesitó?
- **Un permiso:** en `agentes.py` deje que el revisor escriba `plan.md` y pídale en el loop que lo corrija. ¿Qué pasa? Vuelva a dejarlo como estaba: por eso el permiso vive en el código.
- **Una etapa más:** agregue a `ETAPAS` `("seguridad.md", "revisor", "seguridad")` y `"seguridad"` a `SKILLS_PERMITIDAS` en `herramientas.py`.

## Paso 3 · El mentor: un agente sobre lo que el equipo ya sabe · 30 min

*¿Cómo usamos el conocimiento que ya tenemos en SharePoint?* Es la misma pregunta de una persona que llega al equipo: ¿cómo pido accesos?, ¿qué servicio tiene el cupo?, ¿cuándo se despliega? El mentor responde **con la wiki del equipo, citando la página**, y dice «no lo encontré» en vez de inventar. Aquí SharePoint se emula con una **wiki de GitHub**: la carpeta [`wiki/`](wiki/) (datos sintéticos), que el mentor también puede clonar de `<repo>.wiki.git`.

| Concepto | Dónde se ve |
|---|---|
| **De dónde sale el conocimiento** (wiki, carpeta o SharePoint) | `mentor/fuentes.py`: solo esta pieza cambia; `cargar_sharepoint` cuenta el camino con Microsoft Graph |
| **RAG**: fragmentar, indexar, recuperar k, responder citando | `mentor/rag.py` y la tool `buscar_conocimiento` |
| **Agente ReAct**: razona, usa una tool, mira y responde | `mentor/grafo.py`: `ToolNode` y `tools_condition` |
| **Memoria** de la conversación, con límite | el checkpointer y `TURNOS_EN_CONTEXTO` |
| **Persona en el loop** | `proponer_faq`: una pregunta frecuente nueva solo se guarda si usted la aprueba |

### 3.1 Conversar con el mentor

**Atajo (Windows):** `powershell -ExecutionPolicy Bypass -File .\mentor-wiki\mentor.ps1` crea el entorno, instala, le pide la llave, la prueba y abre el chat. Con `-Evaluar` corre la evaluación. En macOS o Git Bash: `bash mentor-wiki/mentor.sh`.

```bash
cd <curso>/sesion-09/mentor-wiki      # con el mismo entorno (.venv) activo
python -m mentor --wiki https://github.com/darkanita/ia-para-desarrolladores.wiki.git
```

Esa es la **wiki del curso en GitHub** (pestaña *Wiki* del repositorio): el mentor la clona como cualquier repositorio git. Si no hay red, usa la copia de la carpeta [`wiki/`](wiki/). Ábrala en el navegador mientras pregunta: las citas del mentor son esas páginas.

Usa el mismo entorno y la misma llave del agente SDLC (lee `../agente-sdlc/.env`). Pregúntele, por ejemplo:
- `Llegué hoy, ¿qué hago primero?`
- `¿Qué servicio tiene el cupo disponible de una tarjeta? ¿Tengo que crear uno nuevo?`
- `¿Puedo desplegar el 20 de diciembre?`
- `¿Cuántos días de vacaciones tengo?` → no está en la wiki: debe decirlo. Respóndale `Son 15 días hábiles, regístrelo como pregunta frecuente` y apruebe o descarte la propuesta.

¿Citó la página? ¿Inventó algo? Con `python -m mentor --repo <demo-clase>` también responde con `banco.yaml` y `AGENTS.md`.

### 3.2 Evaluarlo: un RAG se mide, no se adivina

En `evaluacion/preguntas.json` hay **21 preguntas de oro**: 17 con la página y el dato que las responde, y 4 que **no** tienen respuesta en la wiki.

```bash
python -m evaluacion.evaluar
```

| Métrica | Qué mide | Necesita modelo |
|---|---|---|
| **acierto@k** | ¿Llegó un fragmento de la página esperada entre los k primeros? | No |
| **contexto suficiente@k** | ¿Los k fragmentos traen el dato que responde? | No |
| **correcta** | ¿La respuesta contiene el dato esperado? | Sí (`--juez`) |
| **fiel** | Un modelo juez: ¿cada afirmación sale del contexto? | Sí (`--juez`) |
| **se abstiene** | En las 4 sin respuesta, ¿dice «no lo encontré»? | Sí (`--juez`) |

1. ¿Qué pregunta falla con k = 3? Mire las palabras de la pregunta y las de la página. (Pista: *desplegar* y *despliegue* no son la misma palabra para BM25.)
2. Quite el título de la página de cada fragmento: `--sin-titulo`. ¿Qué pasa con k = 1? ¿Por qué?
3. Cambie el tamaño: `--tamano 300`. ¿Más pequeño es mejor?
4. Mire el puntaje del mejor fragmento en las preguntas sin respuesta: ¿se puede poner un umbral para que el mentor no conteste? ¿O la abstención tiene que decidirla el modelo?
5. Con el juez sobre 6 preguntas con respuesta y las 4 sin respuesta (unas 20 solicitudes que respetan la cuota de Groq: de 3 a 5 minutos): `python -m evaluacion.evaluar --juez --n 6`. Las 21, en casa: `--juez`.
6. Agregue a la wiki una página de su equipo y una pregunta de oro sobre ella, y vuelva a evaluar.

> Lo mismo que el curso hizo con el código: una prueba por regla. Aquí, una pregunta de oro por cosa que el mentor debe saber… y por cosa que debe reconocer que no sabe.

## Paso 4 · ¿El AI SDLC nos está ayudando? · 15 min

Un líder le pregunta: *¿la IA mejoró el desarrollo de historias, features y bugs?* En `demo-clase`:

```bash
cd <demo-clase>
python herramientas/metricas_sdlc.py --transcripciones --laboratorio
```

Abra `metricas/tablero.html` (en Windows: `start metricas/tablero.html`). Mire en orden:

1. **Lo que podemos afirmar hoy:** con un caso, «no concluyente». Es la respuesta honesta.
2. **Flujo de cada caso y sus tiempos entre hitos:** ¿qué hitos dicen «no disponible»?
3. **Control y uso de la IA:** lo que anotó la **bitácora** hoy (sus sesiones, bloqueos, pruebas) y lo que se reconstruye de las transcripciones de su computador (marcado como menos confiable).
4. **Qué falta para medir bien:** la lista de mejoras de su equipo.
5. **Laboratorio** (sintético): así se vería con línea base. ¿Por qué dice «no concluyente» para un tipo de trabajo?

`--transcripciones` lee las conversaciones de Claude Code y Copilot **solo en su computador** y guarda conteos (sesiones, modelos, agentes, herramientas, costo, bloqueos): nunca prompts ni código. Las métricas son del equipo, nunca por persona (`politicas.metricas`).

Preguntas para llevar a su equipo:
- Si mañana le preguntan si la IA los hizo más rápidos, ¿con qué dato responde? ¿Y si le preguntan si la calidad bajó?
- ¿Cuánto tardaba su equipo en una historia o un bug antes de la IA? ¿Dónde está ese dato y cómo se midió?
- Si el agente escribe el código en 10 minutos y usted lo revisa en 2 horas, ¿mejoró el desarrollo?

---

## En casa: el cierre en `mi-reto`

1. **Cerebro 6.1:** `python <curso>/proyectos/actualizar_repositorio.py <mi-reto>` en una rama `documentacion/<caso>-cerebro-v6-1`, pull request y merge.
2. **Cierre los bloqueantes de `demo-clase` y entregue:**
   - `claude --agent desarrollador` en una rama `correccion/simulador-credito-consumo-<descripcion>` para lo que decidió (por ejemplo, quitar el adaptador de `svc-clientes`), con su pull request.
   - En el pull request, la confirmación de la rotación del secreto por la persona dueña del servicio (en el curso, usted en ese rol).
   - Segunda ronda de `/revisar` → sin bloqueantes → aprobar `revision.md` → `/entrega` → `CAMB-1001` → `entrega.md` → pull request `Entrega del simulador de crédito con la solicitud CAMB-1001`.
   - Haga lo mismo con su caso en `mi-reto`.
3. **Su agente sobre su reto:** `python -m agente_sdlc --repo <mi-reto> --caso <un caso nuevo> "<una necesidad de su equipo>"`, con usted en el loop.
4. **Su wiki y su mentor:** active la wiki de `mi-reto` en GitHub, suba tres o cuatro páginas sintéticas de su equipo (cómo hacerlo, en [`mentor-wiki/README.md`](mentor-wiki/README.md)), corra `python -m mentor --wiki https://github.com/<usted>/mi-reto.wiki.git` y agregue cinco preguntas de oro propias, dos de ellas sin respuesta.
5. **Su tablero:** `python herramientas/metricas_sdlc.py --transcripciones` en `mi-reto`.

### Entregable final del curso
En el `README.md` de `mi-reto`, una sección **Cierre** con:
- El enlace a su pull request de entrega y el número `CAMB-####` (de `demo-clase` o de su caso en `mi-reto`).
- El resultado de `evaluacion.evaluar --juez` con sus preguntas de oro: ¿confiaría en su mentor para una persona nueva?
- Una captura de su tablero y **tres cosas de «Qué falta para medir bien»** que cambiaría en su equipo.
- **Su línea base:** cuánto tardaba su equipo antes de la IA en una historia y en un bug (o cómo la va a construir desde hoy).
- Una frase para su líder, con número, tamaño de la muestra y límite: *«En N casos …, con la misma tasa de defectos …; todavía no es concluyente en …»*.
