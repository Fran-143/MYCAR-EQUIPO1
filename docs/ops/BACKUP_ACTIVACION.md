# Activación de backups Neon

Workflow: `.github/workflows/mycar-backup-neon.yml`  
Retención: `docs/ops/BACKUP_RETENCION.md`  
R2 (**off / cancelado** bajo política $0): `docs/ops/BACKUP_R2_SETUP.md`  
Vault local 4+1 ($0): `docs/ops/BACKUP_LOCAL_VAULT.md`  
Cierre operativo: `docs/ops/BACKUP_CIERRE_OPERATIVO.md`  
Costos / límites free: `docs/ops/BACKUP_COSTO_CERO.md`  
Archivos Supabase (plan aparte): `docs/ops/BACKUP_SUPABASE_PLAN.md`  
Watchdog: `.github/workflows/mycar-backup-watchdog.yml`

## Qué hace / qué no hace

| Sí | No |
|---|---|
| `pg_dump` solo schema `mycar` (lectura) | Modificar datos en Neon |
| Cifrar con **age** → artifact `.sql.age` | Subir `.sql` en claro |
| Manual: `confirm=AUTORIZADO` + `destino=neon` | Dispatch sin autorización |
| Schedule semanal: domingo **01:17** America/Lima (`cron: "17 6 * * 0"` UTC) | Crons distintos no autorizados |
| Vault R2 4+1 solo si `MYCAR_BACKUP_R2_ENABLED=true` | Activar R2 / crear bucket sin autorización |
| Evidencia de metadatos sin secretos | Imprimir passwords/tokens |

## Seguridad (repo público)

- **Prohibido:** artifacts `.sql` en claro, commits de dumps, logs con passwords, clave privada age en GitHub.
- **Permitido en Actions:** solo `.sql.age` + `backup_evidence_*.txt`.
- La clave **privada** age permanece fuera de GitHub (gestor offline del equipo).
- Ciphertext en artifact es aceptable a corto plazo; destino sostenible = vault privado (ver retención).

## Secrets (GitHub → Settings → Secrets and variables → Actions)

| Secret | Uso |
|---|---|
| `NEON_PGHOST` | Host Neon |
| `NEON_PGPORT` | Puerto (usualmente `5432`) |
| `NEON_PGDATABASE` | Nombre de base |
| `NEON_PGUSER` | Usuario con permiso de dump (ideal read-only) |
| `NEON_PGPASSWORD` | Password (nunca en logs) |
| `AGE_RECIPIENT` | Clave **pública** age (`age1...`) |

## Configurar age (clave privada fuera de GitHub)

En una máquina segura (no CI):

```bash
# 1) Generar par (una sola vez)
age-keygen -o mycar-neon-backup-age.key
# Imprime la pública age1... — esa va a AGE_RECIPIENT

# 2) Guardar la privada OFFLINE
# - Gestor de secretos del equipo / USB cifrado / password manager
# - NUNCA commitear mycar-neon-backup-age.key
# - NUNCA pegar AGE-SECRET-KEY-1... en Actions secrets (salvo que el equipo
#   autorice un secret separado AGE_PRIVATE_KEY solo para restore drills en runner efímero;
#   por defecto NO se usa en este workflow)

# 3) En GitHub Secrets: AGE_RECIPIENT = age1...
```

Windows (PowerShell), si tienes `age.exe` en PATH:

```powershell
age-keygen -o $env:USERPROFILE\Secure\mycar-neon-backup-age.key
```

## Schedule semanal (tras merge a `main`)

- Cron: `17 6 * * 0` → domingo **01:17** America/Lima (UTC−5).
- GitHub Actions **solo ejecuta `schedule` desde la rama default** (`main`).
- El job `backup` corre en `schedule` **sin** inputs; el dispatch manual sigue exigiendo `AUTORIZADO` + `neon`.
- Concurrency group `prod` evita solapes; no cancela corridas en curso (`cancel-in-progress: false`).
- Tras el merge: verificar en Actions la próxima ventana domingo, o forzar una prueba manual (`AUTORIZADO`/`neon`) si hace falta.

## Primer backup manual cifrado (cuando autorices)

1. Confirmar secrets Neon + `AGE_RECIPIENT` cargados.
2. Actions → **mycar-backup-neon** → Run workflow:
   - `confirm` = `AUTORIZADO`
   - `destino` = `neon`  ← **pg_dump real** (también si `r2_mode=dry-run`)
   - `r2_mode` = `off` | `auto` | `dry-run`
     - Vault R2 solo si secret `MYCAR_BACKUP_R2_ENABLED=true`.
     - Dry-run R2: exige ENABLED; puede subir/verificar; **no borra**. Preferible también `MYCAR_BACKUP_R2_DRY_RUN=true` en la 1ª activación.
     - Sin ENABLED, `r2_mode=dry-run` se **ignora** (ver `BACKUP_R2_SETUP.md`).
3. Descargar artifact `mycar-neon-backup-age-<stamp>` (solo `.sql.age` + evidence).
4. En máquina segura:

```bash
age -d -i mycar-neon-backup-age.key -o restore.sql neon_mycar_full_STAMP.sql.age
```

5. Restore drill en Postgres **desechable y vacío** (Docker local), **nunca** overwrite Neon prod.  
   No crear a mano `SCHEMA`/`TABLE` que el `pg_dump` ya incluye. Un `psql` que “termina” sin `ON_ERROR_STOP` **no** implica recuperación exitosa.

```bash
# Base vacía desechable
docker rm -f mycar-restore-drill 2>/dev/null || true
docker run --rm -e POSTGRES_PASSWORD=tmp -p 55432:5432 -d --name mycar-restore-drill postgres:16

# Esperar readiness
until docker exec mycar-restore-drill pg_isready -U postgres >/dev/null 2>&1; do sleep 1; done

# Restaurar el dump TAL CUAL (el SQL trae CREATE SCHEMA / objetos).
# ON_ERROR_STOP=1: cualquier error SQL = FAIL del drill.
psql "postgresql://postgres:tmp@localhost:55432/postgres" \
  -v ON_ERROR_STOP=1 \
  -f restore.sql

# Verificación mínima (ajustar nombres si el dump no tiene estas tablas)
psql "postgresql://postgres:tmp@localhost:55432/postgres" -v ON_ERROR_STOP=1 -c "\dn mycar"
psql "postgresql://postgres:tmp@localhost:55432/postgres" -v ON_ERROR_STOP=1 -c \
  "SELECT COUNT(*) AS tablas FROM information_schema.tables WHERE table_schema = 'mycar';"
# Opcional: COUNT de una tabla conocida del MVP, p. ej. mycar.vehiculo

# Limpieza: destruir contenedor y borrar SQL descifrado
docker rm -f mycar-restore-drill
shred -u restore.sql 2>/dev/null || rm -f restore.sql
```

Criterio de éxito del drill: `psql` sale 0 con `ON_ERROR_STOP=1` **y** las verificaciones (`\dn` / `COUNT`) confirman objetos/datos. Si falla un statement, el drill es **FAIL** aunque el contenedor siga en pie.

6. Archivar `.sql.age` según `BACKUP_RETENCION.md` (4 semanales + 1 mensual).
7. Solo después de un drill exitoso considerar descomentar `schedule` (otra autorización).

## Validación sin dump

- PR / Actions job `validate-workflow`, o local:

```powershell
pwsh scripts/ops/validar_workflow_backup.ps1
```

Default de `workflow_dispatch`: `destino=skip` → no ejecuta job `backup`.
