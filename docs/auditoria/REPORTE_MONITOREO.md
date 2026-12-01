# Reporte — Monitoreo y logging de operaciones críticas

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Matriz:** `docs/auditoria/MATRIZ_MONITOREO_FINAL.csv`  
**Generación:** `docs/auditoria/_scan_monitoreo.py` (escaneo `OperacionCriticaLogger.*`)

---

## 1. Marco implementado (`backend.monitoreo`)

| Componente | Rol |
|------------|-----|
| `OperacionCriticaLogger` | INFO/WARN/ERROR/CRITICAL (marker SLF4J `CRITICAL`) + MDC |
| `LogSanitizer` | Elimina/mascara secretos en mensajes e identificadores |
| `IdentificadorMonitoreo` | `usuario:*`, `entidad:*`, `proceso:*` |
| `CorrelationIdFilter` | Propaga `X-Correlation-Id` en MDC HTTP |
| `logback-spring.xml` | Patrón con timestamp + campos MDC |
| `OperacionCriticaLoggerTest` | Regresión sanitización |

Logger dedicado: `backend.monitoreo.operacion`.

---

## 2. Cobertura comprobada (matriz regenerada)

| Estado | Filas | Descripción |
|--------|-------|-------------|
| **CUBIERTO** | 84 | Operaciones agrupadas por (RF, módulo, operación, clase, método) con ≥1 llamada `OperacionCriticaLogger` |
| **N/A_SOLO_LECTURA** | 12 | RF09, RF10, RF15, RF18, RF19, RF25, RF28, RF30, RF52, RF55, **RF58**, RF64 |
| **PENDIENTE_IMPLEMENTACION** | 1 | RF50 (sin servicio agregación BE) |
| **OPS** | 1 | `CorrelationIdFilter` |
| **Total** | **98** | |

**48 RF** del catálogo tienen al menos una operación mutante instrumentada en backend (lista en salida del script `_scan_monitoreo.py`).

### RF58 vs RF59 (corrección documental)

| RF | Rol | Monitoreo |
|----|-----|-----------|
| **RF58** | Consultar usuarios admin | **N/A_SOLO_LECTURA** — listados sin mutación |
| **RF59** | Suspensión / bloqueo administrativo | **CUBIERTO** — `CuentaAdminService` (`suspender`, `levantarSuspensión`, `bloquear`, `desbloquear`) con tag `RF59` |

La matriz anterior atribuía erróneamente `suspender cuenta` a RF58.

### RF50

Resumen Inicio se arma en Android (`HomeScreen.kt`) contra APIs existentes; **no** hay `OperacionCriticaLogger` ni servicio de agregación dedicado en `backend/src/main/java` → fila **PENDIENTE_IMPLEMENTACION**.

**No se afirma** cobertura 100 % de las 63 operaciones del catálogo ni evidencia de todos los logs en Render prod.

---

## 3. Comparación auditoría inicial vs cierre

| Métrica | Antes | Después |
|---------|-------|---------|
| Convención CRITICAL | No | Sí (marker + severity MDC) |
| Matriz versionada | Diagnóstico parcial (~27 filas manuales) | **98 filas** CSV + escaneo código |
| Archivos main con `OperacionCriticaLogger` | ~0 formal | **37** archivos |
| RF con instrumentación BE | ~26 estimados | **48** comprobados |
| Evidencia logs prod sanitizados | No adjunta | **Pendiente** captura manual post-deploy |

---

## 4. Brecha residual (muestra)

Consultas puras cubiertas como N/A; mutaciones sin logger en catálogo secundario (p. ej. algunos listados con side-effects menores) y jobs Neon/Supabase permanecen fuera de `OperacionCriticaLogger`. Ver filas CUBIERTO en CSV para inventario positivo.

**Evidencia prod:** pendiente autorización de deploy (`INFORME_EJECUTIVO_CIERRE.md` §7).