# Vault local de backups Neon (costo $0)

Alternativa **gratuita**. Cloudflare R2 permanece **desactivado** (`BACKUP_COSTO_CERO.md`, `BACKUP_R2_SETUP.md`).

## Rutas MyCarSecure (estructura existente)

| Rol | Ruta exacta | Política |
|---|---|---|
| Raíz | `C:\Users\<USER>\Downloads\MyCarSecure` | Reutilizar; no duplicar árbol paralelo |
| Originales descargados | `...\MyCarSecure\Backups\` | **Solo lectura** para el sync (no borrar / no sobrescribir) |
| Vault 4+1 gestionado | `...\MyCarSecure\vault\` | weekly / monthly / evidence / registry |
| Clave privada age | `C:\Users\<USER>\MyCarSecure\mycar-neon-backup-age.key` (u otro offline) | **Fuera** de `Backups\` y `vault\` |

En este equipo (operador actual):

- Backups: `C:\Users\3795f\Downloads\MyCarSecure\Backups`
- Vault: `C:\Users\3795f\Downloads\MyCarSecure\vault`
- Age key: `C:\Users\3795f\MyCarSecure\mycar-neon-backup-age.key`

## Scripts

| Script | Función |
|---|---|
| `scripts/ops/sync_local_backup_vault.ps1` | Seed local y/o sync desde Actions |
| `scripts/ops/register_local_vault_task.ps1` | Task Scheduler semanal + `StartWhenAvailable` |
| `scripts/ops/backup_vault_retention.py` | 4+1 + SHA-256 antes de borrar |

## Uso

```powershell
# 1) Importar ZIP ya descargado (no modifica Backups\)
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -SeedFromLocal

# 2) Listar corridas main con backup
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -ListOnly

# 3) Sync desde GitHub (elige la 1ª corrida main schedule/dispatch con .sql.age)
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1

# 4) Registrar tarea domingo 10:00 local (recupera si el PC estaba apagado)
powershell -ExecutionPolicy Bypass -File scripts/ops/register_local_vault_task.ps1
```

### Garantías del sync

- Solo branch **main**, eventos `schedule` | `workflow_dispatch`.
- Si un run no trae `.sql.age`, prueba el siguiente.
- Compara `age_bytes` / `age_sha256` (si están en evidence) y `zip_sha256` vs `RESTORE_DRILL_*.txt` en seed.
- Re-sync del mismo stamp+SHA → **idempotent skip** (sin duplicados).
- Dry-run: sin eliminaciones en retención.
- Fallo → no deja `status=ok` en `registry/sync_log.csv`.

## Cómo comprobar que el respaldo se descargó bien

1. Existe `vault\weekly\neon_mycar_full_STAMP.sql.age`.
2. `registry\sync_log.csv` tiene línea `status=ok` o `idempotent_skip` con `sha256=...`.
3. (Opcional) `Get-FileHash vault\weekly\....sql.age -Algorithm SHA256` coincide con el log.
4. Tras Task Scheduler: `vault\registry\task_scheduler.log` termina en `OK`.
5. Originales en `Backups\` siguen con mismo tamaño/fecha.

## Task Scheduler

- `StartWhenAvailable=true`: si el PC estaba apagado el domingo, Windows ejecuta la tarea al volver.
- `RunOnlyIfNetworkAvailable=true`: necesita red para `gh run download`.
- Log: `Downloads\MyCarSecure\vault\registry\task_scheduler.log`.

## Restore

Clave age **solo local** (ruta fuera del vault). Ver `BACKUP_ACTIVACION.md`. Nunca Neon prod.
