# MYCAR alertas reales — estado 2026-11-25T02:13:34.4312524-05:00

Cuenta: usuario.pruebas.mycar@example.com (QA)
Samsung RFCX406KNYW · Render data-only FCM · CF cron 05:00 Lima pendiente

## Tabla categorías

| Categoría | Alerta evaluada | Outbox | FCM | Samsung | Navegación |
|---|---|---|---|---|---|
| Mantenimiento | PASS (PENDIENTE/PRÓXIMA en API+UI) | PENDIENTE cron 05:00 | PENDIENTE | PENDIENTE | PASS parcial (detalle desde bandeja; ver 12_*) |
| SOAT | PASS (PROXIMA QAA101, VENCIDA QAB/QAC) | PENDIENTE cron 05:00 | PENDIENTE | PENDIENTE | PASS (detalle→Ver SOAT→Consultar SOAT) |
| Licencia | PASS interna PROXIMA (alerta 54) | NO APLICA (sin emisor push) | NO APLICA | NO APLICA | NO EJECUTADA (bandeja post-alta) |
| Kilometraje | PASS (2 notifs RF43 en bandeja) | PENDIENTE cron 05:00 | PENDIENTE | PENDIENTE | ver 13_nav_km |

## Controles

| Control | Resultado |
|---|---|
| RF48 activado | PASS |
| RF48 desactivado (SOAT off API) | PASS (prefs persistieron) |
| Sin duplicados | NO EJECUTADA (falta 2× despacho) |
| Vehículo eliminado | NO EJECUTADA |
| Cuenta no elegible | NO EJECUTADA |
| Reintento worker | NO EJECUTADA |
| Cloudflare automático | PENDIENTE captura 05:05 Lima (job activo) |
| Datos usuario correctos | PASS (solo QA) |

## Defectos
- Despacho controlado bloqueado: sin MYCAR_CRON_SECRET en workspace + fuera de ventana Lima.
- Push licencia: diseño actual sin emisor (NO APLICA, no defect).
- Captura FCM real por categoría: esperando cron 05:00 Lima (job PID wait).
