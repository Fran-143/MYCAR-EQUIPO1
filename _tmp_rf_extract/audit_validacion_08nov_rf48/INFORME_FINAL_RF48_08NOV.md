# INFORME FINAL — RF48 Preferencias externas (08/11)

**Fecha:** 2026-11-08  
**Docs:** Maestra `MyCar_63_RF_Maestra_Diagramas_RF46_RF47_Actualizados_08NOV2026.xlsx` (hoja RF48); EA consolidados 08NOV; informe RF46/47 previo.  
**Evidencias:** `_tmp_rf_extract/audit_validacion_08nov_rf48/`  
**Stop:** sin outbox/FCM, sin emisores SOAT/LICENCIA, sin RF44.

---

## A) Alcance

| Ítem | Resultado |
|------|-----------|
| Matriz Fase A | Cerrada (`MATRIZ_FASE_A.md`) |
| GET/PUT `/api/v1/preferencias-notificacion` + PATCH permiso | Implementado |
| Desacople `mantenimiento_on` de emisión interna RF46 | Hecho |
| Android Perfil → Notificaciones externas + permiso OS | Implementado |
| Outbox / worker push / 24h | Fuera de alcance |

---

## B) Entorno

| Recurso | Estado al cierre |
|---------|------------------|
| Backend `:8081` | Usado vía script integración (JWT) → **apagado** |
| Postgres `mycarequipo1-postgres-1` | Healthy (compartido) |
| Emulador PHONEBETA | Usado → **apagado** |
| Cuenta | probe (AUD146); sin Francesca |

---

## C) Implementación

### Backend
- `PreferenciasNotificacionController` GET/PUT + PATCH `/permiso-dispositivo`
- `PreferenciaNotificacionService` / `PreferenciaNotificacionJdbcDao` sobre `preferencia_notificacion` (V2)
- Emisión interna ya **no** consulta `mantenimiento_on`

### Android
- Fila **Notificaciones externas** en Perfil (separada de Recordatorios km)
- Switches MANT/SOAT/KM; permiso OS API 33+; EA01–05 en ViewModel

---

## D) Matriz EA

| Escenario | Veredicto | Evidencia |
|-----------|-----------|-----------|
| BCE preferencias | PASS | UI + API |
| EA01 3 OFF | PASS | `13_ea01_saved` + API |
| EA02 DENEGADO | PASS unit / API | ViewModelTest + PUT DENEGADO |
| EA03 ya CONCEDIDO | PASS | `35_ea03` |
| EA04 OS revocado | PASS unit/API; UI parcial | patch + unit |
| EA05 fallo guardar | PASS unit; UI parcial | ViewModelTest |
| OFF ≠ silenciar bandeja | PASS | `16_bandeja` gest=2 |

---

## E) Pruebas

| Suite | Resultado |
|-------|-----------|
| Backend Preferencia* + NotificacionInterna* + NotificacionesController | PASS |
| Android PreferenciasNotificacionViewModelTest + NotificacionesViewModelTest | PASS |
| API smoke probe | PASS (`api_smoke_rf48.json`) |
| Smoke UI A–F | PASS A/B/C/D; E/F parcial UI |

---

## F) Hallazgos

| # | Hallazgo | Gravedad |
|---|----------|----------|
| 1 | UI smoke EA04/EA05 frágil con Back→launcher | Baja (cubierto unit) |
| 2 | Backend sin script JWT → 503 AUTENTICACION_NO_DISPONIBLE | Ops local |
| 3 | Outbox/push diferido a fase posterior | Intencional |

---

## G) Veredicto (10)

1. ¿GET/PUT preferencias conforme BCE? **SÍ**  
2. ¿EA01 sin pedir permiso? **SÍ**  
3. ¿Permiso CONCEDIDO/DENEGADO persistido? **SÍ**  
4. ¿Avisos internos siguen con categorías OFF? **SÍ**  
5. ¿Gate `mantenimiento_on` eliminado de emisión? **SÍ**  
6. ¿UI Perfil distinta de RF44? **SÍ**  
7. ¿Outbox/FCM implementado? **NO** (fuera de alcance)  
8. ¿Francesca/AVB456 tocados? **NO**  
9. ¿DDL nuevo? **NO**  
10. ¿Stop sin planificar RF31–33/outbox? **SÍ**

### Clasificación
**RF48 preferencias externas: COMPLETO Y PROBADO** (API+Android+unit; smoke UI A–D; EA04/EA05 unit).  
**Siguiente:** outbox/push gated por estas prefs — solo con autorización nueva.
