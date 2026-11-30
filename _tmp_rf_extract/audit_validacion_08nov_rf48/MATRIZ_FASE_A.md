# Matriz Fase A — RF48 (08NOV)

Docs ancla:
- `MyCar_63_RF_Maestra_Diagramas_RF46_RF47_Actualizados_08NOV2026.xlsx` (hoja RF48)
- `MyCar_63_RF_Escenarios_Alternativos_Consolidados_Maestra_08NOV2026.xlsx` (EA01–EA05)
- `audit_validacion_08nov_rf46_47/INFORME_FINAL_RF46_RF47_08NOV.md`

| Escenario | Hoy (pre-impl) | Clasificación | Cambio |
|-----------|----------------|---------------|--------|
| BCE 1–21 preferencias | Ausente API/UI | NO IMPLEMENTADO | GET/PUT + Perfil |
| EA01 3 OFF sin permiso | Ausente | NO IMPLEMENTADO | Android+API |
| EA02 permiso DENEGADO | Ausente | NO IMPLEMENTADO | Android+API |
| EA03 permiso ya CONCEDIDO | Ausente | NO IMPLEMENTADO | Android |
| EA04 revocado en OS | Ausente | NO IMPLEMENTADO | reconciliar al abrir |
| EA05 fallo guardar | Ausente | NO IMPLEMENTADO | mensaje + revert UI |
| OFF ≠ silenciar RF46 | `mantenimientoOn` bloquea upsert | BUG coherencia | Quitar gate |
| Outbox/FCM/24h | Ausente | FUERA DE ALCANCE | — |
| Emisores SOAT/LICENCIA | Ausente | FUERA DE ALCANCE | — |

Tabla `preferencia_notificacion` (V2) ya existe; sin DDL nuevo.
