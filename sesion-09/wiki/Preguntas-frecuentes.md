# Preguntas frecuentes

## ¿Puedo usar datos reales para probar?
No. Solo datos sintéticos: los genera `herramientas/generar_datos.py` o la herramienta `datos_sinteticos` del servidor MCP del banco.

## ¿Qué hago si el hook del agente me bloquea?
Lea el motivo: casi siempre es un archivo protegido (`.env`, llaves) o una regla de capas. No desactive el hook; si cree que el bloqueo está mal, hable con el líder técnico.

## ¿Puedo hacer commit directo a main?
No. Todo entra por pull request, con la CI en verde y la revisión aprobada.

## ¿Qué asistente de código uso?
Claude Code o Copilot, con el mismo cerebro del equipo. Los agentes por rol (arquitecto, desarrollador, depurador, verificador, revisor) están en los dos.

## ¿Dónde está la documentación de un servicio de otro equipo?
En el repositorio de ese equipo y en `catalogo_servicios` de `banco.yaml`. Resumen en [[Mapa de servicios]].
