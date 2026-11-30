# MYCAR — Resumen ejecutivo preparación hosting + APK pública

**Fecha:** 2026-11-08  
**Modo:** solo plan — sin Dockerfile, deploy ni cambios de código

## Hallazgos clave del repo

| Pregunta | Respuesta |
|----------|-----------|
| applicationId Firebase | **`com.mycar.app`** |
| Backend | Java **21**, Spring Boot **3.5.16**, puerto 8080 (local script 8081) |
| Postgres | **17** via `compose.yml`; Flyway hasta **V23** |
| Dockerfile | **Ausente**; compose = solo Postgres |
| Jobs | RF23 `@Scheduled` 03:15 America/Lima — necesita JVM 24/7 |
| FCM / outbox | Ausentes; RF48 = prefs, no push |
| Release APK | Sin firma; `API_BASE_URL` = `https://api.example.invalid/` |

## Propuesta

**Railway Hobby** (~USD 5–20/mes) + Postgres + HTTPS.  
Push futuro: FCM detrás de `PushNotificationSender` + outbox; negocio RF22–48 intacto.

## Paquete de decisión (tú)

1. [`DECISION_RAILWAY_PRESUPUESTO.md`](DECISION_RAILWAY_PRESUPUESTO.md)  
2. [`CHECKLIST_FIREBASE_SMTP_ALCANCE.md`](CHECKLIST_FIREBASE_SMTP_ALCANCE.md)  
3. [`GATE_IMPLEMENTACION_HOSTING.md`](GATE_IMPLEMENTACION_HOSTING.md) — código **cerrado** hasta tu OK  

## Veredicto

Se puede planificar distribución pública. **No** está operativo fuera de tu PC hasta hosting persistente, secrets prod y APK firmada con URL real.
