# Opción A — Viabilidad: privilegio mínimo de solo lectura (Supabase Storage)

**Estado:** solo diseño / viabilidad. **Sin cambios en producción, sin inventario, sin descarga, sin Enable de tarea.**  
**Política:** Free · $0 · sin tarjetas · sin R2 · Neon intacto · app MYCAR intacta.

---

## Veredicto ejecutivo

| Pregunta | Respuesta |
|---|---|
| ¿Opción A “custom role + JWT firmado” es viable **sin** guardar la JWT maestra en el PC? | **No.** Firmar el rol exige `JWT_SECRET` (o signing key) del proyecto. |
| ¿Hay una variante A viable en Free que cumpla solo-lectura + renovación + Credential Manager **sin** JWT maestra? | **Sí:** usuario Auth dedicado + políticas RLS `SELECT` solo en los 2 buckets. |
| ¿Requiere plan de pago? | **No.** Auth, Storage RLS y Custom Access Token Hook están en Free. |
| ¿Se puede implementar ya? | **No** hasta tu autorización explícita de SQL/políticas en Dashboard. |

**Recomendación:** adoptar **Opción A′ (Auth user + RLS SELECT)**.  
No pasar a la opción B (`sb_secret_` elevado) mientras A′ sea aceptable.

---

## 1. Dos interpretaciones de “opción A”

### A-clásica (docs Supabase “Custom Roles”)

1. `CREATE ROLE mycar_storage_backup_reader;`
2. Policy `FOR SELECT TO mycar_storage_backup_reader` en `storage.objects`.
3. Mint JWT local con `role: mycar_storage_backup_reader` firmado con **JWT_SECRET**.

**Incompatibilidades con tus requisitos:**

| Requisito | Conflicto |
|---|---|
| No almacenar clave JWT maestra en el PC | El mint periódico **requiere** esa clave (o un servicio que la tenga). |
| Renovación automática segura en Task Scheduler | Sin secret de firma en el PC, no hay forma de emitir JWTs nuevos del rol custom. |
| Free / $0 | Técnicamente Free, pero el modelo de secretos no cumple tu política local. |

**Conclusión:** A-clásica = **NO-GO** bajo tus restricciones actuales (antes de considerar B).

### A′ — identidad Auth dedicada + RLS (viable)

1. Usuario Auth **solo para backups** (email interno, MFA/password fuerte).
2. Políticas **aditivas** `FOR SELECT` en `storage.objects` (y si hace falta `storage.buckets`) limitadas a:
   - `auth.uid() = '<uuid-backup>'`
   - `bucket_id IN ('mycar-fotos-privadas','mycar-documentos-privados')`
3. **Sin** policies INSERT/UPDATE/DELETE para ese usuario → denegado por defecto.
4. Cliente local: `apikey` = **publishable** (pública por diseño) + `Authorization: Bearer <access_token>` de ese usuario.
5. Renovación: `refresh_token` en Windows Credential Manager → Auth API `grant_type=refresh_token` (sin JWT_SECRET).

Esto es privilegio mínimo **efectivo** sobre Storage, renovable, Free, y **no** copia el `service_role` / `sb_secret_` de Render.

---

## 2. Free plan — viabilidad $0

| Capacidad | Free |
|---|---|
| Storage RLS / custom access controls | Incluido |
| Auth users + refresh tokens | Incluido (50k MAU; 1 usuario backup es irrelevante) |
| SQL policies / roles | Incluido |
| Custom Access Token Hook | Incluido (opcional; A′ no lo exige) |
| Secret key con scope “read-only Storage” | **No existe** en el producto |

No hay tarjeta ni upgrade necesario para A′.

---

## 3. Diseño de identidad exclusiva

### Identidad

| Campo | Valor propuesto |
|---|---|
| Tipo | Usuario Supabase Auth (no service_role) |
| Email | p.ej. `mycar-backup-storage@<dominio-interno>` (no compartido con humanos de app) |
| UUID | Anotar al crear (`auth.users.id`) — va en las policies |
| Rol JWT | `authenticated` (estándar) |
| Alcance Storage | Solo los 2 buckets privados MyCar |

### Matriz de permisos Storage

| Operación | ¿Permitida? | Mecanismo |
|---|---|---|
| List (prefijos/páginas) | Sí | Policy `SELECT` |
| Download | Sí | Policy `SELECT` |
| Upload / upsert | No | Sin policy INSERT/UPDATE |
| Delete / move | No | Sin policy DELETE |
| Otros buckets | No | `bucket_id IN (...)` |
| Firmar URLs como admin | No | No hay service role |

### Headers (cliente backup)

```http
apikey: <sb_publishable_... o anon legacy>
Authorization: Bearer <access_token del usuario backup>
```

**No** usar `sb_secret_` ni JWT `service_role` en esta vía.

### Qué NO guardar en el PC

| Secreto | ¿En PC? |
|---|---|
| JWT Secret / signing keys del proyecto | **No** |
| `sb_secret_` / service_role de Render | **No** (objetivo de A′) |
| Publishable / anon | Sí (pública; mejor en Cred Manager o config local no Git) |
| Refresh token del usuario backup | Sí — **solo** Credential Manager |
| Password del usuario backup | Preferible **no** tras el primer login (solo refresh); si se guarda, Cred Manager |

### Credential Manager (propuesta)

| Target | User | Blob |
|---|---|---|
| `MyCar/SupabaseStorageBackup` | Project URL `https://….supabase.co` | JSON: `{"kind":"auth_user","publishable":"…","refresh_token":"…"}` o campos separados en 2 targets |
| Alternativa 2 targets | `MyCar/SupabaseStorageBackupPublishable` + `MyCar/SupabaseStorageBackupRefresh` | Separar publishable y refresh |

Renovación Task Scheduler (diseño; **no activar** aún):

1. Leer refresh + publishable desde Cred Manager.
2. `POST /auth/v1/token?grant_type=refresh_token` con body refresh_token.
3. Usar `access_token` en memoria para list/download.
4. Si Auth devuelve nuevo `refresh_token`, **reescribir** Cred Manager (rotación one-time).
5. Borrar access_token de memoria al terminar.
6. Nunca loguear tokens.

---

## 4. Integridad de MYCAR (app / políticas existentes)

- Las policies nuevas deben ser **PERMISSIVE** y **añadidas**, nunca reemplazar las actuales.
- Nombre fijo p.ej. `mycar_backup_reader_select_objects` → rollback = `DROP POLICY …`.
- MYCAR en prod usa **service_role/sb_secret en Render** para Storage → **bypassa RLS**; las policies del backup user **no alteran** el backend.
- Android sigue con URLs firmadas emitidas por el backend → **sin cambio**.
- Datos de negocio viven en **Neon**, no en el Postgres de Supabase → el JWT del backup no abre Neon.
- Riesgo residual en el proyecto Supabase: cualquier tabla con policy amplia `TO authenticated USING (true)` sería legible por el usuario backup. **Mitigación:** inventariar policies en Dashboard antes de aplicar; el usuario backup no debe usarse en la app; opcionalmente denegar REST no-Storage no es trivial sin Restrictive policies — verificar que no existan tablas sensibles con SELECT abierto a `authenticated`.

---

## 5. SQL de diseño (NO ejecutar hasta autorización)

Marcado para revisión humana. Sustituir `BACKUP_USER_UUID`.

```sql
-- SOLO TRAS AUTORIZACIÓN EXPLÍCITA. Revisar en staging/SQL editor con dry-read primero.

-- 1) Policy SELECT objetos (list + download)
CREATE POLICY mycar_backup_reader_select_objects
ON storage.objects
FOR SELECT
TO authenticated
USING (
  auth.uid() = 'BACKUP_USER_UUID'::uuid
  AND bucket_id IN ('mycar-fotos-privadas', 'mycar-documentos-privados')
);

-- 2) Opcional: lectura de metadatos de bucket (si list bucket exige SELECT en storage.buckets)
-- CREATE POLICY mycar_backup_reader_select_buckets
-- ON storage.buckets
-- FOR SELECT
-- TO authenticated
-- USING (
--   auth.uid() = 'BACKUP_USER_UUID'::uuid
--   AND name IN ('mycar-fotos-privadas', 'mycar-documentos-privados')
-- );

-- Confirmar que NO existen policies INSERT/UPDATE/DELETE que apliquen a este uid
-- de forma amplia (p.ej. TO authenticated USING (true)).
```

**Rollback:**

```sql
DROP POLICY IF EXISTS mycar_backup_reader_select_objects ON storage.objects;
-- DROP POLICY IF EXISTS mycar_backup_reader_select_buckets ON storage.buckets;
-- Luego: Auth → borrar/banear usuario backup + revocar sesiones
```

---

## 6. Pasos manuales exactos en Supabase (cuando autorices)

### Fase M0 — Solo lectura / inventario de riesgos (sin escribir policies)

1. Dashboard → **Authentication → Users**: confirmar que puedes crear un usuario.
2. **Storage → Buckets**: confirmar ambos buckets **Private**.
3. **Storage → Policies** (o SQL `pg_policies`): exportar/listar policies actuales de `storage.objects` / `storage.buckets`.
4. **Table Editor / SQL**: buscar en schemas expuestos policies `TO authenticated` muy abiertas.
5. Anotar project ref y URL `https://<ref>.supabase.co`.
6. Settings → **API Keys**: localizar **publishable** / anon (no abrir secret keys para A′).

### Fase M1 — Crear identidad (aún sin policy de backup)

1. Authentication → Users → **Add user** (email + password fuertes; no reutilizar credenciales humanas).
2. Copiar **User UID**.
3. (Opcional) Deshabilitar confirmación email si el proyecto lo exige para login programático.
4. No asignar este usuario a la app Android.

### Fase M2 — Policies SELECT (cambio de producción — requiere OK aparte)

1. SQL Editor: pegar `CREATE POLICY` de §5 con el UID real.
2. Verificar que policies previas de la app siguen listadas.
3. Prueba manual negativa/positiva (M3).

### Fase M3 — Pruebas de permisos (manual / script local sintético + humo)

| Prueba | Esperado |
|---|---|
| Login usuario backup → list `mycar-fotos-privadas` | 200 / objetos o [] |
| List `mycar-documentos-privados` | 200 |
| Download 1 objeto sintético de lab **o** objeto no sensible de prueba | 200 si existe |
| Upload a esos buckets | **403/401** |
| Delete | **403/401** |
| List otro bucket (si existe) | vacío o 403 |
| Login usuario app normal | comportamiento previo intacto |
| Backend Render (smoke app) | fotos/docs siguen OK |
| Rollback DROP POLICY → list backup | falla; app sigue OK |

### Fase M4 — Credential Manager + dry-run inventario

Solo tras M3 OK y tu autorización de inventario.

---

## 7. Renovación automática (diseño Task Scheduler)

```text
[Task desactivada] → sync script
  → CredRead(refresh, publishable, url)
  → POST /auth/v1/token?grant_type=refresh_token
  → access_token en memoria
  → Storage list/download con Bearer access_token + apikey publishable
  → si refresh rotado → CredWrite nuevo refresh
  → scrub memoria / exit
```

- Access token corto (~1 h): renovar en cada run semanal es suficiente.
- Si refresh inválido: fallar con `auth_failed`, **no** caer a service_role.
- Mutex / dry-run / egress caps del motor S2 se mantienen.

**Cambios de código futuros (no ahora):** adaptar `ReadOnlySupabaseClient` / sync PS1 a modo `auth_user` (publishable + refresh) además del modo secret (B).

---

## 8. Pruebas a preparar (sin tocar prod)

| ID | Tipo | Objetivo |
|---|---|---|
| T1 | Unit | Headers: publishable en `apikey`, user JWT en `Authorization` (no sb_secret) |
| T2 | Unit | Cliente sigue bloqueando PUT/DELETE |
| T3 | Doc/SQL | Checklist M3 permisos |
| T4 | Doc | Script rollback + verificación app |
| T5 | Integración local | Fake Auth refresh → stream download (sintético) |
| T6 | Humo post-M2 | Solo cuando autorices: list dry-run real |

---

## 9. Riesgos residuales de A′

1. **Cambio en producción** (policies + usuario) inevitable para privilegio mínimo real.  
2. **Usuario `authenticated`** podría alcanzar otras APIs Supabase si hay RLS laxa en tablas del proyecto (mitigar con auditoría M0).  
3. **Robo del refresh token** = lectura de ambos buckets hasta revocar sesiones (no escritura si policies OK).  
4. **No** sustituye cifrado age local ni ACL Windows.  
5. A-clásica sigue siendo inadecuada sin JWT maestra en PC.

---

## 10. Relación con opción B

Solo si rechazas A′ (p.ej. no quieres ningún cambio SQL en prod):

- B = `sb_secret_` dedicado o reutilizado → elevado / BYPASSRLS.  
- Más simple, **peor** privilegio.  
- No requerida mientras A′ sea aceptable.

---

## 11. Pasos exactos para continuar (orden)

1. **Tú:** Apruebas A′ (Auth user + SELECT RLS) y descartas A-clásica por JWT maestra.  
2. **Tú:** Ejecutas **solo M0** (inventario de policies existentes; sin CREATE POLICY).  
3. **Nosotros (tras tu OK M0):** plantilla SQL final con nombres fijos + checklist firmada.  
4. **Tú autorizas M1+M2** → creas usuario + policies.  
5. **Tú/nosotros:** M3 pruebas permisos/aislamiento/rollback.  
6. **Tú autorizas:** Cred Manager + dry-run inventario.  
7. Backup real y `-Enable` tarea: **más adelante**, autorización separada.

---

## Resumen GO/NO-GO

| Ítem | Veredicto |
|---|---|
| A-clásica (custom role + firmar JWT) | **NO-GO** (exige JWT maestra en PC) |
| A′ Auth user + RLS SELECT 2 buckets | **GO de diseño** en Free/$0 |
| Aplicar SQL / crear usuario ahora | **NO-GO** hasta tu OK |
| Inventario / download / Enable task | **NO-GO** |
| Opción B | No necesaria aún; inferior en privilegio |
