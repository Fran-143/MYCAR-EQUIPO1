# Auditoría MVP vs Excel 04/11/2026 (RF18–RF25, RF50)

Fuente: `MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx` + EA conciliados.
Rama: `feat/rf17-27-seguro`. Auth/OTP/SMTP congelados.

| RF | Estado | Gaps medibles |
|----|--------|---------------|
| RF17 | OK Fase A | Modo `DESDE_ALERTA` cableado (RF24) |
| RF18 | OK | Listado; tabs RF25 shell |
| RF19 | OK | Detalle GET + UI + security |
| RF20 | Corregido | ACTIVO, solo-lectura protegidos, Sin taller/mantener/cambiar, EA |
| RF21 | Corregido | Anular exige ACTIVO; bloqueo alerta activa |
| RF22 | Parcial | Programar OK; EA restantes → Fase B |
| RF23 | Parcial | Sync + job diario OK |
| RF24 | Corregido | UI reutiliza RF17 DESDE_ALERTA; TX + idempotencia |
| RF25 | OK shell | Tabs; km/talleres diferidos RF15/RF36 |
| RF50 | OK lite | Solo lectura; sin mutaciones al abrir Inicio |

Decisión taller RF20: `nombre_taller` textual (V12); sin catálogo RF34 en este bloque.

## Fase A (cierre 2026-11-05)

- RF18/19/25: sin reescritura; tabs placeholder documentados.
- RF17 DESDE_ALERTA + RF20/21/24 corregidos en este bloque.
- Siguiente: Fase B (RF22/23 EA, notificaciones internas si hay esquema).
