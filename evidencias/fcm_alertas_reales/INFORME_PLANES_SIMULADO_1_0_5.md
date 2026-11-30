# Informe — Pagos simulados en APK release (MyCar 1.0.5)

**Fecha:** 2026-11-25  
**Veredicto:** MÓDULO INTEGRADO EN RELEASE — pruebas API OK; instalación Samsung pendiente (adb offline)

---

## A. Ubicación del módulo existente

**Android**
- `android/app/src/main/java/com/mycar/app/features/planes/` (UI, VM, API, DTOs)
- Entrada: Perfil → «Planes y suscripción»
- Export historial → «Ver planes»

**Backend**
- `backend/src/main/java/backend/planes/`
- `POST /api/v1/suscripciones/solicitudes/pago-simulado`
- `POST /api/v1/suscripciones/solicitudes/prueba-gratuita`
- Admin: `/api/v1/admin/suscripciones/**`

**Tablas:** `plan`, `suscripcion`, `solicitud_suscripcion`, `operacion_pago_prueba`, `suscripcion_evento`

## B. Cómo funcionaba antes

- Catálogo y «Mi suscripción» visibles en release.
- CTAs de contratación solo con `BuildConfig.LOCAL_TEST_TOOLS` (hotfix sidecar).
- Release mostraba «Próximamente».
- Render: `mycar.planes.sandbox.enabled=false` + `sandboxOperativo()` exigía también `local-test`.

## C. Por qué no estaba en release

1. UI gated por `LOCAL_TEST_TOOLS=false` en release.  
2. Backend Render desactivaba sandbox.  
3. Plan PREMIUM en Neon sin `contratacion_sandbox_habilitada` / precio demo.

## D. Cambios realizados

1. Android: CTAs visibles en release; banner «Pago simulado — Proyecto académico»; pantalla de confirmación con «Confirmar simulación»; cancelar no llama al backend.  
2. Backend: `sandboxOperativo()` solo depende de `mycar.planes.sandbox.enabled` (no de local-test).  
3. `activacion-inmediata=true` en Render: simulación → Premium con mismas vigencias (P30D) sin cobro.  
4. Neon: PREMIUM con precio demo PEN 1.00, sandbox habilitado.  
5. Deploy `7bae4b9` → `deploy/render-free`.  
6. APK **1.0.5 / 76** (no sobrescribe 1.0.4).

## E. Flujo Free → Premium

Perfil → Planes → Probar Premium → resumen → Confirmar simulación → backend activa Premium (PAGO_SANDBOX) → UI/cupo actualizados.

## F. Simulación

Sin pasarela, sin tarjeta/CVV, sin Yape/Plin. Comprobante conceptual: SIMULADO · SIN VALIDEZ DE PAGO.

## G. Sin cobros reales

Confirmado por diseño y textos. `mercadopago.test.enabled=false` en Render.

## H. Persistencia

Tras simulación QA: `plan=PREMIUM`, `modalidad=PAGO_SANDBOX`, `fin` ~+30d. Relogin conserva Premium.

## I. Límites / RF62

- FREE: max 1 registrado (código).  
- PREMIUM: max 20.  
- Tras simulación QA: cupo `2/20`, `puedeRegistrar=true`.  
- Vehículos ELIMINADO no cuentan como vigentes (RF62 previo). Suscripción no se altera al eliminar vehículo.

## J. Pruebas aprobadas (API / cuenta QA)

1. Catálogo Free+Premium + flags sandbox.  
2. `puedeContratarSandbox=true`.  
3. `pago-simulado` → solicitud `APROBADA`.  
4. Premium activo.  
5. Relogin persistente.  
6. Cupo Premium 20.  
7. Segundo POST → 409 (sin duplicar).  
8. Cancelar en UI = no POST (confirmación previa).  
9. Sin campos bancarios en flujo.  
10. Release build incluye CTAs (código 1.0.5).

## K. Pendientes

- Instalar 1.0.5 en Samsung (adb offline) y recorrer UI visual.  
- Prueba gratuita end-to-end en UI (API habilitada).  
- GitHub Release oficial (no publicar aún).

## L. Backend

Commits: `7bae4b9`. Props Render: sandbox + prueba + activación inmediata + vencimiento-job.

## M. Render

Health UP; catálogo `sandboxLocalDisponible=true` verificado post-deploy.

## N. Versión Android

**1.0.5** / **versionCode 76** / `com.mycar.app`

## O. Ruta APK

`C:\Proyectos\MyCarEquipo1-talleres-apk\dist\release\MyCar-v1.0.5-release.apk`

## P. SHA-256

`AAAB66CC0FE513FAFA9A42FAD3B986501AD8FFAD8F25A178312C7C0B7AE12283`

## Q. Firma

Release keystore del proyecto (mismo que 1.0.4). Verificar con `apksigner`/`jarsigner` local si hace falta reimprimir CN.

## R. Veredicto

**Simulación académica Premium integrada en release y backend Render.**  
APK 1.0.5 lista; instalación en dispositivo pendiente de USB. No GitHub Release.
