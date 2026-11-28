# Auditoría general integral — MyCar (cierre pre-release)

**Fecha de auditoría:** 2026-11-28  
**Auditor:** Cursor Agent (análisis estático + pruebas seguras + sondas no invasivas)  
**Modo:** SOLO DIAGNÓSTICO — sin correcciones, sin migraciones, sin nueva APK, sin publicar Releases.  
**Restricción de infra:** mantener plan Free (Render/Neon/CF).

---

## A. Resumen ejecutivo

MyCar tiene un núcleo funcional amplio (cuenta, vehículos, km, mantenimientos, alertas, notificaciones, push, planes sandbox, TIVE/soporte, admin) y una APK `1.0.8` firmada cuyo SHA-256 coincide con el declarado. El backend en Render responde `UP` y el Worker Cloudflare está activo.

**No se puede declarar el proyecto “terminado y apto” solo porque compila.** En esta auditoría:

1. La **GitHub Release `v1.0.8` ya está publicada** (`draft=false`, 2 assets), no es solo borrador.
2. El árbol de trabajo actual es **`1.0.27` / versionCode 99**, divergente de la APK de release `1.0.8` / 79.
3. El backend `deploy/render-free` está **adelantado** respecto al commit de la APK 1.0.8 → riesgo de desalineación cliente/servidor.
4. Existe **doble numeración RF** (Excel maestro vs alias en código/docs recientes).
5. No se ejecutó el recorrido E2E físico en Samsung en esta intervención (marcado PENDIENTE).
6. No se confirmaron P0 de acceso cruzado con prueba IDOR controlada; sí hay **P1** de gobernanza, abuso autenticado, privacidad/sandbox y disponibilidad Free.

**Veredicto:** **NO APTA PARA PUBLICACIÓN** como baseline de “primera distribución pública verificada y cerrada”.  
(La Release GitHub ya existe; eso no equivale a aptitud verificada.)

---

## B. Versión y commits auditados

| Artefacto | Valor verificado |
|-----------|------------------|
| APK release auditada | `dist/release/MyCar-v1.0.8-release.apk` |
| SHA-256 | `7FB77A98DC1534A1E32517B045CED6102405ABF6BFE7CCC865E5407A9FCB92C5` (**coincide** con el declarado) |
| aapt package | `com.mycar.app` / versionCode **79** / versionName **1.0.8** |
| Firma | `CN=MyCar Release, OU=MyCar, O=MyCar, L=Lima, ST=Lima, C=PE` |
| Cert SHA-256 | `b71e6b47bfd91d741433287d5750ca75d2f5909317ceaf6d88b9717b574345fd` |
| Tag remoto | `refs/tags/v1.0.8` → `1a798a0` |
| Branch `release/v1.0.8` | `1a798a0` |
| `origin/main` | `b17a6c2` (merge release/v1.0.8 + planes Render) |
| Working tree (audit code) | branch `feat/tive-soporte-vin` @ `d6a8ab8` → **versionName 1.0.27 / versionCode 99** |
| Backend prod deploy | `origin/deploy/render-free` @ `48c65fa` (post-1.0.8: notifs/KM/keepalive) |
| GitHub Release API | `tag=v1.0.8 draft=False` assets: APK + `MyCar-v1.0.8-release.sha256.txt` |
| Backend URL | `https://mycar-backend-1dxi.onrender.com` health **UP** |
| Worker | `mycar-alertas-cron` crons `10 5 * * *`, `0 10 * * *`, `*/8 * * * *`, EVAL_MODO=COMPLETO |

**Conclusión de alineación:** APK 1.0.8 ≠ código local actual ≠ tip completo del backend desplegado. Cualquier “release final” debe fijar un trío APK↔commit Android↔commit backend.

---

## C. Arquitectura verificada

```
Android (Compose) ──HTTPS──► Render Free (Spring Boot)
                                │
                    ┌───────────┼───────────┐
                    ▼           ▼           ▼
                  Neon PG    Supabase    FCM (Firebase)
                    ▲
                    │
         Cloudflare Worker (cron eval/push/keepalive)
                    │
                  Brevo (correo verificación)
```

- Auth: JWT/sesión; admin con `ROLE_ADMIN` + MFA.
- Internos: `/api/v1/interno/**` con `X-MyCar-Cron-Secret` (denyAll por defecto).
- Push: outbox + worker in-process + cron 05:00 Lima + keepalive */8.
- Planes: sandbox académico (`activacion-inmediata` default false en render).

---

## D. Inventario de funcionalidades (alto nivel)

| Dominio | Estado observado en código | Evidencia de verificación en esta auditoría |
|---------|----------------------------|-----------------------------------------------|
| Auth / cuenta / OTP / recovery | Implementado | Tests unitarios parciales; sondas 403/401 |
| Vehículos / km / principal / cupos | Implementado | Tests parciales; sin E2E Samsung aquí |
| Mantenimientos / historial / export | Implementado | Tests parciales |
| Alertas RF22–24 + sync | Implementado | Elegibilidad push tests; E2E pendiente |
| Notificaciones internas | Implementado (+ dedupe KM en tip actual) | Unitario parcial; UI fecha en tip post-1.0.8 |
| Recordatorios KM | Implementado (alias “RF43” en código) | Domain tests; Excel oficial lo llama RF44 |
| Push FCM | Implementado | Histórico Samsung citado en docs; no re-probado aquí |
| Planes Free/Premium/prueba | Sandbox implementado | Seguridad admin ROLE_ADMIN; sin prueba IDOR live |
| SOAT / TIVE / Licencia / Soporte VIN | Implementado | Validadores TIVE OK; E2E pendiente |
| Admin usuarios/suscripciones/MFA | Implementado | Hub 403 sin auth; bootstrap deshabilitado |
| Eliminación definitiva vehículo | Implementado (`EliminacionVehiculo*`, V53/V54) | Sin prueba destructiva en prod (correcto) |
| Inicio RF50 | Implementado | `ReglasResumenInicioTest` PASS |

---

## E. Matriz RF

Ver detalle completo en [`MATRIZ_RF_MYCAR_RELEASE.md`](./MATRIZ_RF_MYCAR_RELEASE.md).

**Fuente maestra:** `docs/requisitos/MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx` → 63 RF vigentes (RF01–RF66 con RF26/RF49/RF57 absorbidos).

**Advertencia crítica:** en código/docs recientes “RF62” = eliminación vehículo y “RF43” = recordatorios KM; en el Excel maestro RF62 = catálogo tipos mantenimiento, RF43 = actualizar imagen, RF44 = recordatorios KM, RF65 = eliminar vehículo (post-MVP).

---

## F–I. Conteos de estado RF (oficiales 63)

Calculados desde la matriz (no inventados):

| Clasificación | Cantidad |
|---------------|----------|
| COMPLETO Y VERIFICADO | **2** |
| IMPLEMENTADO SIN VALIDACIÓN COMPLETA | **48** |
| PARCIAL | **12** |
| PENDIENTE | **1** |
| BLOQUEADO (códigos RF) | **0** |
| NO APLICA (absorbidos) | RF26, RF49, RF57 |
| **Suma vigentes clasificados** | **63** |

Fuente del conteo: columna Estado de `MATRIZ_RF_MYCAR_RELEASE.md` (criterio CV estricto).

---

## J. Seguridad Android (release 1.0.8)

| Control | Resultado |
|---------|-----------|
| applicationId | `com.mycar.app` OK |
| version | 1.0.8 / 79 OK |
| Cleartext | `usesCleartextTraffic=false` + NSC sin cleartext OK |
| API release | Render HTTPS (gradle tip actual; APK 1.0.8 coherente con Render según docs) |
| Permisos | INTERNET, POST_NOTIFICATIONS, CAMERA (+ FCM/WakeLock) |
| MainActivity exported | true (launcher) — esperado |
| FileProvider | exported=false |
| FMS | exported=false |
| allowBackup | **true** → riesgo residual de backup de datos de app (P2) |
| Política | académica v1.0 embebida |
| Keystore | fuera del repo (`LOCALAPPDATA/MyCar/release-signing`) — OK que no esté versionado |

## K–O. Seguridad backend / datos / admin

| Control | Evidencia |
|---------|-----------|
| `/api/v1/local-test/**` | GET → **403** (deshabilitado en render) |
| `/api/v1/admin/hub` | **403** sin sesión |
| `/api/v1/interno/...` sin secreto | **401** |
| `/api/v1/ops/admin-bootstrap` | Endpoint **existe** (permitAll a nivel filter) pero responde **403 MFA_PROHIBIDO** con `bootstrap-enabled=false` |
| `/dispositivos-push/probar*` | Requiere auth; **cualquier usuario autenticado** puede disparar push de prueba (abuso P1) |
| SQL | Predominio JDBC parametrizado en DAOs revisados |
| Sandbox planes | Aprobación admin; `activacion-inmediata` default **false** en render |
| Fotos default | `mycar.fotos.modo` cae a **`fake`** si faltan env vars (P1 si prod no las tiene) |
| JWT secret | via env; no impreso |

Detalle en [`MATRIZ_SEGURIDAD_MYCAR_RELEASE.md`](./MATRIZ_SEGURIDAD_MYCAR_RELEASE.md).

## P. Suscripciones y pagos simulados

- No hay cobro bancario real (académico / sandbox).
- Política 1.0 menciona sandbox.
- Riesgo: usuario puede creer que Premium es comercial; UI de simulación debe permanecer inequívoca (verificar en Samsung — PENDIENTE).
- Activación inmediata desactivada por defecto: OK.

## Q–T. Alertas / notificaciones / FCM / Cloudflare

- Evaluación + despacho vía Worker; keep-alive */8 + endpoint `/api/v1/interno/sistema/keepalive` en tip backend.
- Outbox + reintentos + ventana 05:00–21:59 Lima.
- **Limitación Free:** no se puede garantizar 100% entrega push ni ausencia de cold start.
- “FCM accepted ≠ recibido en dispositivo” — sin re-prueba Samsung en esta auditoría.

## U. Render

- Health UP (liveness/readiness; DB indicator off por diseño Free).
- Free: 1 instancia, sueño 15 min mitigado por keepalive, 750 h/mes.
- Capacidad: apta para pocas personas concurrentes; no para carga masiva.

## V. Privacidad y retención

- Política **1.0 académica** vigente en app.
- Borrador **1.1 RF62** en `docs/propuestas/` — **no activar** sin aprobación humana.
- Eliminación vehículo: purga operativa + auditoría con `placa_snapshot`; archivos Supabase best-effort (fallos logueados).
- No hay certificación Ley 29733.

## W. Calidad / rendimiento

- Debounce sync alertas 25s (tip).
- Pool Hikari 8 / Tomcat 50 en tip render.
- Warnings Compose/Kotlin en compile debug (no bloqueantes).
- `/error` → 500 en sonda (P3).

## X. Pruebas automatizadas ejecutadas (esta auditoría)

**Backend (2026-11-28, local Maven):** 30 tests, 0 failures  
`CronSecretAuthenticatorTest`, `ValidadorFotoPersonalizadaTest`, `TotpServiceTest`, `DetalleNotificacionAssemblerTest`, `RecordatorioPushElegibilidadTest`, `FrecuenciaRecordatorioKmTest`, `ValidadorTiveTest`.

**Android:** `testDebugUnitTest` subset `ReglasResumenInicioTest` + `LocalPrivacyPolicyTest` — BUILD SUCCESS.

**Inventario existente:** ~115 `*Test.java` backend, ~45 unitarios Kotlin, ~10 androidTest. **Cobertura completa no medida.**

## Y. Pruebas manuales

Matriz E2E 30 pasos: **NO EJECUTADA** en esta intervención (sin autorización de datos/Samsung flujo completo). Marcada PENDIENTE.

## Z. GitHub y distribución

- Tag + branch release + Release publicada con APK y SHA.
- No se modificó ni republicó Release en esta auditoría.
- Working tree contiene muchos cambios post-1.0.8 no empaquetados en esa APK.

---

## AA–AD. Hallazgos (resumen)

| Prioridad | Cantidad |
|-----------|----------|
| P0 | **0** confirmados |
| P1 | **9** |
| P2 | **14** |
| P3 | **9** |

### P0 — bloqueantes confirmados
Ninguno con evidencia de explotación en esta auditoría.

### P1 — altos (selección)
1. **H-P1-01** Desalineación APK 1.0.8 ↔ backend deploy ↔ tip local 1.0.27.  
2. **H-P1-02** Doble numeración RF (Excel vs código) — riesgo de cierre incorrecto.  
3. **H-P1-03** Endpoints `probar` / `probar-km` abusables por cualquier sesión válida.  
4. **H-P1-04** Default `fotos.modo=fake` si faltan variables — pérdida/efímero de evidencias.  
5. **H-P1-05** Recorrido E2E Samsung + IDOR cross-user no ejecutados (validación indispensable pendiente).  
6. **H-P1-06** Push/notificaciones no garantizados en Free (cold start / cuota horas).  
7. **H-P1-07** Sandbox Premium + prueba gratuita **habilitados en perfil render** — confusión/abuso académico en hosting público.  
8. **H-P1-08** Eliminación definitiva (Excel RF65 / código “RF62”) sin E2E de purga; **0 tests** RF62/Planes.  
9. **H-P1-09** Orden de purga outbox en eliminación: junction borrado antes de OMITIR → posible **push fantasma** post-eliminación (código; no explotado en prod).

Fuentes de profundidad: [RF62/planes/push](3c8307ea-10a5-4aea-ba4a-aebbfd09e9de), [Android release](990d55ac-e64c-4e27-91ee-1855e95c69b3), [API/auth](dd35e153-59c9-43bb-80ba-a1664a4f950e), [catálogo RF](c7449b2b-1a63-4d32-a69f-dfade29ac290).

### P2 / P3
Ver matriz de seguridad y plan de cierre (allowBackup, FCM prefs en claro, MFA step-up incompleto, `/error` 500, bootstrap reachable-but-disabled, ofuscación limitada a androidx, etc.).

---

## AE. Riesgos residuales aceptables solo con decisión humana

- Plan Free de hosting.
- Política académica (no empresa).
- Sandbox sin cobro real.
- Health sin chequeo DB profundo.

## AF. Pendientes de aprobación humana

- Activar o no política 1.1.  
- Congelar baseline APK↔backend.  
- Restringir o eliminar `probar*` en producción.  
- Confirmar env Supabase real en Render.  
- Autorizar campaña E2E con cuentas ficticias en Samsung.  
- Decidir si la Release GitHub ya publicada debe marcarse pre-release/retirarse hasta cierre.

## AG. Plan de cierre

Ver [`PLAN_CIERRE_MYCAR.md`](./PLAN_CIERRE_MYCAR.md).

## AH. Veredicto final

### **NO APTA PARA PUBLICACIÓN**

(como producto verificado listo para “primera distribución pública cerrada”)

Motivos principales: validaciones E2E indispensables pendientes, desalineación de artefactos, riesgos P1 abiertos, gobernanza RF inconsistente, y limitaciones estructurales Free no mitigadas al 100%.

**No inventar que “ya está lista”.** La Release GitHub existente debe tratarse como distribución **no auditada como cierre** hasta completar el plan.
