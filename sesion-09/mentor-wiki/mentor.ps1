# Mentor del equipo: prepara el entorno (una vez) y abre el chat sobre la wiki de GitHub del curso.
#
#   cd <curso>\sesion-09\mentor-wiki
#   powershell -ExecutionPolicy Bypass -File .\mentor.ps1             # el chat con el mentor
#   powershell -ExecutionPolicy Bypass -File .\mentor.ps1 -Evaluar    # la evaluación del RAG (sin modelo)
#   powershell -ExecutionPolicy Bypass -File .\mentor.ps1 -Juez       # la evaluación con juez (usa el modelo)
param([switch]$Evaluar, [switch]$Juez)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$wiki = "https://github.com/darkanita/ia-para-desarrolladores.wiki.git"
$s9 = Split-Path $PSScriptRoot -Parent
$py = Join-Path $s9 ".venv\Scripts\python.exe"

# 1. Entorno aparte (sesion-09\.venv): las dependencias del laboratorio no tocan el entorno del curso
if (-not (Test-Path $py)) {
    Write-Host "Creando el entorno sesion-09\.venv ..."
    python -m venv (Join-Path $s9 ".venv")
}
Write-Host "Instalando dependencias (la primera vez tarda un minuto) ..."
& $py -m pip install -q -r requirements.txt

# 2. La llave: en .env, nunca en el código ni en git
if (-not (Test-Path ".env") -and -not (Test-Path (Join-Path $s9 "agente-sdlc\.env"))) {
    Copy-Item .env.example .env
    Write-Host "`nSe abre .env: pegue OPENAI_API_KEY=sk-... (la de la clase) o GROQ_API_KEY=gsk_..., guarde y cierre."
    Start-Process notepad .env -Wait
}

# 3. Prueba de humo: ¿la llave funciona?
& $py -c "from mentor.config import modelo_groq, proveedor; m = modelo_groq(); print('Proveedor:', proveedor(), '| modelo:', getattr(m, 'model_name', '?')); print('Respuesta:', m.invoke('Responda solo: listo').content.strip()[:40])"
if ($LASTEXITCODE -ne 0) { Write-Host "La llave no funcionó: revise .env"; exit 1 }

# 4. El mentor o su evaluación
if ($Juez) {
    & $py -m evaluacion.evaluar --wiki $wiki --juez --n 6
} elseif ($Evaluar) {
    & $py -m evaluacion.evaluar --wiki $wiki
    & $py -m evaluacion.evaluar --wiki $wiki --sin-titulo
} else {
    Write-Host "`nAbra la wiki en el navegador: https://github.com/darkanita/ia-para-desarrolladores/wiki`n"
    & $py -m mentor --wiki $wiki
}
