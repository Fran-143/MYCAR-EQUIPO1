# Resumen — Control de versiones MyCar (5.7 + release)

Fecha: 2026-12-02 (recolección local)

## Repositorio

| Campo | Valor |
|-------|-------|
| Nombre | MYCAR-EQUIPO1 |
| URL | https://github.com/Fran-143/MYCAR-EQUIPO1 |
| Default / actual | `main` |
| HEAD | `9203762681608e354614a14c3eed56aeb468811e` |
| Workspace | **dirty** (cambios locales sin commit/push) |

## Conteos Git

| Métrica | Valor |
|---------|-------|
| Ramas únicas (nombre) | **57** |
| Commits únicos (todas las ramas) | **394** |
| Commits en `main` | **198** |
| Tags remotos | `v1.0.8`, `v1.0.27`, `v1.0.52`, `v1.1.0-mfa-admins` |
| Releases GitHub verificados | **v1.0.52** (tag=`92037626`), **v1.0.8** |

### Commits por integrante (hashes únicos, todas las ramas)

| Integrante | Commits | Criterio de alias |
|------------|---------|-------------------|
| Francesca | **344** | `Fran-143` + `Francesca Leonor Urbina Santiago` |
| Nayu | **12** | `NayuValencia` |
| Elsa | **6** | `elsaraquelpv` |
| Sebastián | **5** | `seBas1424` + `Chbazz` (misma identidad de correo en log; correo no publicado) |

Un commit multi-módulo cuenta **1** en el total. Bots/sistema (`Codex`, `MyCar Deploy`) y alias sin mapeo (`Lorenzo`, `black`) se excluyen de la tabla de integrantes.

## Estrategia de ramas (observada)

Prefijos empíricos: `main`, `feat/*`, `fix/*`/`hotfix/*`, `deploy/*`, `cierre/*`, `ops/*`, `release/*`, `respaldo/*`. **No** se acredita GitFlow formal.

## Versiones Android

| Referencia | versionName | versionCode | Evidencia |
|------------|-------------|-------------|-----------|
| Tag/Release **v1.0.52** | Asset APK **1.0.52** | **154** | GitHub Release + `dist/MyCar-1.0.52-vc154-release.apk` |
| Árbol Git del tag `92037626` | **1.0.36** | **138** | `git show HEAD:android/app/build.gradle.kts` |
| Workspace / APK actual | **1.0.56** | **158** | `build.gradle.kts` local + aapt2 badging |

**Correspondencia APK ↔ código:** el APK 1.0.56 refleja el working tree (incl. `PRIVACY_SOURCE` local-académica). Aún **no** hay tag `v1.0.56`. El tip de `main` versionado sigue en 1.0.36 hasta commit.

## Backend desplegado

| Campo | Valor |
|-------|-------|
| Rama | `deploy/render-free` |
| Commit tip | `ff1955b490f723652f3fa9cffc0f225b81c7137c` |
| Relación con Release Android | **Distinto** de `92037626` |

## APK definitivo local (candidato a nuevo Release)

- Ruta: `C:\Proyectos\MyCarEquipo1-talleres-apk\dist\MyCar-1.0.56-vc158-release.apk`
- SHA-256: `97515ED8FBF53CBCE80003A4D34A8766DE52452A3FBF99F4A40B552E772C2D6E`
- Firma: `CN=MyCar Release` (verify OK)

## Entregables generados

| Archivo | Ruta |
|---------|------|
| Paquete 5.7 | `CONTROL_VERSIONES_MYCAR_CHATGPT/` + `.zip` |
| README actualizado | `README.md` |
| Notas de Release | `RELEASE_NOTES.md` |
| Este resumen | `RESUMEN_CONTROL_VERSIONES.md` |

## Instrucciones para publicar el nuevo Release

1. Revisar working tree; excluir secretos y basura (`_tdd_extract`, `.idsig`, etc.).
2. Commit + push a `main` con `versionName=1.0.56` / `versionCode=158`.
3. Crear tag `v1.0.56` en ese commit.
4. GitHub Release: pegar texto de `RELEASE_NOTES.md`, adjuntar el APK, publicar como estable.
5. No desplegar Render desde esta tarea salvo decisión explícita del equipo.
