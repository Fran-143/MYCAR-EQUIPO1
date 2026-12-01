# Reporte — Monitoreo y logging de operaciones críticas

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Matriz:** `docs/auditoria/MATRIZ_MONITOREO_FINAL.csv`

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

## 2. Cobertura por RF (instrumentación en código)

**CUBIERTO** en matriz (27 filas operativas): RF02, RF03, RF04, RF08, RF14, RF16, RF17, RF21, RF22, RF23, RF24, RF29, RF31, RF34, RF38, RF41, RF42, RF44 (×2), RF46 (×2), RF48, RF51, RF58, RF63 + filter HTTP.

**PENDIENTE** (operaciones críticas sin `OperacionCriticaLogger` en main — muestra, no exhaustivo):

| RF | Operación esperada | Brecha |
|----|--------------------|--------|
| RF01 | Registro de usuario | Solo logging ad hoc / mail gateway |
| RF05–07 | Contraseña, cierre sesión, eliminación cuenta | Sin helper unificado |
| RF06 | Cerrar sesión | Tests IT condicionales; sin logger central |
| RF09–13 | Consulta / detalle / principal vehículo | Sin trazas críticas |
| RF18–20 | Historial / modificar mantenimiento | Solo RF21 anulación instrumentada |
| RF25–28, RF30 | Historial integral, PDF, planes consulta | Sin instrumentación |
| RF32–33, RF35–37 | SOAT actualización, talleres CRUD secundario | Parcial o nulo |
| RF39–40, RF43, RF45 | Fotos secundarias, eliminar imagen | Sin logger |
| RF47 | Marcar una (aislado de RF46) | Lógica en mismo servicio — cubierto en RF46 parcialmente |
| RF50 | Resumen Inicio | Solo Android; sin BE |
| RF52–56, RF59–62, RF64–66 | Licencia consulta, TIVE, admin, incidencias | Mayoría sin CRITICAL path log |
| OPS backup | Jobs Neon/Supabase | Logs CI, no `OperacionCriticaLogger` |

**No se afirma cobertura 100 %** de las 63 operaciones del catálogo ni evidencia de todos los logs en Render prod.

---

## 3. Comparación auditoría inicial vs cierre

| Métrica | Antes | Después |
|---------|-------|---------|
| Convención CRITICAL | No | Sí (marker + severity MDC) |
| Matriz versionada | Diagnóstico parcial | CSV con columnas rúbrica |
| Clases BE con `OperacionCriticaLogger` | ~0 formal | **24** archivos main + tests |
| Cobertura estimada ops críticas BE | ~28–35 % | **~40–50 %** (26 RF tocados / 63) |
| Evidencia logs prod sanitizados | No adjunta | **Pendiente** captura manual post-deploy |

---

## 4. Puntaje monitoreo (honesto)

**5.0–5.5 / 6.0** — framework, matriz, tests de sanitización y cobertura sustancial en flujos P0; **no** 6/6 hasta instrumentar RFs restantes y evidenciar operación en prod.