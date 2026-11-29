# Auditoría RO — push colaterales alertas 34 y 68

Contexto: al cerrar el push real de la alerta **119** (outbox **380** ENVIADO), también se enviaron mensajes de **34** y **68**.  
Consultas **solo lectura**. Sin reencolar ni enviar nuevos mensajes.

## Hallazgos (Neon, 2026-11-29)

| id_alerta | estado | tipo | vehículo | control ciclo | motivo control |
|-----------|--------|------|----------|---------------|----------------|
| 34 | PENDIENTE | MANTENIMIENTO | QAA101 (usr 13) | PENDIENTE | ENTRADA_ESTADO |
| 68 | PENDIENTE | MANTENIMIENTO | QAA101 (usr 13) | PENDIENTE | ENTRADA_ESTADO |
| 119 | PENDIENTE | MANTENIMIENTO | QAA101 (usr 13) | PENDIENTE | ENTRADA_ESTADO |

Preferencias usuario 13: push habilitado, canal OK, permiso dispositivo **CONCEDIDO**.

### Outbox del burst RF14 (km)

| id_outbox | estado | id_alerta | clave_idempotencia |
|-----------|--------|-----------|--------------------|
| 378 | ENVIADO | 34 | `MANT:34:2026-11-29:INMEDIATO_KM:PENDIENTE` |
| 379 | ENVIADO | 68 | `MANT:68:2026-11-29:INMEDIATO_KM:PENDIENTE` |
| 380 | ENVIADO | 119 | `MANT:119:2026-11-29:INMEDIATO_KM:PENDIENTE` |

- Duplicados por clave: **ninguno** (`DUP_CLAVES []`).  
- 34/68 eran **elegibles** (PENDIENTE + mismo usuario + prefs OK) al disparar `encolarInmediatosPorKm`.  
- No son duplicados de 119; claves distintas por alerta.  
- **Veredicto:** comportamiento correcto del lote RF14. **Sin cambio de lógica.**
