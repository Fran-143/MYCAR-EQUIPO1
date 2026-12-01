# Informe ejecutivo de cierre — MYCAR / Rúbrica Integrador I

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Commit auditado:** `e3c1b1c` (tip de cierre; base previa `e46cfaa`)  
**PR:** https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73  
**Catálogo oficial:** 63 RF (numeración 1–66; ausentes RF26, RF49, RF57)

---

## 1. Propósito

Cerrar brechas técnicas detectadas en auditoría del 2026-12-01 (commit base `e46cfaa`) sin desplegar a producción ni inventar evidencias académicas.

## 2. Resultado de pruebas (comprobado)

- **Backend:** 870 ejecutados, 0 fallos, 0 errores, 219 omitidos — exit 0  
- **Android unit:** 353, 0 fallos — exit 0  
- Detalle y rationale de skips: `REPORTE_PRUEBAS_SOFTWARE.md`

## 3. Principales entregables técnicos

- Framework monitoreo (`backend.monitoreo`) + matriz CSV  
- CI `.github/workflows/mycar-ci-tests.yml`  
- Hardening Android (backup, cleartext, network config)  
- Restauración `POST /api/v1/notificaciones/leer-todas`  
- Reportes únicos en `docs/auditoria/`

## 4. Calificación estimada (15 pts técnicos, honesta)

| Criterio | Antes | Después |
|----------|-------|---------|
| Software | 1.0 | 2.0* |
| Seguridad | 1.0 | 1.5–2.0* |
| Despliegue | 1.5 | 1.5–2.0* |
| Monitoreo | 2.0 | 5.0–5.5 |
| Construcción producto | 1.0 | 1.0 |
| **Subtotal** | **6.5** | **~11.0–12.0** |

\* Puede reducirse si el evaluador exige evidencias semanales 14–16 y PDF en repo.

## 5. Veredicto

- **GO-CONDICIONAL** para entrega técnica con documentación de brechas  
- **NO** afirmar 15/15 ni 20/20 técnico  
- **NO-GO** deploy automático a Render o APK nueva sin autorización explícita  

## 6. Producto en producción (sin cambio en este cierre)

- APK: `dist/MyCar-1.0.36.apk`  
- Backend: https://mycar-backend-1dxi.onrender.com/ (referencia; no tocado)

## 7. Riesgos residuales

- RF23 / RF48 FCM no cerrados formalmente en ops  
- Drift RF33  
- 219 tests BE omitidos sin PG local en máquina de cierre  
- Minify Android OFF  
- Backups Neon: primer ciclo auto 2026-12-06 sin evidencia aún  

## 8. Pendientes exclusivos del equipo (no inventar)

1. Lean Canvas y Project Charter en PDF  
2. Evidencias semanas 14, 15 y 16  
3. Retroalimentación docente archivada  
4. Autorizar deploy y capturar logs sanitizados prod  
5. Verificar backup Neon post-2026-12-06  

## 9. Matriz RF

Síntesis sin cambio de conteo: 11 IMPLEMENTADO SIN EVIDENCIA, 46 PARCIAL, 2 DEFECTUOSO (RF23, RF48), 2 PENDIENTE (RF65, RF66). Mejoras en RF02, RF22, RF31, RF46–48 documentadas en `MATRIZ_RF_FINAL.csv`.

## 10. Monitoreo

~26 RF con al menos una operación instrumentada; ~37 RF sin cobertura crítica completa. Ver `REPORTE_MONITOREO.md`.

## 11. Video / exposición

**N/E** — 5 pts fuera de alcance.

## 12. PR / SHA / APK / GO-NO-GO

| Ítem | Estado |
|------|--------|
| SHA tip | `e3c1b1c` |
| Commits cierre | `9af4251` → `707f42e` → `04cfb6f` → `3c87b40` → `e3c1b1c` |
| PR | https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73 |
| APK candidata | Conservar `dist/MyCar-1.0.36.apk`; **no** promocionar sin autorización |
| Deploy prod | **NO-GO** automático (comandos listos tras OK humano) |
| Veredicto técnico | **GO-CONDICIONAL** (~11–12/15); **NO** 15/15 |

## 13. Documentos de referencia

| Documento |
|-----------|
| `AUDITORIA_FINAL_RUBRICA_MYCAR.md` |
| `REPORTE_PRUEBAS_SOFTWARE.md` |
| `REPORTE_PRUEBAS_SEGURIDAD.md` |
| `REPORTE_DESPLIEGUE.md` |
| `REPORTE_MONITOREO.md` |
| `PLAN_CIERRE_20_PUNTOS.md` |
| `MATRIZ_REGRESION_MODULOS.md` |