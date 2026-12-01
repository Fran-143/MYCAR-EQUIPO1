# Informe ejecutivo de cierre — MYCAR / Rúbrica Integrador I

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**PR:** https://github.com/Fran-143/MYCAR-EQUIPO1/pull/73  
**SHA FINAL (tip):** `689f91355035fa451c3612424c8efbc1013aaa8a`  
**Catálogo oficial:** 63 RF (numeración 1–66; ausentes RF26, RF49, RF57)

---

## 1. Propósito

Cerrar brechas técnicas del PR #73 sin desplegar a producción ni inventar evidencias académicas (semanas 14–16, Lean Canvas, Charter, retro docente).

## 2. Resultado de pruebas (comprobado en máquina de cierre)

| Plataforma | Ejecutados | Fallos | Errores | Omitidos | Resultado |
|------------|------------|--------|---------|----------|-----------|
| Backend **PG aislado** Docker postgres:17 | **881** | **0** | **0** | **0** | **exit 0** |
| Backend baseline sin flags PG | 870 | 0 | 0 | 219 | exit 0 |
| Android unit | **353** | **0** | **0** | **0** | **exit 0** |

Evidencia: `docs/auditoria/_backend_pg_integration.txt`, `JUSTIFICACION_TESTS_OMITIDOS.md`.  
Script: `scripts/ops/run_integration_tests_isolated.ps1` (sin Neon, $0).

### CI GitHub Actions

Workflow `mycar-ci-tests.yml` actualizado (PG17, Flyway plugin, Hikari acotado, Android licenses).  
**Estado al cierre:** runs tip aún **failure** (logs/artefactos requieren auth GH; evidencia local PG/Android verde).  
**Veredicto CI:** **NO aprobado todavía** — no bloquear merge documental; sí bloquear promoción a prod.

## 3. Entregables técnicos

- `backend.monitoreo` + matriz 98 filas / 48 RF instrumentados  
- CI + script PG aislado  
- Hardening Android + APK candidata  
- `POST /api/v1/notificaciones/leer-todas` (RF46)  
- IT alineadas a API actual (410 registro, 403 tipados, BigDecimal km, MFA step)

## 4. Matriz RF (63 = 11 + 50 + 2 + 0)

| Clasificación | Cantidad |
|---------------|----------|
| IMPLEMENTADO SIN EVIDENCIA | **11** |
| PARCIAL | **50** |
| PENDIENTE | **2** (RF65, RF66) |
| DEFECTUOSO | **0** |
| **Total** | **63** |

**RF23 / RF46 / RF47 / RF48:** PARCIAL — código y tests verdes; evidencia FCM/cron prod formal pendiente.  
**RF33:** catálogo = SOAT; drift testTags talleres documentado sin renombrar.

## 5. Monitoreo

CUBIERTO 84 · RF≥1 op 48 · N/A lectura 12 · PENDIENTE RF50 · infra 1 · total 98 filas.  
INFO/WARNING/ERROR/CRITICAL + sanitización + MDC.

## 6. Rúbrica técnica (~12–13 / 15)

| Criterio | Después |
|----------|---------|
| Software | ~2.0 |
| Seguridad | ~2.0 |
| Despliegue | ~1.5–2.0 |
| Monitoreo | ~5.5–6.0 |
| Construcción producto | 1.0 |

## 7. Veredicto

- **GO merge condicional** (evidencia local suites verdes + docs reconciliadas en PR #73)  
- **NO-GO CI “aprobado”** hasta Actions verde autenticable  
- **NO-GO deploy** Render / APK definitiva  

## 8. APK

| Ítem | Valor |
|------|-------|
| Referencia prod | `dist/MyCar-1.0.36.apk` **intacta** |
| Candidata | `dist/MyCar-1.0.36-cierre73-candidate.apk` |
| SHA-256 | `af2e9687f43d838be64ccf4dce6a3c1116545e14ae967a0b73d4b02690ad8f7e` |

## 9. Pendientes exclusivamente académicos

1. Lean Canvas / Project Charter PDF  
2. Semanas 14–16 + retro docente  
3. Autorizar deploy + logs prod sanitizados  
4. Backup Neon post-2026-12-06  

## 10. Video / exposición

**N/E**
