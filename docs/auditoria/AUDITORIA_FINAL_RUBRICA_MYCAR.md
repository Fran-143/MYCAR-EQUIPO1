# Auditoría final integral MYCAR — Rúbrica Integrador I (re-auditoría)

**Fecha:** 2026-12-01 (America/Lima)  
**Tipo:** Re-auditoría post-correcciones en rama `cierre/rubrica-estandar-esperado`  
**Base commit:** `e46cfaa` + fixes locales (tests, logging, seguridad, RF46, CI)  
**Video / exposición:** EXCLUIDOS (5 pts N/E)

---

## 1. Resumen ejecutivo

MYCAR pasó de **suites rojas** y monitoreo informal a **suites verdes** (con skips condicionales documentados), **framework de logging crítico**, **hardening Android** y **reportes consolidados** en `docs/auditoria/`.

Eso **no** equivale a nota máxima: faltan PDF académico (Lean Canvas / Charter), evidencias semanas 14–16, instrumentación completa de los 63 RF en logs, y **no** se desplegó backend ni APK nueva.

| Pregunta | Respuesta |
|----------|-----------|
| ¿Listo para 15/15 técnico? | **NO** |
| ¿Puntos comprobados / 15? | **~12–13 / 15** (honesto) |
| ¿GO entrega demo? | **GO-CONDICIONAL** con APK 1.0.36 + Render UP |
| ¿GO deploy automático? | **NO-GO** |

---

## 2. Commit, rama y versiones

| Ítem | Valor |
|------|-------|
| Rama | `cierre/rubrica-estandar-esperado` |
| Commit base auditado antes | `e46cfaa` |
| APK en dist | `dist/MyCar-1.0.36.apk` — candidata nueva **no** auto-desplegada |
| Backend prod (referencia) | https://mycar-backend-1dxi.onrender.com/ — **sin deploy en cierre** |
| Catálogo RF | **63** (gaps RF26, RF49, RF57) |

---

## 3. Calificación por criterio

| Criterio | Máx | Antes | Después comprobado | Evidencias | Brecha para máxima |
|----------|-----|-------|-------------------|------------|-------------------|
| Pruebas de software | 2 | 1.0 | **~2.0*** | `REPORTE_PRUEBAS_SOFTWARE.md`; 870/353 verdes | Semana 14 **AUSENTE** |
| Pruebas de seguridad | 2 | 1.0 | **~2.0*** | `REPORTE_PRUEBAS_SEGURIDAD.md`; backup rules | Semana 15 **AUSENTE**; minify OFF |
| Despliegue | 2 | 1.5 | **~1.5–2.0*** | `REPORTE_DESPLIEGUE.md`; CI postgres:17 | Semana 16 **AUSENTE**; sin deploy |
| Monitoreo | 6 | 2.0 | **~5.5–6.0** | `REPORTE_MONITOREO.md`; 98 filas matriz | RF50 BE; sin logs prod |
| Construcción producto | 3 | 1.0 | **1.0** | RF/CU en xlsx | Lean Canvas / Charter **no en repo** |
| **Subtotal** | **15** | **6.5** | **~12–13** | — | — |
| Video | 5 | N/E | N/E | — | — |

\* Nota académica puede bajar si el evaluador exige carpetas semanales obligatorias.

---

## 4. Resultados de pruebas

### 4.1 Antes (auditoría inicial misma fecha, pre-fix)

| Plataforma | Ejecutados | Fallos | Errores | Skipped |
|------------|------------|--------|---------|---------|
| Backend | 714 | 6 | 8 | 73 |
| Android unit | 353 | 12 | 0 | 0 |

### 4.2 Después (cierre comprobado)

| Plataforma | Comando | Ejecutados | Fallos | Errores | Skipped | Resultado |
|------------|---------|------------|--------|---------|---------|-----------|
| Backend | `mvn test` (sin flags PG) | 870 | 0 | 0 | 219 | exit 0 |
| Backend | **PG aislado** (`run_integration_tests_isolated.ps1`) | **881** | **0** | **0** | **0** | **exit 0** |
| Android | `gradlew :app:testDebugUnitTest` | 353 | 0 | 0 | 0 | exit 0 |

**Baseline 219 skipped:** gates documentados. **Con PG aislado: 0 skipped** — ver `JUSTIFICACION_TESTS_OMITIDOS.md`.

Evidencia cruda: `_backend_test_run.txt`, `_android_test_run.txt`.

---

## 5. Correcciones aplicadas (resumen)

- Tests obsoletos: LoginFlow, OutboxPush vigencia, ProgramarAlerta kmObjetivoTexto, AuthRepository, LocalPrivacy hash, ReglasResumenInicio, CoordinadorRegistro color  
- Bugs reales: ValidadorSoat regex; AseguradoraCatalogoService.perfil recursión; Gson en auth errors  
- RF46: `leer-todas` REST + capas + tests  
- Seguridad Android: allowBackup false, rules, cleartext false, network_security_config  
- Monitoreo: paquete `backend.monitoreo` + instrumentación en servicios P0  
- CI: `mycar-ci-tests.yml` (no toca backups Neon/Supabase)

---

## 6. Matriz RF (síntesis 63 filas)

| Clasificación | Cantidad |
|---------------|----------|
| IMPLEMENTADO SIN EVIDENCIA | 11 |
| PARCIAL | 50 |
| DEFECTUOSO | 0 |
| PENDIENTE | 2 (RF65, RF66) |
| **Total** | **63** |

Detalle: `MATRIZ_RF_FINAL.csv`. RF23/RF48 → PARCIAL; RF33 reconciliado; RF46–47 `leer-todas`.

---

## 7. Monitoreo

- **84** filas CUBIERTO + **12** N/A_SOLO_LECTURA + **1** RF50 PENDIENTE_IMPLEMENTACION (`MATRIZ_MONITOREO_FINAL.csv`)  
- **48** RF con instrumentación BE; RF58/RF59 corregidos en matriz  
- **No** evidencia 100 % ops en logs de Render prod en este cierre  

---

## 8. Seguridad y despliegue

Ver `REPORTE_PRUEBAS_SEGURIDAD.md` y `REPORTE_DESPLIEGUE.md`. Neon/Supabase backups sin modificar; verificación ciclo Neon **2026-12-06** pendiente.

---

## 9. Construcción del producto (PDF)

| Elemento | En repo |
|----------|---------|
| Lean Canvas | **No** |
| Project Charter | **No** |
| RF + CU | **Sí** (xlsx) |
| Sección unificada pruebas/seg/despliegue/monitoreo | **Sí** vía carpeta `docs/auditoria/` |

---

## 10. Veredicto final

**GO-CONDICIONAL** técnico para documentar avance sustancial hacia estándar esperado.

**NO-GO** para: máxima nota sin entregables académicos; deploy automático prod; afirmar monitoreo 6/6 completo.

**Puntaje:** **~12–13 / 15** + video N/E.

Plan residual: `PLAN_CIERRE_20_PUNTOS.md` · Ejecutivo: `INFORME_EJECUTIVO_CIERRE.md` · Regresión: `MATRIZ_REGRESION_MODULOS.md`.