# Integración selectiva de seguridad desde MyCar 1.0.27

**Rama:** `cierre/desde-1.0.27-hardening`  
**Base funcional:** `d6a8ab8` (1.0.27 / vc 99) — **no modificada**  
**Respaldo intacto:** `respaldo/mycar-v1.0.27-validada` + tag `v1.0.27`  
**Tip hardening:** ver `git log` en esta rama  
**Versión candidata:** **1.0.29 / versionCode 101**  
**APK SHA-256:** `99FEC41ED792AEBF02F0B0731A7B90AC66C92F493E2A9A6A2EC3E06258FA53DA`

## Política

- Sin merge masivo de 1.0.28 / `cierre/mycar-release`.  
- Solo port de correcciones P1 confirmadas (+ compat mínima de compilación).  
- Reglas de negocio de 1.0.27 conservadas (sandbox, P14D, registro, etc.).

## Commits

| Commit | Contenido |
|--------|-----------|
| `ea48fa9` | Hardening P1: outbox/eliminación, `/probar*`, fotos fake, MFA admin, backup/FCM, etiqueta sandbox UI, props render/local |
| `19be797` | Compat: `PlanesProperties.vigenciaOpcional` + `activacionInmediata` (default false) y `LeerTodasResponse` — el tip 1.0.27 ya usaba estos símbolos / `ILIMITADA` en render pero faltaban en el `.java` committed |
| `c10c90c` | `ic_stat_mycar` (recurso local de builds 1.0.27 no versionado) |
| `0a21625` | Companions Android/notifs del WIP usado al construir la APK de referencia (KM entero, marcarTodas, onVerMisAlertas, orden alertas) — necesarios porque `d6a8ab8` solo no `assembleRelease` |

## Comparación 1.0.27 → cambios incorporados

| Área | 1.0.27 (`d6a8ab8`) | Tras hardening | ¿Cambia regla de negocio? |
|------|-------------------|----------------|---------------------------|
| Eliminación + outbox | Purga podía dejar push fantasma | OMITIR outbox antes de borrar junction; vigencia junction | No |
| `/probar*` | Usuario autenticado podía abusar | ADMIN + `mycar.fcm.probar-habilitado` | No (técnico) |
| Fotos fake hosting | Éxito efímero posible | Rechazo claro si fake+flag | No (protege persistencia) |
| MFA admin | Gaps en mutaciones | Step-up en aceptar/iniciar/verificar/VIN | No (misma capacidad) |
| Backup / FCM | `allowBackup=true`; token backupable | `false` + noBackup file | No |
| Sandbox UI | Texto simulado | Aclara “sin cobro real” | No |
| Sandbox / P14D / registro | enabled / P14D / permitAll | **Igual** | No |
| PlanesProperties | Incompleto vs `PlanesService`+render ILIMITADA | Métodos alineados; activación inmediata **false** | No (habilita config ya aprobada) |

## Pruebas

### Aprobadas (Maven, 93 tests, 0 fallos)

`OutboxVigenciaResumenTest`, `DispositivoPushProbarGateTest`, `OutboxPushServiceTest`, `DispositivoPushServiceTest`, `RegistroMantenimientoServiceTest`, `VehiculoMantenimientoServiceTest`, `VehiculosControllerTest`, `TalleresControllerTest`.

Incluye autorización/ownership (vehículo ajeno en mantenimiento) y 403 admin talleres.

### Pendientes

- E2E Samsung (dispositivo no conectado en esta sesión).  
- Suite IDOR A≠B live amplia (HTTP cruzado cuenta A/B).  
- Confirmación env Supabase real en Render.  
- Deploy Render / publish Release: **requieren autorización humana**.

## APK original 1.0.27

Samsung **sin dispositivo**. SHA histórico `0538A901…` **no recuperado**. No se afirma identidad con recompilación.

## Supabase

En tip/render: modo fotos/docs por defecto **fake** vía env; `rechazar-fake-en-hosting=true` en render. Persistencia durable requiere `MYCAR_FOTOS_MODO=supabase` (+ URL/secret/bucket) en el host — **no confirmado en esta sesión**.

## Veredicto

**HARDENING CANDIDATO SOBRE BASE 1.0.27 — NO RELEASE VALIDADA.**  
Funcionalidades académicas conservadas; P1 de código integrados y unitariamente probados; faltan E2E Samsung, IDOR live y OK de deploy/publicación.
