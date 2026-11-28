# Conservación de funcionalidades y reglas de negocio

**Fecha:** 2026-11-28  
**Rama:** `cierre/mycar-release`

## VERIFICACIÓN DE CONSERVACIÓN DE FUNCIONALIDADES

| Módulo | Resultado | Evidencia |
|--------|-----------|-----------|
| Registro de cuentas | **OPERATIVO (conservado)** | `RegistrationScreen` «Crear cuenta» sin cambios de flujo |
| OTP | **OPERATIVO (conservado)** | Sin cambios en verificación |
| Política y consentimiento | **OPERATIVO (conservado)** | Política 1.0 académica; 1.1 solo propuesta (no activada) |
| Login y recuperación | **OPERATIVO (conservado)** | Sin cambios |
| Plan Free | **OPERATIVO (conservado)** | Reglas cupo intactas |
| Plan Premium | **OPERATIVO (conservado)** | Sandbox UI + backend enabled |
| Sandbox académico | **OPERATIVO (conservado)** | `mycar.planes.sandbox.enabled=true` en render |
| Prueba gratuita 14d | **OPERATIVO (conservado)** | `P14D`, max 1, enabled |
| Aprobación administrativa | **OPERATIVO (reforzado MFA)** | Misma función; más step-up |
| Push reales | **OPERATIVO (conservado)** | Solo restringidos endpoints técnicos `/probar*` |
| Eliminación vehículo | **OPERATIVO (bugfix outbox)** | Misma API; orden purga corregido |

## Tabla no-regresión (cambios de esta rama)

| Módulo | Antes | Cambio | Después | Prueba | Regresión |
|--------|-------|--------|---------|--------|-----------|
| Outbox/eliminación | Junction borrado antes → riesgo push fantasma | OMITIR primero; junction vacío no envía | Outbox OMITIDO | `OutboxVigenciaResumenTest` PASS | No |
| Push prueba | USER autenticado podía `/probar` | ADMIN + flag | User normal 403; push real OK | `DispositivoPushProbarGateTest` PASS | No (técnico) |
| Fotos hosting fake | Podía “guardar” efímero | Rechazo claro en subida si fake+flag | App arranca; error en upload | Compila + config | No (resto OK) |
| Admin MFA | Algunas mutaciones sin step-up | exigirMfa en aceptar/iniciar/verificar/VIN | Misma acción con MFA | Compila | No |
| Android backup | allowBackup true | false + FCM noBackup | Misma app | Manifest | No |
| Sandbox UI | Ya decía simulado | Texto reforzado cobro | Mismo flujo | UI | No |

## Reglas de negocio no alteradas

- Prueba gratuita: **14 días**, una por cuenta.  
- Free: **máx. 1 vehículo ACTIVO**.  
- `activacion-inmediata` default **false** (sigue aprobación admin).  
- Ventana push Lima 05:00–21:59.  
- Política activa: **1.0** (1.1 no activada).
