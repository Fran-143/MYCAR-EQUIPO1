# Conservación de funcionalidades — hardening desde 1.0.27

| Módulo | Funcionalidad | Antes (1.0.27) | Cambio | Después | Prueba | Regresión | Estado |
|--------|---------------|----------------|--------|---------|--------|-----------|--------|
| Auth | Crear cuenta / OTP | Operativo | Ninguno | Igual | Conservado en código | No | CONSERVADO |
| Auth | Login / recuperación | Operativo | Ninguno | Igual | — | No | CONSERVADO |
| Planes | Free | Cupo ACTIVO | Ninguno | Igual | VehiculosController LIMITE_FREE | No | CONSERVADO |
| Planes | Premium sandbox | enabled | Ninguno disable | enabled | Props render | No | CONSERVADO |
| Planes | Prueba 14d | P14D max 1 | Ninguno | Igual | Props | No | CONSERVADO |
| Planes | Aprobación admin | Sí | + MFA step-up | Misma + MFA | Compila / MFA en controller | No | REFORZADO |
| Vehículos | Eliminación definitiva | API OK | Orden outbox | Misma API | OutboxVigencia* | No | MEJORADO |
| Push | Productivos | Operativos | Solo gate probar* | Igual productivos | ProbarGate | No | CONSERVADO |
| Fotos | Módulo | Operativo | Rechazo fake hosting | Arranque OK | Config | No | PROTEGIDO |
| Alertas/KM/Mant/SOAT/TIVE/Lic/Talleres/PDF | Operativos | Ninguno de regla | Igual | Parcial unitario | No | CONSERVADO |

**No se desactivó** registro, sandbox, prueba gratuita ni push reales.
