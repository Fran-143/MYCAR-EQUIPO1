# MYCAR — Auditoría de preparación FCM + APK distribuible

**Fecha:** 2026-11-08  
**Modo ejecutado:** solo plan / sin cambios de código de FCM ni outbox  
**Uso:** pegar o adjuntar a ChatGPT para revisión antes de autorizar implementación  

**Fuentes:**  
- `MyCar_63_RF_Maestra_Diagramas_RF46_RF47_Actualizados_08NOV2026.xlsx`  
- `MyCar_63_RF_Escenarios_Alternativos_Consolidados_Maestra_08NOV2026.xlsx`  
- `_tmp_rf_extract/audit_validacion_08nov_rf48/INFORME_FINAL_RF48_08NOV.md`  
- `_tmp_rf_extract/audit_validacion_08nov_rf46_47/INFORME_FINAL_RF46_RF47_08NOV.md`  
- Código `android/` + `backend/` (lectura)

---

## Veredicto

MyCar **no** puede recibir notificaciones push con la app cerrada hoy.  
RF46/47 (bandeja) y RF48 (preferencias + permiso OS) están listos; **faltan** FCM, tokens de dispositivo, outbox, worker, backend HTTPS público y APK release firmada.

RF48 **no** es push: solo consentimiento/categoría para un envío futuro.

---

## 1) Qué ya está preparado

| Capacidad | Estado |
|-----------|--------|
| Bandeja RF46 + marcar leída RF47 | LISTO |
| Preferencias RF48 (MANT/SOAT/KM + `permisoDispositivo`) | LISTO |
| `POST_NOTIFICATIONS` en guardar RF48 | LISTO |
| OFF ≠ silenciar avisos internos | LISTO |
| Hooks RF22–24 → `mycar.notificacion` | LISTO |
| `id_instalacion` en sesión (no es FCM) | LISTO |
| Debug APK + backend local `:8081` | LISTO |

---

## 2) Qué falta

| Pieza | Estado |
|-------|--------|
| Proyecto Firebase + `google-services.json` | AUSENTE |
| Dependencias FCM / Firebase Admin | AUSENTE |
| `FirebaseMessagingService` + canal tray | AUSENTE |
| Tabla/API `fcm_token` ↔ `id_instalacion` | AUSENTE |
| Outbox post-COMMIT + worker reintentos | AUSENTE |
| Gate RF48 solo en envío (no en upsert RF46) | AUSENTE |
| Deep link al tocar push | AUSENTE |
| Backend HTTPS fuera del PC | AUSENTE (`compose.yml` = Postgres local) |
| APK release firmada + `API_BASE_URL` real | AUSENTE (release = `https://api.example.invalid/`) |

### Arquitectura mínima propuesta

```
RF22/23/24 evento → (1) upsert notificacion interna RF46
                  → (2) afterCommit → outbox_push PENDIENTE
outbox → worker → si RF48 categoría ON y permiso CONCEDIDO → FCM
                → si no → OMITIDO
Android: registra token; MessagingService muestra tray; tap → detalle/bandeja
```

---

## 3) FCM y costos

- **Mensajería FCM:** sin cobro por mensaje en plan Spark (volumen MVP/académico).  
- **Coste real:** hosting backend Java + Postgres (+ dominio/HTTPS).  
- **No** proponer OneSignal u otros de pago sin autorización.  
- SMTP existente (OTP) **no** sustituye tray con app cerrada.

---

## 4) Archivos a tocar (cuando se autorice)

**Android:** `app/build.gradle.kts`, `google-services.json`, nuevo FCM service, Manifest, `MainActivity`/navegación, registro token en sesión, RF48 al conceder permiso.  

**Backend:** Flyway V24 (`dispositivo_push`, `outbox_push`), API tokens, cliente FCM, encolar afterCommit en servicios de alertas, worker `@Scheduled`, flag `mycar.push.habilitado`, `.env.example`.  

**No tocar:** upsert/leída RF46/47 ni LEÍDA≠ATENDIDA (salvo tests de no-regresión).

---

## 5) Riesgos RF46–RF48

| Riesgo | Mitigación |
|--------|------------|
| Prefs silencian bandeja | Gate solo en worker |
| Duplicar internos | Outbox no escribe `notificacion` |
| Fallo FCM revierte alerta | afterCommit + reintento outbox |
| Token inválido | borrar en UNREGISTERED |

---

## 6) Orden de implementación (futuro)

1. Tú: Firebase + SA + URL HTTPS / OK hosting  
2. Backend DDL + API tokens + outbox + worker (flag off)  
3. Android FCM + canal + tap  
4. Encolar MANT desde hooks RF22–24  
5. Activar worker + pruebas  
6. APK release firmada  
7. Luego SOAT RF31–33 reutilizando el mismo tubo  

---

## 7) Pruebas

App abierta / background / cerrada; permiso ON/OFF; pref ON/OFF; tap destino; sin duplicados; backend caído→reintento; token renovado.  
**No** garantizar entrega instantánea (Doze/OEM/red).

---

## 8) APK distribuible

Requiere: backend HTTPS, `API_BASE_URL` release real, keystore, JWT en servidor, FCM si se quiere push cerrado, prueba en teléfono físico, sideload.

---

## 9) Inputs del usuario (bloqueantes)

Ver `CHECKLIST_INPUTS_USUARIO.md` en esta carpeta.

---

## 10) SOAT después

**Sí**, sin rehacer FCM/RF48: mismos outbox/worker; RF31–33 solo emiten categoría SOAT.

---

## Estado de esta ejecución del plan

| Todo del plan | Resultado |
|---------------|-----------|
| Paquete para revisión ChatGPT | **ENTREGADO** (este archivo) |
| Aportar Firebase + hosting | **PENDIENTE DE TI** (checklist) |
| Implementar FCM/outbox/APK | **NO INICIADO** (el plan lo prohíbe hasta autorización) |
