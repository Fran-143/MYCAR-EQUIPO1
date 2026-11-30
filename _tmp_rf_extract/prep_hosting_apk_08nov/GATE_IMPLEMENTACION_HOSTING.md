# Gate de implementación — hosting + APK pública

**Estado:** CERRADO — no iniciar código, Dockerfile, deploy, secretos ni migraciones.

Motivo (plan `Hosting APK publica`):

> Tras OK: Dockerfile+deploy Railway, secrets prod, APK release URL; push adaptador/outbox si autorizado (**NO iniciar ahora**)

## Condiciones para ABRIR el gate

1. Confirmación de presupuesto Railway Hobby ([`DECISION_RAILWAY_PRESUPUESTO.md`](DECISION_RAILWAY_PRESUPUESTO.md))
2. Checklist Firebase / SMTP / alcance ([`CHECKLIST_FIREBASE_SMTP_ALCANCE.md`](CHECKLIST_FIREBASE_SMTP_ALCANCE.md))
3. Mensaje explícito en el chat autorizando implementación

## Qué se hará entonces (recordatorio)

### Siempre (tras OK)

1. Dockerfile multi-stage Java 21 (Temurin) + bind `PORT`
2. Datasource por env hacia Postgres Railway (dejar de asumir `localhost`)
3. Secretos prod: JWT estable, crypto explícitas, `mycar.recuperacion.desarrollo=false`, SMTP
4. Deploy 1 réplica Web + Postgres; healthcheck `/actuator/health`
5. Verificar Flyway hasta V23; backup inicial `pg_dump`
6. APK release: `signingConfigs` + `API_BASE_URL` HTTPS real

### Solo si el alcance incluye FCM

7. Flyway V24: `dispositivo_push` + `outbox_push` (columna `proveedor`)
8. Puerto `PushNotificationSender` + `FcmPushSender`
9. Worker gated RF48; encolar afterCommit desde hooks MANT (sin gatear bandeja)
10. Android: MessagingService + registro token + deep link

## Qué no se hará

- Migrar fuera de PostgreSQL
- Reconstruir RF22–24 / RF46–48
- Integrar proveedores push alternativos ahora
- Contratar mensajería de pago

**Registro:** 2026-11-08 — gate cerrado al completar el plan de preparación (solo plan).
