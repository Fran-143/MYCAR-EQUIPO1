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

| Opción | Viable sin tocar prod | Notas |
|---|---|---|
| Custom role + RLS SELECT en `storage.objects` | **No** (requiere SQL/políticas en proyecto) | Ideal a futuro; docs Supabase “Custom Roles” |
| Publishable / anon | No lista buckets privados enteros | Insuficiente |
| S3 keys limitadas | Puede requerir config dashboard | No adoptado ($0 / sin cambios) |
| **Secret / service_role existente** | **Sí**, solo local | Bypass RLS completo → riesgo |

**Decisión S2:** sin alternativa viable sin modificar producción → usar secret existente **solo en Windows Credential Manager** (`MyCar/SupabaseStorageBackup`), inyectado en env efímero por el sync script. El cliente HTTP **bloquea** PUT/PATCH/DELETE y POST fuera de `/object/list/`. No se regeneran secretos. No se modifican políticas.

**Riesgos residuales:** un script comprometido con el secret podría escribir/borrar en Storage pese al allowlist del cliente (defensa en profundidad solo en nuestro código). Mitigación futura: rol `storage_backup_reader` (requiere tu OK en Dashboard).

---

## Comportamiento

- Full inicial + incrementales (metadatos: size, etag, updated_at, remote_id; **no** confiar solo en size/etag).
- Deduplicación content-addressed (`objects/{sha[:2]}/{sha}.age`).
- Manifiestos cifrados; snapshots incompletos **no** se publican.
- Tombstones: objeto ausente en cloud se conserva local mientras un snapshot retenido lo referencie.
- Retención: 4 weekly + 1 monthly; GC de blobs solo con refcount 0 tras verificar integridad.
- Egress: **250 MiB/run** y **1 GiB/mes** (ajustable); fallos/reintentos cuentan; pausa sin publicar snapshot.
- Dry-run: inventario sin descarga ni borrados.
- Mutex `state/run.lock` evita ejecuciones simultáneas.
- Logs: sin tokens, sin object keys completas, sin nombres originales.

Real mode: requiere `--allow-real` / `-AllowReal` **y** credencial + age recipient. Por defecto el CLI rechaza (exit 2).

---

## Pruebas sintéticas (evidencia)

```text
py -3 scripts/ops/test_supabase_storage_backup.py -v
Ran 21 tests ... OK
```

Cubre: full, incremental, modificado, eliminado/tombstone, dedup, paginación, interrupción/reanudación, cifrado/restore, límites egress, retención 4+1, dry-run, auth fail, SHA-256/cuarentena, bloqueo write remoto, redaction, CLI refuse, snapshot incompleto, mutex, registry sin PII.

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

## Veredicto

| Criterio | Resultado |
|---|---|
| S2 scripts + 4+1 + age/synth + egress | OK |
| Pruebas sintéticas 21/21 | OK |
| Sin descarga real / sin secretos en Git | OK |
| Tarea desactivada | OK |
| Neon / APK / Render / Workers / R2 intactos | OK |
| Auth privilegio mínimo sin tocar prod | **NO disponible** — riesgos documentados; allowlist local |
| Listo para datos reales | **NO** — falta autorización explícita |

**GO condicionado** a merge + tu autorización antes de `-AllowReal` / `-Enable`.  
**NO-GO** para descarga de blobs de usuarios o activación automática en este momento.
