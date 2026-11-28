# Cambios implementados — rama `cierre/mycar-release`

**Principio:** corregir y proteger **sin** desactivar registro, sandbox Premium, push reales ni reglas Free/Premium.

| ID | Defecto | Cambio mínimo | Qué NO se tocó |
|----|---------|---------------|----------------|
| H-P1-09 | Push fantasma post-eliminación | Orden purga: OMITIR outbox **antes** de borrar junctions; junction vacío ≠ vigente | Flujo eliminar vehículo, Soft delete, auditoría |
| H-P1-03 | `/probar` abusable | Flag `probar-habilitado` + `ROLE_ADMIN` | Registro token, outbox, worker, cron push |
| H-P1-04 | Fake silencioso | En hosting, subida fake rechaza con mensaje; arranque OK | Lectura/listados; resto de app |
| H-P1-07 | Confusión sandbox | Etiqueta UI reforzada; **sandbox.enabled=true** conservado | Reglas 14d, cupos, aprobación admin |
| C8 | MFA admin incompleto | Step-up en aceptar/iniciar/verificar/iniciar-revisión | Lecturas admin GET |
| P2 backup | allowBackup + FCM prefs | `allowBackup=false`; token FCM en `noBackupFilesDir` | Sesión Keystore, registro, login |
| Docs | Drift RF | `EQUIVALENCIAS_RF.md` | Sin renombrar clases |

## Conservación explícita

| Módulo | Estado |
|--------|--------|
| Crear cuenta / OTP / política | **Conservado** (sin cambios de flujo) |
| Login / recuperación | **Conservado** |
| Sandbox Premium + prueba 14d | **Conservado y habilitado en render** |
| Push reales (alertas/KM) | **Conservado** |
| Free 1 ACTIVO | **Conservado** |
| Eliminación definitiva | **Conservada** (solo orden outbox) |
