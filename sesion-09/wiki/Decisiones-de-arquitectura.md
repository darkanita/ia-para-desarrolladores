# Decisiones de arquitectura (ADR)

| ADR | Decisión | Por qué |
|---|---|---|
| ADR-001 | Arquitectura por capas: dominio, puertos, casos de uso, adaptadores, app | El dominio se prueba sin frameworks y se cambia la API sin tocar las reglas |
| ADR-002 | Dinero en `Decimal`, redondeo al peso con `ROUND_HALF_UP` | Un `float` pierde centavos y la auditoría lo detecta |
| ADR-003 | **FastAPI** para las APIs internas | Validación con pydantic y documentación OpenAPI sin esfuerzo |
| ADR-004 | Sin ORM en el dominio; el acceso a datos va en adaptadores | El dominio no depende de la base de datos |
| ADR-005 | Logs en JSON y **sin datos personales** | Se pueden buscar y no exponen información confidencial |
| ADR-006 | Caché de **24 horas** para el puntaje del buró | El buró cobra por consulta y el puntaje no cambia en un día |
| ADR-007 | Un caso de uso = un `docs/sdlc/<caso>/` con sus artefactos aprobados | Trazabilidad de la idea al despliegue |

## Cómo se propone un ADR nuevo
Abra un pull request que agregue la fila con estado `propuesto`. Lo aprueba el **líder técnico** en la revisión de arquitectura de los **miércoles**.
