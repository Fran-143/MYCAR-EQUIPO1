# Deploy definitivo preparado — MyCar 1.0.29

**Estado:** listo para **autorización humana** · **NO desplegado**  
**Fecha:** 2026-11-29

## Commit a desplegar

| Campo | Valor |
|-------|-------|
| Rama | `integracion/hardening-p1-sobre-render-free` |
| Tip (docs+código) | **`795cb05`** (o tip actual de la rama; backend idéntico a `19a5a02`) |
| Hardening código | `19a5a02` / `b9ae5ec` |
| Prod actual | `deploy/render-free` @ **`48c65fa`** |
| Migraciones nuevas en el tip | **Ninguna** (Flyway off en Render) |

`git diff 19a5a02..795cb05 -- backend/src/main` → vacío (solo docs después).

## Cómo desplegar sin sobrescribir `deploy/render-free`

1. En Render Dashboard → servicio `mycar-backend` → Settings.  
2. Anotar SHA desplegado (esperado `48c65fa`) y si Auto-Deploy está ON/OFF.  
3. **Opción recomendada (sin tocar la rama de prod):**  
   - Branch de deploy temporal = `integracion/hardening-p1-sobre-render-free`  
   - Manual Deploy del commit **`795cb05`** (o tip).  
4. **No** force-push. **No** reset de `deploy/render-free`.  
5. Tras smoke OK (opcional): PR/merge **fast-forward o merge commit** de integración → `deploy/render-free` desde GitHub; o dejar Render apuntando a la rama de integración.  
6. No rotar secretos · plan Free · Neon intacto.

### Efecto de cambiar de rama en Render

Render construye el Dockerfile del SHA elegido. La app pasa de `48c65fa` → tip integrado. Variables Dashboard (incl. `MYCAR_*_MODO=supabase`) **permanecen**. Cold start Free posible.

## Rollback

Manual Deploy de **`48c65fa`**. Samsung mantiene APK 1.0.29.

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
| Modos FOTOS/DOCUMENTOS | **Confirmados supabase** (propietario) |
| Buckets esperados en código | `mycar-fotos-privadas`, `mycar-documentos-privados` |
| Existencia + Private en Dashboard Storage | **PENDIENTE humano** |
| Persistencia E2E | **PENDIENTE post-deploy** (cuenta ficticia) |
| IDOR paths / firmadas / borrado | Código + unitarios OK |

## Pruebas esta sesión (Docker Desktop OK)

| Suite | Resultado |
|-------|-----------|
| IDOR + outbox + probar* + fotos (previos) | PASS |
| `RegistroVehiculoServicePostgresTest` + `ConsultaRegistroVehiculoPostgresTest` | **PASS** (PG desechable) |
| `RegistroMantenimientoJdbcDaoTest` + `RegistroMantenimientoConcurrenciaTest` | **PASS** (PG desechable) |
| `MfaAdminIntegrationTest` | **4 PASS / 1 FAIL** (`ea04a12` TOTP→401; no tocamos MFA) |
| `scripts/test_rf02.py` (registro directo) | **FAIL esperado por contrato** — `/api/v1/auth/registro` responde **410** `REGISTRO_REQUIERE_VERIFICACION` (OTP); tests RF02 antiguos. **No es regresión del hardening** (registro no modificado vs `48c65fa`). |
| `MvpDatabaseTest` vía script RF08 | FAIL aserción count 25→52 (suite obsoleta); migraciones reales OK |

Neon producción: **no usada**.

## Smoke post-deploy

Ver `CHECKLIST_POST_DEPLOY_1.0.29.md` (ampliado abajo).

## Veredicto

**GO** para autorizar deploy de `integracion/hardening-p1-sobre-render-free` @ **`795cb05`**.  
**GO ≠ autorización.** Esperar OK explícito del propietario.
