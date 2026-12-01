# Cierre operativo — backups locales Neon (MyCar)

**Fecha de cierre:** 2026-11-30  
**main verificado:** incluye merge PR #66 (vault local $0) y PR #67 (Task Scheduler UTF-16 + GCM).

## Estado OPERATIVO

| Componente | Estado |
|---|---|
| Neon semanal cifrado age (`17 6 * * 0`) | Activo en GitHub Actions |
| Artifact GH 35 días | Activo |
| Watchdog schedule | Activo |
| Vault local definitivo | `C:\Proyectos\MyCarSecure` |
| Task Scheduler | `MyCar-LocalBackupVault-Sync` — domingo **10:00**, `StartWhenAvailable=true` |
| Cloudflare R2 | **Desactivado** (código presente, `MYCAR_BACKUP_R2_ENABLED` ≠ true) |
| Política costo $0 | Vigente — sin tarjetas / sin facturación automática de backups |

## Rutas

| Rol | Ruta |
|---|---|
| Proyecto Git | `C:\Proyectos\MyCarEquipo1-talleres-apk` |
| Vault seguro | `C:\Proyectos\MyCarSecure\` (`Backups\`, `vault\`) |
| Clave privada age | `C:\Users\3795f\MyCarSecure\mycar-neon-backup-age.key` (fuera del vault) |
| Copia antigua Descargas | `C:\Users\3795f\Downloads\MyCarSecure\` — **conservar** hasta autorización post ciclo |

Los scripts **no** referencian Descargas. ACL del vault: usuario actual + SYSTEM + Administrators.

## Auth de la tarea (sin exponer tokens)

El wrapper `vault\registry\run_sync_task.ps1` obtiene un `GH_TOKEN` **efímero** desde Git Credential Manager en memoria, ejecuta el sync y limpia la variable. No escribe el token en disco ni en el repo.

## Pendiente (única cola operativa)

1. **2026-12-06 ~10:00** — comprobar primera ejecución automática:
   - `schtasks /Query /TN "MyCar-LocalBackupVault-Sync" /V /FO LIST`
   - `C:\Proyectos\MyCarSecure\vault\registry\task_scheduler.log` → línea `OK exit=0`
   - Nuevo o actualizado `.sql.age` en `vault\weekly\` + entrada en `sync_log.csv`
2. **Tras esa comprobación OK** — autorización explícita del operador para eliminar  
   `C:\Users\3795f\Downloads\MyCarSecure\`  
   (**no eliminar antes**).

## Docs relacionadas

- `BACKUP_LOCAL_VAULT.md` — uso del vault y Task Scheduler  
- `BACKUP_COSTO_CERO.md` — política $0 y límites free  
- `BACKUP_R2_SETUP.md` — R2 diferido / no activar  
- `BACKUP_ACTIVACION.md` / `BACKUP_RETENCION.md` — Neon + retención 4+1  
