# Informe Samsung + cierre validación MyCar 1.0.29

**Fecha:** 2026-11-29  
**Rama:** `cierre/desde-1.0.27-hardening`  
**Commit base validación:** `3668669` (+ docs de este informe)  
**Dispositivo:** Samsung SM_A356E (`RFCX406KNYW`)

---

## A. APK 1.0.27 respaldada

| Campo | Valor |
|-------|-------|
| Origen | `adb pull` del Samsung (antes del update) |
| Permanente | `C:\Proyectos\MyCar-respaldo-permanente\apk\MyCar-v1.0.27-vc99-ORIGINAL-samsung.apk` |
| SHA-256 | `0538A90165D8C2BFDE353FBF58408449E6725CB2625F4FC41593A6528DD4635A` (**match histórico**) |
| versionCode / Name | 99 / 1.0.27 |
| Firma | CN=MyCar Release · cert `b71e6b47…574345fd` |
| Tag/rama respaldo | `v1.0.27` + `respaldo/mycar-v1.0.27-validada` **intactos** |
| Draft GitHub Release | **Sigue draft=true**; assets ahora incluyen APK original + SHA (no publicado) |

## B. APK 1.0.29 verificada

| Campo | Valor |
|-------|-------|
| Artefacto | `android/app/build/outputs/apk/release/app-release.apk` |
| SHA-256 | `99FEC41ED792AEBF02F0B0731A7B90AC66C92F493E2A9A6A2EC3E06258FA53DA` |
| Instalada en Samsung | **Mismo SHA** (pull post-update) |
| Firma | **Misma** CN=MyCar Release / mismo cert |

## C. Resultado instalación Samsung

`adb install -r` → **Success**  
Antes: 1.0.27/99 → Después: **1.0.29/101**  
Datos de sesión **conservados** (sin uninstall / sin clear).

Nota: al abrir tras update, Android mostró “Aplicación pausada por Ahorro de energía máximo” → “Reanudar temporalmente” (sistema Samsung, no fallo MyCar).

## D. Pruebas visuales/funcionales ejecutadas (evidencia UI)

Carpeta: `evidencias/cierre/samsung_1.0.29/`

| Pantalla | Evidencia | Resultado |
|----------|-----------|-----------|
| Inicio | `04_resumed` / `24_home` | Hola Fran, Corolla ABC589, Principal, 420 km, alertas |
| Vehículos | `30_vehiculos` | Lista 1 activo, SOAT vigente, TIVE, Compartir |
| Historial | `31_historial` | Mantenimientos/KM/Talleres, registro aceite 28/11 |
| Alertas | `32_alertas` | Programar, VENCIDA frenos, Anular/Realizado |
| Detalle vehículo | `33_detalle_vehiculo` | SOAT/TIVE, km 420, editar/actualizar |
| Notificaciones | `34_notificaciones` | Bandeja con avisos mantenimiento |
| Perfil | `35_perfil` | Fran, Plan Premium **PREMIUM_SANDBOX_ACTIVA**, Planes, Licencia, Soporte |

**No ejecutado en dispositivo (requiere interacción/datos ficticios o backend nuevo):** crear cuenta nueva, OTP end-to-end, recuperación, MFA admin, eliminación definitiva de vehículo de prueba, PDF share completo, push FCM controlado, subida foto durable.

## E. Funcionalidades conservadas (observadas)

Inicio, vehículos, principal, km, historial/mantenimiento, SOAT, TIVE, alertas, notificaciones, perfil, planes/sandbox, licencia/soporte accesibles, compartir en listado.  
**No** se desactivó Crear cuenta ni sandbox.

## F. Sandbox

Perfil muestra **PREMIUM_SANDBOX_ACTIVA** → sandbox académico **operativo** en dispositivo contra backend actual.

## G. Prueba gratuita

No se forzó un ciclo nuevo de 14d en esta sesión (evitar mutar cuenta real). Código tip conserva P14D/max 1. **Pendiente** prueba con cuenta ficticia.

## H. Push

| Capa | Estado |
|------|--------|
| Bandeja interna en app | **Visible** (notificaciones con contenido) |
| Correcciones outbox/`probar*` del tip 1.0.29 | **En código de la rama; NO desplegadas en Render** |
| Validar push fantasma post-eliminación / gate probar* en prod | **Pendiente deploy** |

No declarar validadas en producción las correcciones de servidor no desplegadas.

## I. IDOR

- Unitario A≠B: **APROBADO** (suite previa + 108 tests).  
- HTTP aislado Postgres desechable: **no ejecutado** (sin `MYCAR_TEST_JDBC_URL` en esta máquina). Procedimiento: `scripts/idor_http_aislado.ps1` + `SesionVehiculosIntegrationTest`.  
- Contra Render: **no ejecutado** (requiere autorización).

## J. Supabase

- Health Render UP; endpoints protegidos 403 sin auth.  
- `actuator/env` 403 → **no** se leyó modo efectivo.  
- Código tip: default fake + `rechazar-fake-en-hosting=true` en render props.  
- **Persistencia real NO confirmada.** Checklist humano: ver `MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` en dashboard.  
- Función fotografías **no desactivada**.

## K. Backend compatible

APK 1.0.29 habla con Render actual (sesión OK, listados OK).  
Hardening servidor (outbox, probar*, fake reject, MFA gaps) requiere **deploy de esta rama**.  
Compat 1.0.27/1.0.8: contratos principales no rotos; features nuevas (marcarTodas) solo en app ≥ companions 1.0.29.

## L. Riesgos pendientes

1. Supabase no confirmado (posible fake en Free).  
2. Correcciones servidor no en prod.  
3. E2E push / eliminación / OTP / prueba 14d con datos ficticios.  
4. IDOR HTTP aislado no corrido aquí.  
5. Ahorro de energía Samsung puede suspender la app.

## M. Documentación

Este informe + `VALIDACION_FINAL_1.0.29.md` + `SAMSUNG_UPDATE_1.0.29.md` + plan deploy.

## N. Falta para autorizar Render

1. Confirmar env fotos/docs (supabase o aceptación fake+rechazo).  
2. Deploy tip `cierre/desde-1.0.27-hardening` con rollback anotado.  
3. Smoke post-deploy: health, login, alerta, outbox, eliminar vehículo **de prueba**.  
4. OK humano explícito.

## O. Falta para publicar GitHub Release

1. Completar N.  
2. E2E Samsung post-deploy push/eliminación.  
3. Draft/release **nueva** para 1.0.29 (no tocar v1.0.8 ni publicar v1.0.27 draft como “segura” sin texto claro).  
4. OK humano.

## P. Veredicto

**CANDIDATA 1.0.29 INSTALADA Y FUNCIONALMENTE OPERATIVA EN SAMSUNG (núcleo UI/datos).**  
**NO RELEASE VALIDADA** hasta deploy compatible + Supabase confirmado + pruebas push/eliminación/IDOR HTTP aislado.

Conservación: sandbox activo, sesión/datos intactos, sin uninstall, sin cambiar reglas.
