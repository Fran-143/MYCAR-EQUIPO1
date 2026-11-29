# Integración segura hardening P1 sobre `deploy/render-free`

**Estado:** rama integrada lista · **NO desplegada** · **NO mergeada** a `deploy/render-free`  
**Fecha:** 2026-11-29

## Producción preservada

| Ítem | Valor |
|------|-------|
| Remoto `origin/deploy/render-free` | `48c65fa` |
| Health prod | UP (`https://mycar-backend-1dxi.onrender.com/actuator/health`) |
| `actuator/env` | 403 (sin lectura de secretos) |
| Force push / reset --hard | **No** |
| Neon / secretos / plan Free | **Sin cambios** |

### Commits exclusivos de producción conservados (base)

Incluyen keep-alive (`48c65fa`, `9a30e64`), notifs/KM/alertas/push, planes sandbox/P14D, talleres/TIVe/SOAT, etc. (33 commits no presentes en la rama de cierre).  
**No se sobrescribió** `deploy/render-free`.

## Rama integrada

| Campo | Valor |
|-------|-------|
| Rama | `integracion/hardening-p1-sobre-render-free` |
| Base | `origin/deploy/render-free` @ `48c65fa` |
| Tip | `2b74ae1` |
| Remoto | `origin/integracion/hardening-p1-sobre-render-free` |

### Commits de integración

1. `b9ae5ec` — hardening P1 selectivo (outbox OMITIR, `/probar*`, fake fotos, MFA step-up).  
2. `2b74ae1` — ajuste test IDOR al constructor prod de `EliminacionVehiculoService`.

### Origen del hardening (referencia, no merge masivo)

- `ea48fa9` (cierre) → archivos backend listados abajo.  
- Tests: `DispositivoPushProbarGateTest`, `OutboxVigenciaResumenTest`, `IdorCruzadoUsuariosTest`.

### Método

Checkout selectivo de archivos desde `origin/cierre/desde-1.0.27-hardening` + props aditivos.  
**Sin** merge de tip `925b424` completo. **Sin** Android. **Sin** cambiar reglas planes.

### Conflictos

**Ningún conflicto de merge** (no hubo merge de historias).  
Único ajuste: constructor `EliminacionVehiculoService` en deploy exige `AlmacenamientoDocumentos` + `AlmacenamientoFotos` (el test de cierre usaba firma corta).

## Archivos tocados (solo backend)

- `EliminacionVehiculoDao` — OMITIR outbox **antes** de borrar junctions  
- `OutboxPushService` — junction vacío ≠ válido  
- `DispositivoPush*` + `PushSecurityConfiguration` — ADMIN + `mycar.fcm.probar-habilitado`  
- `AlmacenamientoFotos` / `FotosConfiguracion` — rechazo fake en hosting  
- `AdminSuscripcionesController` — MFA en `verificar`  
- `AdminIncidencias*Controller` — MFA en acciones faltantes  
- `application-render.properties` / `application.properties` — flags aditivos  
- Tests asociados  

**Conservados sin tocar:** KeepAlive, Cloudflare/cron props, sandbox ILIMITADA, P14D max 1, Flyway off, FCM worker reales.

## Migraciones

**Ninguna.** Flyway permanece conforme a Render (`enabled=false` vía perfil neon/render).

## Variables (verificar, no rotar)

Existentes: Neon, JWT, Brevo, FCM SA, Cron, MFA, Supabase URL/SECRET/buckets.  

Nuevas opcionales (default seguro):

- `MYCAR_FCM_PROBAR_HABILITADO` → default `false`  
- `MYCAR_FOTOS_RECHAZAR_FAKE` → default `true` en render  

Humano debe confirmar en Dashboard (sin pegar secretos):

- `MYCAR_FOTOS_MODO`  
- `MYCAR_DOCUMENTOS_MODO`  
- buckets privados  

## Compatibilidad Android

| APK | Veredicto |
|-----|-----------|
| **1.0.29 / 101** | Compatible — mismos contratos core que prod + hardening servidor |
| **1.0.27 / 99** | Compatible — flujos auth/vehículos/alertas/planes conservados |
| **1.0.8 / 79** | Compatible en core; planes/notifs tienen **extensiones aditivas** posteriores (no se eliminaron endpoints legacy en esta integración) |

No se generó APK. No se modificó Release 1.0.8.

## Pruebas en tip integrado

| Suite | Resultado |
|-------|-----------|
| Seguridad + alertas/mantenimiento/notifs/push (amplia) | **261 tests / 0 fail / 52 skip** (skips = IT locales sin JDBC/Docker) |
| IDOR `IdorCruzadoUsuariosTest` | **PASS** |
| Gate `/probar*` + Outbox vigencia | **PASS** |
| MFA + Registro IT con Postgres desechable | **NO ejecutado** — Docker Desktop daemon no disponible (`dockerDesktopLinuxEngine`) |
| Dependencia exacta para las 6 omitidas | Arrancar Docker + `MYCAR_RF01_TEST_*` / `MYCAR_RF02_TEST_*` (o `python scripts/test_rf02.py` + MFA) |

Neon producción: **no** usada.

## Supabase

**No validado en runtime.** Health UP; env/info 403. Blueprint declara supabase; sin evidencia Dashboard. Fotos **no** desactivadas. Con tip integrado, si queda fake: rechazo claro en hosting.

## Despliegue

**NO ejecutado.** Bloqueos:

1. Falta **autorización expresa** para actualizar Render.  
2. Supabase Dashboard **no confirmado**.  
3. IT MFA/Registro con PG desechable **pendiente** (Docker off).

### Procedimiento cuando se autorice

1. Anotar SHA desplegado actual (`48c65fa` u otro verificado en Render Events).  
2. Confirmar modos Supabase.  
3. Render → Manual Deploy desde rama `integracion/hardening-p1-sobre-render-free` @ `2b74ae1` (o tip actualizado).  
4. **No** force-push a `deploy/render-free`; opcional PR/merge FF **después** de smoke OK.  
5. Health + smoke post-deploy.  
6. Rollback: redeploy `48c65fa`.

## Rollback

Redeploy commit **`48c65fa`** en Render. Mantener APK 1.0.29 en Samsung. Sin tocar Neon ni secretos.
