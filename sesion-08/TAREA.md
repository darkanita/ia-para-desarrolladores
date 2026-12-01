# Sesión 8 · Práctica: de la corrección segura a la CI, todos a la vez

**En clase, en `demo-clase`, siguiendo a la docente.** Primero cerramos lo que quedó abierto de la sesión 7: la corrección y su pull request. Después, el cerebro del equipo (reglas, agentes, skills, hooks y herramientas) se trata como código: se versiona, se revisa y una máquina lo hace cumplir. Al terminar:

1. Su corrección de seguridad de la sesión 7 entró a `main` por un **pull request**, con `seguridad.md` aprobado.
2. El cambio del cerebro (la **versión 6**) entró a `main` por un pull request, con la **CI del equipo** en verde.
3. Vio la CI en **rojo** con el pull request de un compañero que no cumple las convenciones, y lo arregló.
4. Los **hooks de git** revisan sus commits y no lo dejan subir directo a `main`.

La **entrega** (`/entrega` y la solicitud de cambio `CAMB-####`) es en la sesión 9, el cierre del curso.

Todo en **Git Bash**, con el entorno del curso activo (`source .venv/Scripts/activate`). Abra `claude` desde esa terminal. Si usa Copilot, abra en VS Code **la carpeta `demo-clase`** (no la de arriba): si no, los hooks del equipo no encuentran sus scripts y Copilot bloquea todo.

---

## Paso 0 · Cerrar la sesión 7: la corrección y su pull request · 35 min

Usted quedó en la rama `correccion/simulador-credito-consumo-seguridad`, con `seguridad.md` sin guardar. Compruébelo:

```bash
cd ../demo-clase
git status                 # rama correccion/...; seguridad.md sin guardar (Untracked)
```

**1. Guardar la revisión de seguridad y subir `main`**

```bash
git restore .vscode/settings.json            # VS Code lo cambia solo: no va en los commits
git add docs/sdlc/simulador-credito-consumo/seguridad.md
git commit -m "Revisión de seguridad del adaptador de svc-clientes"
git push origin main                         # su main de GitHub recibe el commit del compañero
```

> Si `git push origin main` dice **rejected**, no haga `git pull`: avise a la docente (su `main` de GitHub tiene otra historia).

**2. Corregir: los cinco puntos son obligatorios**

```bash
git rm --cached .env                         # si dice "did not match any files", ya lo había hecho
printf 'SVC_CLIENTES_URL=\nSVC_CLIENTES_TOKEN=\n' > .env.example
claude --agent desarrollador
```

```text
Corrige los hallazgos de seguridad de docs/sdlc/simulador-credito-consumo/seguridad.md en src/simulador_credito/adaptadores/clientes_http.py. Esta corrección no tiene pasos en plan.md: la lista de abajo es el plan y la decidí yo, dueño del código. Son 5 puntos y los cinco son obligatorios. Para cada punto, primero una prueba en tests/test_clientes_http.py que se llame test_punto_<n>_... (sin llamar a la red) y después el cambio: 1) el token se lee solo de la variable de entorno SVC_CLIENTES_TOKEN, sin valor por defecto; si falta, error claro; 2) json.loads en vez de eval; 3) el log solo con el id del cliente, sin nombre ni montos; 4) TLS verificado: nada de _create_unverified_context; 5) id_cliente se valida antes de armar la URL con el formato CLI- + 3 letras mayúsculas + - + 4 dígitos (como CLI-SIN-0001); si no cumple, ValueError sin llamar al servicio. No toques .env ni rediseñes la integración. Al terminar, muéstrame una tabla: punto, prueba que lo cubre y línea del código que cambió.
```

En Copilot: agente **Desarrollador** y el mismo texto.

**3. Revisar al agente: lo hace usted**

```bash
/exit
python -m pytest tests/test_clientes_http.py -v   # test_punto_1 a test_punto_5: si falta uno, pídaselo
python -m pytest -q                              # más de 48
python herramientas/buscar_secretos.py           # OK
git restore .vscode/settings.json
git add -A
git commit -m "Corrige la seguridad del adaptador de svc-clientes: sin secretos, sin eval y sin datos restringidos en el log"
```

> En el ensayo, con un prompt menos preciso, el agente se saltó el punto 5. Nadie garantiza que un agente haga todo; lo que sí se garantiza es **detectarlo**: una prueba por punto y una persona que las cuenta.

**4. Segunda ronda de seguridad, y aprobar**

`seguridad.md` todavía tiene la revisión de **antes** de corregir, que dice "no puede fusionarse". Pida otra ronda, mejor en el **otro** asistente (revisión cruzada):

- Claude Code: `claude --agent seguridad` y luego `/seguridad simulador-credito-consumo`
- Copilot: agente **Seguridad** y luego `/seguridad simulador-credito-consumo rama`

> **Copilot dice que "el hook falló y bloqueó todas las lecturas"?** Copilot también lee los hooks de `.claude/settings.json`, y en Windows la variable `$CLAUDE_PROJECT_DIR` no existe: el script no se encuentra y todo queda bloqueado. Para esta ronda, en `.claude/settings.json` cambie los dos comandos a `python -m herramientas.hooks.proteger` y `python -m herramientas.hooks.verificar_cambio`, guarde y repita. **No haga commit de ese cambio:** al terminar, `git restore .claude/settings.json`. La versión 6 del paso 1 ya trae el arreglo.

La ronda nueva debe decir que los bloqueantes quedaron corregidos. Usted **no edita los hallazgos**: solo cambia, al inicio de `seguridad.md`, `Estado` a `aprobado` y `Aprobado por` a su nombre. El agente redacta; la persona aprueba.

```bash
git add docs/sdlc/simulador-credito-consumo/seguridad.md
git commit -m "Aprueba la revisión de seguridad del adaptador de svc-clientes"
git push -u origin HEAD
```

**5. Pull request y merge**

En GitHub, **Compare & pull request** hacia `main`:

- **Título:** `Corrige la seguridad del adaptador de svc-clientes (politicas.seguridad)`. Con más de un commit, GitHub propone el nombre de la rama (`Correccion/simulador credito…`): cámbielo.
- **Descripción:** caso, rama, etapa (corrección), las casillas que sean verdad y la sección 7 de la **última** ronda de `seguridad.md`.
- Revise **Files changed**: solo `.env` (sale), `.env.example`, `seguridad.md`, el adaptador y su prueba.
- **Merge pull request**. En la terminal: `git switch main && git pull`.

**Anote el número del pull request** (por ejemplo `#1`): lo pide la entrega en la sesión 9.

---

## Paso 1 · Poner al día demo-clase para la sesión 8 · 5 min

Con el pull request de seguridad ya fusionado y en `main` (`git switch main && git pull`). Desde la carpeta del curso, con el material nuevo (`git pull`):

```bash
python proyectos/nivelar_clase.py ../demo-clase --sesion 8
cd ../demo-clase
git branch                                # dos ramas nuevas (abajo); usted queda en la del cerebro
python -m pytest -q                       # 48 passed
python herramientas/verificar_equipo.py   # "Listo para trabajar con el agente." (aviso: hooks de git sin activar)
git push -u origin documentacion/simulador-credito-consumo-cerebro-v6
git push -u origin documentacion/simulador-credito-consumo-guia-asesor
```

Esta vez el script **no toca `main`**. Hoy el cambio del cerebro también entra por pull request (`politicas.gobierno`), así que deja dos ramas:

| Rama | Qué trae | Para qué |
|---|---|---|
| `documentacion/simulador-credito-consumo-cerebro-v6` | El agente del equipo en la **versión 6**: CI del equipo, hooks de git, `validar_convenciones.py`, skill `/entrega`, `crear_solicitud_cambio`, `CHANGELOG.md`, `CODEOWNERS` y `empaquetar_cerebro.py` | Su primer pull request de hoy (paso 2) |
| `documentacion/simulador-credito-consumo-guia-asesor` | La guía de un **compañero** para los asesores, con un commit `update docs` que **no cumple** las convenciones | El pull request que la CI rechaza (paso 3) |

> Si el script dice que hay **cambios sin guardar**: apártelos con `git stash -u` (los recupera después con `git stash pop` en la misma rama) y vuelva a correrlo.
> Si dice **AVISO: su main todavía tiene el adaptador inseguro**: no fusionó su pull request de seguridad de la sesión 7. Fusiónelo en GitHub (**Merge pull request**), haga `git switch main && git pull` y vuelva a correr el script. Si no alcanza, siga: la CI saldrá en rojo en *Secretos*, y también es una lección.

Cierre y vuelva a abrir `claude`; en VS Code, *Reload Window*.

## Paso 2 · Hola mundo de la CI: el pull request del cerebro · 10 min

La **CI** (integración continua) es un programa que GitHub corre solo, en sus servidores, cada vez que alguien abre o cambia un pull request. Lo que corre está escrito en `.github/workflows/equipo.yml`. Ábralo en VS Code: son los mismos comandos que usted ya conoce (pruebas, capas, secretos), más la revisión de convenciones.

1. En GitHub, en su `demo-clase`: **Compare & pull request** de `documentacion/simulador-credito-consumo-cerebro-v6`, hacia `main`.
2. Título: `Actualiza el cerebro del equipo a la versión 6 (politicas.gobierno)`. Descripción: la plantilla. **Create pull request**.
3. Abajo, en el pull request, aparece **Equipo / verificar** en amarillo (corriendo). Haga clic en **Details** y vea cada paso: dependencias, convenciones, pruebas, capas, secretos, skills. Tarda uno o dos minutos.
4. Con todo en verde: **Merge pull request** → **Confirm merge**.
5. En la terminal:

```bash
git switch main
git pull
git log --oneline -3          # arriba: "Merge pull request #..."
```

Desde ahora, `main` tiene el cerebro en la versión 6. Mire `banco.yaml` → `cerebro.version` y `CHANGELOG.md`.

## Paso 3 · Un pull request que no cumple: el del compañero · 10 min

1. En GitHub: **Compare & pull request** de `documentacion/simulador-credito-consumo-guia-asesor`. GitHub propone como título el mensaje del commit: `update docs`. **Déjelo así** y cree el pull request.
2. La CI corre y sale en **rojo**. Abra **Details** → el paso *Convenciones*:

```text
✗ El título del pull request 'update docs' no dice qué cambió y por qué (convenciones.commits).
✗ El título del pull request debe empezar con mayúscula: 'update docs'.
```

3. Edite el título (el lápiz junto al título) a: `Agrega la guía rápida del simulador para los asesores (RF-06)`. La CI corre otra vez sola (evento `edited`) y sale en **verde**.
4. **Merge pull request** y en la terminal: `git switch main && git pull`.

> Nadie tuvo que revisar a mano si el título cumplía: lo revisó una máquina, igual para todos. Pruebe la misma revisión en su computador:
> `python herramientas/validar_convenciones.py --titulo "update docs"`

Si otro paso sale en rojo, lea el error:

| Paso en rojo | Causa | Arreglo |
|---|---|---|
| Pruebas | Una prueba depende de su computador o falta una dependencia | Corríjala en una rama |
| Regla de capas | Una violación que no había visto | `python herramientas/verificar_capas.py` |
| Secretos | Su `main` todavía tiene el token de la sesión 7 | Fusione su PR de seguridad de la sesión 7 |
| Skills sincronizadas | Editó una skill en `.claude/` y no la copió | `python herramientas/sincronizar_skills.py` |

## Paso 4 · Hola mundo de los hooks de git · 10 min

Los hooks de la sesión 7 frenan al **agente**. Los **hooks de git** frenan a **la persona**, en su computador, antes de que el commit o el push salgan. Viven en `.githooks/` y se activan **una vez** por repositorio (no viajan solos con git):

```bash
git switch main
git config core.hooksPath .githooks
python herramientas/verificar_equipo.py      # "Hooks de git activos (sesión 8)": OK
```

> **¿Cómo funciona?** Un hook de git es un script con un nombre fijo (`commit-msg`, `pre-push`, sin extensión) que git corre solo en ese momento: si termina en 0, git sigue; si no, se detiene. Por defecto git los busca en `.git/hooks/`, pero esa carpeta no se versiona; por eso el equipo los pone en `.githooks/` (que sí viaja con el repositorio) y cada persona le dice a git que los busque ahí con `core.hooksPath`. Ábralos en VS Code: son dos scripts cortos que llaman a `validar_convenciones.py`. Esa configuración queda en `.git/config` de su clon (sección `[core]`, línea `hooksPath = .githooks`): no se sube a GitHub, por eso cada persona la hace una vez. Comprobar: `git config --show-origin --get core.hooksPath` (dice `file:.git/config`); desactivar: `git config --unset core.hooksPath`.

Pruébelos con commits vacíos (`--allow-empty`), para no tocar archivos:

| # | Haga | Debe pasar |
|---|---|---|
| 1 | `git commit --allow-empty -m "fix"` | **Rechazado** por `commit-msg`: no dice qué ni por qué |
| 2 | `git commit --allow-empty -m "Prueba los hooks de git del equipo"` | Pasa, con un **aviso**: no cita RF/RN (es solo un aviso) |
| 3 | `git push origin main` | **Rechazado** por `pre-push`: `main` es una rama protegida. El commit de la prueba 2 sí quedó en su computador |
| 4 | `git switch -c Arreglos` y `git push -u origin Arreglos` | **Rechazado** por `pre-push`: la rama no cumple `convenciones.ramas` |

Deshaga las pruebas:

```bash
git switch main
git branch -D Arreglos
git reset --soft HEAD~1       # quita el commit vacío de la prueba 2
git status                    # "Your branch is up to date with 'origin/main'"
```

> Los hooks de git se pueden saltar (`--no-verify`, otro computador, alguien que no los activó). Por eso existe la CI: corre lo mismo, en GitHub, para todos. Y el hook `proteger.py` de la sesión 7 no deja que el agente use `--no-verify`.

---

## En casa: lo mismo en mi-reto

Con **su** caso, en `mi-reto`. Tenga a mano `<caso>` (su carpeta en `docs/sdlc/`) y `<paquete>` (su carpeta en `src/`).

### 1 · Cerrar su corrección de seguridad

Si su corrección de la sesión 7 en `mi-reto` no entró a `main`, haga lo mismo del paso 0: los cinco puntos con una prueba cada uno, la segunda ronda de `/seguridad`, aprobar `seguridad.md`, pull request y merge.

### 2 · El cerebro v6 en una rama y su pull request

```bash
cd ../mi-reto
git switch main && git pull
git switch -c documentacion/<caso>-cerebro-v6
cd ../<carpeta del curso>
bash proyectos/poner_al_dia.sh ../mi-reto
cd ../mi-reto
git log --oneline -3
git push -u origin documentacion/<caso>-cerebro-v6
```

Pull request con el título `Actualiza el cerebro del equipo a la versión 6 (politicas.gobierno)`, CI en verde, merge, y `git switch main && git pull`. Luego active los hooks de git: `git config core.hooksPath .githooks`.

### 3 · Hito 4: refactorizado y asegurado

| Criterio | Comando | Debe dar |
|---|---|---|
| Capas | `python herramientas/verificar_capas.py` | OK |
| Pruebas y cobertura | `python -m pytest -q --cov=src/<paquete>/dominio` | todo en verde y **≥ 80 %** (`convenciones.pruebas`) |
| Seguridad | `seguridad.md` | `Estado: aprobado`, sin bloqueantes, con revisión cruzada |
| Secretos | `python herramientas/buscar_secretos.py` | OK |
| CI | GitHub → Actions, en `main` | verde |

Si la cobertura del dominio está por debajo de 80 %: `claude --agent verificador` y `/pruebas <caso>` en una rama `pruebas/<caso>-cobertura`.

### Para la sesión 9

Traiga `mi-reto` con la CI en verde en `main` y el número de un pull request fusionado de su caso (por ejemplo, el de seguridad). En la sesión 9 hacemos la **entrega** y algunos voluntarios muestran su reto en 5 minutos.

---

**Comandos de hoy**

| Para | Comando |
|---|---|
| Poner al día demo-clase | `python proyectos/nivelar_clase.py ../demo-clase --sesion 8` |
| Activar los hooks de git | `git config core.hooksPath .githooks` |
| Revisar una rama o un título a mano | `python herramientas/validar_convenciones.py --rama <rama> --titulo "<título>"` |
| Ver la CI | GitHub → pestaña **Actions**, o **Checks** del pull request |
| Cobertura del dominio | `python -m pytest -q --cov=src/<paquete>/dominio` |
