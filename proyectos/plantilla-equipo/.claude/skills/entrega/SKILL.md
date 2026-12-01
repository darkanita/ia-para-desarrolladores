---
name: entrega
description: Cierra el ciclo AI SDLC de un caso de uso. Revisa que los artefactos estén aprobados, que el pull request esté fusionado con la CI en verde y sin hallazgos bloqueantes, pide el número CAMB-#### con la herramienta crear_solicitud_cambio del banco y escribe docs/sdlc/<caso>/entrega.md con el plan de despliegue y de reversa. Úsela cuando el cambio ya está en main.
argument-hint: "Nombre del caso (la carpeta en docs/sdlc) y el número o enlace del pull request fusionado"
---

# Entregar un caso: la solicitud de cambio

La entrega es la sexta y última etapa del ciclo AI SDLC: el cambio ya está en `main` y ahora se pide permiso para llevarlo a producción. Lo aprueba el **gestor de cambios**, no el equipo. Usted redacta; las personas aprueban.

## Pasos

1. **Ubique el caso y el pull request.** Lea `docs/sdlc/<caso>/` y pregunte el número o enlace del pull request fusionado si no se lo dieron. Si tiene `gh`, puede comprobarlo con `gh pr view <numero> --json state,mergedAt,statusCheckRollup` (estado `MERGED` y la CI en verde). Si no, pregúntele a la persona.
2. **Revise los requisitos de entrega** (`ciclo.requisitos_entrega` en `banco.yaml`): `intent.md`, `spec.md`, `plan.md`, `revision.md` y `seguridad.md` con `Estado: aprobado`; sin hallazgos bloqueantes abiertos en la última ronda de `revision.md` ni de `seguridad.md`; `pruebas.md` como evidencia. Además corra `python -m pytest -q`, `python herramientas/verificar_capas.py` y `python herramientas/buscar_secretos.py` en `main`.
   Si falta algo, **no siga**: diga qué falta y quién lo aprueba. No cambie usted el `Estado` de ningún artefacto.
3. **Proponga el riesgo** con `gestion_cambios.criterios_riesgo` (bajo, medio, alto) y explique por qué en una línea. La persona lo confirma.
4. **Pida el número** con la herramienta `crear_solicitud_cambio` del servidor MCP `banco` (caso, resumen, riesgo, pull_request). Si responde que falta algo, muéstrelo tal cual y pare.
5. **Escriba `docs/sdlc/<caso>/entrega.md`** con la plantilla `plantilla-entrega.md` de esta skill, sin quitar secciones: el número CAMB, qué entra, evidencias (enlaces a los artefactos y al PR), plan de despliegue, **plan de reversa** (cómo se deshace: `git revert` del merge, bandera, versión anterior) y qué se vigila después. Deje `Estado: borrador` y `Aprobado por: pendiente (gestor de cambios)`.
6. **Termine** con 3 líneas: el número CAMB, el riesgo y cuántas aprobaciones necesita, y el siguiente paso (subir `entrega.md` en una rama `documentacion/<caso>-entrega` con su pull request).

## Reglas
- No apruebe nada ni cambie el `Estado` de otros artefactos.
- No pida un CAMB para algo que no está fusionado en `main`.
- Un riesgo alto necesita dos aprobaciones del gestor de cambios: dígalo.
- Nada de datos restringidos ni secretos en `entrega.md`.
