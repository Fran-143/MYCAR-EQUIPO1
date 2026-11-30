# RF01–RF06 — Guía para probar en emulador

Esta guía sirve para levantar Postgres + backend y validar **cuenta y acceso** en el emulador:

| RF | Qué probar |
|----|------------|
| **RF01** | Registrar usuario (nombre + apellido, correo, fecha, contraseña, privacidad) + OTP |
| **RF02** | Iniciar sesión con correo y contraseña |
| **RF03** | Olvidé mi contraseña → código → nueva contraseña → volver a login |
| **RF04** | Inicio → avatar → Perfil → Datos personales → Editar → Guardar |
| **RF05** | Perfil → Cambiar contraseña |
| **RF06** | Perfil → Cerrar sesión (confirmación → Bienvenida) |

Informes técnicos: [INFORME_RF01_RF06.md](INFORME_RF01_RF06.md), [INFORME_EA_RF01_RF06.md](INFORME_EA_RF01_RF06.md).

## 1. Requisitos

- Docker Desktop encendido  
- JDK / Android Studio (JBR)  
- Emulador Android (recomendado **PHONEBETA**, API 37)  
- Archivo `.env` en la raíz del repo (pedirlo al equipo si no lo tienes)

## 2. Base de datos + backend

```powershell
cd C:\Proyectos\MyCarEquipo1
docker compose up -d --wait postgres
.\scripts\iniciar_backend_integracion_local.ps1
```

- Puerto **8081** (JWT local + privacidad académica `1.0`).  
- Flyway debe aplicar hasta **V13** (`V13__rf03_codigo_recuperacion.sql` para RF03).  
- Health: `http://localhost:8081/actuator/health` → `{"status":"UP"}`.

Tras cambios Java: Ctrl+C y vuelve a ejecutar el script.

> La app **debug** usa `http://10.0.2.2:8081/` (emulador → PC). No confundir con Postgres (5432) ni con un backend en 8080 sin el script.

## 3. Emulador + instalar app

```powershell
# Arrancar AVD (si no está encendido)
& "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd PHONEBETA -netdelay none -netspeed full

# En otra terminal, cuando `adb devices` muestre device:
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
cd C:\Proyectos\MyCarEquipo1\android
.\gradlew.bat :app:installDebug

$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adb shell pm grant com.mycar.app android.permission.ACCESS_LOCAL_NETWORK
& $adb shell am force-stop com.mycar.app
& $adb shell am start -n com.mycar.app/.MainActivity
```

O abre el módulo `android` en Android Studio → emulador → **Run**.

## 4. Prueba paso a paso — RF01 → RF02 → RF03

Prepara un correo **nuevo** que no exista en BD (ej. `prueba.mycar.TUFECHA@gmail.com`). Escribe bien el dominio (`gmail.com`).

**Cómo llega el OTP de registro** (`.env`):

| Modo | Qué haces |
|------|-----------|
| `smtp` (tu caso) | Abre Gmail / spam; la app **no** muestra el código |
| `desarrollo` | En pantalla verás **Código de desarrollo: ######** |

### Validaciones que ya deben cumplirse

| RF | Debe rechazar / exigir |
|----|------------------------|
| **RF01** | Nombre/apellido 2–100; edad 18–85; correo válido ≤254; contraseña 8–64 (mayús+minús+dígito+especial, sin espacios); confirmación igual; privacidad marcada; correo **no** duplicado; OTP 6 dígitos |
| **RF02** | Correo válido; contraseña no vacía; solo cuenta **ACTIVA** + clave correcta entra; clave mala no abre Inicio |
| **RF03** | Correo **registrado y ACTIVA** (si no → error, sin SMTP); reenvío ≥60 s; código 6 dígitos / expirado / malo; nueva ≠ actual; política de contraseña + confirmación |

### Paso A — RF01 Registro (cuenta nueva)

1. App en **Bienvenida** → **Crear una cuenta**.  
2. Rellena nombre, apellido, correo nuevo, fecha válida, contraseña fuerte + confirmación.  
3. Abre política, marca consentimiento → **Continuar**.  
4. **Verificar correo**: usa el OTP del mail (SMTP) → confirma.  
5. Debe decir éxito y **mandarte a login** (sin sesión automática).

**Pruebas negativas rápidas (hazlas con otro intento o antes del éxito):**  
- Sin privacidad / edad &lt;18 / clave débil → no avanza.  
- Mismo correo otra vez → correo no disponible.

### Paso B — RF02 Login

1. **Iniciar sesión** con el correo y la contraseña del Paso A.  
2. Debe entrar a **Inicio**.  
3. Comprueba el enlace **Olvidé mi contraseña**.

**Negativas:** clave incorrecta → mensaje de error y sigues en login.

### Paso C — RF03 Recuperación

1. Desde login → **Olvidé mi contraseña**.  
2. Pon un correo **inventado** → debe decir que **no hay cuenta registrada** (no avanza).  
3. Pon el correo del Paso A → **Enviar código**.  
4. En **Verificar código**: OTP del mail (y/o código de desarrollo si aplica).  
5. Pulsa **Reenviar**: debe esperar **~60 s** (`Reenviar código (Ns)`).  
6. Código malo → error; código bueno → **Nueva contraseña**.  
7. Intenta la **misma** clave de antes → rechaza.  
8. Pon una **clave nueva** distinta + confirmación → éxito → **Iniciar sesión**.  
9. Entra con la **nueva**; la anterior debe fallar.

### Después (opcional RF04–RF06)

Sigue las secciones de abajo: Perfil → datos / cambiar contraseña / cerrar sesión.

### RF04 — Perfil / datos personales

1. Inicio → **avatar** (arriba derecha) → pantalla **Perfil** (no el formulario de edición).  
2. Tarjeta con iniciales, nombre y correo.  
3. **Datos personales** → consulta (correo solo lectura: «El correo no puede modificarse»).  
4. **Editar** → nombre y apellido separados + fecha; Guardar → banner «Datos actualizados correctamente».  
5. **Cancelar** no persiste.  
6. Vuelve a Inicio: el saludo refleja el nombre nuevo.  
7. Opciones Planes / Notificaciones / Eliminar cuenta: **Próximamente** (sin simular guardado).

### RF05 — Cambiar contraseña

1. Perfil → **Cambiar contraseña**.  
2. Actual + nueva + confirmación (ocultas; mostrar/ocultar por campo).  
3. Éxito → **Volver al perfil**.  
4. Cierra sesión y entra con la **nueva**; la anterior debe fallar.  
5. **EA:** actual incorrecta o nueva inválida → rechaza.

### RF06 — Cerrar sesión

1. Inicio → avatar → Perfil → baja hasta la sección **SESIÓN** → **Cerrar sesión**.  
   (El botón también aparece si el perfil no carga: Reintentar + Cerrar sesión.)  
2. Diálogo: Cancelar deja en Perfil; confirmar → **Bienvenida** de inmediato.  
3. Atrás no debe reabrir Inicio/Perfil con datos de sesión.  
4. **EA:** si la sesión ya caducó, solo pantallas de acceso (sin datos protegidos).

## 5. Checklist rápido EA

| Caso | Esperado |
|------|----------|
| RF01 correo duplicado | No crea otra cuenta |
| RF02 SUSPENDIDA / clave mala | Sin sesión |
| RF03 código malo/expirado | Sin cambio de hash |
| RF04 campo inválido | Conserva datos previos |
| RF05 política / actual mala | Sin cambio |
| RF06 logout | Bienvenida + sin tokens locales |

## 6. Problemas frecuentes

| Síntoma | Qué revisar |
|---------|-------------|
| App no llega al API | Backend UP en 8081; permiso `ACCESS_LOCAL_NETWORK`; URL debug `10.0.2.2:8081` |
| Registro 503 privacidad | Script con `-VersionPrivacidad 1.0` (default del script de integración) |
| RF03/RF01 sin correo | Con `modo=smtp` el OTP de registro va al correo; RF03 local también muestra `codigoDesarrollo` si `mycar.recuperacion.desarrollo=true`. Revisa typo + spam. |
| RF03 «No se pudo completar la recuperación» | Casi siempre: BD sin V13 (`codigo_recuperacion`). Reinicia el backend para que Flyway aplique `V13__rf03_codigo_recuperacion.sql`. |
| Perfil «Próximamente» | Instala el APK nuevo (`installDebug`); fuerza cierre y reabre |
| Flyway / RF03 | Confirma que V13 corrió al arrancar el backend contra Postgres limpio o migrado |

## 7. No cubierto en esta guía

- Escenarios del Excel **MYCAR_68_EA** (RF17–RF27).  
- Panel **ADMINISTRADOR** (el esquema MVP solo admite `USUARIO`).  
- Comparación visual automatizada vs PDF.
