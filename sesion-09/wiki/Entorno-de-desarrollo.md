# Entorno de desarrollo

## Lo que necesita
- **Python 3.12** (no 3.13: una dependencia del sandbox todavía no lo soporta).
- Git y VS Code con la extensión de Python.
- Claude Code o Copilot, con el cerebro del equipo (plantilla `plantilla-equipo`).

## Pasos
1. Clone el repositorio y cree el entorno: `python -m venv .venv` y actívelo.
2. `python -m pip install -r requirements.txt`
3. Copie `.env.example` a `.env`. El `.env` **nunca** se sube: está en `.gitignore` y el hook `proteger` bloquea que el agente lo lea.
4. `git config core.hooksPath .githooks` para los hooks de git del equipo.
5. `python herramientas/verificar_equipo.py` y `python -m pytest -q` deben quedar en verde.

## Servicios simulados
- El **buró de crédito simulado** corre en el puerto **8081** (`python herramientas/simuladores/buro.py`). Responde un puntaje sintético entre 150 y 950.
- La base de datos local es SQLite con datos sintéticos: `datos/sinteticos.db`. Se regenera con `python herramientas/generar_datos.py`.
- El sandbox **no necesita VPN**. Producción sí, y no la va a usar el primer mes.

## Problemas comunes
- *`pytest` no se encuentra en el hook*: abra la terminal con el entorno `.venv` activo antes de abrir `claude` o VS Code.
- *El puerto 8081 está ocupado*: `python herramientas/simuladores/buro.py --puerto 8082` y cambie `BURO_URL` en `.env`.
