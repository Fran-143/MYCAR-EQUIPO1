# Backups automáticos — preparados, NO activados

## Propuesta (requiere autorización)
| Campo | Valor propuesto |
|---|---|
| Frecuencia | Domingos 06:00 UTC (01:00 America/Lima) |
| Mecanismo | GitHub Actions `schedule` (hoy comentado) **o** runner ops con `backup_con_evidencia.ps1` |
| Destino | Artefacto **privado** GH (retención 7–14 días) y/o `%LOCALAPPDATA%\MyCar\neon-backups\` fuera de git |
| Contenido | `pg_dump` schema `mycar` (schema+data) vía script existente |
| Credenciales | Solo GitHub Secrets / `.env.neon` local gitignored — nunca en repo |
| Retención | 4 dumps semanales + 1 mensual; borrar más antiguos |
| Validación | `validar_backup.ps1` + restore drill Docker desechable |
| Costo | Minutos Actions free tier; **sin** servicio de pago nuevo; Neon sin cambio de plan |

## Estado actual
- `workflow_dispatch` con confirmación `AUTORIZADO` — existe
- `schedule:` — **comentado** (no activo)
- Dumps reales — **prohibido** subirlos a git
- Neon producción — **no modificar** en esta fase

## Activación (solo con OK humano)
1. Configurar secrets en GitHub.
2. Completar steps reales de `pg_dump` + upload artifact privado.
3. Descomentar `schedule`.
4. Una corrida manual + restore drill documentado.
