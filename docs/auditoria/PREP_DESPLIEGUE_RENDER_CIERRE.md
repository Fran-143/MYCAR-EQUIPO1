# Preparación despliegue Render — cierre definitivo

**NO DESPLEGAR hasta autorización explícita única.**

| Campo | Valor |
|-------|--------|
| Commit a desplegar | `98fafe0e366f845f677048b9a99be0fdb4f80932` |
| Origen | `main` = merge PR #73 |
| Costo | $0 (Render free / Neon / Supabase existentes) |

## Compatibilidad migraciones

- Suite CI aplicó Flyway `db/mvp` hasta **v55** en PG 17 aislado (883 tests verdes).
- No ejecutar migraciones nuevas en este cierre: el tip ya está en main.
- Antes de deploy: confirmar en Neon el `flyway_schema_history` actual vs v55 (solo lectura).

## Variables / secretos

- No rotar ni volcar credenciales en docs.
- Conservar: datasource Neon, JWT, FCM, Supabase Storage, cron secrets existentes.
- No tocar workflows de backup cifrado ni Task Scheduler.

## Rollback

1. En Render: redeploy del release anterior conocido-bueno (anotar service release ID actual antes del deploy).
2. No revertir Flyway en Neon salvo incidente de migración (no previsto aquí).
3. APK: conservar `dist/MyCar-1.0.36*.apk`; no forzar update store en este paso.

## Smoke post-deploy (manual)

1. `GET /actuator/health` (o health actual del servicio).
2. Login + listado vehículos + Inicio.
3. Una alerta / bandeja notificaciones (RF46).
4. Log sample: una línea `backend.monitoreo.operacion` sin secretos.
5. FCM: seguir checklist acotado en `docs/vehiculos/PLAN_DESPLIEGUE_RF23_FCM_RECORDATORIOS.md` (no disparar sin OK).

## Referencia FCM / RF23

Ver plan existente: `docs/vehiculos/PLAN_DESPLIEGUE_RF23_FCM_RECORDATORIOS.md` (worker diurno, cron Lima, sin gap).
