# 06 — Sustentación oral (preparación · no garantiza nota)

## Secuencia sugerida (12–15 min + demos)
1. Problema y alcance (1 min)
2. Arquitectura Android↔API↔Neon↔Supabase↔FCM↔Cloudflare (2)
3. Testing + seguridad (IDOR/OTP/MFA) (2)
4. Despliegue Maven/Docker/Render + health LIVE (2)
5. Monitoreo: honestidad (health ahora; plan/métricas en mejora) (1.5)
6. Mantenimiento: crons LIVE + backups script/manual → roadmap programado (1.5)
7. Demo app (login, vehículo, alerta/notif) (3)
8. Conclusiones y pendientes honestos (1)

## Demos obligatorias
- Health UP en navegador
- Worker JSON crons
- App: flujo KM o alerta
- Admin MFA (si expositor admin)
- Mostrar test IDOR en IDE (nombre clase + assert)

## Preguntas probables → anclas de respuesta
| Pregunta | Ancla en proyecto |
|---|---|
| ¿Maven? | `pom.xml` + etapa build Dockerfile `mvn package` |
| ¿Docker? | Multi-stage temurin 21; user no root 10001 |
| ¿Render? | Profile render; PORT; health probes |
| ¿Logs estructurados? | Hoy SLF4J; plan JSON (no fingir que ya hay) |
| ¿Métricas? | Health sí; metrics endpoint no expuesto |
| ¿Cron? | Cloudflare 00:10 / 05:00 / */8 |
| ¿Backup? | Script pg_dump; aún no Task Scheduler |
| ¿OTP/MFA? | Verification + MfaController TOTP |
| ¿IDOR? | IdorCruzadoUsuariosTest + ownership services |
| ¿FCM? | Outbox + worker despacho; E2E KM periódico pendiente |

## Nota
La calificación oral la asigna el docente en acto. Este guion solo prepara.
