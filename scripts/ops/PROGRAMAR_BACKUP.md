# Automatización de backups MyCar — preparada, NO activar prod sin autorización

## Clasificación actual
| Modo | Estado |
|---|---|
| Script `neon_backup_full.ps1` | EXISTE |
| Wrapper con evidencia `backup_con_evidencia.ps1` | PREPARADO |
| Restore drill local | PREPARADO (`restaurar_backup_local.ps1`) |
| Programación confiable 24/7 | **PENDIENTE DE AUTORIZACIÓN** |

## Opciones evaluadas (sin costo extra / sin exponer secretos en git)

### A) GitHub Actions programado (recomendado académico)
- Workflow: `.github/workflows/mycar-backup-neon.yml` (solo `workflow_dispatch` hasta autorización).
- Secretos en GitHub Secrets (nunca en repo): JDBC URL partes / password.
- Runner ejecuta `pg_dump` y sube artefacto **privado** o guarda en storage autorizado.
- **No** subir dumps a git.
- Requiere autorización para: habilitar `schedule:` y configurar secrets.

### B) Neon PITR / backups del proveedor
- Si el plan Neon incluye historial: capturar evidencia del dashboard (humano).
- Complementa, no reemplaza, el dump del equipo si el docente pide script propio.

### C) Task Scheduler en PC
- **No suficiente solo**: la PC puede apagarse.
- Útil como respaldo del desarrollador, no como único mecanismo 24/7.

### D) Cloudflare Worker
- **No recomendado** para `pg_dump`: expondría credenciales DB al Worker.

## Activación (cuando autorices)
1. Confirmar destino de retención y cifrado.
2. Habilitar `schedule` en el workflow o servicio acordado.
3. Ejecutar 1 corrida + `validar_backup.ps1` + restore drill.
4. Adjuntar evidencias en `ENTREGA_RUBRICA_FINAL_MYCAR/04_Mantenimiento_Cron_Backups/evidencias/`.
