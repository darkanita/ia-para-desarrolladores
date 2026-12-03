# Entrega · <caso>

| Campo | Valor |
|---|---|
| Solicitud de cambio | CAMB-<####> |
| Caso | `docs/sdlc/<caso>/` |
| Pull request | <número o enlace, fusionado> |
| Riesgo | <bajo · medio · alto> — <por qué, con gestion_cambios.criterios_riesgo> |
| Estado | borrador |
| Aprobado por | pendiente (gestor de cambios; riesgo alto: dos aprobaciones) |
| Aprobado el | pendiente (AAAA-MM-DD, la pone quien aprueba) |

## 1. Qué entra
<Dos o tres frases: qué cambia para el usuario y por qué. Cite los RF/RN.>

## 2. Requisitos de entrega
| Artefacto | Estado | Aprobó |
|---|---|---|
| `intent.md` | <aprobado> | <dueño del producto> |
| `spec.md` | | |
| `plan.md` | | |
| `revision.md` (sin bloqueantes) | | |
| `seguridad.md` (sin bloqueantes) | | |
| `pruebas.md` (evidencia) | — | — |
| CI del pull request | <verde> | — |

## 3. Plan de despliegue
<Pasos, en orden. Quién los ejecuta. Ventana sugerida.>

## 4. Plan de reversa
<Cómo se deshace si algo sale mal: git revert del merge, versión anterior, bandera. Cuánto tarda.>

## 5. Qué se vigila después
<Qué evento o métrica mirar (sin datos restringidos) y durante cuánto tiempo.>

## 6. Para el gestor de cambios
<Un párrafo para pegar en la solicitud: qué, riesgo, evidencias y reversa.>
