# Informe ejecutivo de cierre — MYCAR / Rúbrica Integrador I

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**PR:** https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73  
**Commit auditado (tip):** `e3c1b1c`  
**SHA FINAL documentación cierre:** `PLACEHOLDER_SHA` (rellenar tras merge/commits de esta rama)  
**Catálogo oficial:** 63 RF (numeración 1–66; ausentes RF26, RF49, RF57)

---

## 1. Propósito

Cerrar brechas técnicas detectadas en auditoría del 2026-12-01 sin desplegar a producción ni inventar evidencias académicas (semanas 14–16, Lean Canvas, Charter, retro docente).

## 2. Resultado de pruebas (comprobado)

| Plataforma | Ejecutados | Fallos | Errores | Omitidos | Resultado |
|------------|------------|--------|---------|----------|-----------|
| Backend `mvn test` (sin flags PG) | 870 | 0 | 0 | 219 | exit 0 |
| Android `gradlew :app:testDebugUnitTest` | 353 | 0 | 0 | 0 | exit 0 |

Detalle, contenedores PG y gates: `REPORTE_PRUEBAS_SOFTWARE.md`, `JUSTIFICACION_TESTS_OMITIDOS.md`.

## 3. Principales entregables técnicos

- Framework `backend.monitoreo` + `MATRIZ_MONITOREO_FINAL.csv` regenerada por escaneo de código  
- CI `.github/workflows/mycar-ci-tests.yml` (postgres:17-alpine)  
- Hardening Android (backup, cleartext, network config)  
- Restauración `POST /api/v1/notificaciones/leer-todas`  
- Reportes consolidados en `docs/auditoria/`

## 4. Matriz RF — clasificación (63 filas, suma = 63)

| Clasificación | Cantidad |
|---------------|----------|
| IMPLEMENTADO SIN EVIDENCIA | **11** |
| PARCIAL | **50** |
| PENDIENTE | **2** (RF65, RF66) |
| DEFECTUOSO | **0** |
| **Total** | **63** |

Cambios respecto a matriz previa: RF23 y RF48 pasan de DEFECTUOSO → PARCIAL (código y tests verdes; evidencia ops prod formal pendiente). Detalle fila a fila: `MATRIZ_RF_FINAL.csv`.

### 4.1 Reconciliación RF33 (sin renombrar testTags UI)

- **Catálogo oficial:** RF33 = Recordatorio SOAT.  
- **Backend:** `SoatService.configurarRecordatorio` instrumentado con tag `RF33`.  
- **Drift histórico:** testTags `rf33` en pantallas de talleres corresponden a **RF34–RF37** del catálogo; la documentación de cierre los mapea explícitamente. **No** se renombran testTags en Android.

## 5. Monitoreo — cobertura (matriz regenerada)

Fuente: `docs/auditoria/_scan_monitoreo.py` → `MATRIZ_MONITOREO_FINAL.csv` (escaneo exhaustivo de `OperacionCriticaLogger.*` en `backend/src/main/java`).

| Métrica | Valor |
|---------|-------|
| Filas agrupadas **CUBIERTO** | 84 |
| RF con ≥1 operación instrumentada | **48** |
| Filas **N/A_SOLO_LECTURA** (consulta) | 12 (RF09,10,15,18,19,25,28,30,52,55,58,64) |
| **PENDIENTE_IMPLEMENTACION** | 1 (RF50 — sin servicio agregación BE) |
| Infra HTTP | 1 (OPS `CorrelationIdFilter`) |
| **Total filas matriz** | 98 |

**RF58 vs RF59:** RF58 (consultar usuarios admin) = solo lectura / **N/A_SOLO_LECTURA**. Suspender, bloquear, desbloquear y levantar suspensión en `CuentaAdminService` están etiquetados **RF59** (corrección de matriz previa que atribuía suspensión a RF58).

## 6. Calificación estimada (15 pts técnicos, honesta)

| Criterio | Antes | Después |
|----------|-------|---------|
| Software | 1.0 | **~2.0** |
| Seguridad | 1.0 | **~2.0** |
| Despliegue | 1.5 | **~1.5–2.0** |
| Monitoreo | 2.0 | **~5.5–6.0** |
| Construcción producto | 1.0 | **1.0** |
| **Subtotal** | **6.5** | **~12–13 / 15** |

Puede bajar si el evaluador exige carpetas semanales 14–16 y PDF académico en repo.

## 7. Veredicto

- **GO merge condicional** — documentación y suites verdes sin flags PG en máquina de cierre  
- **NO-GO deploy automático** a Render ni APK nueva sin autorización explícita  
- **NO** afirmar 15/15 técnico ni monitoreo 6/6 con evidencia prod completa  

## 8. Producto en producción (sin cambio en este cierre)

- APK referencia: `dist/MyCar-1.0.36.apk`  
- Backend: https://mycar-backend-1dxi.onrender.com/ (no tocado en cierre)

## 9. Riesgos residuales

- RF23/RF48/RF24: evidencia cron-FCM y despliegue prod no archivada  
- RF50: resumen Inicio solo Android (APIs múltiples)  
- 219 tests BE omitidos sin PG local / flags en cierre  
- Minify Android OFF; primer ciclo backup Neon 2026-12-06 sin evidencia aún  

## 10. Pendientes exclusivos académicos / equipo (no inventar)

1. Lean Canvas y Project Charter en PDF  
2. Evidencias semanas 14, 15 y 16 con retroalimentación docente  
3. Autorizar deploy y capturar logs sanitizados prod  
4. Verificar backup Neon post-2026-12-06  

## 11. Video / exposición

**N/E** — 5 pts fuera de alcance del cierre técnico.

## 12. Trazabilidad PR / SHA / referencias

| Ítem | Estado |
|------|--------|
| PR | https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73 |
| SHA tip (pre-docs finales) | `e3c1b1c` |
| **SHA FINAL** | `PLACEHOLDER_SHA` |
| Cadena commits cierre (referencia) | `9af4251` → `707f42e` → `04cfb6f` → `3c87b40` → `e3c1b1c` |
| APK | Conservar 1.0.36; no promocionar sin OK humano |

| Documento |
|-----------|
| `AUDITORIA_FINAL_RUBRICA_MYCAR.md` |
| `MATRIZ_RF_FINAL.csv` |
| `MATRIZ_MONITOREO_FINAL.csv` |
| `REPORTE_PRUEBAS_SOFTWARE.md` |
| `REPORTE_PRUEBAS_SEGURIDAD.md` |
| `REPORTE_DESPLIEGUE.md` |
| `REPORTE_MONITOREO.md` |
| `PLAN_CIERRE_20_PUNTOS.md` |
| `MATRIZ_REGRESION_MODULOS.md` |
| `JUSTIFICACION_TESTS_OMITIDOS.md` |
## APK candidata (no definitiva)
- Archivo: `dist/MyCar-1.0.36-cierre73-candidate.apk`
- SHA-256: `af2e9687f43d838be64ccf4dce6a3c1116545e14ae967a0b73d4b02690ad8f7e`
- Manifest release: allowBackup=false, usesCleartextTraffic=false, networkSecurityConfig presente
- APK 1.0.36 original: conservada si existía en dist/
- NO promocionar / NO deploy Render automático
