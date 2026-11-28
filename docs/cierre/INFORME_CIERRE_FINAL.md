# Informe de cierre final — MyCar

**Fecha:** 2026-11-28  
**Rama:** `cierre/mycar-release`  
**Commits de cierre seguridad/versión:** `b9b4876` → `6311990`  
**Veredicto:** **RELEASE CANDIDATA CON VALIDACIONES PENDIENTES**

---

## 1. Resumen ejecutivo

Se cerró el plan de seguridad P1 sin desactivar funcionalidades académicas ni reglas de negocio aprobadas. La APK candidata **1.0.28 (versionCode 100)** se construyó localmente. No se sobrescribió la Release/APK **1.0.8** publicada. No se desplegó backend ni se activó política 1.1 (requieren OK humano).

---

## 2. Correcciones aplicadas (mínimas)

| ID | Defecto | Cambio | Funcionalidad de usuario |
|----|---------|--------|--------------------------|
| C6 | Push fantasma post-eliminación RF65/código RF62 | OMITIR outbox antes de borrar junction; junction vacío ⇒ no vigente | Eliminación definitiva **conservada** |
| C3 | Abuso endpoints `/probar*` | ADMIN + flag técnico | Push reales / FCM / outbox **intactos** |
| C4 | Fake storage “éxito” en hosting | Rechazo explícito en subida si fake+flag | Arranque OK; no se apaga fotos |
| C8 | MFA gaps admin | Step-up en aceptar/iniciar/verificar/revisión VIN | Mismas acciones; más protección |
| P2 | Backup/FCM en cleartext prefs | `allowBackup=false` + token en noBackup | App igual; menos fuga local |
| Rel | Versioning | 1.0.28 / vc 100 | Candidata; no toca 1.0.8 |

---

## 3. APK candidata

| Campo | Valor |
|-------|-------|
| versionName | 1.0.28 |
| versionCode | 100 |
| Artefacto | `android/app/build/outputs/apk/release/app-release.apk` |
| Tamaño | 6 894 558 bytes |
| SHA-256 | `F3DB311EFDA2F5FB489DDB09A0DC8C7BC6611DE7966287E5E8868B48422CBA85` |
| Build | `assembleRelease` OK 2026-11-28 |
| Tag/Release GitHub 1.0.8 | **No modificado** |

Copia de evidencia: `evidencias/cierre/app-release-1.0.28-vc100.apk` (si se generó en este cierre).

---

## 4. Pruebas ejecutadas

| Suite | Resultado |
|-------|-----------|
| `OutboxVigenciaResumenTest` | PASS |
| `DispositivoPushProbarGateTest` | PASS |
| `OutboxPushServiceTest` (ajuste stub EXISTS) | PASS |
| Compilación backend módulos touchados | OK |
| `assembleRelease` Android | BUILD SUCCESSFUL |

**No inventado:** E2E Samsung físico — **PENDIENTE**. IDOR A≠B live — **PENDIENTE**.

---

## 5. Documentación de cierre

| Documento | Estado |
|-----------|--------|
| `REGISTRO_INICIAL.md` | Hecho |
| `EQUIVALENCIAS_RF.md` | Hecho (RF65 Excel ↔ RF62 código; RF44↔RF43) |
| `CAMBIOS_IMPLEMENTADOS.md` | Hecho |
| `CONSERVACION_FUNCIONALIDADES.md` | Hecho |
| `PENDIENTES_DE_APROBACION.md` | Hecho |
| `RELEASE_CANDIDATE.md` | Hecho |
| Este informe | Hecho |

---

## 6. Pendientes (no ocultos)

1. E2E Samsung (push, alertas, eliminación, planes) — humano/dispositivo.  
2. Suite IDOR A≠B automatizada amplia.  
3. Confirmación env Supabase real en hosting (hoy fake+rechazo seguro).  
4. Deploy backend a Render — **solo con autorización**.  
5. Publicar Release GitHub nueva — **solo con autorización** (sin tocar 1.0.8).  
6. Política Privacidad 1.1 — propuesta; **no activar** sin OK.  
7. WIP local no relacionado en working tree — **no mezclado** en commits de cierre.

---

## 7. CONSERVACIÓN DE FUNCIONALIDADES Y REGLAS DE NEGOCIO

| Módulo | Funcionalidad | Comportamiento antes | Cambio aplicado | Comportamiento después | Prueba | Resultado | Regresión | Estado final |
|--------|---------------|----------------------|-----------------|------------------------|--------|-----------|-----------|--------------|
| Auth | Registro cuentas | Crear cuenta + OTP | Ninguno de flujo | Igual | Conservación / UI intacta | OK | No | **CONSERVADO** |
| Auth | OTP | Verificación vigente | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Auth | Login / recuperación | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Auth | Política + consentimiento | 1.0 académica | Solo propuesta 1.1 en docs | 1.0 activa | Docs | OK | No | **CONSERVADO** |
| Vehículos | Alta/edición/principal | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Vehículos | ACTIVOS / INACTIVOS | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Vehículos | Eliminación definitiva (RF65/RF62) | API OK; outbox podía enviar fantasma | Orden OMITIR + vigencia junction | Misma eliminación; sin push fantasma | OutboxVigencia* | PASS | No | **MEJORADO** |
| KM | Kilometraje / correcciones | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Mant. | Mantenimientos / historial | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Docs | SOAT / TIVE / Licencias | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Talleres | Talleres | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Alertas | Estados / programación / sync | Operativo | Ninguno de regla | Igual | — | OK | No | **CONSERVADO** |
| Notifs | Internas + push reales | Operativo | Solo gate `/probar*` | Push productivos iguales | ProbarGate | PASS | No | **CONSERVADO** |
| Notifs | Recordatorios KM / RF48 prefs | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| Fotos | Privadas | Fake hosting podía “éxito” | Rechazo claro si fake+flag | Arranque OK; upload falla con mensaje | Config | OK | No | **PROTEGIDO** |
| Admin | Roles / MFA / aprobaciones | Aprobación Premium | MFA step-up adicional | Misma función + MFA | Compila | OK | No | **REFORZADO** |
| Planes | Free / Premium / 14d / sandbox | Habilitados | **Ninguna desactivación** | Iguales | Props render | OK | No | **CONSERVADO** |
| Pagos | Sandbox académico | Simulado | Etiqueta UI cobro simulado | Mismo sandbox | UI | OK | No | **CONSERVADO** |
| PDF | Export / share | Operativo | Ninguno | Igual | — | OK | No | **CONSERVADO** |
| VIN | Soporte / corrección | Operativo | MFA en revisión admin | Usuario igual; admin más MFA | — | OK | No | **CONSERVADO** |

### Cambios funcionales estrictamente necesarios

1. **Orden de purga outbox** al eliminar vehículo (bugfix seguridad/datos; no cambia contrato de eliminación).  
2. **Restricción técnica** de `/probar*` (no es flujo de usuario).  
3. **Rechazo de upload** con almacenamiento fake en hosting (evita falsa persistencia; no elimina módulo fotos).  
4. **MFA step-up** en mutaciones admin sensibles (misma capacidad, más control).  
5. **Backup Android off** + token FCM fuera de backup (hardening; UX igual).

Ninguna regla de cupos Free/Premium, duración 14 días, ventana push 05–21:59 Lima, ni política 1.0 fue alterada para “hacer pasar” auditoría.

---

## 8. Cumplimiento del principio de no regresión

- No se deshabilitó registro, sandbox, prueba 14d ni push reales.  
- No se sustituyó eliminación definitiva por baja lógica.  
- No se reemplazó storage por fake silencioso nuevo: se endureció el rechazo.  
- No se modificó working tree ajeno al cierre en los commits de seguridad/versión.  
- Veredicto honest: **no** es RELEASE VALIDADA hasta E2E + IDOR + deploy autorizado.
