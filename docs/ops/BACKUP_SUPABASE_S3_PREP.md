# Supabase Storage — FASE S3 preparación (pre-inventario)

**Estado:** preparación local lista. **Inventario real y credenciales de producción: pendientes de tu autorización explícita.**  
**Política:** costo $0 · Free plan · sin R2 · sin Neon tocado · Task Scheduler OFF.

Cuotas Dashboard (confirmadas por operador):

| Métrica | Uso / Límite |
|---|---|
| Storage | 0.035 / 1 GB |
| Egress | 0.068 / 5 GB |
| Cached Egress | 0.103 / 5 GB |
| Log Ingestion | 0.307 / 1 GB |

Buckets privados: `mycar-fotos-privadas`, `mycar-documentos-privados`.

---

## 1. Merges en `main`

| PR | Merge commit | Contenido |
|---|---|---|
| #69 | `a92b0eb` | S2 motor + hardening inventario/retención |
| #70 | `cb6e187` | Descarga por bloques + headers + egress |

`main` local sincronizado en `cb6e187`.

## 2. Pruebas

```text
py -3 scripts/ops/test_supabase_storage_backup.py -v
Ran 38 tests in ~3s  OK
```

Incluye dry-run sin download/delete (test_12).

## 3. Vault y ACL

Raíz: `C:\Proyectos\MyCarSecure\SupabaseStorage\`  
Layout: `objects/`, `snapshots/weekly|monthly|staging/`, `state/`, `registry/`, `quarantine/`.

ACL verificada (`icacls`): solo **usuario actual**, **SYSTEM**, **Administrators** — sin Everyone.

## 4. Clave age (independiente de Neon)

| Rol | Ruta | Nota |
|---|---|---|
| Identidad privada Supabase | `%USERPROFILE%\MyCarSecure\mycar-supabase-storage-age.key` | **Fuera** del vault y de Git |
| Recipient (público) | `%USERPROFILE%\MyCarSecure\mycar-supabase-storage-age.recipient.txt` | Leer localmente; no pegar en Issues |
| Neon (intacta) | `%USERPROFILE%\MyCarSecure\mycar-neon-backup-age.key` | **No modificada** |

ACL restringida en la identidad privada. Nunca copiar la privada al repo ni a `SupabaseStorage\`.

## 5. Autenticación de mínimo privilegio (evaluación)

Referencias: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [Custom Roles Storage](https://supabase.com/docs/guides/storage/schema/custom-roles).

| Opción | Privilegios | ¿Sin tocar prod? | Recomendación |
|---|---|---|---|
| **A.** Custom role + RLS `SELECT` solo en buckets MyCar + JWT firmado | Solo lectura Storage | **No** (SQL/policies) | Ideal a medio plazo |
| **B.** Nuevo `sb_secret_` dedicado “backup” en Dashboard | Elevado (BYPASSRLS) | Crea secret nuevo; no rota el de Render | Mejor que reutilizar el de la app si aceptas un secret elevado aislado |
| **C.** Reutilizar `sb_secret_` / JWT `service_role` de Render | Elevado completo | Sí, copia local | **No automático.** Solo si lo autorizas; mayor blast radius |
| Publishable / anon | RLS | Sí | **Insuficiente** para listar buckets privados enteros |

**Decisión de preparación:** no se ha copiado ningún secret de producción.  
Para el dry-run de inventario (cuando lo autorices) hace falta **alguna** credencial capaz de `list` en ambos buckets. El cliente del script solo permite list/download y bloquea write/delete; eso no sustituye un rol de solo lectura en Supabase.

**Preferencia documentada:** (1) A si autorizas cambio controlado en Dashboard; (2) B secret dedicado; (3) C solo con OK explícito.

Cabeceras del script (ya en código):

- `sb_secret_*` → solo header `apikey`
- JWT `eyJ…` service_role → `Authorization: Bearer` + `apikey`

## 6. Cómo guardar credenciales (Windows Credential Manager)

**No pegues URL ni secret en el chat.** Ejecuta en tu máquina:

```powershell
cd C:\Proyectos\MyCarEquipo1-talleres-apk
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ops\store_supabase_backup_credential.ps1
```

1. Cuando pida **URL**: pega `https://<tu-ref>.supabase.co` (HTTPS, sin path).
2. Cuando pida **secret** (oculto): pega el valor que **tú** elijas según §5 (preferible `sb_secret_` dedicado; no lo compartas aquí).
3. Confirma mensaje `OK stored … MyCar/SupabaseStorageBackup`.
4. Opcional allowlist de proyecto:
   ```powershell
   $env:MYCAR_SUPABASE_ALLOWED_REFS = "<tu-project-ref>"
   ```
5. Para borrar la credencial más adelante:
   ```powershell
   powershell -File scripts\ops\store_supabase_backup_credential.ps1 -Remove
   ```

El sync lee la credencial en memoria y la limpia al terminar; no la escribe en el vault.

## 7. Dry-run real de inventario (preparado — no ejecutado)

Cuando autorices **inventario list-only**:

```powershell
cd C:\Proyectos\MyCarEquipo1-talleres-apk
$recip = (Get-Content -Raw "$env:USERPROFILE\MyCarSecure\mycar-supabase-storage-age.recipient.txt").Trim()
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ops\sync_supabase_storage_backup.ps1 `
  -AllowReal -DryRun -ApplyAcl `
  -AgeRecipient $recip `
  -MaxRunBytes 262144000 -MaxMonthBytes 1073741824
```

**Garantías dry-run (código + test_12):**

- Lista objetos (recursivo); **no** llama `download_stream` / descarga de cuerpo.
- **No** publica snapshots nuevos con blobs.
- **No** elimina objetos locales ni remotos.
- Puede escribir solo meter/log de inventario en `registry\` (metadatos operativos, sin keys completas).

Egress esperado del dry-run: despreciable (solo API list), muy por debajo de 5 GB Free.

**Aún no autorizado:** full/incremental real (`-AllowReal` sin `-DryRun`).

## 8. Task Scheduler

`MyCar-SupabaseBackup-Sync`: **Disabled**, domingo 12:00, `StartWhenAvailable` en XML.  
No ejecutar `register_supabase_storage_task.ps1 -Enable` hasta tu OK posterior al primer backup real.

## 9. Límites de transferencia (backup real futuro)

Iniciales: **250 MiB/run**, **1 GiB/mes** exclusivo backup.  
Storage actual ~35 MB → un full cabe holgado en Free egress si se hace en ventana controlada.

## 10. Checklist de autorización pendiente

- [ ] Autorizar uso de credencial (opción A / B / C de §5)
- [ ] Autorizar **dry-run inventario real** (`-AllowReal -DryRun`)
- [ ] Tras revisar conteos: autorizar primer backup real
- [ ] Tras OK backup: autorizar `-Enable` de la tarea

---

## Veredicto preparación S3

| Ítem | Estado |
|---|---|
| main + #69/#70 | OK |
| 38 pruebas | OK |
| Vault + ACL | OK |
| age Supabase independiente | OK (Neon intacta) |
| Task OFF | OK |
| Credenciales prod en máquina del agente | **No** (correcto) |
| Inventario real | **Bloqueado** hasta tu OK |

**GO** para que configures Credential Manager cuando elijas la opción de auth.  
**NO-GO** para inventario/backup real hasta autorización explícita.
