# FASE M2 — Policy SELECT para usuario de respaldo

**Estado:** SQL listo para que **tú** lo ejecutes manualmente.  
El agente **no** aplica cambios en producción.

Archivo SQL: `scripts/ops/supabase_m2_backup_select_policies.sql`

---

## Garantías respecto a MYCAR

| Componente | ¿Afectado por esta policy? |
|---|---|
| Backend Render (`sb_secret_` / service_role) | **No** — BYPASSRLS; fotos/docs siguen igual |
| Android (URLs firmadas) | **No** |
| Neon | **No** |
| Otros usuarios Auth de la app | **No** — la policy exige el UUID del backup |
| Usuario backup | Solo **SELECT** en los 2 buckets (list/download) |

No se crean policies INSERT / UPDATE / DELETE.

Con M0 (0 policies previas), esta será la **única** policy permisiva de Storage hasta que añadáis más. Eso no rompe MYCAR porque la app no depende de RLS de `authenticated` para Storage.

---

## 1. Dónde reemplazar el UUID

1. Abre en el editor (local):  
   `C:\Proyectos\MyCarEquipo1-talleres-apk\scripts\ops\supabase_m2_backup_select_policies.sql`
2. Busca el placeholder:

   ```text
   00000000-0000-0000-0000-000000000000
   ```

3. Sustitúyelo por el **User UID** del usuario backup (el que guardaste en M1).  
   Debe quedar **entre comillas simples** delante de `::uuid`, por ejemplo:

   ```sql
   auth.uid() = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890'::uuid
   ```

4. Si descomentas la policy opcional de `storage.buckets`, cambia el UUID **también** ahí.
5. **No** subas el archivo con tu UUID real a Git/PRs (vuelve a poner el placeholder antes de commit, o no commitees la copia personal).

---

## 2. Cómo ejecutar el SQL manualmente en Supabase

1. [Dashboard](https://supabase.com/dashboard) → tu proyecto → **SQL Editor**.
2. **New query**.
3. Copia **solo** el bloque `CREATE POLICY mycar_backup_reader_select_objects ... ;`  
   (con el UUID ya sustituido).  
   Deja comentada la policy de `storage.buckets` en la primera pasada.
4. Pulsa **Run**.
5. Debe mostrar éxito (sin error de “policy already exists”).
6. Verificación solo lectura (misma sesión o nueva query):

   ```sql
   SELECT policyname, tablename, cmd, roles, qual
   FROM pg_policies
   WHERE schemaname = 'storage'
     AND policyname LIKE 'mycar_backup%';
   ```

   Esperado: 1 fila, `cmd = SELECT`, `tablename = objects`.

7. Guarda el texto de **ROLLBACK** a mano (o déjalo en el archivo) por si M3 falla.

### Si “policy already exists”

```sql
DROP POLICY IF EXISTS mycar_backup_reader_select_objects ON storage.objects;
```

Luego vuelve a ejecutar el `CREATE POLICY` (solo si fue un intento tuyo previo).

### Policy opcional de buckets

Solo si en M3 el **list** falla de forma clara por permisos de bucket: descomenta y ejecuta `mycar_backup_reader_select_buckets` con el mismo UUID.

---

## 3. SQL de rollback (manual)

```sql
DROP POLICY IF EXISTS mycar_backup_reader_select_objects ON storage.objects;
DROP POLICY IF EXISTS mycar_backup_reader_select_buckets ON storage.buckets;
```

Opcional después: Auth → usuario backup → ban/delete + revoke sessions.

Tras rollback, el usuario backup vuelve a **no** poder leer Storage (RLS + sin policy). MYCAR sigue OK.

---

## 4. Qué no hacer en M2

- No crear policies INSERT/UPDATE/DELETE.
- No usar `USING (true)`.
- No pegar `service_role` / `sb_secret_` en el PC.
- No activar Task Scheduler.
- No lanzar backup real ni dry-run de inventario hasta autorizar M3/credenciales.

---

## 5. Siguiente paso

Cuando el `CREATE POLICY` haya corrido y la query de verificación muestre la fila:

Responde **“M2 aplicado”** (sin pegar el UUID ni secretos).

Entonces se puede autorizar **M3** (pruebas de aislamiento con publishable + sesión del usuario backup). El plan M3 está en `docs/ops/BACKUP_SUPABASE_M3_PRUEBAS.md`.
