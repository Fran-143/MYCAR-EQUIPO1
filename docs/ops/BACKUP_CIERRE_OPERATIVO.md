# Cierre operativo — backups locales Neon + Supabase (MyCar)

**Fecha de cierre:** 2026-11-30  
**main verificado:** `9fffbbf` — PR #66/#67 (Neon vault + Task) · PR #69/#70 (Storage S2) · **PR #71** (A′ / M3 / primer full + progreso).

Copia operativa fuera de Git (mismo contenido de control):  
`C:\Proyectos\MyCarSecure\registry\CIERRE_OPERATIVO_NEON_SUPABASE.md`

## Política

| Regla | Estado |
|---|---|
| Costo **$0** | Vigente |
| Sin tarjetas / facturación automática de backups | Vigente |
| Cloudflare R2 | **Desactivado** (`MYCAR_BACKUP_R2_ENABLED` ≠ true) |
| `service_role` / `sb_secret_` en el PC (Storage) | **Prohibido** — modo A′ |
| Cambios de producción Supabase/Neon por backups | Ninguno en este cierre |

---

## Estado OPERATIVO (ambos stacks)

| Componente | Estado |
|---|---|
| Neon semanal cifrado age (GH Actions `17 6 * * 0`) | Activo |
| Artifact GH 35 días + watchdog | Activo |
| Vault Neon local 4+1 | `C:\Proyectos\MyCarSecure\vault\` |
| Task Neon | `MyCar-LocalBackupVault-Sync` — dom **10:00** · Enabled · Ready |
| Vault Supabase Storage | `C:\Proyectos\MyCarSecure\SupabaseStorage\` |
| Task Supabase | `MyCar-SupabaseBackup-Sync` — dom **12:00** · Enabled · Ready |
| Primer full Supabase | stamp `20261201_015755` · 88 objetos · `status=ok` · restore drill OK |

---

## Tareas → scripts definitivos (confirmado 2026-11-30)

Wrappers regenerados con `register_*_task.ps1 -Enable` desde `main`:

| Tarea | Wrapper | Invoca |
|---|---|---|
| `MyCar-LocalBackupVault-Sync` | `MyCarSecure\vault\registry\run_sync_task.ps1` | `scripts\ops\sync_local_backup_vault.ps1` |
| `MyCar-SupabaseBackup-Sync` | `MyCarSecure\SupabaseStorage\registry\run_supabase_backup_task.ps1` | `scripts\ops\sync_supabase_storage_backup.ps1` `-AllowReal` + age recipient/identity |

Auth:

- Neon: `GH_TOKEN` efímero (Git Credential Manager) → limpia al salir  
- Supabase: Cred Manager `MyCar/SupabaseStorageBackup` (JSON `auth_user`) + refresh rotado  

Age (separadas):

- Neon: `%USERPROFILE%\MyCarSecure\mycar-neon-backup-age.key`  
- Supabase: `%USERPROFILE%\MyCarSecure\mycar-supabase-storage-age.key` (+ `.recipient.txt`)

---

## Rutas

| Rol | Ruta |
|---|---|
| Proyecto Git | `C:\Proyectos\MyCarEquipo1-talleres-apk` |
| Raíz segura | `C:\Proyectos\MyCarSecure\` |
| Copia antigua Descargas (Neon) | `%USERPROFILE%\Downloads\MyCarSecure\` — **conservar** hasta OK post 2026-12-06 |

ACL: usuario actual + SYSTEM + Administrators.

---

## Pendiente (cola operativa — sin acción ahora)

1. **2026-12-06 ~10:00** — verificar Task Neon (`OK exit=0` + weekly `.sql.age`).  
2. **2026-12-06 ~12:00** — verificar Task Supabase (`TASK_OK` + snapshot/progreso).  
3. Tras Neon OK — autorización explícita para borrar Descargas legacy.  

Monitor Supabase si la consola no muestra progreso:  
`scripts\ops\monitor_supabase_backup_progress.ps1`

---

## Docs relacionadas

- `BACKUP_LOCAL_VAULT.md` · `BACKUP_COSTO_CERO.md` · `BACKUP_R2_SETUP.md` (R2 diferido)  
- `BACKUP_SUPABASE_FIRST_REAL_CIERRE.md` · `BACKUP_SUPABASE_M3_CIERRE_FINAL.md`  
- Diseño M0–M3 / Auth A′ bajo `docs/ops/BACKUP_SUPABASE_*.md`
