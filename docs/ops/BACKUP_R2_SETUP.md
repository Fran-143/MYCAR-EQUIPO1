# Cloudflare R2 — estado diferido (política costo $0)

## Decisión vigente

**Activación de R2 CANCELADA.**  
MyCar mantiene infraestructura **costo $0**: sin tarjetas bancarias ni servicios con cobros automáticos por exceso.

| Ítem | Estado |
|---|---|
| Código vault 4+1 (PR #64 / #65) | **Conservado en el repo** |
| Integración en workflow | **Permanente OFF** hasta nueva autorización (`MYCAR_BACKUP_R2_ENABLED` ≠ `true`) |
| Bucket / billing / payment method | **NO crear / NO registrar** |
| Alternativa operativa | **Vault local** → `docs/ops/BACKUP_LOCAL_VAULT.md` |
| Política de costos | `docs/ops/BACKUP_COSTO_CERO.md` |

Mientras R2 esté off, el backup semanal Neon + artifact GitHub (35d) + watchdog **siguen operativos**.

## Por qué no activar R2 bajo política $0

Activar R2 en Cloudflare suele exigir un **perfil de facturación / método de pago**, aunque el uso quepa en el free tier. Eso incumple la decisión de no registrar tarjetas ni exponerse a cobros automáticos.

## Secretos R2 (NO cargar ahora)

Si en el futuro hubiera autorización explícita (y cambio de política de costos), los nombres serían:

`MYCAR_BACKUP_R2_ENABLED`, `MYCAR_BACKUP_R2_DRY_RUN`, `R2_BUCKET`, `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`

**Hoy:** no crear estos secrets con `ENABLED=true`. Si existen por pruebas, `ENABLED` debe ser distinto de `true` o eliminarse.

## Dry-run / gate (referencia de código)

El workflow exige `MYCAR_BACKUP_R2_ENABLED=true` para cualquier vault (incluido dry-run).  
Con la política actual eso **no debe cumplirse**.

## Costos R2 (solo referencia; no activar)

Free tier típico Standard: 10 GB-month, 1M Class A, 10M Class B / mes.  
Ver [R2 pricing](https://developers.cloudflare.com/r2/pricing/).

## Recuperación sin R2

Usar artifact GH (35d) o vault local 4+1 (`BACKUP_LOCAL_VAULT.md`) + age privado offline + Postgres desechable.
