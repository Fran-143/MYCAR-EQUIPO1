# Vault local de backups Neon (costo $0)

Alternativa **gratuita e independiente de almacenamiento cloud de pago**.  
Cloudflare R2 queda **permanentemente desactivado** hasta nueva autorización explícita (política infraestructura $0).

## Qué hace

1. Descarga el artifact cifrado más reciente de Actions (`mycar-backup-neon`).
2. Conserva solo `.sql.age` + evidencias (nunca SQL en claro).
3. Aplica retención **4 weekly + 1 monthly** en disco local.
4. Verifica SHA-256 / tamaño **antes** de eliminar copias antiguas administradas.

Script: `scripts/ops/sync_local_backup_vault.ps1`  
Motor de retención: `scripts/ops/backup_vault_retention.py --backend local`

## Requisitos

- GitHub CLI (`gh`) autenticado con acceso de lectura al repo.
- Python 3.
- Espacio en disco local (orden de MB; dumps MyCar cifrados son pequeños).
- Clave privada age **offline** (solo para restore drills; el sync no la usa).

## Uso

```powershell
# Ver corridas disponibles (sin descargar)
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -ListOnly

# Primera sync con dry-run (no elimina en el vault local)
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -DryRun

# Sync real 4+1
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1

# Vault en otra ruta
powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1 -VaultRoot "$env:USERPROFILE\MyCarSecure\vault"
```

Estructura resultante:

```text
MyCarSecure/vault/
  weekly/*.sql.age
  monthly/*_monthly.sql.age
  evidence/...
  registry/sync_log.csv   # fecha, run id, sha256 (sin secretos)
```

## Relación con GitHub Artifacts

| Capa | Rol |
|---|---|
| Artifact GH (35 días) | Buffer temporal automático del cron |
| Vault local 4+1 | Copia recuperable **fuera** de Actions |
| R2 | Código presente pero **off**; no activar sin OK y sin política $0 |

Recomendación: ejecutar el sync **después de cada domingo** (o tras un dispatch autorizado), antes de que caduque el artifact.

## Restore (local)

1. Elegir `.sql.age` del vault.
2. `age -d -i <clave_privada_local> -o restore.sql archivo.sql.age`
3. Restaurar en Postgres desechable (`BACKUP_ACTIVACION.md`).
4. Borrar `restore.sql`. Nunca Neon prod.

## Qué no hace

- No conecta a Neon.
- No activa R2 ni crea buckets.
- No imprime passwords ni AGE-SECRET-KEY.
- No sustituye el backup de fotos/docs en Supabase (`BACKUP_SUPABASE_PLAN.md`).
