# Proyecto Consulta de Cupo

## Qué es
Los asesores necesitan ver el **cupo disponible de la tarjeta de crédito** de un cliente antes de ofrecerle un crédito de consumo, para no sobreendeudarlo.

## Estado
- **En descubrimiento.** Todavía no hay `intent.md` aprobado.
- Caso del ciclo: `consulta-cupo`.
- Responsable de negocio: el product owner de Crédito Digital.

## Lo que ya sabemos
- El dato lo tiene `svc-tarjetas` (`GET /tarjetas/{id}/cupo`); **no se crea un servicio nuevo**.
- El número de la tarjeta es información **restringida**: se muestra enmascarado y nunca va a los logs.
- El cupo disponible debe sumarse a las deudas al calcular el endeudamiento del cliente.

## Preguntas abiertas
- ¿El asesor necesita el cupo de todas las tarjetas del cliente o solo de las del banco?
- ¿Cada cuánto se actualiza el cupo en `svc-tarjetas`?
