# Reglas vigentes (código)

## Estados
- MANT tiempo: PROXIMA -30d, PENDIENTE -7d, VENCIDA +15d
- SOAT: PROXIMA -30d, PENDIENTE -7d, VENCIDA +1d
- LICENCIA: misma máquina tiempo; **sin emisor push** en RecordatorioPushService
- KM RF43: frecuencias DIARIO/INTERDIARIO/SEMANAL/QUINCENAL/MENSUAL (no PROXIMA/PENDIENTE)

## Push externo
- Categorías: MANTENIMIENTO, SOAT, KILOMETRAJE
- Ventana Lima 05:00–21:59
- Cron CF: eval 00:10 Lima, push 05:00 Lima
- RF48: prefs + permiso CONCEDIDO; KM usa RF43 ACTIVO

## QA fixtures (2026-11-25)
- QAA101 SOAT PROXIMA venc 2026-12-10
- QAB202 / QAC303 SOAT VENCIDA
- Notifs internas: 5 MANT + 3 SOAT + 2 KM
