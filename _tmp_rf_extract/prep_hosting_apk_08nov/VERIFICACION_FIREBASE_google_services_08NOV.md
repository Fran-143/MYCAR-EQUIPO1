# Verificación Firebase — google-services.json (08NOV)

**Modo:** solo verificación; sin cambios de código ni integración FCM.

## 1) Ubicación

| Comprobación | Resultado |
|--------------|-----------|
| Ruta esperada | `android/app/google-services.json` |
| Archivo presente | **SÍ** |

## 2) Identificador de paquete

| Campo | Valor |
|-------|--------|
| `client[].android_client_info.package_name` | **`com.mycar.app`** |
| `applicationId` / `namespace` en Gradle | `com.mycar.app` |
| Coincide | **SÍ** |

Project ID Firebase (no secreto): `mycar-df81b`.

## 3) Android — qué falta para FCM (aún no implementar)

- Plugin Gradle `com.google.gms.google-services` (root + `app`)
- Dependencia `firebase-messaging` (BOM Firebase recomendado)
- `FirebaseMessagingService` + canal de notificación
- Registro/renovación de token → API backend
- Deep link / extras al tocar la notificación
- (Opcional CI) mecanismo para inyectar `google-services.json` sin commitearlo

Hoy: **cero** referencias Firebase/FCM en `android/`.

## 4) Backend — qué hará falta para enviar push

- Credencial **service account** JSON (solo servidor; no en APK)
- Cliente FCM HTTP v1 detrás de adaptador `PushNotificationSender`
- DDL: `dispositivo_push` + `outbox_push` (columna `proveedor`)
- API autenticada de registro de token
- Worker `@Scheduled` gated por RF48; encolar afterCommit desde hooks MANT
- Flag `mycar.push.habilitado` + secret path/env del SA
- **No** poner FCM dentro de RF46/47/48

Hoy: **cero** deps/código Firebase en `backend/`. SA: **no** encontrado en el repo (correcto por ahora).

## 5) Adaptador intercambiable (diseño a respetar)

```
RF22-24 → notificacion interna (RF46) + outbox
outbox worker → RF48 gate → PushNotificationSender → FcmPushSender
```

RF46/47/48 no se reconstruyen; FCM no entra en reglas de negocio.

## 6) Secretos / repositorio

| Control | Estado |
|---------|--------|
| `.gitignore` → `**/google-services.json` | **Presente** (raíz) |
| `.gitignore` → `**/service-account*.json` | **Presente** |
| `.gitignore` → `*.jks` / `keystore.properties` / `.env` | **Presente** |
| Service account en árbol del proyecto | **No encontrado** (bien) |

**Nota:** `google-services.json` incluye `api_key` de cliente Android (restringible por package/SHA en Google Cloud). Aunque suele ir en la app, aquí está **ignorado por git** — correcto para no subirlo al remoto. En CI/build local debe existir el archivo en `android/app/` sin versionarlo.

No se listan valores de claves en este informe.

## Listo vs falta

**Listo**

- Registro Firebase package `com.mycar.app`
- Archivo en `android/app/`
- `package_name` coincide con `applicationId`
- Gitignore bloquea `google-services.json` y `service-account*.json`

**Falta (cuando autorices implementación)**

- Gradle/plugin + deps FCM Android
- MessagingService, canal, registro token, deep link
- Backend: SA, adaptador, outbox, API tokens, worker
- SA FCM entregado por canal seguro (aún no en máquina/proyecto)
- Hosting HTTPS + APK release con URL real (fuera de este check)

**No hecho en esta pasada:** modificar código, plugins, ni implementar FCM.
