# Despliegues y guardias

## Ventanas de despliegue
- **Martes y jueves, de 7:00 a 9:00 p. m.**
- Todo despliegue necesita su solicitud de cambio **CAMB-####** aprobada (skill `/entrega`).
- Riesgo alto: dos aprobaciones del gestor de cambios.

## Congelamientos
- El **último día hábil de cada mes** (cierre contable): no se despliega.
- **Del 15 de diciembre al 10 de enero**: congelamiento de fin de año. Solo correcciones de severidad 1 con aprobación del gestor de cambios.

## Guardia
- Rotación **semanal**; empieza el **lunes a las 8:00 a. m.**
- Las personas nuevas entran a la rotación después de su **segundo mes**, primero como acompañantes.
- Incidentes en el canal `#incidentes-credito`.

| Severidad | Ejemplo | Primera respuesta |
|---|---|---|
| 1 | El simulador no responde en la app | **15 minutos** |
| 2 | Un cálculo da un resultado distinto al de la especificación | 1 hora |
| 3 | Un texto mal escrito en la interfaz | Siguiente día hábil |

## Reversa
Cada `entrega.md` trae su plan de reversa. La reversa por defecto es `git revert` del merge y un nuevo despliegue en la misma ventana.
