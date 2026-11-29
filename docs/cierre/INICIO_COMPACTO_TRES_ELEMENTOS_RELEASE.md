# Inicio compacto — máximo tres elementos por sección

## Alcance
Cambio exclusivo del resumen **Inicio** de Android. No recorta los datos almacenados ni las pantallas completas.

- **Alertas:** máximo tres. Primero `VENCIDA`, después `PROXIMA`; se conserva el orden relativo del backend dentro de cada estado. La navegación **Ver alertas** sigue mostrando la lista completa.
- **Talleres:** los tres talleres activos más recientes por ID descendente. **Ver talleres** conserva el catálogo completo.
- **Mantenimientos:** los tres últimos con estado `REALIZADO`, ordenados por fecha y, ante empate, ID descendente. Se excluyen `ANULADO`; **Ver historial** conserva el historial completo.
- Si hay menos de tres elementos, se muestran solamente los existentes; los bloques vacíos mantienen sus mensajes.

## Archivos Android
- `features/inicio/HomeScreen.kt` (tarjetas).
- `features/inicio/data/RemoteResumenInicioRepository.kt` (resumen limitado).
- `features/inicio/domain/ResumenInicio.kt` (reglas puras y compatibilidad con campos anteriores).
- `src/test/.../ReglasResumenInicioTest.kt` (orden, prioridad y límites).

## Release: importante
Este PR nace de `cierre/desde-1.0.27-hardening` (código Android 1.0.29) porque la compilación local **MyCar 1.0.30 / versionCode 102** con el logo definitivo todavía no está subida en una rama GitHub accesible. **No usar esta rama como sustituto completo de la compilación local 1.0.30**; integrar exclusivamente los cuatro archivos/cambios de Inicio en la fuente de la compilación 1.0.30 y resolver cualquier diferencia de la rama local antes de generar el APK.

Una compilación Android posterior a la distribuida 1.0.30/102 deberá usar **versionCode >= 103** (por ejemplo 1.0.31/103), conservar `com.mycar.app`, firmarse con la clave release original, mantener el logo definitivo y verificar `adb install -r` sin perder la sesión.

## Validación pendiente
- Ejecutar `ReglasResumenInicioTest` y los tests relacionados con Inicio en el entorno Android/Gradle de Cursor (no se ejecutaron desde GitHub).
- Inspección visual del Inicio: 0, 1, 2, 3 y >3 elementos; vencidas primero; talleres y mantenimientos por recencia; navegación a listas completas.
- Confirmar no regresión de sesión, principal, alertas ni push.
- El E2E del recordatorio KM periódico sigue pendiente de ejecución natural; el resumen visual no cambia su lógica.

**No se ha generado ni publicado un APK o una nueva GitHub Release a partir de este PR.** La release pública previa no se modifica.
