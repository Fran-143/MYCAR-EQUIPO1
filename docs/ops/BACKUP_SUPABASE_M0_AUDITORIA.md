# Auditoría M0 — Opción A′ (Auth user solo lectura)

**Autorización:** solo M0. **Sin** crear usuarios, **sin** CREATE/DROP POLICY, **sin** service_role local, **sin** descargas, **sin** Enable task, **sin** cambios Neon/Render/Android.

---

## 1. Alcance ejecutado desde el repo / estación

| Actividad | Estado |
|---|---|
| Inventario de políticas en el **código** MyCar | Hecho — **no hay** SQL de `storage.objects` policies en el repo (viven solo en Dashboard Supabase) |
| Confirmación arquitectura | Storage en Supabase; datos de negocio en **Neon**; backend Render usa secret/service_role (BYPASSRLS) |
| Script SELECT-only para Dashboard | `scripts/ops/supabase_m0_audit_readonly.sql` |
| SQL propuesto + rollback (no ejecutado) | `scripts/ops/supabase_m0_proposed_policies.sql` |
| Helpers A′ + pruebas sintéticas | `supabase_backup_auth_user.py` + `test_supabase_backup_auth_user_m0.py` (**9/9 OK**) |
| Suite Storage previa | **38/38 OK** (sin red) |
| Consultas live al proyecto Free | **Completadas por el operador** (evidencia §2.1) |

---

## 2.1 Evidencia live M0 (operador — 2026-11-30)

| Hallazgo | Valor | Interpretación |
|---|---|---|
| Buckets | Ambos **privados** | Alineado con diseño MyCar |
| `pg_policies` Storage | **0 filas** | Ninguna policy RLS en Storage hoy |
| `pg_policies` generales | **0 filas** | Sin policies en schemas auditados |
| `storage.objects` RLS | **true** | Sin policy permisiva ⇒ **denegado** para `anon`/`authenticated` |
| `storage.buckets` RLS | **true** | Igual: list metadatados de bucket denegado sin policy |
| Grants `authenticated` | SELECT e INSERT (sujetos a RLS) | El GRANT no bypasea RLS; sin policy, INSERT/SELECT fallan |
| Schema `public` | Sin tablas/vistas | Superficie REST app casi nula en este proyecto |
| `public.rls_auto_enable` | `event_trigger` → `ensure_rls` / `ddl_command_end` | Nuevas tablas tienden a nacer con RLS |
| Plan | **FREE** | $0; sin tarjeta requerida para A′ |
| Storage / Egress / Cached | 0.035/1 · 0.068/5 · 0.103/5 GB | Holgado para inventario/backup futuro acotado |

**Implicación para A′:** crear el usuario backup (M1) **no** le da acceso a objetos todavía. El list/download solo existirá tras M2 (`CREATE POLICY` SELECT acotada). El backend Render sigue con secret/service_role (BYPASSRLS) → MYCAR intacto.

**R2/R3 (policies peligrosas):** **no aplican** con 0 policies. Riesgo residual: grants INSERT a `authenticated` serían peligrosos **solo si** en el futuro se añade una policy INSERT amplia — M2 no debe crear INSERT/UPDATE/DELETE.

---

## 2. Hallazgos de código (baseline)

1. Buckets canónicos: `mycar-fotos-privadas`, `mycar-documentos-privados` (PRIVATE; docs ops).
2. APK no usa anon para Storage; sube vía URLs firmadas del backend.
3. Policies Storage **no versionadas** en Git → riesgo de drift; M0 live es obligatorio antes de M2.
4. Un futuro usuario `authenticated` **no** afecta Neon ni el tráfico service_role de Render.

---

## 3. Checklist M0 (cumplida con evidencia §2.1)

| Señal | Resultado operador | Acción |
|---|---|---|
| Policies peligrosas authenticated | **0 policies** | OK para M1 |
| Buckets privados | Confirmado | OK |
| `public` con tablas/vistas | Ninguna | OK |
| GRANT INSERT authenticated | Presente pero sujeto a RLS | OK hoy; prohibido policy INSERT en M2 |
| Funciones / grants `storage.*` detalle | No listados en resumen | Opcional §9.1; **no bloquea M1** |

---

## 4. Confirmación de alcance del futuro usuario (por diseño)

Con **únicamente** la policy propuesta (y sin grants peligrosos del §3):

| Operación | ¿Permitida? |
|---|---|
| LIST/DOWNLOAD en `mycar-fotos-privadas` | Sí (SELECT + uid backup) |
| LIST/DOWNLOAD en `mycar-documentos-privados` | Sí |
| Otros buckets | No |
| UPLOAD / UPDATE / DELETE | No (sin policy de escritura) |
| JWT maestra / sb_secret en el PC | No |

Verificado en simulador sintético (`test_proposed_policy_allows_select_only_on_two_buckets`, aislamiento con policies de app).

**Confirmación live** de que no hay policies permisivas extras: depende de tus resultados A–J.

---

## 5. Diseño de policies (UUID exclusivo)

Sustituir `BACKUP_USER_UUID` tras M1:

```sql
CREATE POLICY mycar_backup_reader_select_objects
ON storage.objects
FOR SELECT
TO authenticated
USING (
  auth.uid() = 'BACKUP_USER_UUID'::uuid
  AND bucket_id IN ('mycar-fotos-privadas', 'mycar-documentos-privados')
);
```

Opcional `mycar_backup_reader_select_buckets` solo si M3 lo exige.  
Archivo: `scripts/ops/supabase_m0_proposed_policies.sql`.

**Rollback:**

```sql
DROP POLICY IF EXISTS mycar_backup_reader_select_objects ON storage.objects;
DROP POLICY IF EXISTS mycar_backup_reader_select_buckets ON storage.buckets;
-- Dashboard Auth: ban/delete usuario + revoke sessions
```

Aditivas PERMISSIVE: no reemplazan policies de la app.

---

## 6. Renovación de tokens + Credential Manager

```text
CredRead MyCar/SupabaseStorageBackup
  blob JSON: {kind:auth_user, publishable, refresh_token, user_id?}
       ↓
POST /auth/v1/token?grant_type=refresh_token
  apikey: publishable
  body: { refresh_token }
       ↓
access_token (memoria) + refresh nuevo si Auth rota
       ↓
CredWrite blob actualizado (solo si cambió refresh)
       ↓
Storage list/download: Authorization Bearer access_token + apikey publishable
       ↓
Scrub access_token; fin
```

Helpers ya probados: `credential_blob_*`, `apply_refresh_response` en `supabase_backup_auth_user.py`.  
**No** almacenar JWT Secret ni `sb_secret_`.  
Task Scheduler: sigue **Disabled**.

---

## 7. Pruebas sintéticas preparadas (M0)

```text
py -3 scripts/ops/test_supabase_backup_auth_user_m0.py -v
# 9 tests OK — headers, refresh rotate, SELECT-only, aislamiento, detección USING(true)
```

M3 (humano, tras M2) añadirá humo real list/upload-deny sin usar service_role en el PC.

---

## 8. Instrucciones exactas M1 / M2 / M3

### M1 — Crear usuario (solo cuando autorices M1)

1. Dashboard → **Authentication → Users → Add user**.
2. Email dedicado (p.ej. `mycar-backup-storage@…`) + password fuerte (gestor de contraseñas).
3. Copiar **User UID** (UUID).
4. No uses este usuario en Android/Render.
5. (Opcional) Desactivar “confirm email” si bloquea login programático.
6. Anotar UID en nota privada; **no** en Git.

### M2 — Policies (solo cuando autorices M2 y M0 live esté limpio)

1. Sustituir `BACKUP_USER_UUID` en `supabase_m0_proposed_policies.sql`.
2. SQL Editor → ejecutar **solo** el `CREATE POLICY` de objects (descomentar).
3. Verificar en **Storage → Policies** que las policies previas de la app siguen.
4. No crear INSERT/UPDATE/DELETE para este usuario.
5. Tener el bloque ROLLBACK listo en la misma sesión por si M3 falla.

### M3 — Permisos / aislamiento / rollback (sin service_role en PC)

Usar **publishable** + sesión del usuario backup (login una vez → guardar refresh en Cred Manager).

| # | Prueba | Esperado |
|---|---|---|
| 1 | List `mycar-fotos-privadas` | OK (200 / lista) |
| 2 | List `mycar-documentos-privados` | OK |
| 3 | Download de un objeto de **prueba sintética** subido por Render/lab (no datos de usuario finales en demos) | OK si existe |
| 4 | Upload con el JWT backup | **Denegado** |
| 5 | Delete con el JWT backup | **Denegado** |
| 6 | List otro bucket | vacío / denegado |
| 7 | Smoke app (foto/doc usuario normal vía backend) | Intacta |
| 8 | Ejecutar ROLLBACK → repetir list backup | Falla; app sigue OK |
| 9 | Re-aplicar policy solo si 8 OK y autorizas de nuevo | — |

---

## 9. Riesgos detectados (actualizado post-evidencia)

| ID | Riesgo | Severidad | Estado |
|---|---|---|---|
| R1 | Policies no versionadas en Git | Baja | Aceptado; 0 policies live hoy |
| R2 | `USING (true)` authenticated | Alta | **No presente** (0 policies) |
| R3 | Write amplio authenticated vía policy | Alta | **No presente**; vigilar en M2 |
| R4 | Refresh token robado (tras M2) | Media | Cred Manager + revoke |
| R5 | Buckets / nombres | Baja | Privados confirmados |
| R6 | GRANT INSERT a `authenticated` | Baja hoy | Inerte sin policy; **no** crear policy INSERT en M2 |
| R7 | Funciones EXECUTE no re-listadas en el resumen | Baja | Comprobación residual opcional §9.1 |

### 9.1 Comprobaciones residuales (opcionales, solo SELECT — no bloquean M1)

Si quieres cerrar M0 al 100 % antes de M2, en SQL Editor (solo lectura):

```sql
-- Privilegios concretos sobre storage.*
SELECT table_schema, table_name, privilege_type, grantee
FROM information_schema.table_privileges
WHERE table_schema = 'storage'
  AND grantee IN ('anon', 'authenticated', 'PUBLIC')
ORDER BY table_name, grantee, privilege_type;

-- Funciones en public/storage ejecutables por authenticated (si hay filas, revisar)
SELECT n.nspname, p.proname, pg_get_function_identity_arguments(p.oid) AS args
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
JOIN pg_roles r ON r.rolname = 'authenticated'
WHERE n.nspname IN ('public', 'storage')
  AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
ORDER BY 1, 2;
```

Con **sin tablas en `public`** y Storage solo vía service_role hoy, estas queries son higiene; **no son bloqueantes para M1**.

---

## 10. Veredicto GO / NO-GO

| Decisión | Veredicto |
|---|---|
| Cerrar M0 (diseño + evidencia live) | **GO** |
| Preparar / ejecutar **M1** (crear usuario backup) | **GO** (autorizado por operador) |
| M2 (CREATE POLICY) | **NO-GO** hasta autorización aparte |
| M3 / inventario real / Enable task | **NO-GO** |
| Opción B / service_role en PC | **NO-GO** |

Guía detallada M1: `docs/ops/BACKUP_SUPABASE_M1_GUIA.md`.

---

## Archivos entregables

| Archivo | Uso |
|---|---|
| `scripts/ops/supabase_m0_audit_readonly.sql` | Auditoría Dashboard (SELECT) |
| `scripts/ops/supabase_m0_proposed_policies.sql` | CREATE/DROP propuesto (no ejecutar) |
| `scripts/ops/supabase_backup_auth_user.py` | Headers, Cred blob, simulador RLS |
| `scripts/ops/test_supabase_backup_auth_user_m0.py` | 9 pruebas sintéticas |
| Este documento | Informe M0 |
