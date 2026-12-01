# Reporte — Despliegue MYCAR

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`

---

## 1. Estado actual

| Ítem | Estado |
|------|--------|
| Backend Render | **UP** — health liveness conocido (`/actuator/health/liveness` → 200) |
| URL prod | https://mycar-backend-1dxi.onrender.com/ |
| **Deploy en este cierre** | **NO** — sin promoción a prod |
| APK existente | `dist/MyCar-1.0.36.apk` (vc 138) |
| APK candidata nueva | **No auto-desplegada** (suite verde ≠ publicación) |
| Neon / Flyway | Conectado; migraciones ops según perfil Render |
| Docker / Maven | `backend/Dockerfile`, `pom.xml` |

---

## 2. Comparación antes / después

| Aspecto | Antes | Después |
|---------|-------|---------|
| CI tests | Solo backups Neon/Supabase | **+** `.github/workflows/mycar-ci-tests.yml` (BE + Android unit) |
| Suites pre-deploy local | Rojas | Verdes (870 BE / 353 Android) |
| Evidencia semana 16 | Ausente | **Sigue ausente** — usuario debe aportar |
| Auto-deploy prod | No promovido en auditoría | **Sigue NO-GO** explícito |

---

## 3. Checklist técnico (sin ejecutar deploy)

- [x] Maven compila y `mvn test` exit 0 (con skips documentados)
- [x] Android `testDebugUnitTest` exit 0
- [x] CI definido en GitHub Actions
- [ ] APK release firmada nueva con versión incrementada post-aprobación usuario
- [ ] Evidencia académica semana 16 (despliegue + retroalimentación)
- [ ] Verificación post-deploy Render (solo tras autorización explícita)

---

## 4. Veredicto despliegue

**1.5–2.0 / 2.0** — infraestructura y health demostrados; **GO condicional** para demo con APK 1.0.36 existente; **NO-GO** deploy automático y **NO-GO** nota máxima sin evidencia sem 16.