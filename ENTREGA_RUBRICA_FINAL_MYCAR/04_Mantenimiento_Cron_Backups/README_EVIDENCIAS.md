# 04 — Mantenimiento · Cron · Backups

## Crons (evidencia LIVE 2026-11-29)
| Cron UTC | Lima | Acción |
|---|---|---|
| 10 5 * * * | 00:10 | Eval alertas + KM |
| 0 10 * * * | 05:00 | Despacho push |
| */8 * * * * | cada 8 min | Keepalive |

Worker: `mycar-alertas-cron` · EVAL_MODO vars COMPLETO

## Backups — clasificación honesta
| Tipo | ¿MyCar? |
|---|---|
| BACKUP MANUAL | Sí (pre-migrate gates) |
| SCRIPT DE BACKUP EXISTENTE | Sí `scripts/neon_backup_full.ps1` |
| BACKUP PROGRAMADO | **No evidenciado** |
| BACKUP PROGRAMADO Y VERIFICADO | **No** |

Dumps locales observados: stamps 20261120, 20261121, 20261122 bajo `%LOCALAPPDATA%\MyCar\neon-backups\`.

## Capturas pendientes
- Cloudflare → Triggers
- Explorador con `.meta.txt` de backup (sin abrir SQL con PII en pantalla compartida)
- Acta de restore en DB local vacía
