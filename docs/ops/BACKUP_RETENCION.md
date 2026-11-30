# Retención de backups Neon (4 semanales + 1 mensual)

## Objetivo

Conservar de forma sostenible:

- **4 copias semanales** (las más recientes)
- **1 copia mensual** adicional (primer backup satisfactorio del mes más reciente)
- Evidencias: fecha, tamaño, SHA-256, resultado

Sin dejar SQL en claro en GitHub ni en el repo. Clave privada age **fuera** de GitHub y Cloudflare.

## Estado

| Capa | Estado |
|---|---|
| Artifact GH Actions | `retention-days: 35`, solo `.sql.age` + evidence — **activo** |
| Schedule semanal | `17 6 * * 0` (domingo 01:17 America/Lima) — **activo en main** |
| Vault R2 4+1 (código) | **Conservado, OFF permanente** (política $0; ver `BACKUP_COSTO_CERO.md`) |
| Vault **local** 4+1 | **`C:\Proyectos\MyCarSecure`** → `BACKUP_LOCAL_VAULT.md` + `sync_local_backup_vault.ps1` |
| Bucket R2 real | **No crear** (`BACKUP_R2_SETUP.md`) |
| Watchdog ausencia semanal | `mycar-backup-watchdog.yml` (lunes 12:00 UTC) |

## Política 4+1 (cuando R2 esté activo)

Orden obligatorio:

1. Subir nuevo `.sql.age` + evidence/manifest a `weekly/` / `evidence/`.
2. Verificar existencia, tamaño y SHA-256 del weekly **antes** de cualquier borrado.
3. Si no existe monthly del `YYYYMM` actual → crear `monthly/…_monthly.sql.age` **y** copiar evidence/manifest dedicados bajo `monthly/`; verificar SHA-256.
4. Solo tras monthly nueva verificada → eliminar monthly del mes anterior (y sus metadatos `monthly/*`).
5. Podar `weekly/`: conservar 4 más recientes; **nunca** dejar 0 copias age recuperables; **no** borrar evidence de stamps protegidos por weekly retenidos o por el monthly activo.
6. Si falla creación/verificación monthly → **no** borrar la monthly anterior.
7. Borrados solo sobre claves administradas (`weekly/neon_mycar_full_*`, `evidence/*`, `monthly/neon_mycar_full_*_monthly*`).
8. `dry-run` (secret `MYCAR_BACKUP_R2_DRY_RUN=true` y/o `r2_mode=dry-run`): puede subir/verificar; **sin eliminaciones**. Requiere `MYCAR_BACKUP_R2_ENABLED=true`. Un `destino=neon` sigue siendo pg_dump real (ver `BACKUP_R2_SETUP.md`).

Script: `scripts/ops/backup_vault_retention.py`  
Pruebas locales (sin Neon/R2): `python scripts/ops/test_backup_vault_retention.py`

## Fase A — vault local (operativa recomendada, $0)

Tras cada domingo (o dispatch autorizado):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1
```

Detalle: `docs/ops/BACKUP_LOCAL_VAULT.md` (ruta `C:\Proyectos\MyCarSecure`).

Rotación manual equivalente:

```powershell
py -3 scripts/ops/backup_vault_retention.py --backend local --local-root "C:\Proyectos\MyCarSecure\vault" --source-dir <carpeta_con_age>
```

## Fase B — R2 (CANCELADA bajo política $0)

Código presente pero **no activar**. Ver `BACKUP_R2_SETUP.md` y `BACKUP_COSTO_CERO.md`.

Con R2 off, el job omite el vault (`r2_status=skipped_disabled`). Neon+artifact siguen OK.
## Alertas

| Evento | Mecanismo |
|---|---|
| Fallo pg_dump / age / secrets | Fallo del job `backup` → notificación Actions (email GitHub del watcher) |
| Fallo upload/integridad/rotación R2 | Step vault falla el job |
| Ausencia/fallo del **schedule** dominical | Workflow `mycar-backup-watchdog` (lunes); un manual exitoso **no** oculta el fallo del cron |
| Espacio/permisos R2 | Error boto3/S3 → job fallido |
| Correo/webhook externo | **No configurado** (requiere tu autorización) |

### Cómo comprobar estado desde GitHub

1. Actions → `mycar-backup-neon` → última corrida `schedule` o `workflow_dispatch`.
2. Artifact `mycar-neon-backup-age-*` presente.
3. Step “Vault privado R2…”: `skipped_disabled` | `ok` | `failed_*`.
4. Actions → `mycar-backup-watchdog` tras cada lunes.

## Convención de nombres

```text
neon_mycar_full_YYYYMMDD_HHMMSS.sql.age
neon_mycar_full_YYYYMM_monthly.sql.age
backup_evidence_YYYYMMDD_HHMMSS.txt
evidence/manifest_YYYYMMDD_HHMMSS.json
```

## Recuperación

1. Elegir `.sql.age` (GH artifact, vault local o R2 weekly/monthly).
2. `age -d -i <clave_privada> -o restore.sql archivo.sql.age`
3. Restaurar en Postgres **desechable** (`BACKUP_ACTIVACION.md`).
4. Borrar `restore.sql`; no tocar Neon prod.

## Qué no hacer

- No activar `MYCAR_BACKUP_R2_ENABLED` sin bucket + token; poner `MYCAR_BACKUP_R2_DRY_RUN=true` **antes** del primer ENABLED; no quitar dry-run hasta restore drill OK.
- No subir SQL en claro ni la clave privada age.
- No restaurar drills sobre Neon producción.
- No alterar el cron `17 6 * * 0` sin autorización.
