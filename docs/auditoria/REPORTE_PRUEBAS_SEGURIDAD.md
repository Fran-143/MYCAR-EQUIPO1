# Reporte único — Pruebas y controles de seguridad MYCAR

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Backend prod (solo referencia, sin deploy en este cierre):** https://mycar-backend-1dxi.onrender.com/

No se ejecutaron pruebas de penetración ofensivas ni cambios destructivos en producción.

---

## 1. Resumen

| Área | Estado en cierre |
|------|------------------|
| Autenticación JWT + roles + MFA admin | Implementado; tests unitarios/integration condicionales |
| Recuperación OTP | BE instrumentado; sin OTP en logs (`LogSanitizer`) |
| SOAT cifrado (AES-GCM) | Tests verdes incl. `ValidadorSoatTest` |
| Fotos buckets privados (Supabase) | Documentado en entregas previas |
| Android: backup / cleartext | **Endurecido** (ver §3) |
| Reporte consolidado | Este archivo |
| Evidencia semana 15 académica | **AUSENTE en repo** — usuario debe aportar |

**Puntaje seguridad estimado:** **1.5–2.0 / 2.0** (técnico fuerte; brecha académica sem 15).

---

## 2. Controles verificados en código (post-cierre)

| Control | Evidencia |
|---------|-----------|
| Cifrado credenciales en dispositivo | `KeystoreCredentialStore.kt` |
| Parse seguro errores API (sin `org.json` frágil en auth) | `AuthRepository` + Gson |
| SQL parametrizado | DAOs `JdbcTemplate` (sin hallazgo de SQL dinámico inseguro en main) |
| Política no filtrar secretos en logs BE | `LogSanitizer` + `OperacionCriticaLoggerTest` |
| IDOR / sesión vehículos | Tests condicionales `mycar.sesion.vehiculos.tests` |
| Backups operativos | Neon/Supabase workflows **sin modificar**; primer ciclo auto Neon **2026-12-06 pendiente de verificar** |

---

## 3. Hardening Android aplicado

| Ítem | Antes (auditoría) | Después |
|------|-------------------|---------|
| `android:allowBackup` | `true` / débil | **`false`** |
| `backup_rules` / `data_extraction_rules` | Incompletos | Excluyen prefs sensibles y BD |
| `usesCleartextTraffic` | Habilitado en manifest | **`false`** |
| `network_security_config` | Ausente / parcial | HTTPS producción + `debug-overrides` cleartext solo debug |
| Minify release (R8) | OFF | **Sigue OFF** — decisión consciente; documentar riesgo residual |

Archivos: `android/app/src/main/AndroidManifest.xml`, `android/app/src/main/res/xml/network_security_config.xml`, `backup_rules.xml`, `data_extraction_rules.xml`.

---

## 4. Hallazgos residuales (honestos)

| Severidad | Hallazgo | Notas |
|-----------|----------|-------|
| MEDIUM | Minify desactivado en release | Superficie de ingeniería inversa mayor |
| MEDIUM | Neon backup automático no evidenciado hasta 2026-12-06 | Workflows configurados, sin log de primer ciclo en repo |
| MEDIUM | RF23 / RF48 FCM en prod no cerrados formalmente en documentación ops | Producto usable; riesgo operativo notificado |
| LOW | README vs versión APK | `dist/MyCar-1.0.36.apk` vs README desfasado |
| RESUELTO | Cliente `leer-todas` sin BE | Endpoint restaurado + tests |

---

## 5. Brechas académicas

- Carpeta o entregable **semana 15** (avance seguridad + observaciones del docente): **no inventar** — equipo debe adjuntar.
- Escaneo estático automatizado (MobSF, dependency-check) en CI: **no añadido** en este cierre.