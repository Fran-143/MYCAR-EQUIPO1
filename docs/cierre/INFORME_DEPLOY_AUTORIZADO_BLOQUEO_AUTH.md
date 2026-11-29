# Informe — Deploy autorizado 1.0.29 (bloqueo de autenticación Render)

**Fecha:** 2026-11-29  
**Autorización humana:** sí (commit exacto + rollback + límites)  
**Despliegue ejecutado:** **NO**

## Pre-checks completados

| Control | Resultado |
|---------|-----------|
| Commit autorizado existe | `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682` |
| Contiene hardening backend vs `48c65fa` | **Sí** (12 archivos `backend/src/main`; outbox, probar*, fotos fake, MFA) |
| Incluye fix test MFA `d7fb9b9` | **Sí** (ancestro) |
| Migraciones nuevas vs prod | **Ninguna** |
| Rama remota contiene el commit | `origin/integracion/hardening-p1-sobre-render-free` |
| Health **antes** | UP (`/actuator/health` + liveness) |
| Force-push / secretos / Free / Neon | **No tocados** |
| `deploy/render-free` | **No modificado** (sigue en `48c65fa`) |

## Bloqueo concreto

No hay `RENDER_API_KEY` en el entorno del agente.  
El Dashboard Render en el navegador de Cursor pide **login** (sin sesión).  
Sin eso **no es posible** disparar Manual Deploy ni leer el SHA/Auto-Deploy reales del servicio.

**No** se improvisó deploy vía force-push a `deploy/render-free` (prohibido).

## Cómo completar el deploy (elige UNA)

### A) API (recomendado para el agente)

1. En tu máquina (PowerShell), define la clave **sin pegarla en el chat**:  
   `$env:RENDER_API_KEY = "<desde Render Account → API Keys>"`  
2. Anota el Service ID del servicio `mycar-backend` (Dashboard → Settings → URL `.../services/srv-...`).  
3. Indica al agente: *continua deploy con ServiceId srv-…* (la key ya en env).  
4. El agente ejecutará `scripts/deploy_commit_render.ps1 -ServiceId srv-… -CommitId 7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`.

### B) Dashboard manual (tú)

1. https://dashboard.render.com → `mycar-backend`.  
2. **Settings → Build & Deploy:**  
   - Branch = `integracion/hardening-p1-sobre-render-free` (no borrar `deploy/render-free` en Git).  
   - Auto-Deploy: preferir **No** / off para este cierre.  
3. **Manual Deploy → Deploy a specific commit** (o equivalente) →  
   `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`.  
4. Esperar Live. Avisa al agente para smoke + informe.

### C) Sesión Dashboard en Cursor Browser

Inicia sesión en la pestaña Render del agente y responde *continuar deploy*.

## Rollback autorizado (si falla tras deploy)

Redeploy **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## Post-deploy (cuando LIVE)

Checklist: `CHECKLIST_POST_DEPLOY_1.0.29.md`  
Persistencia Supabase E2E: **PENDIENTE** hasta prueba con cuenta ficticia.  
**No** declarar RELEASE VALIDADA aún.

## Conservado

APK 1.0.29/101 · OTP · sandbox · P14D · Free/Premium · buckets PRIVATE · Release 1.0.8.
