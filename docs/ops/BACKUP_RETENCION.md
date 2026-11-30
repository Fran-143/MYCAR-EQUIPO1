# Retención de backups Neon (4 semanales + 1 mensual)

## Objetivo

Conservar de forma sostenible:

- **4 copias semanales** (las más recientes)
- **1 copia mensual** (la del primer domingo / primer backup del mes)

Sin dejar SQL en claro en GitHub ni en el repo.

## Por qué Actions solo no alcanza

| Capa | Límite | Rol |
|---|---|---|
| GitHub Actions artifacts | Máx. práctico ~90 días (público); coste/espacio | **Puente corto**: descargar el `.sql.age` |
| Este workflow | `retention-days: 35` | Cubre ≥ 4 semanas para descarga |
| Vault privado del equipo | Ilimitado (política propia) | **Fuente de verdad** 4+1 |

Un artifact de 35 días **no sustituye** el vault: si no se descarga, se pierde.

## Solución recomendada (segura y barata)

### Fase A — operativa inmediata (sin cloud nuevo)

1. Cada backup autorizado (o semanal cuando exista schedule) descarga el artifact `.sql.age`.
2. Guardar en carpeta cifrada offline / OneDrive empresarial / USB con BitLocker:

```text
mycar-neon-backups/
  weekly/
    neon_mycar_full_20261130_120000.sql.age
    …
  monthly/
    neon_mycar_full_20261101_monthly.sql.age
  evidence/
    backup_evidence_….txt
```

3. Política de rotación (checklist manual o script local):
   - En `weekly/`: conservar solo los **4** `.sql.age` más recientes; borrar el resto.
   - En `monthly/`: al primer backup del mes, copiar/renombrar una pieza a `monthly/`; conservar **1** (o 3 si el equipo pide más adelante).
4. La clave privada age **no** vive en esa carpeta compartida si es multi-usuario; vive en el gestor de secretos.

### Fase B — sostenible (cuando se autorice cuenta/costo)

Bucket **privado** (Cloudflare R2 / S3 / GCS) con:

- Escritura solo desde CI (OIDC o access key de mínimo privilegio) **o** upload manual del `.sql.age`.
- Lifecycle:
  - prefijo `weekly/`: expirar objetos > 28–35 días
  - prefijo `monthly/`: expirar > 400 días (o retención legal del curso)
- Versioning opcional; **bloqueo público** obligatorio.
- Nunca objects `.sql` sin cifrar.

Este PR **no** configura el bucket (queda pendiente de autorización).

## Convención de nombres

```text
neon_mycar_full_YYYYMMDD_HHMMSS.sql.age     # emitido por el workflow
neon_mycar_full_YYYYMM_monthly.sql.age      # alias/copia en vault mensual
backup_evidence_YYYYMMDD_HHMMSS.txt         # metadatos sin secretos
```

## Qué no hacer

- No subir dumps a Issues/PRs/Drive público.
- No sincronizar la clave `AGE-SECRET-KEY-1` al mismo folder que los `.age` en un zip compartido.
- No restaurar el drill sobre Neon producción.
- No activar schedule hasta tener al menos un drill + rotación 4+1 ensayada.
