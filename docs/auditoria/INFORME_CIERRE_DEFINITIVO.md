# Informe técnico definitivo — MYCAR (producción)

**Fecha:** 2026-12-01 (America/Lima)  
**Commit LIVE Render:** `53f5ce12e003f80a8da1e06a58b83ec34d6db9b1`  
**Contenido:** tree idéntico al merge PR #74 (`9203762681608e354614a14c3eed56aeb468811e`)  
**Costo:** $0 · sin cambios de negocio/UI · sin re-ejecutar 883/Android

---

## 1. Despliegue

| Criterio | Evidencia | Estado |
|----------|-----------|--------|
| Commit activo | GitHub Deployment `8190426804` → sha `53f5ce12…`, state **`success`**; runtime `X-Correlation-Id` | **OK** |
| Health UP | `/actuator/health` + liveness + readiness → `UP`/200 | **OK** |
| Neon | Arranque Live con fail-timeout JDBC; Flyway pre-check v55/0 pending; Flyway off en prod | **OK (inferido + pre-check)** |
| Supabase | Rutas documentos vivas (403 auth); E2E Storage no ejercido aquí | **Parcial remoto** |
| Migraciones | Sin pendientes vs tip; no se aplicó Flyway en deploy | **OK** |
| Memoria Free 512 MB | Pool 3 / idle 0 / health DB off / sin métrica heap pública; smoke estable | **OK residual** |
| Plan / costo | Sin cambios de plan ni servicios nuevos | **OK** |

Rollback documentado: `512cfeb0`.

## 2. Funcionamiento en producción (remoto, no destructivo)

| Módulo | Resultado remoto |
|--------|------------------|
| Autenticación | Login inválido 400; respuesta sin secretos |
| Vehículos / km / mantenimientos / alertas / documentos / notificaciones / preferencias / push registrar | Rutas vivas → 401/403 + correlation |
| RF23 / FCM | Worker `evalModoVars=COMPLETO`; paths eval/push/keepalive; **push en dispositivo = celular** |
| RF46 / RF47 / RF48 | Endpoints bandeja / leer-todas / preferencias / dispositivos protegidos y vivos |
| Cron / worker | Triggers esperados `10 5`, `0 10`, `*/8`; internos sin secreto → 401; **no** se disparó eval/push manual |

## 3. Monitoreo y seguridad

| Ítem | Estado |
|------|--------|
| Matriz 99 filas | **85 CUBIERTO + 14 N/A_SOLO_LECTURA + 0 PENDIENTE** |
| Niveles INFO/WARN/ERROR/CRITICAL | Implementados en `OperacionCriticaLogger` (+ marker CRITICAL) |
| Sanitización | `LogSanitizer` en emisión |
| Correlation prod | **Comprobado** (`X-Correlation-Id` eco en respuestas LIVE) |
| Logs Render texto (muestra INFO/WARN/ERROR/CRITICAL sanitizados) | **No leídos aquí** (sin API key; requiere dashboard) |
| Respaldos / secretos / infra | No modificados |

## 4. APK definitiva

| Campo | Valor | Check |
|-------|-------|-------|
| Ruta | `dist/MyCar-1.0.36-definitivo-92037626.apk` | Conservada (+ copia `entregas`) |
| versionName / versionCode | 1.0.36 / 138 | OK |
| SHA-256 | `9c93901c56d39de6cc02d04b46301cda1a995e588401dab871fdf946b66f1eb6` | OK |
| Firma | apksigner · CN=MyCar Release | OK |
| Firebase | `mycar-df81b` (≠ fixture CI) | OK |
| API | `https://mycar-backend-1dxi.onrender.com/` | OK |

## 5. Rúbrica — 12 puntos técnicos (2+2+2+6)

| Bloque | Máx | Evaluación honesta |
|--------|----:|--------------------|
| Pruebas software | 2 | **2** — suites #73/#74 ya verdes (no re-corridas) |
| Pruebas seguridad | 2 | **2** — hardening + smoke sin fuga; cleartext off |
| Despliegue | 2 | **2** — LIVE `53f5ce12` success + health UP + APK |
| Monitoreo | 6 | **5.5–6** — matriz 0 pendientes + correlation LIVE; **falta muestra de logs UI** |

**Subtotal técnico orientativo:** ~**11.5–12 / 12**  
Excluidos por instrucción: académicos / video / exposición.

### Requisitos obligatorios aún abiertos (no inventados como OK)

1. **Celular:** FCM real, login/sesión, vehículos, km, mantenimientos, alertas, documentos, bandeja RF46/47/48 (checklist §6).  
2. **Dashboard logs:** 1–2 líneas INFO/WARN/ERROR (y CRITICAL si aparece) sin secretos.  
3. **Supabase Storage E2E** con sesión real (opcionalmente en el mismo checklist).

## 6. Checklist único — tu celular

Instalar: `dist/MyCar-1.0.36-definitivo-92037626.apk`

1. Instalar/actualizar; permisos de notificación.  
2. Login real.  
3. Listado vehículos + detalle.  
4. Registrar/consultar kilometraje.  
5. Ver/crear mantenimiento (sin borrar datos críticos).  
6. Alertas visibles acordes al vehículo.  
7. Documento (SOAT/TIVE) listar o abrir si ya existe — **no** subir basura.  
8. Bandeja notificaciones (RF46); marcar leída (RF47); preferencias (RF48).  
9. Push FCM en background (sin force-stop); tap abre app.  
10. Confirmar uso de red HTTPS (sin error de emulador/`10.0.2.2`).

## 7. Veredicto

| Pregunta | Respuesta |
|----------|-----------|
| ¿Producción LIVE con tip #74? | **Sí** (`53f5ce12` success) |
| ¿Defecto bloqueante detectado en humo remoto? | **No** |
| ¿APK definitiva válida? | **Sí** |
| ¿Cierre físico 100 % (FCM + logs UI)? | **Pendiente checklist celular + muestra logs** |

### **GO-CONDICIONAL**

**GO** para operación en producción del backend LIVE + APK definitiva.  
**Condicionado** solo a las validaciones físicas del §6 y a una ojeada de logs en Render (punto 2 de requisitos abiertos).  

No se declara FCM en dispositivo ni contenido textual de logs prod como “comprobado”.
