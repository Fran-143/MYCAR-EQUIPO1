# Deploy definitivo preparado — MyCar 1.0.29

**Estado:** listo para **autorización humana** · **NO desplegado**  
**Fecha:** 2026-11-29

## Commit a desplegar

| Campo | Valor |
|-------|-------|
| Rama | `integracion/hardening-p1-sobre-render-free` |
| Tip a desplegar | **`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`** |
| Hardening código | incluido en ese tip (`19a5a02` / `b9ae5ec` + MFA test fix) |
| Prod / rollback | **`48c65fadc016736d882fb770648510d0f19d11cf`** |
| Migraciones nuevas en el tip | **Ninguna** (Flyway off en Render) |

APK objetivo: MyCar **1.0.29 / versionCode 101** (sin regenerar).

## Cómo desplegar sin sobrescribir `deploy/render-free`

1. En Render Dashboard → servicio `mycar-backend` → Settings.  
2. Anotar SHA desplegado (esperado `48c65fadc016736d882fb770648510d0f19d11cf`) y Auto-Deploy ON/OFF (**preferir off**).  
3. **Sin tocar Git `deploy/render-free`:**  
   - Branch del servicio = `integracion/hardening-p1-sobre-render-free` **o**  
   - Manual Deploy del commit exacto **`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`**.  
4. Alternativa API: `scripts/deploy_commit_render.ps1` + `RENDER_API_KEY` (nunca en chat).  
5. **No** force-push. **No** reset de `deploy/render-free`.  
6. Tras smoke OK (opcional): PR/merge a `deploy/render-free`.  
7. No rotar secretos · plan Free · Neon intacto.  
8. Estado actual del intento autorizado: ver `INFORME_DEPLOY_AUTORIZADO_BLOQUEO_AUTH.md`.

### Efecto de cambiar de rama en Render

Render construye el Dockerfile del SHA elegido. La app pasa de `48c65fa` → tip integrado. Variables Dashboard (incl. `MYCAR_*_MODO=supabase`) **permanecen**. Cold start Free posible.

## Rollback

Manual Deploy de **`48c65fadc016736d882fb770648510d0f19d11cf`**. Samsung mantiene APK 1.0.29.

## Autodeploy

Blueprint no fija `autoDeploy`. Confirmar en Dashboard; preferir **Manual Deploy** para este cierre.

## Compatibilidad

- APK **1.0.29 / 101**: sí  
- APK **1.0.27 / 99**: sí (core)  
- APK **1.0.8**: core OK; Release **intacta**

## Funcionalidades conservadas

Registro vía verificación/OTP (POST directo `/registro` = 410 por diseño), login, vehículos, km, mantenimientos, alertas, notifs/push, fotos/docs, eliminación, Free/Premium/sandbox/P14D, MFA admin, KeepAlive — **sin cambios de reglas** en el tip.

## Supabase

| Ítem | Estado |
|------|--------|
| Modos FOTOS/DOCUMENTOS | **Confirmados supabase** (propietario, Render) |
| Buckets | `mycar-fotos-privadas`, `mycar-documentos-privados` |
| Existencia + Private (Dashboard) | **VERIFICADO** — Public desactivado; fotos 5 MB JPG/PNG; docs 10 MB JPG/PNG/PDF |
| Persistencia / subida / lectura E2E | **PENDIENTE post-deploy** (cuenta ficticia; ≠ comprobación Dashboard) |
| IDOR paths / firmadas / borrado | Código + unitarios OK |

Ver `SUPABASE_BUCKETS_VERIFICADOS_DASHBOARD.md`.

## Pruebas esta sesión (Docker Desktop OK)

| Suite | Resultado |
|-------|-----------|
| IDOR + outbox + probar* + fotos (previos) | PASS |
| `RegistroVehiculoServicePostgresTest` + `ConsultaRegistroVehiculoPostgresTest` | **PASS** (PG desechable) |
| `RegistroMantenimientoJdbcDaoTest` + `RegistroMantenimientoConcurrenciaTest` | **PASS** (PG desechable) |
| `MfaAdminIntegrationTest` | **5/5 PASS** (test alineado a anti-reuso TOTP) |
| Registro HTTP OTP (410) + servicio Free | **PASS** |
| Migraciones MVP conteo actualizado | **PASS** (asserción fija 25 retirada) |

Neon producción: **no usada**.

## Smoke post-deploy

Ver `CHECKLIST_POST_DEPLOY_1.0.29.md` (ampliado abajo).

## Veredicto

**GO** para autorizar deploy de `integracion/hardening-p1-sobre-render-free` @ **`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`**.  
Buckets privados **verificados** en Dashboard; E2E persistencia **pendiente post-deploy**.  
**GO ≠ autorización.** Esperar OK explícito del propietario. **No desplegado.**
