# Informe Neon PostgreSQL — MyCar (actualizado)

**Fecha:** 2026-11-11  
**Alcance:** Neon (sin FCM, sin hosting público)  
**Presupuesto:** US$0  

---

## A. Estado de Neon

### **NEON LISTO PARA PRUEBAS**

Backend local Spring Boot conectado a Neon, Hibernate `validate` OK, Flyway OFF (sin migraciones duplicadas), comparación Docker↔Neon coherente.  
Falta solo prueba en emulador/dispositivo Android (ninguno conectado en esta sesión).  
**No** hay backend público: MyCar aún no funciona “desde cualquier red”.

---

## B. Verificaciones realizadas

### 1) PostgreSQL / integridad

| Check | Resultado |
|-------|-----------|
| Conexión Neon SSL directa | OK (`ep-autumn-night-bcyfc2fr...` / `neondb`) |
| Tablas `mycar` | **30** = Docker |
| Flyway history | **24** filas = Schema Creation + **V1…V23** (no es V24) |
| Conteos clave | Idénticos Docker↔Neon (alerta 22, combustible 3, usuario 14, vehiculo 8, …) |
| Motor reportado por Hibernate | PostgreSQL **18.6** (Neon; Docker local sigue en 17) |

Evidencia: `docker_snapshot.txt`, `neon_snapshot.txt`, `neon_snapshot_status.txt=OK`.

### 2) Spring Boot

| Check | Resultado |
|-------|-----------|
| Arranque perfil `neon` puerto **8081** | OK — `Started BackendApplication` |
| Flyway | **disabled** — sin `Migrating` / `Successfully applied` |
| RF23 scheduled | **OFF** |
| Hibernate validate | OK (arranque sin error de esquema) |
| `/actuator/health` | **200** `{"status":"UP"}` |

### 3) API

| Check | Resultado |
|-------|-----------|
| Health | UP |
| GET protegidos (`/vehiculos`, `/notificaciones`, `/perfil`) | 401 (seguridad activa) |
| POST `/api/v1/auth/login` (credencial inexistente) | **400** (API responde contra Neon; sin writes de negocio) |
| Login autenticado con cuenta real | No ejecutado (sin pedir/usar password de usuario en chat) |

### 4) Android

| Check | Resultado |
|-------|-----------|
| Arquitectura | Android → Spring (`http://10.0.2.2:8081/`) → Neon; **sin** JDBC en la app |
| `applicationId` | `com.mycar.app` |
| Emulador/dispositivo | **Ninguno** (`adb devices` vacío) — prueba UI pendiente |

---

## C. Cambios aplicados

| Archivo | Cambio |
|---------|--------|
| `.env.neon` | Creado (gitignored); password vía diálogo seguro |
| `scripts/solicitar_password_neon.ps1` | **Nuevo** — WinForms password oculto (no chat) |
| `scripts/iniciar_backend_neon.ps1` | Fix: no importar `.env.neon` como ConfigData (extensión `.neon` inválida); skip `.env` Docker; vars `SPRING_DATASOURCE_*` en proceso |
| `.env.neon.example` | Nota sobre el mecanismo de password/arranque |
| Informe / snapshots | `_tmp_rf_extract/neon_08nov/` |

### Errores y soluciones

1. **Bloqueo credenciales** → diálogo `solicitar_password_neon.ps1` + `.env.neon` gitignored.  
2. **`File extension is not known` (`.neon`)** → dejar de usar `MYCAR_ENV_FILE` apuntando a `.env.neon`; cargar vars al entorno y `spring.config.import` dummy para no mezclar Docker `.env`.

**No tocado:** RF46–48, FCM, Firebase, migraciones Flyway, datos Docker/Neon (solo lectura).

---

## D. Pendientes reales

| Pendiente | Severidad |
|-----------|-----------|
| Smoke UI Android (emulador/dispositivo) contra backend Neon `:8081` | Importante para app; **no** bloquea Neon/backend |
| Login API con cuenta de prueba real (opcional) | Opcional |
| Hosting público del backend | Etapa posterior (fuera de Neon) |
| Reactivar Flyway en Neon solo tras checksum OK | Opcional / futuro |

---

## E. Siguiente etapa

**Sí: se puede comenzar Firebase FCM** (etapa siguiente acordada), con backend local + Neon operativos.

Recordatorio de alcance FCM futuro (aún no implementar): adaptador `PushNotificationSender`, outbox, SA servidor — sin reconstruir RF46–48.

### Diferenciación

| Capacidad | Estado |
|-----------|--------|
| 1. Base Neon configurada/restaurada | **Sí** (verificada en vivo) |
| 2. Backend conectado a Neon | **Sí** (local `:8081`) |
| 3. App Android verificada en dispositivo | **No** (sin emulador) |
| 4. Backend publicado en Internet | **No** |
| 5. App desde cualquier red | **No** |

Docker Postgres (`mycarequipo1-postgres-1`) se mantiene intacto como respaldo.

---

## Confirmación FCM

**FCM permanece pospuesto:** sin Admin SDK, sin deps nuevas, sin tablas token, sin cambios a notificaciones existentes ni a `google-services.json`.
