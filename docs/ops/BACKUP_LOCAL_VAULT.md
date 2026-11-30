# Vault local de backups Neon (costo $0)

Alternativa **gratuita**. Cloudflare R2 permanece **desactivado** (`BACKUP_COSTO_CERO.md`, `BACKUP_R2_SETUP.md`).

## Rutas definitivas (fuera de Descargas y fuera del repo Git)

Proyecto MyCar: `C:\Proyectos\MyCarEquipo1-talleres-apk`  
Vault seguro (hermano del proyecto, **no** versionado):

| Rol | Ruta exacta | Política |
|---|---|---|
| Raíz segura | `C:\Proyectos\MyCarSecure` | ACL restringida (usuario + SYSTEM + Administrators) |
| Backups | `C:\Proyectos\MyCarSecure\Backups\` | ZIP + RESTORE_DRILL; el sync no los borra |
| Vault 4+1 | `C:\Proyectos\MyCarSecure\vault\` | weekly / monthly / evidence / registry |
| Clave privada age | `C:\Users\3795f\MyCarSecure\mycar-neon-backup-age.key` | **Independiente**; nunca en `MyCarSecure` del proyecto ni en Git |

Copia antigua en Descargas (conservar hasta autorización de borrado):  
`C:\Users\3795f\Downloads\MyCarSecure\`

## Scripts

| Script | Función |
|---|---|
| `scripts/ops/sync_local_backup_vault.ps1` | Seed local y/o sync desde Actions → `C:\Proyectos\MyCarSecure` |
| `scripts/ops/register_local_vault_task.ps1` | Task Scheduler domingo 10:00 + `StartWhenAvailable` |
| `scripts/ops/backup_vault_retention.py` | 4+1 + SHA-256 antes de borrar |

## Uso

```powershell
# Importar ZIP ya presente en C:\Proyectos\MyCarSecure\Backups
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -SeedFromLocal

# Sync desde GitHub (main + .sql.age válido)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1

# Task Scheduler (domingo 10:00, recupera si el PC estaba apagado)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/register_local_vault_task.ps1
```

### Garantías

- Solo branch **main**, eventos `schedule` | `workflow_dispatch`.
- Si un run no trae `.sql.age`, prueba el siguiente.
- Compara `zip_sha256` vs `RESTORE_DRILL_*.txt` y `age_bytes` / `age_sha256` vs evidence.
- Re-sync del mismo stamp+SHA → **idempotent skip**.
- Dry-run: sin eliminaciones.
- Fallo → no deja `status=ok` en `registry\sync_log.csv`.
- Nada de esto vive dentro del clon Git.

## Comprobar descarga correcta

1. `C:\Proyectos\MyCarSecure\vault\weekly\neon_mycar_full_STAMP.sql.age` existe.
2. `vault\registry\sync_log.csv` → `status=ok` o `idempotent_skip` con `sha256=`.
3. `Get-FileHash ...\weekly\....sql.age -Algorithm SHA256` coincide con el log.
4. Task log: `vault\registry\task_scheduler.log` termina en `OK`.
5. `icacls C:\Proyectos\MyCarSecure` solo muestra tu usuario, SYSTEM y Administrators.

## Task Scheduler

- Tarea: `MyCar-LocalBackupVault-Sync` — domingo **10:00** local, `StartWhenAvailable=true`.
- Auth: wrapper obtiene `GH_TOKEN` efímero desde Git Credential Manager (sin guardar token en disco).
- Log: `C:\Proyectos\MyCarSecure\vault\registry\task_scheduler.log`.
- Re-registrar: `scripts/ops/register_local_vault_task.ps1`.

## Restore

Usar la clave en `C:\Users\3795f\MyCarSecure\mycar-neon-backup-age.key`.  
Ver `BACKUP_ACTIVACION.md`. Nunca Neon prod.
