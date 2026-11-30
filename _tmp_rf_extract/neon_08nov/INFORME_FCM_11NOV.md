# INFORME FCM — MyCar (cierre Render → inicio push)

Fecha: 2026-11-11 (continuación 2026-11-12 UTC)  
Backend público: https://mycar-backend-1dxi.onrender.com  
Presupuesto: US$0/mes

---

## 1. Qué ya existía de notificaciones

| Pieza | Estado previo |
|-------|----------------|
| RF46 bandeja interna (`notificacion`) | Código local completo; **no desplegado** en Render |
| RF47 marcar leída | Idem |
| RF48 preferencias (`preferencia_notificacion`) | Idem; switches + `permiso_dispositivo` |
| Sync aviso desde alertas RF22/23/24 | `NotificacionInternaService` |
| Android bandeja / preferencias UI | Paquetes locales `features/notificaciones`, `preferenciasnotif` |
| FCM Admin / tokens / outbox | **No existía** |
| `google-services.json` | Presente (`mycar-df81b`, package `com.mycar.app`) |
| Service Account Firebase | **Ausente** |

### Fase 1 — HTTP 403

- `/actuator/health` → **200**
- `/api/v1/notificaciones` (sin auth) → **403**
- `/api/v1/dispositivos-push/registrar` → **403**

**Causa:** no es un bug de permisos JWT en producción. Los módulos `backend/notificaciones/**` (y talleres) están **untracked / fuera** del commit desplegado en `origin/deploy/render-free` (`3bae1af`). Spring Security niega rutas no cableadas o ausentes. Las correcciones recientes de notificaciones **no** están en la rama desplegada.

OTP / recuperación insegura: **no habilitada**. Neon y RF existentes: **intactos**.

---

## 2. Qué se implementó (esta sesión)

### Backend

- Puerto `PushNotificationSender` + adaptador `FcmPushSender` (Firebase Admin 9.4.3) + `NoOpPushSender` sin SA.
- API autenticada:
  - `POST /api/v1/dispositivos-push/registrar`
  - `POST /api/v1/dispositivos-push/desvincular`
- Tablas V24 (revisión, no aplicada en Neon): `dispositivo_push`, `outbox_push`.
- Outbox idempotente + worker `@Scheduled` (scheduling **independiente** de RF23).
- Encolado tras upsert PENDIENTE en RF46, solo si RF48 `mantenimiento=true` y `permiso_dispositivo=CONCEDIDO`.
- Tokens inválidos FCM → desactivación; sin Firestore / Realtime Database.

### Android

- Plugin Google Services + Firebase Messaging BOM.
- `MycarFirebaseMessagingService` + canal local.
- `PushTokenSync` en login/validate y desvínculo en logout.
- Deep link: extras → Notificaciones o Alertas (`id_vehiculo` + `id_alerta`).
- Solicitud `POST_NOTIFICATIONS` (API 33+).

### Documentación

- `_tmp_rf_extract/neon_08nov/MIGRACION_V24_FCM_REVISION.md`
- `_tmp_rf_extract/neon_08nov/CONFIG_CLOUDFLARE_CRON_RF23.md` (solo doc; sin Worker desplegado)

### Corrección colateral mínima

- Eliminado duplicado erróneo `backend/vehiculos/dto/ConsultaRegistroVehiculoDao.java` (bloqueaba compilación).

---

## 3. Pruebas

Ejecutadas **aparte** del Dockerfile (`maven.test.skip=true`):

```text
mvnw -Dtest=DispositivoPushServiceTest,OutboxPushServiceTest,NotificacionInternaServiceTest test
```

| Suite | Resultado |
|-------|-----------|
| `DispositivoPushServiceTest` | PASS |
| `OutboxPushServiceTest` | PASS |
| `NotificacionInternaServiceTest` | PASS |

**No** se enviaron push a usuarios reales (sin SA → NoOp).  
Colateral: se corrigió compilación de tests de vehículos desfasados (constructores) para poder compilar el módulo de test.

---

## 4. Intervención requerida (usuario)

1. **Firebase Service Account (obligatorio para push real desde Render)**  
   - Consola Firebase → Project settings → Service accounts → Generate new private key.  
   - En Render → Environment (secretos, no chat):  
     - `MYCAR_FCM_CREDENTIALS_BASE64` = Base64 del JSON SA  
     - o montar archivo + `MYCAR_FCM_CREDENTIALS_PATH`  
   - Opcional local: misma variable / path.

2. **Aplicar V24 en Neon** tras revisar `MIGRACION_V24_FCM_REVISION.md` (Flyway off en Render; SQL manual + alinear `flyway_schema_history` si se desea).

3. **Desplegar** en `deploy/render-free` al menos:  
   - `backend/notificaciones/**`  
   - `backend/push/**`  
   - V23 (si Neon aún no tiene notificacion) ya debe estar en Neon histórico; V24 nuevo  
   - Android release con FCM cuando quieras probar en dispositivo

4. **No** pegar el JSON SA en el chat; usar env de Render / archivo local ignorado por git.

---

## 5. ¿FCM funciona desde Render?

**No todavía.** Código listo en working tree; Render sigue en commit sin notificaciones/push; sin tablas V24; sin SA → Admin = NoOp.

---

## 6. Qué falta para alertas automáticas (RF23)

Documentado en `CONFIG_CLOUDFLARE_CRON_RF23.md`:

- Endpoint interno autenticado por secreto (aún no implementado).
- Worker Cron Cloudflare Free.
- Mantener RF23 off en Render hasta validar efectos.
- No activar cron externo en esta entrega.

---

## 7b. Continuación (autorización V24 + publish)

| Paso | Estado |
|------|--------|
| SA env `MYCAR_FCM_CREDENTIALS_BASE64` en Render | Configurado por usuario (valor no leído) |
| V24 ensayo Docker | OK |
| Backup Neon schema-only | OK (`backups/neon_mycar_schema_*.sql`) |
| V24 Flyway en Neon (autorizado) | **OK** — history V24 + tablas presentes (32) |
| Commit + push `deploy/render-free` | **OK** `245414b` (sin secretos) |
| Docker build local FCM | **OK** BUILD SUCCESS |
| Render imagen nueva | **Pendiente** — live sigue con notificaciones/push en **403** (vehículos 401); hace falta Manual Deploy o esperar auto-deploy |
| Prueba dispositivo `/dispositivos-push/probar` | Bloqueada hasta imagen nueva + app con token |

## 7. Estado FCM

### **PARCIAL** (Neon V24 listo; Render aún sin imagen FCM)

| Criterio | Estado |
|----------|--------|
| Diseño / código backend+Android | Hecho (local) |
| Tests unitarios push | Ver corrida |
| SA Firebase en Render | Pendiente usuario |
| V24 en Neon | Pendiente revisión/aplicación |
| Deploy Render con notificaciones+push | Pendiente |
| Envío real a dispositivos | Bloqueado hasta lo anterior |
| Cron RF23 | Solo documentado |

Cuando SA + V24 + deploy estén OK → revalidar registro token + outbox con cuenta de prueba (no usuarios reales).
