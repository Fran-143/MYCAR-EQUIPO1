# Checklist release 1.0.1 (versionCode 72)

- [x] applicationId `com.mycar.app`
- [x] versionName `1.0.1` / versionCode `72`
- [x] API_BASE_URL → `https://mycar-backend-1dxi.onrender.com/`
- [x] DEBUG=false; cleartext deshabilitado (`usesCleartextTraffic=false`)
- [x] PRIVACY_SOURCE=external sin URL/versión → registro bloqueado (política en revisión académica)
- [x] Firma release (keystore fuera de Git); apksigner Verifies (v2)
- [x] Artefacto `MyCar-v1.0.1-release.apk` + SHA-256
- [x] Conservada copia `MyCar-v1.0.0-vc71-release.apk`
- [x] Instalación Samsung update `-r` OK (misma firma)
- [ ] Login QA + humo módulos (manual / credenciales)
- [ ] Push funcionales post-cron
- [ ] Captura launcher
