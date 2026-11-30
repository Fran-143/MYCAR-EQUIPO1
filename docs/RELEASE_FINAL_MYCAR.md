# RELEASE FINAL MYCAR — 1.0.0

Fecha actualización: 2026-11-25 ~03:32 America/Lima  
Commit workspace: `f5a3568c758c6fcb232f0ea3f3c521cfe2c1f797`  
Artefacto: `dist/release/MyCar-v1.0.0-release.apk`

---

## A. VERSIÓN

| Campo | Valor |
|---|---|
| VersionName | `1.0.0` |
| VersionCode | `65` |
| ApplicationId | `com.mycar.app` |
| Nombre APK | `MyCar-v1.0.0-release.apk` |
| SHA-256 (build actual) | `c96ae3e0bbaed7c9dbdfed30e9a923bd024f072e92cabb5751532dcb5072cab4` |
| Tamaño | 7 141 913 bytes |
| Firma | PASS (apksigner v2, CN=MyCar Release) |

SemVer: primera release estable oficial (`1.0.0`). Códigos internos previos hasta 64.

**Rebuild:** el primer artefacto firmado crasheaba al abrir (`IllegalAccessError` por optimization AGP sobre `kotlin.**`). Se corrigió el `packageScope` (solo `androidx.**`) y se recompiló. Esta es la APK instalada en Samsung.

---

## B. LOGO

| Ítem | Estado |
|---|---|
| Recursos mipmap / adaptive / monochrome | PASS |
| `ic_stat_mycar` (FCM, monocromo) | PASS |
| Launcher Samsung One UI | **PASS** — `evidencias/release_100/18_launcher_icon_crop.png` |
| Pantalla bienvenida (icono in-app legacy) | Sin rediseño (alcance: solo launcher) |

---

## C. SEGURIDAD

| Control | Estado |
|---|---|
| HTTPS Render | PASS (`BuildConfig` release) |
| `usesCleartextTraffic=false` | PASS |
| networkSecurityConfig sin cleartext | PASS |
| debuggable | false (release) |
| Keystore | `%LOCALAPPDATA%\MyCar\release-signing\` (fuera de Git) |

---

## D. BACKEND

| Campo | Valor |
|---|---|
| URL | `https://mycar-backend-1dxi.onrender.com` |
| Health | UP |
| Datos QA en servidor | Conservados (no dependen del uninstall local) |

---

## E. FIREBASE / PUSH

| Ítem | Estado |
|---|---|
| App abre + canal preparado en código | PASS parcial |
| Permiso notificaciones / token en release | **PENDIENTE** (espera login QA manual) |
| Push funcionales MANT/SOAT/KM | **PENDIENTE** (login + ventana 05:00 Lima) |
| Cloudflare cron captura 05:06 | Programada |

---

## F. PRUEBAS DISPOSITIVO (Samsung RFCX406KNYW)

| Prueba | Resultado |
|---|---|
| Install release | PASS |
| versionName/Code 1.0.0 / 65 | PASS |
| Logo launcher oficial | PASS |
| Apertura sin crash | PASS (post-fix R8) |
| Pantalla login / HTTPS listo | PASS (UI login visible) |
| Login QA | **PENDIENTE — acción usuario** |
| Vehículos / mant / SOAT / licencia / PDF / notifs | **NO EJECUTADA** |
| Push reales + tap | **NO EJECUTADA** |

Evidencias: `evidencias/release_100/`

---

## G. ARCHIVO FINAL

```
C:\Proyectos\MyCarEquipo1-talleres-apk\dist\release\MyCar-v1.0.0-release.apk
SHA-256: c96ae3e0bbaed7c9dbdfed30e9a923bd024f072e92cabb5751532dcb5072cab4
```

---

## H. VEREDICTO

# RELEASE COMPILADA, PERO PENDIENTE DE VALIDACIÓN

Bloqueante actual: **login QA manual** en el Samsung para continuar FCM, módulos y push funcionales.  
No se declara lista para distribución.
