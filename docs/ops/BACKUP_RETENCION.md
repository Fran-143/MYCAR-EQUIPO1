# Retención de backups Neon (4 semanales + 1 mensual)

## Objetivo

Conservar de forma sostenible:

- **4 copias semanales** (las más recientes)
- **1 copia mensual** adicional
- Evidencias: fecha, tamaño, resultado, SHA del artifact/cifrado

Sin dejar SQL en claro en GitHub ni en el repo.

## Estado actual (implementado en Actions)

| Capa | Qué hay hoy | Limitación |
|---|---|---|
| Artifact GH Actions | `retention-days: 35`, solo `.sql.age` + evidence | **No** garantiza copia mensual ni vault offline |
| Schedule semanal | Propuesto en PR (`17 6 * * 0`) | Genera artifact; no archiva fuera de GH |
| Vault 4+1 automático | **NO implementado** | Requiere autorización (bucket/credenciales) |

**Declaración explícita:** la retención automática 4+1 en almacenamiento privado queda **documentada, no implementada**, hasta que autorices Fase B.

## Fase A — operativa inmediata (sin servicios pagos nuevos)

1. Cada domingo (o tras dispatch autorizado) descargar el artifact `mycar-neon-backup-age-<stamp>`.
2. Guardar en carpeta cifrada local (ya usada: `Downloads\MyCarSecure\Backups\` o equivalente BitLocker):

```text
mycar-neon-backups/
  weekly/     # máximo 4 archivos .sql.age
  monthly/    # 1 archivo .sql.age del mes
  evidence/   # backup_evidence_*.txt + registro SHA-256 del ZIP
```

3. Rotación (manual o script local futuro):
   - `weekly/`: conservar solo los **4** más recientes; no borrar si quedaría 0.
   - `monthly/`: el primer backup del mes → copiar/renombrar a `monthly/`; conservar **1**.
4. Clave privada age **fuera** de esa carpeta compartida.
5. Alerta simple Fase A: si el workflow falla, GitHub envía mail al usuario que tiene notifications de Actions; revisar Actions → `mycar-backup-neon` tras cada domingo.

## Fase B — propuesta Cloudflare R2 (pendiente de autorización)

**No crear bucket ni credenciales sin OK explícito.**

### Diseño

- Bucket **privado** (acceso público = deshabilitado).
- Prefijos: `weekly/`, `monthly/`, `evidence/`.
- Objetos: únicamente `.sql.age` + `backup_evidence_*.txt` (ya cifrados / sin secretos).
- Lifecycle:
  - `weekly/`: borrar objetos con antigüedad > 28 días (≈ 4 semanales).
  - `monthly/`: retener ≥ 400 días (o política del curso); nunca borrar el único objeto del mes en la misma corrida que sube el reemplazo (subir primero, borrar después).
- Upload: job opcional post-cifrado con token R2 de mínimo privilegio (put/list/delete solo en ese bucket) **o** sync manual desde el vault local.
- Alerta: fallo del workflow → notificación GitHub; opcional webhook Slack/email en fase posterior.

### Credenciales necesarias (cuando se autorice)

| Secret propuesto | Uso |
|---|---|
| `R2_ACCOUNT_ID` | Cuenta Cloudflare |
| `R2_ACCESS_KEY_ID` | API token S3-compatible |
| `R2_SECRET_ACCESS_KEY` | Secreto (nunca en logs) |
| `R2_BUCKET` | Nombre del bucket privado |
| `R2_ENDPOINT` | `https://<accountid>.r2.cloudflarestorage.com` |

### Costos orientativos (orden de magnitud, verificar en Cloudflare)

- Almacenamiento R2: ~USD 0.015/GB-mes; un dump cifrado MyCar (~1 MB) es **centavos/año**.
- Operaciones Clase A/B: irrelevantes a 4–8 objetos/mes en plan free típico de R2 (10 GB storage gratis según plan vigente — confirmar en dashboard).
- Sin egreso a Internet cobrado en muchos escenarios R2; aun así mantener bucket privado.

### Alternativas

- **S3** / **GCS**: similar; suele haber free tier menor o tarjeta requerida.
- **Solo vault local + calendario**: 0 costo; riesgo = un solo disco.

## Convención de nombres

```text
neon_mycar_full_YYYYMMDD_HHMMSS.sql.age
neon_mycar_full_YYYYMM_monthly.sql.age
backup_evidence_YYYYMMDD_HHMMSS.txt
mycar-neon-backup-age-YYYYMMDD_HHMMSS.zip   # artifact descargado
```

Registro local sugerido (sin PII): `fecha_utc, zip_sha256, age_bytes, plain_bytes, workflow_sha, resultado_restore`.

## Recuperación (resumen)

1. Elegir `.sql.age` (weekly o monthly) del vault.
2. `age -d -i <clave_privada> -o restore.sql archivo.sql.age`
3. Restaurar en Postgres **desechable vacío** con `ON_ERROR_STOP=1` (ver `BACKUP_ACTIVACION.md`).
4. Verificar esquema `mycar`, tablas/secuencias y conteos.
5. Borrar `restore.sql`; no tocar Neon prod.

## Qué no hacer

- No subir dumps a Issues/PRs/Drive público.
- No declarar “retención 4+1 automática ACTIVADA” hasta existir bucket + lifecycle + al menos una corrida verificada.
- No restaurar drills sobre Neon producción.
- No introducir servicios pagos / R2 en el workflow sin autorización.
