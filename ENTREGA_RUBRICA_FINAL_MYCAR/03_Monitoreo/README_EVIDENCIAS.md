# 03 — Monitoreo (brecha prioritaria · 5 pts)

## Estado real
| Elemento | Estado |
|---|---|
| SLF4J niveles INFO/WARN/ERROR | Sí en código |
| Logs estructurados (JSON/MDC) | No |
| Actuator health | Configurado + LIVE UP |
| Liveness/Readiness | Sí (render props) |
| Metrics/Prometheus | No en pom/exposure |
| Plan monitoreo formal | Ausente |
| APM externo | No |

## Distinción herramienta
- **INSTALADA:** spring-boot-starter-actuator
- **CONFIGURADA:** solo `health` (+ probes)
- **FUNCIONANDO:** health UP verificado

## Capturas pendientes
| Pantalla | Qué mostrar |
|---|---|
| Browser health | `{"status":"UP",...}` |
| Render metrics (si hay) | CPU/memoria del free tier |
| Log sample | Línea INFO cron/push sin secretos |

## Propuesta (requiere autorización para código)
1. Documentar PLAN_MONITOREO (sin código).
2. Logback JSON encoder.
3. Micrometer + metrics limitadas o consulta admin de outbox counts.
