# Preparación de despliegue FCM (hotfix v63) — SIN EJECUTAR

Fecha: 2026-11-25 America/Lima. Autorización de deploy: **pendiente**.

## 1. Estado del código

| Componente | Ubicación | En git working tree | En Render / CF desplegado |
|---|---|---|---|
| `FcmPushSender` + `channelId` | `backend/.../fcm/FcmPushSender.java` | Sí (local) | **No** (falta push a `deploy/render-free` + deploy) |
| Android canal / RF48 / onNewToken | `MycarPushChannels`, `PushTokenSync`, FMS, MainActivity | Sí + APK v63 en Samsung | N/A (cliente) |
| Worker timeouts | `cloudflare/mycar-alertas-cron/wrangler.toml` | Sí | **No** (`wrangler deploy` pendiente) |

Branch de trabajo: `feat/tive-soporte-vin` (y worktree `C:\Proyectos\MyCarEquipo1` en `deploy/render-free`, 47 commits detrás de origin).

## 2. Backend Render — cambios a publicar

Archivo único crítico para FCM:

- `backend/src/main/java/backend/push/fcm/FcmPushSender.java`
  - `AndroidConfig` HIGH
  - `AndroidNotification.channelId = mycar_alertas`
  - data `titulo`/`cuerpo` redundantes para foreground
  - `SENDER_ID_MISMATCH` → `TOKEN_INVALIDO`

Variables de entorno (ya esperadas en Render; **no rotar** sin ops):

| Variable | Uso |
|---|---|
| `MYCAR_FCM_CREDENTIALS_BASE64` (o JSON/PATH) | SA Firebase Admin |
| `mycar.fcm.habilitado=true` | Perfil `render` |
| `MYCAR_CRON_SECRET` | Auth Cloudflare → interno |

### Estrategia de publicación sugerida

1. Cherry-pick / copiar solo el diff de `FcmPushSender.java` a la rama que Render construye (`deploy/render-free` o la configurada en el servicio).
2. Commit aislado: `fix(push): channel_id FCM y errores permanentes`.
3. Push + esperar deploy Render Free (health UP).
4. Smoke: `GET /actuator/health` tras wake.

### Reversión

- Revert del commit en la rama de deploy + redeploy.
- Alternativa de emergencia: `mycar.fcm.habilitado=false` (cae a NoOp; **deja de enviar push**). Preferible revert del sender.

## 3. Cloudflare Worker

Diff local en `wrangler.toml`:

```toml
MAX_ATTEMPTS = "6"       # antes 4
RETRY_BASE_MS = "10000"  # antes 8000
FETCH_TIMEOUT_MS = "45000" # antes 25000
```

Crons **sin cambio**: `10 5 * * *` (00:10 Lima), `0 10 * * *` (05:00 Lima).

Secretos (Dashboard / `wrangler secret`; no en git):

- `CRON_SECRET` ≡ `MYCAR_CRON_SECRET` en Render

### Publicación (cuando autoricen)

```bash
cd cloudflare/mycar-alertas-cron
npx wrangler deploy
```

No usar `POST /run` como prueba de cron: fuerza `SIMULAR`. Cron real: logs `scheduled-push` / `scheduled-eval`.

### Reversión

```bash
# Restaurar valores 4 / 8000 / 25000 en wrangler.toml y redeploy
# o rollback de versión en Cloudflare Dashboard
```

Duplicados: el outbox usa `clave_idempotencia` + `FOR UPDATE SKIP LOCKED`; más reintentos de wake **no** deben crear pushes duplicados si el despacho ya marcó `ENVIADO`.

## 4. Prueba FCM controlada (post-deploy)

1. Samsung con hotfix v63 (o superior) apuntando al backend con FCM real.
2. Login cuenta de prueba **existente en ese backend**.
3. Confirmar RF48 `permiso_dispositivo=CONCEDIDO` (v63 lo sincroniza al sesión si OS granted).
4. `POST /api/v1/dispositivos-push/probar` con Bearer (solo tokens del usuario).
5. Verificar bandeja: foreground / background / recientes / lockscreen + tap.

Script existente (interactivo, no imprime secretos):

`C:\Proyectos\MyCarEquipo1\scripts\fcm_probar_dispositivo.ps1`

## 5. Bloqueo actual de prueba real (actualizado 2026-11-25)

| Prueba | Resultado |
|---|---|
| Login fixture local `rf.activa@mycar.test` | **200** en `:8081` |
| Login mismo fixture en Render | **401** (fixtures no sembrados en Neon/Render) |
| `POST .../dispositivos-push/registrar` local | **200** `{"ok":true}` (JSON vía `ConvertTo-Json`; PowerShell quote-mangling → falso 403) |
| `POST .../dispositivos-push/probar` local | **503** `FCM_NO_CONFIGURADO` (esperado: `mycar.fcm.habilitado=false`, sin SA en `.env`) |
| SA / `MYCAR_FCM_*` en `.env` local | **ausente** |
| Worker CF desplegado | Último deploy listado ~**2026-11-12**; vars `MAX_ATTEMPTS=6` / timeouts **solo en working tree** |
| `FcmPushSender` channel_id en `deploy/render-free` | **No** (rama 47 commits detrás; sender sin `AndroidConfig`/`channelId`) |

### Fixes locales de esta sesión (código, no deploy)

- `PushSecurityConfiguration`: `anyRequest().authenticated()` (alineado a RF43).
- `RegistrationSecurityConfiguration`: `permitAll` en `/error` (evita 403 vacío al enmascarar errores MVC).
- `ErroresDispositivoPushController`: respuestas JSON para 401/400/503 de push.
- `PushSenderBeanSelectionTest`: actualizado a `@Lazy` FCM → **PASS**.

### Para desbloquear entrega real (requiere autorización)

1. Publicar `FcmPushSender` (+ security/error handlers si se desea) en rama Render.
2. `npx wrangler deploy` del worker con timeouts nuevos.
3. Cuenta de prueba **existente en Neon** + token FCM del Samsung v63 + `POST /probar` contra Render.
4. Evidencia Samsung FG/BG/recientes/lock + tap; logs CF `scheduled-push` (no `POST /run`).
