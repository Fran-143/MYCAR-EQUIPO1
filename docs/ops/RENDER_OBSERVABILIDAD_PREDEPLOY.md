# Render — activación de observabilidad (PENDIENTE DE AUTORIZACIÓN)

## Commit exacto a desplegar
- Rama: `ops/rubrica-observabilidad-mantenimiento`
- SHA: ver tip actual de la rama en origin (base `276cfbe69415aec35624aa0ccc03cbcd6f9176cd` + commits de pruebas de cierre si los hay)

## Cambio en Render (mínimo)
Opción A — profile adicional:
```
SPRING_PROFILES_ACTIVE=neon,render,observabilidad
```

Opción B — variables equivalentes sin profile:
```
LOGGING_STRUCTURED_FORMAT_CONSOLE=logstash
MYCAR_OBSERVABILIDAD_LOGS_ESTRUCTURADOS=true
MYCAR_OBSERVABILIDAD_CORRELATION_FILTER=true
```
(Spring Boot relaja `logging.structured.format.console` / `mycar.observabilidad.*`)

## Qué NO cambiar
- No abrir `management.endpoints.web.exposure.include` a `metrics` en público.
- No tocar `MYCAR_CRON_SECRET`, JWT, Brevo, FCM, Supabase.
- No cambiar crons Cloudflare.

## Verificación post-deploy (cuando se autorice)
1. `GET /actuator/health` → UP
2. `GET /api/v1/interno/observabilidad/resumen` sin header → 401
3. Con `X-MyCar-Cron-Secret` → JSON solo contadores
4. Smoke login Android sin cambios de APK

## Rollback
1. Quitar `,observabilidad` de `SPRING_PROFILES_ACTIVE` (volver a `neon,render`) o borrar las 3 env de opción B.
2. Redeploy del commit de producción previo (el que corre hoy en Render).
3. Confirmar health UP.
