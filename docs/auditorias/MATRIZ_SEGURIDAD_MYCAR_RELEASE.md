# Matriz de seguridad — MyCar (auditoría 2026-11-28)

Referencias de verificación (no certificación): **OWASP MASVS** (Android) y **OWASP ASVS** (backend).  
**No se declara cumplimiento OWASP certificado.**

---

## 1. Controles Android (MASVS-oriented)

| ID | Control | Riesgo | Implementación | Evidencia | Resultado | Sev | Recomendación | Pendiente |
|----|---------|--------|----------------|-----------|-----------|-----|---------------|-----------|
| A-01 | applicationId / versiones release | Confusión de artefactos | APK 1.0.8/79; tip 1.0.27/99 | aapt badging; gradle | **FAIL gobernanza** | P1 | Congelar trío APK↔git↔backend | Sí |
| A-02 | Firma release | Suplantación | Keystore local no versionado | apksigner verify OK | PASS | — | Rotación documentada | No |
| A-03 | Cleartext deshabilitado | MITM | NSC + manifest false | network_security_config.xml | PASS | — | — | No |
| A-04 | API HTTPS prod | Interceptación | Render URL en release | build.gradle.kts tip | PASS (tip) | — | Verificar smali/strings APK 1.0.8 en Samsung | Parcial |
| A-05 | Componentes exported | Ataque intent | MainActivity launcher; FMS/FileProvider false | AndroidManifest.xml | PASS | — | — | No |
| A-06 | FileProvider | Filtrado URI | exported=false + paths | manifest | PASS | — | Revisar file_paths | Bajo |
| A-07 | Backup automático | Exfiltración local | `allowBackup=true` | manifest L34 | **FAIL/riesgo** | P2 | `allowBackup=false` o exclusiones fuertes | Sí |
| A-08 | Almacenamiento credenciales | Robo tokens | KeystoreCredentialStore | código presente | PASS parcial | P2 | Auditar qué se cifra exactamente | Sí |
| A-09 | Logs sensibles | Fuga | no barrido exhaustivo Log.d | parcial | **Riesgo** | P2 | Grep CI de tokens/OTP | Sí |
| A-10 | Política privacidad | Consentimiento | v1.0 académica raw | LocalPrivacyPolicyTest PASS | PASS académico | P2 | No activar 1.1 sin OK | Humano |
| A-11 | Permisos mínimos | Sobrepermisos | INTERNET, NOTIF, CAMERA | aapt | PASS razonable | P3 | Justificar CAMERA en store listing | No |

---

## 2. Autenticación / autorización (ASVS-oriented)

| ID | Control | Riesgo | Implementación | Evidencia | Resultado | Sev | Recomendación |
|----|---------|--------|----------------|-----------|-----------|-----|---------------|
| B-01 | Rutas admin ROLE_ADMIN | Escalada | LoginSecurityConfiguration | GET /admin/hub → 403 | PASS sonda | — | IDOR admin con 2 cuentas ficticias |
| B-02 | Internos cron secret | Ejecución no auth | CronInternoSecurity + filter | POST interno → 401 | PASS | — | Rotar secreto si expuesto en logs CF |
| B-03 | local-test desactivado | Fixtures públicos | render `local-test.enabled=false` | GET local-test → 403 | PASS | — | Guardrail CI |
| B-04 | admin-bootstrap | Alta admin | Controller + bootstrap-enabled=false | POST → 403 MFA_PROHIBIDO | PASS funcional | P2 | denyAll total del path en prod |
| B-05 | OTP no en JSON prod | Fuga OTP | recuperacion.desarrollo=false | properties render | PASS config | — | Confirmar Brevo sin eco |
| B-06 | Propiedad vehículo | IDOR | verificarVehiculo* en servicios | revisión código | **Riesgo no explotado** | P1 | Suite IDOR A≠B obligatoria |
| B-07 | Documentos/fotos firmados | Lectura ajena | Supabase + auth | no prueba cruzada | **Pendiente** | P1 | Prueba con 2 usuarios ficticios |
| B-08 | MFA admin | Bypass admin | TotpServiceTest PASS | unitario | PASS parcial | — | E2E MFA Samsung |

---

## 3. API / abuso

| ID | Control | Evidencia | Resultado | Sev | Recomendación |
|----|---------|-----------|-----------|-----|---------------|
| C-01 | Push probar / probar-km autenticados | PushSecurityConfiguration permite POST con sesión | **Riesgo abuso** | P1 | Restringir a local-test o ROLE_ADMIN / rate-limit |
| C-02 | Rate limiting global | No evidenciado | **Riesgo** | P2 | Rate limit login/OTP/registro |
| C-03 | Validación entradas | Validadores TIVE/foto PASS | PASS parcial | — | Ampliar fuzz seguro |
| C-04 | SQL injection | JDBC `?` predominante | PASS parcial | P2 | Prohibir concatenación en CI |
| C-05 | `/error` 500 | Sonda GET /error → 500 | FAIL menor | P3 | Página error segura |
| C-06 | Enumeración usuarios | no evaluado en vivo | Pendiente | P2 | Respuestas homogéneas login/recovery |

---

## 4. Planes sandbox

| ID | Control | Evidencia | Resultado | Sev |
|----|---------|-----------|-----------|-----|
| P-01 | Auto-activación | `activacion-inmediata` default false | PASS config | — |
| P-02 | Aprobar solo admin | AdminSuscripcionesController + ROLE_ADMIN | PASS código | P1 verificar IDOR |
| P-03 | Usuario no aprueba propia solicitud | flujo service | PASS probable | P1 prueba |
| P-04 | Etiquetado simulación | Política 1.0 lo menciona | Parcial UI | P1 |

---

## 5. Datos / Neon / Supabase / terceros

| ID | Control | Evidencia | Resultado | Sev |
|----|---------|-----------|-----------|-----|
| D-01 | Credenciales no en git | .env.example only; no keystore tracked | PASS | — |
| D-02 | Unicidad placa/VIN vigente | V53 índices parciales | PASS diseño | — |
| D-03 | Purga RF65/“RF62” | EliminacionVehiculoDao | PASS código | P1 E2E |
| D-04 | Fotos modo fake default | application-render.properties | **Riesgo** | P1 |
| D-05 | Health sin DB | db.enabled=false | By design Free | P2 (ocultar fallos DB) |
| D-06 | FCM / Brevo / CF secrets | env/wrangler secrets | No impresos | — |
| D-07 | Historial secretos git | no dump de contenido | Riesgo residual histórico | P2 |

---

## 6. Disponibilidad / push

| ID | Control | Evidencia | Resultado | Sev | Recomendación |
|----|---------|-----------|-----------|-----|---------------|
| I-01 | Keepalive Worker | `/` worker muestra */8 + keepalive path | PASS tip | P1 residual Free | Validar logs CF |
| I-02 | Outbox reintentos | OutboxPushWorker + marcar ERROR | PASS código | — | — |
| I-03 | No push alertas no vigentes | sigueVigenteParaEnvio | PASS código | P2 prueba | Caso post-eliminación |
| I-04 | Ventana Lima | VentanaPushLima 05–22 | PASS | — | — |
| I-05 | Purga outbox post-eliminación | DELETE junction antes de OMITIR outbox | **FAIL diseño** | P1 | Reordenar purga; junction vacío ≠ vigente |
| I-06 | Sandbox/prueba en render | `sandbox.enabled=true`; prueba default true | **Riesgo producto** | P1 | Apagar o etiquetar+limitar |
| I-07 | MFA step-up incompleto admin | Algunas mutaciones sin `exigirMfaReciente` | **FAIL parcial** | P2 | Unificar step-up |
| I-08 | FCM token en SharedPreferences | `mycar_push` / pending plano + allowBackup | **Riesgo** | P2 | Cifrar o noBackup |
| I-09 | Código app no ofuscado | R8 solo `androidx.**` | Residual | P3 | Ampliar minify app si se acepta mapping |

---

## 7. Resumen severidades seguridad

| Sev | Cantidad (controles en fallo/riesgo abierto) |
|-----|-----------------------------------------------|
| P0 | 0 confirmados |
| P1 | 9 (H-P1-01…09 del informe general) |
| P2 | 14 |
| P3 | 9 |

**Nota:** ausencia de P0 confirmado ≠ sistema seguro para cierre. Faltan pruebas IDOR y E2E de archivos privados.
