# Informe único — cierre definitivo MyCar (nivel programación)

**Fecha:** 2026-12-01  
**Main mergeado:** `98fafe0e` (PR #73)  
**Rama cierre docs+fix monitoreo:** `cierre/definitivo-rubrica`  
**Principio:** no se alteró lógica de negocio ni UI aprobada.

---

## Cambios estrictamente necesarios

| Cambio | Tipo |
|--------|------|
| Tags logger `marcarLeida` / `marcarTodasLeidas`: RF46 → **RF47** | Corrección de cumplimiento monitoreo (catálogo oficial) |
| RF46 / RF50 como `N/A_SOLO_LECTURA` en matriz | Justificación correcta; 0 pendientes |
| Docs prep deploy + reportes monitoreo | Entrega / autorización deploy |

**Descartado:** endpoint nuevo RF50 (hubiera sido funcionalidad nueva).

## Preservación

Sin cambios a validaciones, contratos HTTP de negocio, flujos Android, Neon, Supabase, backups ni secretos.

## Monitoreo (6 pts)

| Métrica | Valor |
|---------|------:|
| Filas | 99 |
| CUBIERTO | 85 |
| N/A_SOLO_LECTURA | 14 |
| PENDIENTE | **0** |
| RF mutantes instrumentados | 48 |

## Notificaciones RF23/46/47/48

| Ítem | Estado |
|------|--------|
| Eval RF23 | Código + tests verdes (afectados + integral) |
| Consultar RF46 | Implementado; N/A monitoreo (lectura) |
| Marcar RF47 | Implementado + logger RF47 verificado |
| Preferencias/FCM/outbox RF48 | Código + tests push/outbox/FCM verdes |
| Device background vs force-stop | Comportamiento SO; no defecto de app |

## Pruebas de cierre (ejecutadas ahora)

| Suite | Resultado |
|-------|-----------|
| Afectados (notif/FCM/alertas/monitoreo/EA08) | **40 / 0 / 0 / 0** |
| Integral PG aislado (mismo orden CI) | **883 / 0 / 0 / 0** |
| Android `testDebugUnitTest` | **exit 0** |
| CI main PR #73 | Backend 883 + Android OK en `98fafe0e` |

## Seguridad

- Release: `usesCleartextTraffic=false`, cleartext base false.
- Aislamiento propietario: cubierto en suites notificaciones/sesión (integral verde).
- Infra backups/Neon/Supabase: intacta.

## APK candidata (conservada)

| Archivo | SHA-256 |
|---------|---------|
| `dist/MyCar-1.0.36-cierre73-candidate.apk` | `af2e9687f43d838be64ccf4dce6a3c1116545e14ae967a0b73d4b02690ad8f7e` |

Versión **1.0.36** / vc **138**. No se regeneró (candidata release real ya existe).

## Rúbrica técnica

| Criterio | Pts | Estado |
|----------|----:|--------|
| Pruebas software | 2 | Cumple (883 + Android) |
| Pruebas seguridad | 2 | Cumple en código/tests |
| Despliegue | 2 | Preparado (`PREP_DESPLIEGUE_RENDER_CIERRE.md`); **no desplegado** |
| Monitoreo | 6 | Cumple matriz 0 pendientes + RF47 corregido |

## Brechas no bloqueantes de código

1. Logs prod Render — solo tras deploy autorizado.  
2. Push FCM en dispositivo real — checklist gated.  
3. RF65/RF66 sin UI completa — reportados, **no ampliados**.

## Defectos bloqueantes encontrados en este cierre

| Defecto | Resolución | Regresión |
|---------|------------|-----------|
| Logger de marcar-leída etiquetado RF46 en vez de RF47 | Corregido | Integral 883 verde |

## Veredicto

| Pregunta | Veredicto |
|----------|-----------|
| ¿Hay defecto bloqueante abierto en código tip de cierre? | **No** (tras fix RF47 + 883 verde) |
| ¿Merge main #73? | **Ya hecho** `98fafe0e` |
| ¿GO merge del fix RF47+docs a main? | **GO técnico** (requiere tu push/PR; no auto-merge) |
| ¿GO deploy Render `98fafe0e` (+fix RF47 si merges antes)? | **GO condicionado a autorización explícita** |

**No se despliega ni se hace merge automático.**  
Si autorizas: (1) merge/push de `cierre/definitivo-rubrica`, (2) deploy Render del SHA que indiques.
