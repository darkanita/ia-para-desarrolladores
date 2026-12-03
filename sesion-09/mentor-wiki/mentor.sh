#!/usr/bin/env bash
# Mentor del equipo (macOS, Linux o Git Bash): prepara el entorno y abre el chat sobre la wiki del curso.
#   cd <curso>/sesion-09/mentor-wiki && bash mentor.sh [--evaluar | --juez]
set -e
cd "$(dirname "$0")"
WIKI="https://github.com/darkanita/ia-para-desarrolladores.wiki.git"
S9="$(cd .. && pwd)"
PY="$S9/.venv/bin/python"; [ -x "$PY" ] || PY="$S9/.venv/Scripts/python.exe"
if [ ! -x "$PY" ]; then python3 -m venv "$S9/.venv" 2>/dev/null || python -m venv "$S9/.venv"; PY="$S9/.venv/bin/python"; [ -x "$PY" ] || PY="$S9/.venv/Scripts/python.exe"; fi
"$PY" -m pip install -q -r requirements.txt
if [ ! -f .env ] && [ ! -f "$S9/agente-sdlc/.env" ]; then
  cp .env.example .env
  echo "Edite .env: OPENAI_API_KEY=sk-... (la de la clase) o GROQ_API_KEY=gsk_..., y vuelva a correr."; exit 1
fi
"$PY" -c "from mentor.config import modelo_groq, proveedor; m = modelo_groq(); print('Proveedor:', proveedor()); print('Respuesta:', m.invoke('Responda solo: listo').content.strip()[:40])"
case "$1" in
  --juez) "$PY" -m evaluacion.evaluar --wiki "$WIKI" --juez --n 6 ;;
  --evaluar) "$PY" -m evaluacion.evaluar --wiki "$WIKI"; "$PY" -m evaluacion.evaluar --wiki "$WIKI" --sin-titulo ;;
  *) "$PY" -m mentor --wiki "$WIKI" ;;
esac
