# Informe ejecutivo de cierre — MYCAR / Rúbrica Integrador I

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**PR:** https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73  
**SHA FINAL:** `ae9f1de367ca7f1f7916c5d1d8db68214f1d3547`  
**Catálogo oficial:** 63 RF (numeración 1–66; ausentes RF26, RF49, RF57)

---

## 1. Propósito

Cerrar brechas técnicas del PR #73 sin desplegar a producción ni inventar evidencias académicas (semanas 14–16, Lean Canvas, Charter, retro docente).

## 2. Resultado de pruebas (comprobado)

| Plataforma | Ejecutados | Fallos | Errores | Omitidos | Resultado |
|------------|------------|--------|---------|----------|-----------|
| Backend `mvn test` **con PG aislado** (Docker postgres:17, BD desechables) | **885** | **0** | **0** | **2** | **exit 0** |
| Backend `mvn test` sin flags PG (baseline unitario) | 870 | 0 | 0 | 219 | exit 0 |
| Android `gradlew :app:testDebugUnitTest` | **353** | **0** | **0** | **0** | **exit 0** |

Detalle PG: `REPORTE_PRUEBAS_SOFTWARE.md`, `JUSTIFICACION_TESTS_OMITIDOS.md`, `docs/auditoria/_backend_pg_integration.txt`.

Los **2 omitidos** con PG+flags son exclusiones legítimas documentadas (p. ej. `MYCAR_V26_DUP_JDBC_URL` opcional / rutas fail-closed MFA sin clave). No se desactivaron suites para “pintar verde”.

## 3. Principales entregables técnicos

- Framework `backend.monitoreo` + `MATRIZ_MONITOREO_FINAL.csv` (escaneo de código)
- CI `.github/workflows/mycar-ci-tests.yml` — postgres:17-alpine, Flyway previo, flags IT, Android SDK
- Script `scripts/ops/run_integration_tests_isolated.ps1` (PG Docker local, $0, sin Neon)
- Hardening Android (backup, cleartext, network config)
- Restauración `POST /api/v1/notificaciones/leer-todas` (RF46)
- APK candidata independiente (no reemplaza 1.0.36)
- Reportes en `docs/auditoria/`

## 4. Matriz RF — clasificación (63 filas, suma = 63)

| Clasificación | Cantidad |
|---------------|----------|
| IMPLEMENTADO SIN EVIDENCIA | **11** |
| PARCIAL | **50** |
| PENDIENTE | **2** (RF65, RF66) |
| DEFECTUOSO | **0** |
| **Total** | **63** |

RF23 y RF48: **PARCIAL** (código + tests verdes; evidencia ops/FCM prod formal pendiente).  
RF46/RF47: **PARCIAL** (`leer-todas`, marcar leída, aislamiento por propietario en tests).

### 4.1 Reconciliación RF33

- **Catálogo oficial:** RF33 = Recordatorio SOAT.  
- **Backend:** `SoatService.configurarRecordatorio` con tag `RF33`.  
- **Drift histórico:** testTags UI `rf33` en talleres → RF34–RF37; documentado, **sin** renombrar testTags.

## 5. Monitoreo — cobertura

| Métrica | Valor |
|---------|-------|
| Filas agrupadas **CUBIERTO** | 84 |
| RF con ≥1 operación instrumentada | **48** |
| Filas **N/A_SOLO_LECTURA** | 12 |
| **PENDIENTE_IMPLEMENTACION** | 1 (RF50 — sin servicio agregación BE) |
| Infra HTTP | 1 (`CorrelationIdFilter`) |
| **Total filas matriz** | 98 |

Severidades INFO/WARNING/ERROR/CRITICAL vía `OperacionCriticaLogger` + sanitización + MDC (usuario/proceso).

## 6. Calificación estimada (15 pts técnicos)

| Criterio | Antes | Después |
|----------|-------|---------|
| Software | 1.0 | **~2.0** |
| Seguridad | 1.0 | **~2.0** |
| Despliegue | 1.5 | **~1.5–2.0** |
| Monitoreo | 2.0 | **~5.5–6.0** |
| Construcción producto | 1.0 | **1.0** |
| **Subtotal** | **6.5** | **~12–13 / 15** |

## 7. Veredicto

- **GO merge condicional** — suites verdes (unit + PG aislado) y documentación reconciliada en PR #73  
- **NO-GO deploy automático** a Render; **NO** promocionar APK candidata como definitiva  
- **NO** afirmar 15/15 ni monitoreo 6/6 con evidencia prod completa  

## 8. Producto en producción (sin cambio en este cierre)

- APK referencia: `dist/MyCar-1.0.36.apk` (intacta)  
- Backend: https://mycar-backend-1dxi.onrender.com/ (no tocado)

## 9. Riesgos residuales

- Evidencia cron-FCM / logs prod formal pendiente (RF23/RF48/RF24)  
- RF50 resumen Inicio solo Android  
- Minify Android OFF  
- Primer ciclo backup Neon 2026-12-06 sin evidencia aún  

## 10. Pendientes exclusivamente académicos

1. Lean Canvas y Project Charter en PDF  
2. Evidencias semanas 14, 15 y 16 con retroalimentación docente  
3. Autorizar deploy y capturar logs sanitizados prod  
4. Verificar backup Neon post-2026-12-06  

## 11. Video / exposición

**N/E** — 5 pts fuera de alcance del cierre técnico.

## 12. Trazabilidad PR / SHA / APK

| Ítem | Estado |
|------|--------|
| PR | https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73 |
| **SHA FINAL** | `ae9f1de367ca7f1f7916c5d1d8db68214f1d3547` |
| Cadena previa | `…` → `ed58b8d` → `78341e42` → *(tip)* |
| APK candidata | `dist/MyCar-1.0.36-cierre73-candidate.apk` |
| SHA-256 candidata | `af2e9687f43d838be64ccf4dce6a3c1116545e14ae967a0b73d4b02690ad8f7e` |
| APK 1.0.36 | Conservada; no reemplazada |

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
