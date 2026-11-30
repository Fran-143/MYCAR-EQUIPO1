# Informe A–M — Pre-deploy backend MyCar 1.0.29

## A. Estado real de Supabase

**No confirmado en runtime** (`https://mycar-backend-1dxi.onrender.com/actuator/env` = **403**). Health **UP**.  
Blueprint `render.yaml` declara `MYCAR_FOTOS_MODO=supabase` y `MYCAR_DOCUMENTOS_MODO=supabase` con buckets privados.  
Props tip: si el env falta → fake + rechazo de subida en hosting.  
**Fotografías no desactivadas.** Instrucciones: `INSTRUCCIONES_SUPABASE_DASHBOARD.md`.

## B. Commit backend candidato

Rama `cierre/desde-1.0.27-hardening` tip **`925b424`** (hardening `ea48fa9` + compat + tests/docs).  
Desplegar la **rama**, no solo un cherry-pick aislado.

## C. Diferencias con Render actual

Render hoy: `origin/deploy/render-free` @ **`48c65fa`**.  
Faltan en prod: outbox/eliminación, gate `/probar*`, rechazo fake fotos, MFA gaps admin (+ alineación keep-alive/notifs de la línea 1.0.27).  
Ramas **divergentes** (commits paralelos). **0 migraciones** nuevas en el diff.

## D. Pruebas ejecutadas

- Pre-deploy Maven: **127 run, 0 fail, 6 skipped** (MFA/registro integración sin JDBC).  
- IDOR unitario: **11 PASS**.  
- Samsung 1.0.29 UI (sesión previa): núcleo operativo.  
- Health Render: UP.

## E. Resultado IDOR

**Aprobado unitario/gates.** HTTP aislado Postgres: pendiente (sin `MYCAR_TEST_JDBC_*`). No invasivo a Neon/Render.

## F. Compatibilidad con 1.0.29

**Sí** — APK y backend tip cohabitan en la misma rama; sesión/UI ya hablan con API actual; post-deploy habilita fixes servidor.

## G. Funcionalidades conservadas

Registro/OTP, sandbox, P14D, Free/Premium, push reales, eliminación definitiva, mantenimientos/alertas/vehículos — **sin desactivar** en el tip.

## H. Migraciones requeridas

**Ninguna** para este hardening. Flyway sigue off en blueprint.

## I. Riesgos de despliegue

1. Divergencia `deploy/render-free` ↔ tip (usar rama de cierre completa).  
2. Supabase no verificado en Dashboard.  
3. Cold start Free / health timeouts (ya mitigado con liveness).  
4. Smoke push/eliminación solo tras deploy.

## J. Plan de rollback

Redeploy `48c65fa` (anotar SHA real pre-deploy). Mantener APK 1.0.29 en Samsung. Detalle en preparación §6.

## K. Pruebas post-despliegue

Checklist §5 de `PREPARACION_DEPLOY_BACKEND_1.0.29.md` — **PENDIENTES** hasta ejecutar.

## L. Acciones con autorización humana

1. Confirmar Supabase en Dashboard.  
2. Autorizar y ejecutar deploy Render.  
3. Autorizar pruebas prod controladas (eliminación vehículo prueba / IDOR HTTP).  
4. Cualquier Release GitHub (ahora: **no**).

## M. Veredicto ¿backend listo para desplegarse?

**SÍ, TÉCNICAMENTE PREPARADO PARA DESPLIEGUE AUTORIZADO**, condicionado a:

1. Confirmación humana de modos Supabase (o aceptación explícita fake+rechazo), y  
2. OK explícito de deploy sobre `cierre/desde-1.0.27-hardening`.

**NO** está desplegado. **NO** es RELEASE VALIDADA.  
No se generó APK nueva · no se tocó v1.0.8 · no se desinstaló MyCar · reglas aprobadas conservadas.
