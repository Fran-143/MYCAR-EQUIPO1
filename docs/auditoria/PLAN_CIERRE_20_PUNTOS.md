# Plan de cierre hacia estándar esperado (rúbrica Integrador I)

**Fecha actualización:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Puntaje comprobado anterior:** 6.5 / 15  
**Puntaje comprobado posterior (honesto):** **~12–13 / 15**  
**Veredicto:** **GO-CONDICIONAL** técnico; **NO** 15/15; **NO-GO** deploy automático.

---

## Estado de prompts integrales

### A — Monitoreo (6 pts)

| # | Ítem | Estado |
|---|------|--------|
| 1 | Matriz RF → operaciones en `docs/auditoria/` | **HECHO** — `MATRIZ_MONITOREO_FINAL.csv` (98 filas, `_scan_monitoreo.py`) |
| 2 | Logger en operaciones críticas P0 | **HECHO** — 37 archivos; 48 RF instrumentados |
| 3 | Niveles INFO/WARN/ERROR/CRITICAL | **HECHO** — marker `CRITICAL` |
| 4 | Campos mínimos MDC + timestamp | **HECHO** — `OperacionCriticaLogger`, `logback-spring.xml` |
| 5 | Política no secretos + tests | **HECHO** — `LogSanitizer`, `OperacionCriticaLoggerTest` |
| 6 | Evidencia logs Render prod sanitizados | **PENDIENTE** usuario — sin deploy en cierre |

### B — Pruebas software + seguridad

| # | Ítem | Estado |
|---|------|--------|
| 1 | Suite verde BE + Android | **HECHO** — 870/0/0/219 y 353/0/0/0 |
| 2 | `REPORTE_PRUEBAS_SOFTWARE.md` | **HECHO** |
| 3 | `REPORTE_PRUEBAS_SEGURIDAD.md` | **HECHO** |
| 4 | Evidencias semanas 14/15/16 | **PENDIENTE usuario** — ausentes en repo |
| 5 | Endpoint `leer-todas` | **HECHO** |

### C — Despliegue + producto documental

| # | Ítem | Estado |
|---|------|--------|
| 1 | PDF final (Lean Canvas + Charter + cierre) | **PENDIENTE usuario** — no en repo |
| 2 | Checklist despliegue documentado | **PARCIAL** — `REPORTE_DESPLIEGUE.md` |
| 3 | Evidencia semana 16 | **PENDIENTE usuario** |
| 4 | APK definitiva post-aprobación | **PENDIENTE** — existe 1.0.36; candidata nueva no publicada |

### D — Hardening P0/P1

| # | Ítem | Estado |
|---|------|--------|
| 1 | Drift RF33 (SOAT vs talleres) | **DOCUMENTADO** — reconciliación en `MATRIZ_RF_FINAL.csv` / informe (sin renombrar testTags) |
| 2 | FCM RF23/RF48 prod formal | **PENDIENTE ops** — RF23/RF48 **PARCIAL** en matriz (código OK) |
| 3 | Render V26 talleres Live | **PENDIENTE** verificación ops |
| 4 | `backup_rules` Android | **HECHO** |
| 5 | Primer ciclo backup Neon 2026-12-06 | **PENDIENTE verificación** |
| 6 | CI tests antes de imagen | **HECHO** — workflow tests (imagen Docker sin cambio forzado) |

---

## Prioridad restante (usuario / equipo)

| ID | Item |
|----|------|
| P0 | Aportar Lean Canvas + Project Charter + PDF unificado |
| P0 | Carpetas semanas 14, 15, 16 con retroalimentación real |
| P0 | Autorizar deploy a Render y evidenciar health post-release |
| P1 | Completar instrumentación monitoreo RF pendientes (§REPORTE_MONITOREO) |
| P1 | Verificar backup Neon tras 2026-12-06 |
| P2 | Minify release; IT Postgres locales documentados |