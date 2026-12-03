# Mapa de servicios

Antes de crear un servicio nuevo, busque aquí y en `catalogo_servicios` de `banco.yaml`: casi siempre el dato ya existe.

| Servicio | Qué hace | Dueño | Notas |
|---|---|---|---|
| `svc-clientes` | Perfil del cliente: segmento, ingresos declarados, antigüedad | Equipo Clientes | Datos confidenciales; nunca en logs |
| `svc-cuentas` | Saldos y movimientos de cuentas de ahorro y corriente | Equipo Cuentas | Muestra la cuenta enmascarada (últimos 4 dígitos) |
| `svc-tarjetas` | Tarjetas de crédito, **cupo total y cupo disponible** | Equipo Tarjetas | `GET /tarjetas/{id}/cupo`; límite de 50 solicitudes por segundo |
| `svc-buro` | Puntaje de buró externo | Equipo Riesgo | Tiempo de espera de **2 segundos**; respuesta en caché **24 horas** (ADR-006) |
| `svc-credito` | Simulación y radicación de crédito de consumo | **Equipo Crédito Digital** (nosotros) | Ver [[Proyecto Simulador de Crédito]] |
| `svc-transferencias` | Transferencias entre cuentas y GMF | Equipo Pagos | Ver [[Proyecto Transferencias]] |

## Cómo pedir algo a otro equipo
- Un cambio en un servicio que no es nuestro se pide con un issue en el repositorio del equipo dueño, con la etiqueta `solicitud-externa`.
- Para dudas rápidas: el canal `#svc-<nombre>` (por ejemplo `#svc-tarjetas`).
