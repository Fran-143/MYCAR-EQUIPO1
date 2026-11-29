# Respaldo MyCar v1.0.27 (versión funcional de referencia)

**Fecha de respaldo:** 2026-11-28 / 2026-11-29  
**Rama:** `respaldo/mycar-v1.0.27-validada`  
**Commit de código:** `d6a8ab83564e11753504515dccc8dd61165ff202`  
**Origen:** `feat/tive-soporte-vin` @ tip con `versionName=1.0.27` / `versionCode=99`  
**applicationId:** `com.mycar.app`

---

## 1. Identificación del código

| Campo | Valor |
|-------|-------|
| Commit | `d6a8ab8` — `fix(ops): keep-alive robusto y más capacidad para tráfico concurrente` |
| Fecha commit | 2026-11-28 15:46:20 -0500 |
| `versionName` en gradle | **1.0.27** |
| `versionCode` en gradle | **99** |
| Rama de origen | `feat/tive-soporte-vin` (también ancestro de `cierre/mycar-release`) |
| Worktree de respaldo | `C:\Proyectos\MyCar-respaldo-v1027` (no altera WIP de `cierre/mycar-release`) |

Este commit es el **primer commit del historial git** donde `build.gradle.kts` fija 1.0.27 / 99 (bump desde 1.0.26 / 98).

---

## 2. APK probada — estado de procedencia (honesto)

### Evidencia histórica (auditoría 2026-11-28)

Durante la auditoría de solo lectura se midió:

| Campo | Valor documentado |
|-------|-------------------|
| Ruta entonces | `android/app/build/outputs/apk/release/app-release.apk` |
| versionName / versionCode | **1.0.27 / 99** |
| applicationId | `com.mycar.app` |
| SHA-256 | `0538A90165D8C2BFDE353FBF58408449E6725CB2625F4FC41593A6528DD4635A` |
| Firma | `CN=MyCar Release, OU=MyCar, O=MyCar, L=Lima, ST=Lima, C=PE` |
| Cert SHA-256 | `b71e6b47bfd91d741433287d5750ca75d2f5909317ceaf6d88b9717b574345fd` |

Esa medición indica que el binario entonces presente en `outputs` correspondía a 1.0.27.

### Estado actual del binario (2026-11-29)

| Hecho | Detalle |
|-------|---------|
| APK con nombre `MyCar-1.0.27*.apk` en `dist/release` | **No existe** |
| SHA histórico `0538A901…` en disco | **No encontrado** (búsqueda en proyecto / dist / evidencias) |
| `app-release.apk` actual | **1.0.28 / vc 100**, SHA `F3DB311E…` (sobrescrito 2026-11-28 16:23) |
| Samsung USB / adb | **Sin dispositivo** al momento del respaldo → no se pudo extraer APK instalada |
| Relación código↔APK bit-idéntica | **No reconfirmable** sin el binario original |

**Conclusión:** el **código de referencia** de 1.0.27 está congelado en `d6a8ab8`. El **binario exacto** probado (SHA `0538A901…`) **no está disponible localmente** tras el build de 1.0.28.  
**No se presenta ninguna recompilación como si fuera la APK original.**

### Cómo recuperar el binario original

1. Conectar el Samsung con la app **sin desinstalar**.  
2. `adb shell dumpsys package com.mycar.app` → confirmar `versionName=1.0.27` / `versionCode=99`.  
3. `adb pull $(adb shell pm path com.mycar.app | cut -d: -f2)` → guardar como evidencia.  
4. Calcular SHA-256 y comparar con `0538A901…`.

---

## 3. Backend / ops asociados al tip 1.0.27

En `d6a8ab8` / `application-render.properties`:

- Sandbox académico: **enabled=true**
- Activación inmediata sandbox: default **false** (aprobación admin)
- Prueba gratuita: **enabled**, vigencia **P14D**, max **1**
- Keep-alive / Worker: cambios de capacidad en el mismo commit

Registro (`RegistrationSecurityConfiguration`): endpoints de registro/OTP **permitAll** (flujo académico operativo).

---

## 4. Relación con 1.0.28 (`cierre/mycar-release`)

Commits **posteriores** a `d6a8ab8` en la línea de cierre:

1. `b9b4876` — correcciones P1 seguridad (outbox, probar*, fotos fake, MFA admin, backup/FCM)  
2. `6311990` — bump a **1.0.28 / 100**  
3. `50adc26` — docs informe cierre  

Ver `docs/respaldo/COMPARATIVA_1.0.27_vs_1.0.28.md`.

**Política:** 1.0.27 = referencia funcional. 1.0.28 = candidata de seguridad **no sustituye** automáticamente a 1.0.27. Integración selectiva futura, sin cambiar reglas de negocio.

---

## 5. Funcionalidades congeladas (referencia)

Conservar el comportamiento de 1.0.27 para: registro, OTP, login, recuperación, política académica 1.0, vehículos (principal / activos / inactivos / eliminación definitiva), km, mantenimientos, SOAT, TIVE, licencia, talleres, alertas, notificaciones, push, recordatorios, fotos, soporte, admin, MFA, Free, Premium, sandbox, simulación pagos, prueba 14 días, aprobación admin, PDF.

No desactivar sandbox ni registro para “pasar” auditoría.

---

## 6. GitHub

- Repo: https://github.com/Fran-143/MYCAR-EQUIPO1  
- Rama esperada: `respaldo/mycar-v1.0.27-validada`  
- Tag `v1.0.27`: solo si libre y apunta a este commit; Release en **DRAFT**, sin publicar como “segura”.  
- Release `v1.0.8` publicada: **no modificar**.
