# Proyecto Simulador de Crédito

## Qué es
El simulador calcula la cuota mensual, el total a pagar y el costo total de un crédito de consumo, y valida el monto, el plazo y el endeudamiento contra las reglas de `banco.yaml`. Lo usan la app móvil y los asesores de oficina.

## Estado
- **En producción desde octubre de 2026.**
- Repositorio: `simulador-credito` (en el curso, `demo-clase`).
- Servicio: `svc-credito`, ruta `POST /simulaciones`.
- Objetivo de desempeño: **p95 menor a 300 ms**.

## Cómo está hecho
- Arquitectura por capas (ADR-001): el cálculo vive en `dominio/` y no conoce FastAPI.
- Dinero en `Decimal` con `ROUND_HALF_UP` (ADR-002). La tasa mensual sale de la efectiva anual, nunca de dividir por 12.
- Interfaz para asesores: la guía del asesor, en la sesión 8 del curso.

## Pendientes conocidos
- Mostrar el seguro de vida deudor dentro de la cuota (issue con la etiqueta `buena-primera-tarea`).
- Guardar las simulaciones para analítica, sin datos personales.
