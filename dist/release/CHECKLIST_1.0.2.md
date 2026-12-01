# Checklist release 1.0.2 (versionCode 73)

- [x] applicationId `com.mycar.app`
- [x] versionName `1.0.2` / versionCode `73`
- [x] PRIVACY_SOURCE=`local-academic` + raw `mycar_privacy_1_0` (16 apartados)
- [x] Consentimiento obligatorio (checkbox desmarcado; consulta previa en local)
- [x] Backend `mycar.registro.privacidad.version-vigente=1.0` (sin cambio)
- [x] LazyColumn notificaciones con `weight(1f)` (lista visible)
- [x] Contadores globales aclarados; chips de lectura sin totales engañosos
- [x] Encabezado compacto: flecha atrás + título
- [x] API_BASE_URL Render HTTPS; cleartext off; firma v2
- [x] Conservada `MyCar-v1.0.1-release.apk`
- [x] Instalación Samsung `-r` → 1.0.2 (73)
- [x] Unit tests: NotificacionesViewModelTest + LocalPrivacyPolicyTest
- [ ] Registro E2E manual (aceptar política + OTP)
- [ ] Humo visual notificaciones en Samsung (lista + contadores)
- [ ] Atender/anular alerta y verificar bandeja
