# Informe A–P — Integración hardening 1.0.29 sobre producción

## A. Commit de producción anterior

`origin/deploy/render-free` @ **`48c65fa`** (`fix(ops): limpiar conflictos del keep-alive en deploy`).  
Health prod: **UP**. Env: **403**.

## B. Rama integrada

`integracion/hardening-p1-sobre-render-free` tip **`2b74ae1`**  
Remoto: `origin/integracion/hardening-p1-sobre-render-free`  
Base: `48c65fa` (sin sobrescribir `deploy/render-free`).

## C. Commits incorporados

| Commit | Contenido |
|--------|-----------|
| `b9ae5ec` | Outbox OMITIR ordenado, gate `/probar*`, rechazo fake fotos, MFA step-up faltante + tests |
| `2b74ae1` | Fix test IDOR ↔ constructor prod `EliminacionVehiculoService` |

Fuente lógica: `ea48fa9` (cierre), **archivo a archivo**, no merge de `925b424`.

## D. Conflictos y resolución

Sin merge de historiales → **0 conflictos de merge**.  
Resolución puntual: firma del servicio de eliminación en prod (docs+fotos) vs test de cierre.

## E. Pruebas ejecutadas

- Suite amplia tip integrado: **261 / 0 fail / 52 skip**.  
- IDOR + outbox + probar*: **PASS**.  
- MFA/Registro IT Postgres desechable: **PENDIENTE** (Docker daemon no activo).  
- Neon: no usada.

## F. Estado de Supabase

**No confirmado.** Solo evidencia: health UP; `actuator/env|info` 403.  
Humano debe reportar: `MYCAR_FOTOS_MODO`, `MYCAR_DOCUMENTOS_MODO`, buckets privados (sin secretos).

## G. Compatibilidad Android 1.0.29

**Sí** — hardening servidor; contratos core alineados a prod; sin cambio Android/APK.

## H. Compatibilidad APK antiguas

- **1.0.27:** sí (misma línea funcional prod).  
- **1.0.8:** core OK; extensiones aditivas de planes/notifs posteriores; Release **intacta**.

## I. Estado de Render

Sigue en **`48c65fa`**. Rama integrada **no desplegada**. Plan Free / secretos sin cambio.

## J. Estado de notificaciones

Push reales / worker / ventana Lima: **conservados** (base prod).  
`/probar*`: restringido ADMIN+flag (default off).  
Outbox post-eliminación: corregido en tip integrado (pendiente smoke post-deploy).

## K. Estado de almacenamiento

Código: rechazo fake en hosting. Runtime supabase: **PENDIENTE Dashboard**. Fotos **no** desactivadas.

## L. Riesgos pendientes

1. Supabase no verificado.  
2. IT MFA/Registro sin Docker.  
3. Deploy aún no autorizado.  
4. Cold start Free (mitigado liveness).

## M. Resultado del despliegue

**No autorizado / no ejecutado.** Bloqueo: falta OK humano + confirmación Supabase (+ recomendable completar IT con Docker).

## N. Pruebas posteriores (PENDIENTES post-deploy)

Health, login, registro/OTP ficticio, vehículos, planes/sandbox, MFA admin, alertas/notifs, push Samsung, foto persistente, eliminar vehículo ficticio + outbox, IDOR A≠B, re-registro placa.  
Solo cuentas ficticias.

## O. Documentación

- `INTEGRACION_HARDENING_SOBRE_RENDER_FREE.md` (este paquete)  
- `INFORME_INTEGRACION_RENDER_1.0.29.md`  
- Prep previa en rama cierre sigue válida como contexto; **candidato de deploy = esta rama integrada**, no el tip de cierre completo.

## P. Veredicto final

**Integración selectiva COMPLETA y lista para revisión/autorización.**  
**NO** mezclar/sobreescribir `deploy/render-free` con cierre.  
**NO** desplegar hasta: (1) confirmación Supabase Dashboard, (2) OK expreso de deploy de `integracion/hardening-p1-sobre-render-free` @ `2b74ae1`, (3) preferible Docker IT MFA/Registro.  
Funcionalidades aprobadas **conservadas**. Sin nueva APK · sin tocar Release 1.0.8 · sin desinstalar Samsung.
