# Informe final A–O — Cierre bug SOAT OTRA + prep release 1.0.29

## A. Causa del error SOAT

Con **OTRA** activa, un nombre libre no está en el índice DB.  
`AseguradoraCatalogoService.perfil` → `CatalogoAseguradorasSoat.perfil` → `runtime.perfil` → recursión infinita → `StackOverflowError` → **HTTP 500**.

## B. Corrección exacta

Si `resolver(codigoONombre) == null`, devolver `PerfilValidacionPoliza` genérico (`Validación general.`) **sin** llamar a `CatalogoAseguradorasSoat.perfil`.

## C. Archivos modificados

- `backend/src/main/java/backend/catalogos/service/AseguradoraCatalogoService.java`
- `backend/src/test/java/backend/catalogos/service/AseguradoraCatalogoPerfilRecursionTest.java` (nuevo)
- Docs cierre: FIX, DEPLOY preparado, SMOKE, auditoría 34/68, registro pruebas, RC, este informe

## D. Tests ejecutados

`AseguradoraCatalogoPerfilRecursionTest`, `ValidadorSoatTest`, `SoatAutorizacionDocumentoTest`

## E. Resultados

Todos **PASS** (sin StackOverflow; catálogo/OTRA/nombre libre/espacios/vigencia inválida/datos inválidos OK).

## F. Confirmación de no regresión

Sin cambios en OTP, MFA, planes, sandbox, P14D, vehículos, km, mantenimientos, TIVE, licencia, alertas, push, delete, Supabase, PDF, admin. Sin Android. Sin migraciones. Sin secretos.

## G. Push 34 y 68

Auditoría RO: ambas PENDIENTE MANTENIMIENTO del mismo usuario (13 / QAA101), prefs CONCEDIDO, claves idempotencia distintas, outbox 378/379 ENVIADO junto a 380 (alerta 119). Sin duplicados. Comportamiento RF14 legítimo. Sin cambio de lógica. Detalle: `AUDITORIA_PUSH_34_68_RO_1.0.29.md`.

## H. Nuevo commit completo

- Fix código SOAT: `71f013f6fd2296e8416bb6b60b88fdd19997699a`  
  Padre: `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`
- Tip rama (docs A–O + fix): `1747a9b9b30337152281b3b6be801c26793859ad`

## I. Rama de despliegue

`fix/soat-otra-perfil-recursion` → `origin/fix/soat-otra-perfil-recursion`

## J. Compatibilidad Android

APK **1.0.29 / vc 101** — sin cambios de contrato; solo elimina 500 en OTRA/nombre libre.

## K. Plan de despliegue

Manual Deploy en Render del **tip** `1747a9b9b30337152281b3b6be801c26793859ad` (incluye el fix) cuando el usuario autorice. Conservar env, Neon, Supabase, Firebase, Cloudflare. Ver `DEPLOY_SOAT_OTRA_PREPARADO_1.0.29.md`.  
**No desplegado en esta sesión.**

## L. Rollback

Redeploy `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`.

## M. Pruebas post-deploy

Checklist en `SMOKE_POST_DEPLOY_SOAT_OTRA_1.0.29.md` (catálogo, OTRA, 400 vigencia, persistencia, IDOR, health).

## N. Riesgos todavía pendientes

SOAT OTRA no verificado aún en Render; cold start Free; resto de E2E previos ya OK.

## O. Veredicto final

**BACKEND LISTO PARA DEPLOY AUTORIZADO.** Corrección mínima sobre tip de producción; tests PASS; push 34/68 documentados como correctos; **sin deploy** hasta tu autorización. No APK nueva. No GitHub Release.
