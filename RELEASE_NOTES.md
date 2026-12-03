# MyCar v1.0.56 — Actualización post entrega académica

**Tag recomendado:** `v1.0.56`  
**Rama de origen:** `main` (tras publicar los cambios locales) o commit que contenga `versionName = "1.0.56"` / `versionCode = 158`  
**Commit exacto actual de `main`/tag `v1.0.52`:** `9203762681608e354614a14c3eed56aeb468811e` — **no** contiene aún 1.0.56 en el árbol versionado  
**Tipo sugerido:** Release **estable** solo después de commit + push del working tree; mientras los cambios estén solo locales, tratar como **borrador / Pre-release**

## APK a adjuntar

- **Ruta absoluta:** `C:\Proyectos\MyCarEquipo1-talleres-apk\dist\MyCar-1.0.56-vc158-release.apk`
- **Nombre:** `MyCar-1.0.56-vc158-release.apk`
- **Tamaño:** ~15,6 MB (16 397 453 bytes)
- **SHA-256:** `97515ED8FBF53CBCE80003A4D34A8766DE52452A3FBF99F4A40B552E772C2D6E`
- **applicationId:** `com.mycar.app`
- **minSdk / targetSdk:** 26 / 37
- **Firma:** `CN=MyCar Release, OU=MyCar, O=MyCar, L=Lima, ST=Lima, C=PE` (apksigner verify OK)

## Principales novedades respecto a v1.0.52

Basado en el working tree frente a HEAD `92037626` (no inventado):

- Política de privacidad **local-académica** por defecto en el APK general (`PRIVACY_SOURCE=local-academic`), habilitando registro con documento embebido.
- Ajustes de flujo **eliminar cuenta** (wizard / estados de solicitud).
- Mejoras de **Inicio** (saludo) y navegación/cabecera.
- Máscara de **fecha** en formularios de mantenimiento.
- Cambios en **talleres**, **notificaciones**, **push/FCM** y **administración** (catálogos/usuarios) Android + backend.
- Migración local adicional de catálogo (archivo untracked `V56__...` — verificar antes de incluir en release).

## Correcciones y mejoras técnicas

- Alineación de tests de talleres y elegibilidad de recordatorios push (archivos de test modificados en el working tree).
- Continuidad de la suite local documentada en cierre: Backend Maven **876** run / **0** fail / **219** skip; Android unit **353** / **0** fail (sesión 2026-12-02; no re-ejecutada en esta tarea).

## Requisitos de instalación

1. Android **8.0+** (API 26).
2. Descargar el APK desde GitHub Releases (Assets).
3. Permitir instalación desde fuentes desconocidas si el dispositivo lo exige.
4. Backend de ensayo/producción académica: API Render del equipo (sin pagos reales).

## Limitaciones conocidas

- Los cambios 1.0.56 están en **working tree**; hace falta commit/push antes de etiquetar.
- Backend tip `deploy/render-free` (`ff1955b4`) **no es** el mismo commit que el tag Android `v1.0.52`/`main`.
- No procesa pagos reales; planes Free/Premium simulados.
- Integraciones push/correo dependen de secretos de entorno no versionados.

## Texto listo para GitHub Release

```markdown
# MyCar v1.0.56

Actualización del aplicativo Android MyCar posterior al Release académico v1.0.52.

## Incluye
- Política de privacidad local-académica en el APK de distribución general.
- Mejoras en eliminación de cuenta, inicio, mantenimientos (fecha), talleres, notificaciones/push y administración.
- APK firmado de release (`CN=MyCar Release`).

## Requisitos
- Android 8.0 (API 26) o superior.
- Archivo: `MyCar-1.0.56-vc158-release.apk`

## Académico
Universidad Tecnológica del Perú — Curso Integrador I: Sistemas - Software — Equipo 1 — 2026-II.

## Nota
No es un producto comercial. No realiza cobros reales.
```

## Cómo publicar (manual — no automatizado aquí)

1. Revisar y commitear el working tree (sin secretos).
2. `git push origin main`
3. Crear tag `v1.0.56` en el commit que declare `versionCode=158`.
4. GitHub → Releases → Draft → adjuntar el APK → publicar.
5. Actualizar README si el tip remoto aún muestra versión anterior.
