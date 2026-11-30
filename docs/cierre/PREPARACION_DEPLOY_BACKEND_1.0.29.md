# Preparación final — deploy backend compatible con MyCar 1.0.29

**Estado:** TÉCNICAMENTE PREPARADO — **NO DESPLEGADO**  
**Fecha:** 2026-11-29  
**Rama candidata:** `cierre/desde-1.0.27-hardening`  
**Tip documentado:** `925b424` (actualizar al tip al momento del OK humano)

---

## 1. Supabase — estado real

| Fuente | Qué dice | Confirmado en vivo |
|--------|----------|--------------------|
| `render.yaml` (blueprint) | `MYCAR_FOTOS_MODO=supabase`, `MYCAR_DOCUMENTOS_MODO=supabase`, buckets `mycar-fotos-privadas` / `mycar-documentos-privados` | Intención de diseño |
| `application-render.properties` | Si env ausente → **fake**; `rechazar-fake-en-hosting=true` | Código tip |
| API `actuator/env` | **403** | No se leyeron secretos ni modos |
| Health | **UP** | Sí |

**Veredicto Supabase:** **NO CONFIRMADO en runtime.** El blueprint apunta a supabase; hay que verificar el Dashboard.

### Instrucciones exactas (responsable humano — sin pegar secretos)

1. Abrir [Render Dashboard](https://dashboard.render.com) → servicio `mycar-backend` (`https://mycar-backend-1dxi.onrender.com/`).  
2. Environment → buscar (solo mirar valores, no exportar):  
   - `MYCAR_FOTOS_MODO` → debe ser `supabase`  
   - `MYCAR_DOCUMENTOS_MODO` → debe ser `supabase`  
   - `MYCAR_FOTOS_SUPABASE_BUCKET` → `mycar-fotos-privadas` (o el bucket privado real)  
   - `MYCAR_DOCUMENTOS_SUPABASE_BUCKET` → `mycar-documentos-privados`  
   - URL/SECRET presentes (sync:false) — **no copiar al chat**  
3. En Supabase: buckets **privados** (no public).  
4. Probar en Samsung (post-deploy o ahora si ya es supabase): subir foto de vehículo de prueba → debe persistir tras reinicio app.  
5. Si está en `fake`: la app **no** debe fingir éxito (tip rechaza upload en hosting); fotos siguen en UI; configurar supabase **con OK** sin desactivar la función.

**Corrección preparada (sin aplicar):** mantener `rechazar-fake-en-hosting=true`; fijar Dashboard a `supabase` + secretos existentes del blueprint. No hace falta nueva APK.

---

## 2. Commit backend candidato

| Concepto | Valor |
|----------|-------|
| Rama | `cierre/desde-1.0.27-hardening` |
| Tip | `925b424` (o tip actual de la rama al autorizar) |
| Hardening P1 | `ea48fa9` |
| Compat Planes/notifs | `19be797` + partes backend de `0a21625` |
| Base funcional 1.0.27 | `d6a8ab8` |
| Render **actual** | `origin/deploy/render-free` @ **`48c65fa`** |

### Correcciones de seguridad incluidas (vs tip 1.0.27 / vs prod)

| Corrección | Commit clave | En Render `48c65fa` |
|------------|--------------|---------------------|
| Outbox OMITIR al eliminar | `ea48fa9` | **No** |
| Gate `/probar*` ADMIN+flag | `ea48fa9` | **No** |
| Fake fotos rechazo hosting | `ea48fa9` | **No** |
| MFA admin suscripciones/VIN | `ea48fa9` | **No** |
| Keep-alive / notifs / push tip 1.0.27 | `d6a8ab8` y ancestros paralelos | Parcial (rama divergente con cherry-picks) |

**Nota de divergencia:** `deploy/render-free` y esta rama **divergieron** (mismos fixes en commits distintos, p. ej. keep-alive `48c65fa`/`9a30e64` vs `d6a8ab8`). El deploy autorizado debe usar **esta rama** completa, no un cherry-pick aislado, para no mezclar mitades.

### Migraciones Flyway nuevas en el diff tip vs `48c65fa`

**Ninguna** (`SPRING_FLYWAY_ENABLED=false` en blueprint). Sin migraciones nuevas en este hardening.

### Conservación de reglas (código tip)

Sandbox enabled · P14D max 1 · registro/OTP permitAll · push reales · eliminación definitiva · Free/Premium · activacion-inmediata default false.

---

## 3. Pruebas pre-deploy ejecutadas (esta sesión)

| Suite | Resultado |
|-------|-----------|
| IDOR unitario `IdorCruzadoUsuariosTest` | **11 PASS** |
| Outbox / probar* / push / mantenimiento / vehículos / talleres / notifs / recordatorios / fake docs | Incluidos en corrida **127 run, 0 fail, 6 skipped** |
| Skipped | `MfaAdminIntegrationTest` (5) + `RegistrationPrivacyUnavailableIntegrationTest` (1) — requieren JDBC/props de integración, no defectos |
| IDOR HTTP Postgres desechable | **No ejecutado** — dependencia: `MYCAR_TEST_JDBC_URL` + user/pass + signing key locales |
| Pruebas destructivas Neon | **No** |

---

## 4. Procedimiento de despliegue (SOLO CON AUTORIZACIÓN)

Mantener plan **Free**. No rotar secretos.

1. Anotar SHA actual desplegado: `48c65fa` (verificar en Render “manual deploy” / events).  
2. Confirmar Dashboard fotos/docs (§1).  
3. Confirmar `MYCAR_FCM_PROBAR_HABILITADO` ausente o `false`.  
4. En Render: apuntar el servicio al repo branch **`cierre/desde-1.0.27-hardening`** @ tip autorizado **o** merge/FF controlado hacia `deploy/render-free` **solo tras OK** (preferible: deploy directo desde la rama de cierre para trazabilidad).  
5. Manual Deploy → esperar healthy (`/actuator/health/liveness` + health UP).  
6. No tocar Neon datos; no habilitar Flyway.  
7. Ejecutar smoke §5.  
8. Si falla: rollback §6.

### Variables requeridas (ya en blueprint; solo verificar)

Datasource Neon · JWT · Brevo · FCM SA · Cron secret · MFA keys · Documentos/Fotos supabase URL+secret+buckets · Taller admin secret.

Nuevas del tip (opcionales, con default seguro):

- `MYCAR_FCM_PROBAR_HABILITADO` → default false  
- `MYCAR_FOTOS_RECHAZAR_FAKE` → default true en render props  

---

## 5. Smoke post-deploy (PENDIENTE hasta ejecutar)

Checklist Samsung + API (cuenta/vehículo **de prueba**):

1. Health UP / liveness OK  
2. Login sesión existente 1.0.29  
3. Registro + OTP (cuenta ficticia nueva)  
4. Listado vehículos / km / mantenimiento  
5. Alertas + bandeja notifs  
6. Push FCM (ventana 05–21:59 Lima)  
7. Subida foto (persistencia si supabase)  
8. Solicitud Premium sandbox + aprobación admin + MFA  
9. Eliminar **vehículo de prueba** → outbox OMITIDO / sin push fantasma  
10. IDOR rápido: token B no lee vehículo A (si se autoriza prueba controlada)  
11. Sandbox / P14D / Crear cuenta siguen visibles  

---

## 6. Rollback

1. Redeploy commit **`48c65fa`** (o el SHA anotado pre-deploy) en Render.  
2. Verificar health UP.  
3. Samsung: **mantener** 1.0.29 instalada (no downgrade forzado).  
4. Worker CF: no tocar salvo que el deploy lo hubiera cambiado.

---

## 7. Compatibilidad APK

| APK | Esperado tras deploy tip |
|-----|---------------------------|
| **1.0.29 / 101** | Compatible (misma rama) |
| **1.0.27 / 99** | Compatible en flujos core; sin companions `marcarTodas` locales |
| **1.0.8 / 79** | Core auth/vehículos probablemente OK; divergencia funcional mayor — no es target de este cierre |

---

## 8. Acciones que requieren autorización humana

1. Lectura/confirmación Dashboard Supabase (y opcionalmente fijar `supabase` si estuviera fake).  
2. **Despliegue** Render a tip `cierre/desde-1.0.27-hardening`.  
3. Prueba IDOR HTTP / eliminación de vehículo de prueba en prod.  
4. Publicar cualquier GitHub Release (prohibido ahora; v1.0.8 intacta).  
5. Cambiar secretos o planes de hosting.
