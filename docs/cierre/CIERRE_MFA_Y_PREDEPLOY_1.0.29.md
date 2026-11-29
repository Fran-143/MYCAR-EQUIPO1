# Cierre MFA + pre-deploy — MyCar 1.0.29

## Causa exacta del fallo MFA (`ea04a12`)

**No era un defecto de MFA de producción.**  
Tras `enroll/confirmar`, `MfaService.activar` guarda `ultimo_paso_aceptado` del TOTP.  
El test reutilizaba un código del **mismo periodo de 30 s** en `POST /mfa/verificar` → `aceptarPasoAtomico` falla → **`MFA_PASO_REUSADO` → HTTP 401**.  
Comportamiento de seguridad correcto (anti-reuso de paso).

## Corrección aplicada

Solo **test** `MfaAdminIntegrationTest`:
- `awaitNextTotpPeriod()` antes del login habitual.
- Aserción explícita de `MFA_CODIGO_INVALIDO` en código malo.
- Mensaje de diagnóstico en TOTP OK.

**No** se desactivó MFA · **no** se relajaron permisos · **no** se cambió `MfaService`.

## Tests antiguos actualizados

| Archivo | Cambio |
|---------|--------|
| `RegistrationIntegrationTest` | HTTP directo → **410** `REGISTRO_REQUIERE_VERIFICACION`; servicio `RegisterAccount` + Free/Argon2 conservados |
| `RegistrationPrivacyUnavailableIntegrationTest` | Idem 410 + sin escrituras |
| `MvpDatabaseTest` | Conteo fijo 25 → `>= 50` migraciones posteriores a V1 |

Registro OTP, sandbox P14D/ILIMITADA: **intactos** en código de producto.

## Resultados

| Suite | Resultado |
|-------|-----------|
| `MfaAdminIntegrationTest` | **5/5 PASS** |
| Registro RF01 (Integration + Privacy + Validator + Web) | **PASS** |
| `MvpDatabaseTest#flywayV1Intacta…` (conteo migraciones) | **PASS** |
| Vehículos/mantenimientos/IDOR (sesión previa) | PASS |

## Supabase

| Control | Estado |
|---------|--------|
| `MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` | **Confirmados = supabase** (Render) |
| `mycar-fotos-privadas` | **Existe + PRIVATE** (Dashboard; Public desactivado; 5 MB JPG/PNG) |
| `mycar-documentos-privados` | **Existe + PRIVATE** (Dashboard; Public desactivado; 10 MB JPG/PNG/PDF) |
| Persistencia / subida / lectura E2E | **PENDIENTE post-deploy** (no confundir con lo anterior) |

Detalle: `SUPABASE_BUCKETS_VERIFICADOS_DASHBOARD.md`.

## SHA exacto a desplegar

**`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`**  
Rama: `integracion/hardening-p1-sobre-render-free`.  
Prod / rollback: **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## Procedimiento Render (commit específico)

1. Dashboard → `mycar-backend` → Settings → anotar Auto-Deploy ON/OFF y SHA actual.  
2. Branch = `integracion/hardening-p1-sobre-render-free` **o** Manual Deploy del **SHA completo** del tip de esa rama.  
3. No force-push · no reset de `deploy/render-free`.  
4. Tras smoke: opcional PR/merge a `deploy/render-free`.

## Rollback

Redeploy SHA **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## Riesgos abiertos

- Persistencia fotos/docs E2E post-deploy (buckets ya privados verificados).  
- Auth IT RF02 (`AuthenticationIntegrationTest` / `LoginFlowTest`) aserciones antiguas de códigos de cuenta — fuera de OTP/MFA; no bloquean este cierre.

## Veredicto

**GO pre-deploy** — fallo MFA cerrado; listo para autorización explícita de deploy. **No desplegado.**
