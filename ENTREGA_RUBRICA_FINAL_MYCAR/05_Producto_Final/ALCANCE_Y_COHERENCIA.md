# 05 — Producto final · Alcance y coherencia

## Alcance comprometido (académico)
App Android `com.mycar.app` + API Spring Boot + PostgreSQL/Neon + storage privado + FCM + crons:
cuenta, vehículos, KM, mantenimientos, alertas, SOAT, licencia, TIVE, talleres, fotos/docs, PDF, planes Free/Premium sandbox (sin pago real), notificaciones, admin MFA.

## 63 RF
Catálogo vigente RF01–RF66 sin RF26/49/57. No renumerar.

## Equivalencias críticas
- **RF44 Excel** = recordatorios KM periódicos = alias código **RF43** (V37)
- **RF43 Excel** = actualizar imagen vehículo
- **RF62** = catálogo tipos mantenimiento
- **RF65** = eliminación vehículo (código presente; catálogo histórico decía post-MVP)

## Versionado
- APK local reciente: 1.0.32 vc104 (fix atrás KM)
- No afirmar Release GitHub publicada ni E2E push KM PASS
- PR#60: funcionalidad Inicio×3 en APK≥1.0.31; merge remoto no verificado aquí
