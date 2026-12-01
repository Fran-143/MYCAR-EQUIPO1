# FASE M3 — Cierre y evidencias

**Fecha cierre código:** 2026-11-30  
**Modo:** A′ (Auth user + publishable + refresh_token)  
**Sin** service_role · **Sin** respaldo completo · **Sin** Task Enable · Costo $0

---

## 1. Evidencia operador (sonda M3 inicial)

Reportado por el operador tras Cred Manager + primera sonda:

| Campo | Valor |
|---|---|
| Refresh token rotated | sí |
| `go` / `list_ok` / `writes_denied` | true |
| Documentos / Fotos list | 200 (count 4 / 2) |
| Upload/delete HTTP | 400 |
| `policy_buckets_ok` | null |

**Hallazgo de cierre:** esos 400 iniciales **no** eran RLS. Cuerpos reales al re-sondar con captura:

- Upload `application/octet-stream` → `InvalidMimeType` (415 en cuerpo)
- DELETE con `Content-Type: application/json` sin body → `InvalidRequest` (Fastify)

Por tanto la primera corrida **no** demostraba aislamiento de escritura.

---

## 2. Sonda v2 (cierre) — RLS confirmado

Tras corregir MIME (`image/jpeg` / `application/pdf`) y DELETE sin Content-Type JSON:

| Campo | Resultado cierre |
|---|---|
| `go` | **true** |
| `failures` | `[]` |
| `list_ok` | true (docs=4, fotos=2) |
| `writes_denied` | true |
| `rls_deny_confirmed` | **true** |
| `no_synthetic_residue` | **true** (prefijo `m3-isolation-probe` count=0) |
| Upload cuerpo | `403` / `AccessDenied` / `new row violates row-level security policy` |
| Delete cuerpo | `404` / `NoSuchKey` / Object not found (objeto nunca creado) |
| Refresh | rotado de nuevo en Cred Manager |

Clasificador: `classify_storage_deny` distingue `rls_or_auth` · `not_found` · `invalid_request` · `allowed`.

Referencias Storage legacy 400+403: [error codes](https://supabase.com/docs/guides/storage/debugging/error-codes), storage#640.

---

## 3. Objetos reales / sintéticos

- Keys de escritura solo bajo `m3-isolation-probe/…`.
- Tras write-deny, la sonda lista el prefijo: **count debe ser 0** en ambos buckets.
- No se autorizó ni ejecutó DELETE/UPDATE sobre paths de usuarios.
- Listados raíz (count 2 / 4) son **metadatos de inventario**; no implican descarga de contenido.

---

## 4. Política M2

Diseño aplicado (`supabase_m2_backup_select_policies.sql`):

- `mycar_backup_reader_select_objects` · `SELECT` · `authenticated`
- `auth.uid() = <backup>` **AND** `bucket_id IN (fotos, documentos)`
- `with_check` NULL

Verificación recomendada (solo lectura, SQL Editor) — **no pegar UUID/qual en el chat**:

```sql
SELECT policyname, cmd, roles,
       (qual ILIKE '%mycar-fotos-privadas%'
        AND qual ILIKE '%mycar-documentos-privados%') AS both_buckets,
       (with_check IS NULL) AS with_check_null
FROM pg_policies
WHERE schemaname = 'storage'
  AND policyname = 'mycar_backup_reader_select_objects';
```

Esperado: `both_buckets = true`. Opcional: pasar `-PolicyQual` a la sonda (solo local).

---

## 5. Smoke MYCAR (app / Render)

| Chequeo | Quién | Resultado |
|---|---|---|
| Subir o ver foto/documento con flujo normal de la app | Operador | ☐ confirmar OK (atestación manual) |
| Backend Render sigue con secret/service_role (BYPASSRLS) | Diseño | sin cambio de código app en M3 |

Diseño: policy SELECT acotada al uid backup no altera grants del service_role de Render.

---

## 6. Renovación refresh_token

| Paso | Evidencia |
|---|---|
| Target Cred Manager | `MyCar/SupabaseStorageBackup` |
| Blob | `kind=auth_user` (publishable + refresh_token + user_id) |
| Rotación | operador + cierre: “Cred Manager: refresh_token rotated” en cada sonda/sync |
| Persistencia | `CredWrite` tras refresh si Auth rota el token |
| Log vault | `registry/task_scheduler.log` → `CRED_REFRESH_ROTATED` (sin secretos) |
| Limpieza | env efímero eliminado al salir del PS1 |
| Prohibido | `sb_secret_` / service_role en PC |

Prueba unitaria: `test_refresh_rotates_credential_blob`.

---

## 7. Sintéticos + CI (ejecutado en cierre)

| Suite | Resultado |
|---|---|
| `test_supabase_backup_auth_user_m0.py` | **13/13 OK** |
| `test_supabase_storage_backup.py` | **40/40 OK** |
| Workflow | `.github/workflows/mycar-supabase-storage-backup.yml` (auth_user + refusals) |

---

## 8. Inventario dry-run ejecutado (sin descarga)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts/ops/sync_supabase_storage_backup.ps1 -AllowReal -DryRun
```

Resultado real (cierre):

```json
{
  "status": "dry_run_ok",
  "dry_run": true,
  "downloaded": 0,
  "egress_run_bytes": 0,
  "egress_month_bytes": 0,
  "snapshot": null,
  "inventory_count": 87,
  "inventory_failed": false,
  "errors": []
}
```

- Auth mode A′; sin age en DryRun.
- Listado recursivo: 87 objetos metadatos; **0** bytes de contenido.
- **No** se publicó snapshot; **no** Task Enable; **no** sync completo.

---

## 9. Veredicto

| Ámbito | Estado |
|---|---|
| Aislamiento write (RLS) | **GO** — upload `AccessDenied` RLS; delete `NoSuchKey`; residuo sintético 0 |
| Refresh Cred Manager | **GO** |
| Sintéticos locales | **GO** |
| Inventario dry-run | **GO** (`dry_run_ok`, count=87, downloaded=0) |
| Smoke MYCAR app | **pendiente atestación operador** |
| Respaldo completo / Task | **NO autorizado** — no ejecutar aún |

**GO para inventario real (dry-run)** — ya ejecutado con éxito.  
Siguiente paso solo tras tu OK explícito: sync con age **sin** Enable de Task (o Enable aparte).
