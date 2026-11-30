# Validación final MyCar 1.0.29 (vc 101)

**Fecha:** 2026-11-29  
**Rama:** `cierre/desde-1.0.27-hardening` @ tip tras esta validación  
**Base funcional:** `d6a8ab8` (1.0.27)  
**Respaldo:** `respaldo/mycar-v1.0.27-validada` + tag `v1.0.27` — **no modificados**  
**APK candidata:** 1.0.29 / 101 — **no regenerada** en esta fase  
**APK 1.0.27 en Samsung:** recuperada (ver §Samsung)

---

## 1. No regresión — clasificación de los 53 archivos vs `d6a8ab8`

### A. Seguridad / hardening (correcciones P1)

| Archivo | Rol |
|---------|-----|
| `EliminacionVehiculoDao.java` | OMITIR outbox antes de borrar junction |
| `OutboxPushService.java` | Vigencia: junction vacío no envía |
| `DispositivoPushController/Service` + `PushSecurityConfiguration` | Gate `/probar*` ADMIN+flag |
| `AlmacenamientoFotos` + `FotosConfiguracion` | Rechazo fake en hosting |
| `AdminSuscripcionesController` + admin incidencias | MFA step-up |
| `AndroidManifest` + `backup_rules` + `data_extraction_rules` + `PushTokenSync` | Backup off / FCM noBackup |
| `PlanesScreens.kt` | Etiqueta “sin cobro real” |
| `application-render.properties` / `application.properties` | Props probar* + rechazar-fake (**sandbox/P14D intactos**) |
| Tests push outbox / probar* | Evidencia unitaria |

### B. Companions necesarios para compileRelease (estaban en WIP local de la APK 1.0.27)

| Área | Archivos | Efecto en reglas de negocio |
|------|----------|------------------------------|
| Mantenimiento / KM | `BorradorMantenimiento`, `ComponentesMantenimiento`, pantallas registro | Validación KM/importe alineada al backend; **no** cambia cupos Free/Premium |
| Alertas | `AlertasScreen`, `ProgramarAlerta*`, `RemoteAlertasRepository` | UX/validación; **no** cambia estados/prioridades de negocio en servidor |
| Historial | `Historial*`, `Detalle*`, `EntradaHistorial*` | Navegación `onVerMisAlertas`; **no** cambia historial backend |
| Notificaciones | API/repo/VM Android + controller/security backend | `marcarTodas`; **no** desactiva push |
| PlanesProperties + `LeerTodasResponse` | Compat con `ILIMITADA` / servicio ya en tip | activacionInmediata **default false** |
| `ic_stat_mycar.png` | Icono notificación | Sin lógica |

### C. Documentación / evidencias

`docs/cierre/*`, `evidencias/cierre/APK_CANDIDATA_1.0.29.txt`

### Conservación comprobada

| Regla | Estado |
|-------|--------|
| Registro / OTP | Sin cambios en `registro/**` |
| Sandbox `enabled=true` | Conservado en render |
| Prueba gratuita P14D max 1 | Conservado |
| Free/Premium cupos | Sin cambios en límites |
| Eliminación definitiva | Conservada + outbox corregido |
| Push reales | Conservados; solo `/probar*` restringido |

**Conclusión no-regresión de código:** los 53 archivos = seguridad + companions de build + docs. **Ninguno desactiva** registro/sandbox/P14D ni sustituye eliminación por baja lógica.

---

## 2. IDOR

**Suite nueva:** `backend.seguridad.IdorCruzadoUsuariosTest`  
**Resultado:** incluido en corrida **108 tests, 0 fallos** (2026-11-28/29).

Cubre con usuarios ficticios A=101 / B=202:

- Fotos (claves perfil/vehículo)
- SOAT / TIVE (titularidad de object key)
- Fake hosting rechazo upload
- Vehículo detalle / eliminación preparar
- Alertas listado
- Notificaciones marcar leída
- Gate solicitud planes FORBIDDEN
- Contrato mantenimiento vehículo ajeno

**También reejecutados:** outbox, probar*, mantenimiento ownership, actualización vehículo ajeno, vehículos controller, talleres 403.

**Veredicto IDOR:** **APROBADO a nivel unitario/gates de servicio.**  
**No** equivale a campaña HTTP live A≠B contra Render con dos cuentas reales de prueba (pendiente opcional en sandbox).

---

## 3. Supabase

| Comprobación | Resultado |
|--------------|-----------|
| Health Render | `UP` |
| `actuator/env` | **403** (no expone secretos; correcto) |
| Código tip | Default render: `mycar.fotos.modo` vía env → **fake** si no hay override; `rechazar-fake-en-hosting=true` |
| Persistencia real confirmada en prod | **NO confirmada** sin acceso al dashboard/env de Render |

**Comprobación manual requerida (humano, sin pegar secretos):**

1. Render → Environment: ¿`MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` = `supabase`?  
2. ¿Existen URL + secret (sin copiarlos al chat)?  
3. Probar subida de foto de prueba: éxito durable vs error “modo fake”.

Con fake+rechazo: el módulo sigue existiendo; la subida **falla con mensaje claro** (no se finge persistencia).

---

## 4. Compatibilidad backend ↔ APK 1.0.29

- APK 1.0.29 y backend tip viven en la **misma rama** `cierre/desde-1.0.27-hardening`.  
- Contratos touchados: notifs `LeerTodas`, push gate, eliminación/outbox — app companions alineados.  
- Tests unitarios de módulos compartidos: **PASS**.  
- Integración Postgres desechable (`mycar.sesion.vehiculos.tests=true`): **no ejecutada** en esta sesión (requiere JDBC local desechable).

**Plan deploy (sin ejecutar):** ver `PLAN_DEPLOY_RENDER_HARDENING.md` — trío rama+APK 101+Render; rollback = redeploy tip anterior `deploy/render-free`.

---

## 5. Samsung

| Ítem | Valor |
|------|-------|
| Dispositivo | `SM_A356E` / `RFCX406KNYW` — **conectado** |
| Instalada | **1.0.27 / versionCode 99** |
| APK extraída | `evidencias/cierre/MyCar-1.0.27-from-samsung-base.apk` |
| SHA-256 | `0538A90165D8C2BFDE353FBF58408449E6725CB2625F4FC41593A6528DD4635A` |
| Match histórico auditoría | **SÍ** |

**Actualización 1.0.29:** preparada, **no ejecutada** (conservar evidencia 1.0.27 hasta que autorices).

```text
adb install -r "C:\Proyectos\MyCar-hardening-1027\android\app\build\outputs\apk\release\app-release.apk"
```

No desinstalar. No borrar datos. Tras instalar: checklist §7.

---

## 6. Pruebas — resumen

### Pasaron

- IDOR unitario A≠B (nueva suite)
- Outbox vigencia / probar gate / push service
- Mantenimiento ownership + vehículos controller + talleres 403
- Actualización vehículo ajeno
- Fake docs titularidad SOAT
- Total corrida focal: **108 / 0 fallos**

### Faltan / pendientes

- E2E Samsung post-update 1.0.29 (manual)
- IDOR HTTP live en Render con 2 cuentas de prueba
- Confirmación env Supabase real en Render
- Integración Postgres desechable completa
- Deploy / Release publish (autorización humana)

---

## 7. Checklist Samsung (manual, no destructivo)

Tras `adb install -r` de 1.0.29 (cuando autorices):

1. Login cuenta de prueba (no borrar datos)  
2. Crear cuenta nueva de prueba / OTP  
3. Registrar vehículo de prueba  
4. Registrar mantenimiento  
5. Programar alerta + esperar/forzar sync  
6. Verificar push (ventana 05–21:59 Lima)  
7. Plan Free / sandbox Premium / prueba 14d (sin cobro real)  
8. Foto vehículo (esperar OK si supabase; error claro si fake)  
9. SOAT/TIVE de prueba  
10. Eliminar **vehículo de prueba** → no push fantasma  
11. Confirmar versionName 1.0.29 / vc 101 en Ajustes o `dumpsys`

---

## 8. Veredicto

**HARDENING 1.0.29 LISTO PARA PRUEBA EN DISPOSITIVO — NO RELEASE VALIDADA.**

Samsung 1.0.29 (install -r): **hecho** (sesión/datos/UI núcleo OK).  
Pre-deploy backend: **técnicamente preparado** — ver `INFORME_PREDEPLOY_1.0.29.md`.

Bloqueantes para declarar release pública / producción endurecida:

1. Confirmación humana Supabase Dashboard (o aceptación consciente de fake+rechazo).  
2. OK explícito para deploy Render de `cierre/desde-1.0.27-hardening`.  
3. Smoke post-deploy (§5 preparación).  
4. Release GitHub: **no** (v1.0.8 intacta).

**No** se desactivó registro/sandbox/P14D.  
**No** se generó APK nueva. **No** se desplegó.
