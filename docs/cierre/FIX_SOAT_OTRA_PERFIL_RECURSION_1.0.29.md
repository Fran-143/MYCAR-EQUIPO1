# Fix SOAT OTRA / nombre libre — anti-recursión (1.0.29)

Fecha: 2026-11-29  
Base producción: `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`  
Rama: `fix/soat-otra-perfil-recursion`  
APK: **1.0.29 / versionCode 101** (sin regenerar)

## Causa

Con aseguradora **OTRA** activa, un nombre libre no resuelve en el índice DB.  
`AseguradoraCatalogoService.perfil` delegaba a `CatalogoAseguradorasSoat.perfil`, que con runtime enlazado vuelve a `runtime.perfil` → **StackOverflowError** → HTTP **500** en alta/corrección SOAT.

## Corrección

Si `resolver` es null, devolver perfil genérico (`Validación general.`) **sin** reentrar al catálogo estático.  
Se conservan catálogo, OTRA, nombres libres, vigencia anual y resto de reglas.

## Diff (único archivo productivo)

- `backend/.../AseguradoraCatalogoService.java` — método `perfil`
- Test nuevo: `AseguradoraCatalogoPerfilRecursionTest.java`

## Verificaciones locales

| Suite | Resultado |
|-------|-----------|
| `AseguradoraCatalogoPerfilRecursionTest` | PASS |
| `ValidadorSoatTest` | PASS |
| `SoatAutorizacionDocumentoTest` | PASS |

## No incluido

Migraciones nuevas · secretos · cambios Android · refactor · deploy (pendiente autorización).
