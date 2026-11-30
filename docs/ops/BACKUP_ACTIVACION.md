# Activación de backups (PENDIENTE DE AUTORIZACIÓN)

## Seguridad (repo público)
- **Prohibido:** artifacts `.sql` en claro, commits de dumps, logs con passwords.
- **Permitido en Actions:** solo `.sql.age` + `backup_evidence_*.txt` (metadatos).
- La clave **privada** age permanece fuera de GitHub (gestor de secretos del equipo / offline).
- Ciphertext en artifact público es aceptable criptográficamente; preferible a largo plazo: bucket privado (R2/S3) cuando se autorice costo/cuenta.

## Secrets requeridos (GitHub → Settings → Secrets)
| Secret | Uso |
|---|---|
| `NEON_PGHOST` | Host Neon |
| `NEON_PGPORT` | Puerto (usualmente 5432) |
| `NEON_PGDATABASE` | DB |
| `NEON_PGUSER` | Usuario con permiso SELECT/dump |
| `NEON_PGPASSWORD` | Password |
| `AGE_RECIPIENT` | Clave pública `age1...` |

## Limitación Actions schedule
El `schedule:` **solo se ejecuta si el workflow está en la rama default** del repositorio.
Hasta fusionar/copiar el workflow a `main` (con autorización), usar `workflow_dispatch` + confirmación `AUTORIZADO`.

## Pasos de activación (cuando autorices)
1. Crear par age (`age-keygen`); guardar privada offline; poner pública en `AGE_RECIPIENT`.
2. Cargar secrets Neon (read-only ideal).
3. Ejecutar **una** corrida `workflow_dispatch` con `confirm=AUTORIZADO`.
4. Descargar `.sql.age`, descifrar en máquina segura, restore drill en Postgres desechable.
5. Solo entonces descomentar `schedule` **y** asegurar el YAML en la rama default.
6. No declarar “backup automático ACTIVADO” hasta ver una corrida programada exitosa.

## Retención
- Artifact Actions: **7 días** (configurable en YAML).
- Política propuesta equipo: 4 semanales + 1 mensual en almacenamiento privado cuando exista.
