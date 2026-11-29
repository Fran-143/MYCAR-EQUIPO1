# MyCar v1.0.27 — Versión funcional de referencia (DRAFT)

**Estado:** borrador de respaldo / auditoría — **NO** publicada como release segura.  
**Tag propuesto:** `v1.0.27` → commit de código `d6a8ab83564e11753504515dccc8dd61165ff202`  
**Rama:** `respaldo/mycar-v1.0.27-validada` (tip docs `2f3c70c`)

## Qué es esta versión

Referencia funcional probada por el propietario del proyecto (funcionamiento satisfactorio).  
`versionName` **1.0.27**, `versionCode` **99**, `applicationId` `com.mycar.app`.

## APK

| Concepto | Valor |
|----------|-------|
| SHA-256 del binario medido en auditoría | `0538A90165D8C2BFDE353FBF58408449E6725CB2625F4FC41593A6528DD4635A` |
| Disponibilidad del binario original en este draft | **Pendiente de recuperación** (archivo local sobrescrito por build 1.0.28; Samsung no conectado) |
| Recompilación | **No** se adjunta como si fuera el original |

Cuando se recupere el APK desde el dispositivo, adjuntarlo aquí y verificar el SHA.

## Características (conservadas)

Registro, OTP, login, recuperación, política académica, vehículos, km, mantenimientos, SOAT, TIVE, licencia, talleres, alertas, notificaciones, push, planes Free/Premium, sandbox académico, prueba 14 días, aprobación admin, eliminación definitiva, PDF, admin/MFA.

## Seguridad

Pendiente de auditoría de cierre e integración **selectiva** de hardenings de 1.0.28 (`b9b4876`).  
Ver: `docs/respaldo/AUDITORIA_1.0.27.md` y `COMPARATIVA_1.0.27_vs_1.0.28.md`.

## Importante

- No sustituye ni altera la Release publicada **v1.0.8**.  
- No declarar esta draft como distribución pública verificada hasta E2E + hardenings + OK humano.
