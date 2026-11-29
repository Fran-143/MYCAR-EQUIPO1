# Pre-deploy GO/NO GO — MyCar 1.0.29 (backend integrado)

**Fecha:** 2026-11-29  
**Rama:** `integracion/hardening-p1-sobre-render-free`  
**Commit a desplegar:** `19a5a02`  
**Prod actual:** `deploy/render-free` @ `48c65fa`  
**Despliegue:** **NO ejecutado** (sin autorización expresa)

---

## A. Supabase — configuración confirmada

| Variable | Estado |
|----------|--------|
| `MYCAR_FOTOS_MODO` | **Confirmado por propietario = `supabase`** |
| `MYCAR_DOCUMENTOS_MODO` | **Confirmado por propietario = `supabase`** |

Código tip (y prod actual con esos env): beans `@ConditionalOnProperty(... havingValue = "supabase")` → `SupabaseAlmacenamientoDocumentos` / `supabaseFotos`.  
Con `modo=supabase` el bean **fake no se selecciona**.

## B. Buckets — privados / verificados

| Esperado (blueprint) | Verificación en vivo |
|----------------------|----------------------|
| `mycar-fotos-privadas` | **PENDIENTE** confirmación humana: existe + **Private** |
| `mycar-documentos-privados` | **PENDIENTE** confirmación humana: existe + **Private** |

Sin acceso al Dashboard Supabase Storage desde este agente.  
Confirmar solo: `fotos_bucket=…`, `docs_bucket=…`, `private=sí/no` — **sin secretos**.

## C. Persistencia

**PENDIENTE prueba de extremo a extremo** (subida → reinicio app → recuperación).  
Motivo: requiere sesión autenticada + objeto real en Storage; no se tocarán datos reales ni se cambiarán variables.  
Queda en smoke **post-deploy** con cuenta/vehículo **ficticios**.

### Controles de código ya verificados

| Control | Evidencia |
|---------|-----------|
| Proveedor supabase si modo=supabase | `FotosConfiguracion` / `DocumentosConfiguracion` |
| Fake no activo con modo supabase | ConditionalOnProperty mutuamente excluyente |
| Download firmado `expiresIn=300` (~5 min) | `SupabaseAlmacenamientoDocumentos` |
| Upload firmado TTL cliente ~7000 s | mismo adaptador |
| Paths validados / pertenencia dueño | `RutasDocumento*` + IDOR unitario |
| Eliminación borra objetos best-effort | `EliminacionVehiculoService.programarBorradoAlmacenamiento` |
| Errores sin secretos | adaptador no loguea secret |
| URL/SECRET en blueprint | `sync: false` (presentes como claves; valores no leídos) |

## D. Las 52 pruebas omitidas — clasificación

| Suite | # | Clase | Prioridad |
|-------|---|-------|-----------|
| `RegistroVehiculoServicePostgresTest` | 21 | PostgreSQL vehículos / Free cupo / concurrencia | Crítica negocio — requiere `mycar.rf08.tests=true` + `MYCAR_TEST_JDBC_*` |
| `ConsultaRegistroVehiculoPostgresTest` | 10 | PostgreSQL consultas / IDOR ops | Crítica negocio — mismo JDBC |
| `RegistroMantenimientoConcurrenciaTest` | 9 | PostgreSQL concurrencia RF17 | Importante — JDBC |
| `RegistroMantenimientoJdbcDaoTest` | 6 | PostgreSQL DAO RF17 | Importante — JDBC |
| `MfaAdminIntegrationTest` | 5 | **MFA seguridad** | **Crítica seguridad** — `MYCAR_RF02_TEST_*` + Docker PG |
| `AnularAlertaEa08LocalIT` | 1 | IT local alertas | No crítica / opcional |

**No marcadas como aprobadas.**  
Docker Desktop **sigue sin daemon** → no se pudo levantar Postgres desechable en esta sesión.

Además (fuera del conteo 52, por env distinto): `RegistrationIntegrationTest` / `RegistrationPrivacyUnavailableIntegrationTest` / `AuthenticationIntegrationTest` → **Registro/OTP/Auth IT** pendientes de Docker (`scripts/test_rf02.py`).

## E. Pruebas críticas adicionales ejecutadas (esta sesión)

**41 tests / 0 fail / 0 skip**, incluyendo:

- IDOR A≠B (11)  
- Gate `/probar*` + outbox vigencia  
- Fake documentos + rutas pertenencia  
- Supabase URL normalización  
- Foto vehículo/perfil/validador  
- SOAT autorización documento  

## F. Compatibilidad Android 1.0.29 / 101

**Sí.** Tip = prod + hardening servidor; sin cambios de DTO/endpoints en el diff. Sin nueva APK.

## G. Compatibilidad versiones anteriores

| APK | Estado |
|-----|--------|
| 1.0.27 / 99 | Compatible (misma línea prod) |
| 1.0.8 / 79 | Core OK; extensiones aditivas posteriores; Release **intacta** |

**0 archivos Java eliminados** vs `48c65fa`.

## H. Correcciones P1 conservadas en `19a5a02`

- Outbox **OMITIDO antes** de borrar junctions (`H-P1-09`)  
- Junction vacío ≠ válido (anti push fantasma)  
- `/probar*` → `ROLE_ADMIN` + `mycar.fcm.probar-habilitado` (default false en render)  
- Fake fotos rechazo en hosting (red de seguridad; con modo supabase no aplica)  
- MFA step-up admin (verificar + incidencias faltantes)  
- Push productivos / worker: **intactos** (solo gate probar*)

### Mejoras Render Free preservadas (base `48c65fa`)

KeepAlive, evaluación programada/cron, notifs, FCM worker, sandbox ILIMITADA, P14D max 1, Flyway off, Neon profile — **sin tocar** en el diff de integración.

## I. Funcionalidades preservadas

Registro/OTP/login, vehículos/km/mantenimientos, SOAT/TIVE/licencia, alertas/notifs/push, fotos/documentos, eliminación definitiva, admin/MFA, Free/Premium/sandbox/P14D, PDF — **sin desactivar ni “Próximamente”**.

## J. Commit exacto a desplegar

`integracion/hardening-p1-sobre-render-free` @ **`19a5a02`**

## K. Procedimiento de despliegue (solo con OK humano)

1. Anotar SHA actual en Render Events (esperado `48c65fa`).  
2. Confirmar buckets privados (§B) si aún no.  
3. Render → Manual Deploy desde rama `integracion/hardening-p1-sobre-render-free` @ `19a5a02`.  
4. **No** force-push; **no** sobrescribir `deploy/render-free` destructivamente (merge/PR opcional tras smoke).  
5. No rotar secretos; plan Free; Flyway off.  
6. Esperar health/liveness UP.  
7. Ejecutar checklist post-deploy (§N docs).

Autodeploy: blueprint **no** declara `autoDeploy`; usar **manual** salvo que el Dashboard diga lo contrario (verificar humano).

## L. Rollback

Redeploy **`48c65fa`**. Mantener APK 1.0.29. Neon/secretos sin cambio.

## M. Riesgos residuales

1. Buckets Private no verificados desde este agente.  
2. Persistencia E2E fotos/docs pendiente (post-deploy, cuenta ficticia).  
3. 52 skips JDBC/MFA IT sin Docker.  
4. Cold start Free.

## N. Veredicto

# **GO** (técnicamente preparado para despliegue autorizado)

**GO ≠ autorización.** No desplegar hasta OK expreso del propietario.  
No Release · no APK · no cambios de reglas.
