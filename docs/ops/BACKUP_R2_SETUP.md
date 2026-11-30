# Cloudflare R2 — setup controlado (MyCar backups)

## Estado

| Ítem | Estado |
|---|---|
| Código vault 4+1 en repo | Implementado (`scripts/ops/backup_vault_retention.py`) |
| Integración en workflow | **Lista pero DESACTIVADA** (`MYCAR_BACKUP_R2_ENABLED` ≠ `true`) |
| Bucket real creado | **NO** (requiere tu autorización) |
| Clave privada age en R2/GH | **PROHIBIDO** |

Mientras R2 esté off, el backup semanal Neon + artifact GitHub (35d) sigue operativo.

## Disponibilidad y costos (verificar en dashboard Cloudflare)

Fuente: [R2 pricing](https://developers.cloudflare.com/r2/pricing/) (Standard storage).

| Concepto | Free / mes | Después |
|---|---|---|
| Storage | 10 GB-month | ~USD 0.015 / GB-month |
| Class A (writes/lists) | 1 millón | ~USD 4.50 / millón |
| Class B (reads) | 10 millones | ~USD 0.36 / millón |
| Egress | Free | Free |

Un dump MyCar cifrado (~1–5 MB) × 5 objetos (4 weekly + 1 monthly) queda **muy por debajo** del free tier. Aun así: **no crear bucket ni habilitar facturación sin tu OK**.

**No modificar** Workers ni crons Cloudflare ya existentes de MyCar. R2 es solo object storage + API token S3.

## Qué debes configurar tú en Cloudflare (cuando autorices)

1. Cloudflare Dashboard → **R2** → Create bucket.
   - Nombre sugerido: `mycar-neon-backups` (o el que prefieras).
   - **Public access: Off**. Sin custom domain público.
2. R2 → Manage R2 API Tokens → Create API token.
   - Permisos: **Object Read & Write** **solo** en ese bucket (mínimo privilegio).
   - No uses el token global de cuenta si puedes evitarlo.
3. Anota:
   - Account ID
   - Access Key ID
   - Secret Access Key
   - Endpoint: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`
   - Bucket name
4. **No** subas la clave privada age a Cloudflare ni a GitHub.

## Secretos nuevos en GitHub (nombres; sin valores aquí)

Repo → Settings → Secrets and variables → Actions:

| Secret | Uso |
|---|---|
| `MYCAR_BACKUP_R2_ENABLED` | Debe ser exactamente `true` para activar el vault. Ausente/otro = off. |
| `MYCAR_BACKUP_R2_DRY_RUN` | Opcional. `true` = subir/verificar sin eliminaciones de rotación. |
| `R2_BUCKET` | Nombre del bucket privado |
| `R2_ENDPOINT` | `https://<ACCOUNT_ID>.r2.cloudflarestorage.com` |
| `R2_ACCESS_KEY_ID` | Access Key del token R2 |
| `R2_SECRET_ACCESS_KEY` | Secret del token R2 |

`R2_ACCOUNT_ID` no es obligatorio si el endpoint ya lo incluye; puedes guardarlo aparte como referencia local.

**Secretos existentes (no regenerar):** `NEON_PGHOST`, `NEON_PGPORT`, `NEON_PGDATABASE`, `NEON_PGUSER`, `NEON_PGPASSWORD`, `AGE_RECIPIENT`.

## Dry-run (importante)

| Modo | Qué hace | Qué **no** hace |
|---|---|---|
| `r2_mode=dry-run` o `MYCAR_BACKUP_R2_DRY_RUN=true` | Puede **subir y verificar** weekly/monthly/evidence reales | **No elimina** (prune weekly/monthly solo en `would_delete`) |
| Gate `MYCAR_BACKUP_R2_ENABLED` | Debe ser `true` para cualquier vault (live o dry-run) | Sin ese secret, `r2_mode=dry-run` se **ignora** (skip) |
| `destino=neon` + `AUTORIZADO` | Ejecuta **pg_dump real** a Neon (lectura) | No evita el dump aunque R2 sea dry-run |
| Pruebas CI / `test_backup_vault_retention.py` | Backend **local** + datos sintéticos | No toca Neon ni bucket R2 |

**Resumen:** dry-run de R2 ≠ dry-run de Neon. Un dispatch con `destino=neon` siempre hace dump real. R2 dry-run exige además `MYCAR_BACKUP_R2_ENABLED=true`.

## Activación controlada (orden obligatorio)

El vault **no corre** si `MYCAR_BACKUP_R2_ENABLED` ≠ `true`. Por tanto dry-run **también** exige ese secret.

1. Crear bucket **privado** + API token **solo** a ese bucket (pasos Cloudflare arriba).
2. En GitHub Actions secrets, cargar primero (sin activar el vault):
   - `R2_BUCKET`
   - `R2_ENDPOINT`
   - `R2_ACCESS_KEY_ID`
   - `R2_SECRET_ACCESS_KEY`
3. Cargar `MYCAR_BACKUP_R2_DRY_RUN` = `true` (**antes** de habilitar el vault).
4. Solo entonces cargar `MYCAR_BACKUP_R2_ENABLED` = `true`.
   - Con ENABLED + DRY_RUN: el schedule/dispatch puede **subir y verificar** en R2; **cero eliminaciones**.
5. Tras tu autorización explícita de dump: dispatch `confirm=AUTORIZADO`, `destino=neon`, `r2_mode=dry-run` (o `auto` con DRY_RUN=true).
6. Verificar en el bucket: `weekly/`, `monthly/` (si aplica), `evidence/`; SHA-256 OK; `deleted` vacío en el resumen.
7. Restore drill local desde un `.sql.age` de R2 (clave age **solo local**).
8. Con tu OK: quitar o poner `MYCAR_BACKUP_R2_DRY_RUN` ≠ `true` → rotación live 4+1.
9. Rollback sin tocar Neon: borrar o cambiar `MYCAR_BACKUP_R2_ENABLED` ≠ `true` → vault skip; dump+artifact siguen.

**Incorrecto:** poner solo `r2_mode=dry-run` sin `MYCAR_BACKUP_R2_ENABLED=true` (se ignora; no hay upload R2).
## Estructura de objetos

```text
weekly/neon_mycar_full_YYYYMMDD_HHMMSS.sql.age
monthly/neon_mycar_full_YYYYMM_monthly.sql.age
evidence/backup_evidence_YYYYMMDD_HHMMSS.txt
evidence/manifest_YYYYMMDD_HHMMSS.json
```

Solo `.sql.age` + comprobantes sin PII. Nunca SQL en claro.

## Si R2 falla

- El artifact de GitHub Actions **ya se subió** (35d).
- El step R2 **falla el job** → no se reporta éxito integral.
- Las copias previas en el bucket **no se borran** (prune solo tras verify OK).

## Recuperar desde R2

1. Descargar el `.sql.age` (weekly o monthly) con el token o dashboard.
2. `age -d -i <clave_privada_local> -o restore.sql archivo.sql.age`
3. Restaurar en Postgres desechable (ver `BACKUP_ACTIVACION.md`).
4. Borrar `restore.sql`. Nunca overwrite Neon prod.
