# Comparativa 1.0.27 (referencia) vs 1.0.28 (candidata seguridad)

| | 1.0.27 | 1.0.28 |
|--|--------|--------|
| Commit código | `d6a8ab8` | tip cierre ≥ `6311990` (seguridad `b9b4876` + bump) |
| versionName / code | 1.0.27 / **99** | 1.0.28 / **100** |
| Validación Samsung propietaria | Reportada satisfactoria (funcional) | No equivalente aún |
| Rol | **Referencia funcional congelada** | Candidata con P1; no reemplazo automático |

## Correcciones en `b9b4876` (post-1.0.27)

| Corrección | Defecto en 1.0.27 | ¿Existe en 1.0.27? | Compatible sin cambiar regla de negocio | Riesgo regresión | Prioridad integración |
|------------|-------------------|--------------------|------------------------------------------|------------------|------------------------|
| Outbox OMITIR antes de borrar junction al eliminar vehículo | Push fantasma tras RF65/RF62 | **Sí** (orden de purga) | Sí — misma eliminación | Bajo si tests outbox | **Alta** |
| Junction vacío ⇒ no vigente en outbox | Envío huérfano | **Sí** | Sí | Bajo | **Alta** |
| Gate ADMIN+flag en `/probar*` | Abuso técnico autenticado | **Sí** | Sí — no es flujo usuario | Muy bajo | **Alta** |
| Fake storage: rechazo upload en hosting | “Éxito” efímero | **Sí** si fake activo | Sí — no quita fotos | Medio (mensaje error visible) | **Alta** si hosting sigue fake |
| MFA step-up admin (aceptar/iniciar/verificar/VIN) | Mutaciones sin step-up | **Parcial/Sí** | Sí — misma capacidad + MFA | Bajo (admin UX) | **Alta** |
| `allowBackup=false` + reglas backup | Backup podía incluir datos | **Sí** (`allowBackup` true en 1.0.27) | Sí — UX igual | Bajo | **Media-Alta** |
| Token FCM pendiente en noBackup | Token en prefs/backup | **Sí** | Sí | Bajo | **Media-Alta** |
| Etiqueta sandbox “simulado” UI | Claridad cobro | Cosmético | Sí | Ninguno | Baja |

## Qué NO cambia entre versiones (reglas)

- Sandbox enabled, prueba **P14D**, max 1, activación inmediata default false  
- Registro / OTP permitAll en cadena de registro  
- applicationId `com.mycar.app`  
- Firma release CN=MyCar Release (misma cadena observada en 1.0.25 y 1.0.28)

## Ruta de integración selectiva (futura)

1. Mantener rama `respaldo/mycar-v1.0.27-validada` intacta.  
2. Nueva rama desde `d6a8ab8` (p. ej. `cierre/desde-1.0.27-hardening`).  
3. Cherry-pick / port **solo** archivos de seguridad de `b9b4876` listados arriba.  
4. Tests: OutboxVigencia*, ProbarGate*, regresión eliminación, planes sandbox, registro.  
5. versionCode **≥ 101** (no reutilizar 99 ni 100).  
6. E2E Samsung antes de publicar.
