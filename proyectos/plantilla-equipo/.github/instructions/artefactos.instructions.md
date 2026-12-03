---
description: "Cómo se escriben los artefactos del ciclo en docs/sdlc"
applyTo: "docs/sdlc/**/*.md"
---
<!-- Generado desde .claude/rules/artefactos.md con herramientas/sincronizar_skills.py: edite el original. -->

# Reglas para los artefactos del ciclo (docs/sdlc)

- Cada artefacto empieza con la tabla de su plantilla: `Caso`, `Estado`, `Autor`, `Fecha`, `Aprobado por`, `Aprobado el` (y `Tipo de trabajo` en `intent.md`).
- El asistente deja siempre `Estado: borrador`, `Aprobado por: pendiente` y `Aprobado el: pendiente`. Solo una persona aprueba, y al aprobar pone su nombre y la fecha: es el dato con el que el equipo mide cuánto tarda cada etapa (`politicas.metricas`).
- La bitácora del caso (`bitacora.jsonl`) la escriben los hooks; nadie la edita a mano. Para anotar algo: `python herramientas/registrar_evento.py`.
- Toda regla de negocio cita su clave de `banco.yaml` o su política (`politicas.<tema>`). Un valor que no está ahí va en Supuestos o en Preguntas abiertas, no como regla.
- Los términos de negocio se usan como los define el glosario del banco.
- Lenguaje de negocio, frases cortas. Sin código en `intent.md` ni en `spec.md`.
- `pruebas.md` es evidencia: no lleva `Estado` ni aprobación; se actualiza cada vez que se corre `/pruebas`.
