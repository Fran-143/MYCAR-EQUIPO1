# Supabase Storage backup — FASE S2 (implementación + pruebas sintéticas)

**Estado:** implementado, pruebas sintéticas OK, **tarea desactivada**, **sin descarga de datos reales**.  
**Política:** costo $0 · sin R2 · sin facturación · independiente de Neon.

Diseño aprobado: `BACKUP_SUPABASE_DISENO_S0_S1.md`. Plan base: `BACKUP_SUPABASE_PLAN.md`.

---

## Artefactos

| Ruta | Rol |
|---|---|
| `scripts/ops/supabase_storage_backup.py` | Motor: incremental, age/synth crypto, 4+1, egress, mutex |
| `scripts/ops/test_supabase_storage_backup.py` | 21 pruebas sintéticas (sin red) |
| `scripts/ops/sync_supabase_storage_backup.ps1` | Wrapper Windows + Credential Manager |
| `scripts/ops/store_supabase_backup_credential.ps1` | Guarda URL/secret en CredWrite (no disco vault) |
| `scripts/ops/register_supabase_storage_task.ps1` | Task `MyCar-SupabaseBackup-Sync` (OFF por defecto) |
| `C:\Proyectos\MyCarSecure\SupabaseStorage\` | Vault local (fuera de Git) |

Clave age (cuando se autorice real): **separada**, p.ej. `%USERPROFILE%\MyCarSecure\mycar-supabase-storage-age.key` — nunca dentro del vault ni del repo. Distinta de la clave Neon si se desea aislamiento.

---

## Autenticación — privilegio mínimo (investigación)

Referencia oficial: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [Custom Roles (Storage)](https://supabase.com/docs/guides/storage/schema/custom-roles).

| Tipo | Formato | Privilegio |
|---|---|---|
| Secret key (recomendado) | `sb_secret_…` | Elevado; rol Postgres `service_role` + **BYPASSRLS** |
| Legacy service_role | JWT `eyJ…` | Equivalente elevado; deprecación anunciada ~2027 |
| Publishable / anon | `sb_publishable_…` / JWT anon | Bajo; sujeto a RLS — **no** lista buckets privados enteros |

| Opción backup | Viable sin tocar prod | Notas |
|---|---|---|
| Custom role + policy SELECT en `storage.objects` | **No** (SQL/políticas) | Única vía a privilegio mínimo real |
| Publishable / anon | No | Insuficiente para inventario completo privado |
| **`sb_secret_` o JWT service_role existente** | **Sí**, solo local | Misma superficie elevada |

**Decisión:** sin alternativa de solo-lectura sin modificar producción → secret existente en Windows Credential Manager; cliente HTTP allowlist list/download; HTTPS obligatorio; **redirects bloqueados**; `MYCAR_SUPABASE_ALLOWED_REFS` opcional. Preferir `sb_secret_` sobre JWT legacy cuando ambos existan. No regenerar secretos.

**Riesgos residuales:** secret con BYPASSRLS podría mutar Storage si se elude el allowlist. Mitigación futura: rol `storage_backup_reader` (OK Dashboard aparte).

---

## Comportamiento

- Inventario **recursivo** por prefijos; carpetas = `id=null` (docs Supabase); keys completas preservadas; paginación por prefijo.
- Fallo de listado → `inventory_failed` (sin tombstones ni snapshot).
- Full + incremental (size/etag/updated_at/remote_id; sin confiar solo en size/etag).
- Deduplicación content-addressed; manifiestos cifrados; incompletos no se publican.
- Tombstones solo tras inventario OK.
- Retención 4+1 **fail-closed**: manifiesto/objeto retenido corrupto → `gc_aborted`, cero borrados.
- Descarga HTTP **por bloques** (`download_stream`): presupuesto antes (Content-Length) y durante (corte mid-stream); no materializa el objeto completo si excede.
- Egress 250 MiB/run + 1 GiB/mes; parciales reales vía `on_chunk`; fallo sin cuerpo + size desconocido cobra `UNKNOWN_SIZE_FAIL_CHARGE` (1 MiB), nunca 1 byte.
- Cabeceras: `sb_secret_*` → solo `apikey`; JWT `service_role` → `Authorization: Bearer` + `apikey` (docs oficiales).
- ACL Windows: `--apply-acl` verifica con `icacls` o exit 5.
- Dry-run / mutex / logs sin PII.

Real mode: `--allow-real` + credencial + age. Default refuse (exit 2).

CI: `.github/workflows/mycar-supabase-storage-backup.yml` (sintéticos + age lab).

---

## Pruebas (evidencia)

```text
py -3 scripts/ops/test_supabase_storage_backup.py -v
Ran 38 tests ... OK
```

Incluye stream por bloques, parciales, headers sb_secret/JWT, anidación HTTP, GC fail-closed, age lab. Ver `BACKUP_SUPABASE_S2_EVIDENCIA.md`.

---

## Task Scheduler

- Nombre: `MyCar-SupabaseBackup-Sync`
- Domingo **12:00** (hora local Perú), `StartWhenAvailable=true`, `IgnoreNew`
- **Enabled=false** hasta `-Enable` con tu autorización
- No interfiere con Neon (`MyCar-LocalBackupVault-Sync` 10:00)

```powershell
# Solo registrar desactivada (OK ahora)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/register_supabase_storage_task.ps1

# NO ejecutar todavía:
# ... -Enable
# sync ... -AllowReal
```

---

## Credenciales necesarias (manual, cuando autorices datos reales)

1. URL del proyecto Supabase (la misma de fotos/docs si comparten proyecto).
2. Secret existente (`sb_secret_*` o JWT service_role) — **copia local**, no rotar.
3. Recipient age + identidad privada fuera del vault.
4. Guardar con `store_supabase_backup_credential.ps1` (CredWrite).

**No** crear secretos nuevos en Dashboard salvo procedimiento aparte autorizado.

---

## Acciones manuales pendientes

1. Revisar/aprobar este PR (sin merge hasta tu OK).
2. Confirmar Usage Free (storage + egress) en Dashboard.
3. Cuando autorices: inventario dry-run real (`-AllowReal -DryRun`) → full controlado.
4. Activar tarea solo con `-Enable` tras OK del primer backup real.
5. No autorizar restore a producción (solo laboratorio).

---

## Veredicto (post-auditoría)

| Criterio | Resultado |
|---|---|
| Inventario recursivo + abort en list fail | OK |
| Retención fail-closed | OK |
| HTTPS / no-redirect / ACL verificada | OK |
| Egress anti-bypass + persistencia | OK |
| Pruebas 33/33 + CI workflow | OK |
| Auth privilegio mínimo sin tocar prod | **NO disponible** — documentado |
| Datos reales / Enable task | **NO-GO** |

**GO** para merge del hardening S2 (sintéticos).  
**NO-GO** para `-AllowReal` / `-Enable` / descarga real.
