# Verificación de integraciones RF14–RF24 (2026-11-05)

## Contratos respetados

| Par | Verificación |
|-----|--------------|
| RF17 km histórico ≠ RF14 | DESDE_ALERTA usa lecturas RF17 / HISTORICO_MANUAL; no llama ActualizarKm |
| RF20 no altera fecha/km/tipo/repuestos/alertas | PATCH solo `costo_total`, `descripcion`, `nombre_taller`; vehículo ACTIVO |
| RF21 vs alerta activa | `anulable` bloqueado si alerta activa con `id_mantenimiento_referencia`; anular exige ACTIVO |
| RF23 job diario | Independiente de abrir app (sin cambio en este bloque) |
| RF24 vía RF17 | UI abre `RegistrarMantenimientoRoute` + `ContextoDesdeAlerta`; submit → `POST …/atender` (TX) |
| RF25 | Tabs shell; km/talleres diferidos RF15/RF36 |

## Pruebas automatizadas ejecutadas

- `Rf20ModificarMantenimientoTest` (ACTIVO, Sin taller → null, costo negativo)
- `Rf21AnularMantenimientoTest`
- `AtenderAlertaServiceTest` (VENCIDA→ATENCION_TARDIA_RF24, PROGRAMADA rechazada, idempotencia REALIZADA)

## Manual recomendada (app+DB)

1. RF20: editar costo/obs/taller en REALIZADO+ACTIVO; reabrir detalle y confirmar persistencia; cancelar recarga.
2. RF24: desde detalle alerta → formulario RF17 (sin próxima); guardar → alerta REALIZADA + 1 mantenimiento nuevo; referencia intacta; reintento idempotente.
3. RF14: actualizar km desde vehículo; no se crea lectura al atender alerta.
