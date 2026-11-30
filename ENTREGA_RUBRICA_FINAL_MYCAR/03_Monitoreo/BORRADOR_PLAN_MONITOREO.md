# Borrador — Plan de monitoreo MyCar (completar con responsables del equipo)

## Objetivo
Detectar indisponibilidad del API, fallos de cron/push y degradación de outbox antes de impacto a usuarios académicos.

## Métricas clave propuestas
| Métrica | Fuente | Umbral sugerido | Acción |
|---|---|---|---|
| Health status | `/actuator/health` | ≠ UP > 5 min | Revisar Render + keepalive |
| Cold starts / timeouts cron | Logs Worker + Render | >3 fallos wake/día | Ajustar keepalive / horarios |
| Outbox PENDIENTE/ERROR | DB/consulta interna | ERROR creciente | Revisar FCM creds/tokens |
| HTTP 5xx | Render logs | picos anómalos | Rollback candidato |
| DB connectivity | Errores JPA en logs | errores sostenidos | Revisar Neon |

## Herramientas
Actuator health (actual); logs Render; Cloudflare Worker status; (futuro) metrics estructuradas.

## Frecuencia
- Diaria: health + worker JSON
- Semanal: revisión outbox/errores
- Pre-deploy: health + smoke auth

## Responsable
_Definir nombres del equipo_

## Escalamiento
1. Dev de guardia → 2. Lead → 3. Docente solo si afecta entrega

## Recuperación
Keepalive, restart Render, rollback imagen, reintento despacho (sin flood).

## Evidencia
Adjuntar capturas datadas en esta carpeta (no fabricar).
