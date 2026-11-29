# Auditoría sobre código exacto MyCar 1.0.27 (`d6a8ab8`)

**Alcance:** código congelado en `respaldo/mycar-v1.0.27-validada` @ `d6a8ab8`.  
**No** se usa el tip de `cierre/mycar-release` (1.0.28) como si fuera esta versión.

## Clasificación

### A. Verificadas en dispositivo (reporte propietario / sesión previa)

Funcionamiento satisfactorio reportado sobre build 1.0.27 instalada.  
Esta auditoría **no** reejecutó E2E Samsung (adb sin dispositivo). Tratar como **validación funcional del propietario**, no como certificación de seguridad.

### B. Implementadas con pruebas automáticas (parciales en el tip)

Auth validators, talleres controller tests, push sender selection, cuentas RF tests parciales, etc. (suite del repo en ese commit). Cobertura **no** equivale a seguridad E2E.

### C. Pendientes de prueba

- E2E Samsung completo (push real, eliminación, planes, IDOR A≠B).  
- Confirmación binario instalado = SHA `0538A901…`.  
- Supabase real vs fake en hosting.  
- Carga concurrente lunes / keep-alive bajo estrés.

### D. Defectos confirmados en 1.0.27 (código)

1. Orden de purga outbox al eliminar vehículo → riesgo push fantasma.  
2. Endpoints `/probar*` alcanzables por usuario autenticado (si no hay gate admin).  
3. Almacenamiento fotos fake puede reportar éxito sin persistencia durable.  
4. Gaps MFA en algunas mutaciones admin de planes/incidencias.  
5. `allowBackup` habilitado + token FCM en ubicación backupable.

### E. Vulnerabilidades / riesgos de seguridad confirmados o fuertes

| ID | Tema | Severidad |
|----|------|-----------|
| S1 | Push outbox post-eliminación | P1 |
| S2 | Abuso `/probar*` | P1 (técnico) |
| S3 | Fake upload “éxito” | P1 integridad |
| S4 | MFA admin incompleto | P1 |
| S5 | Backup / FCM local | P2 |
| S6 | IDOR A≠B no demostrado cerrado | P1 investigación |
| S7 | Desalineación posible APK↔backend deploy | P1 gobernanza |

### F. Requieren investigación

- Exposición exacta de internos cron en el deploy vivo vs código tip.  
- Estado real de secretos Supabase en Render.  
- Correspondencia bit a bit APK instalada vs `d6a8ab8` (WIP local al compilar no descartado al 100% sin binario).

## Estado de módulos clave en 1.0.27

| Módulo | Estado en código `d6a8ab8` |
|--------|----------------------------|
| Registro cuentas | **Operativo** (permitAll registro/OTP) |
| Sandbox académico | **enabled=true** |
| Prueba gratuita 14d | **enabled**, P14D, max 1 |
| Premium + aprobación admin | Operativo; activación inmediata default false |
| Eliminación definitiva | Operativa; defecto outbox pendiente de port |
| Push productivos | Operativos; probar* a restringir |

**Veredicto seguridad 1.0.27:** útil como **referencia funcional**; **no** declarar “release segura” sin integrar correcciones selectivas + E2E + IDOR.
