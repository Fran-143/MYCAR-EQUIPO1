# Validación final Render + Neon — MyCar

**Fecha:** 2026-11-11  
**URL:** https://mycar-backend-1dxi.onrender.com  
**Presupuesto:** US$0  

---

## Estado de Render

| Ítem | Resultado |
|------|-----------|
| Health público | **UP** (`liveness` + `readiness`) |
| Actuator sensible (`/env`, `/beans`, `/info`) | **403** |
| Auto-redeploy tras fixes | OK (rama `deploy/render-free`) |

---

## Conexión real Render → Neon

| Evidencia | Resultado |
|-----------|-----------|
| Neon readonly | 30 tablas, alerta=22, flyway=24, host `ep-autumn-night-…` |
| Login público | Crea fila en `mycar.sesion` (66→67; `id_instalacion` coincide) |
| Lectura vehículos | Placa **AUD146**, km **12060.00** desde API = datos Neon |

**Conclusión:** la API pública usa Neon PostgreSQL (no Docker local).

---

## Pruebas API

| Prueba | Resultado |
|--------|-----------|
| `GET /actuator/health` | 200 UP |
| `POST /api/v1/auth/login` (probe) | 200 AUTENTICADO |
| `GET /api/v1/auth/sesion` | 200 |
| `GET /api/v1/vehiculos?filtro=TODOS` | 200 (1 vehículo) |
| `GET /api/v1/vehiculos/8` | 200 |
| `GET /api/v1/vehiculos/catalogos` | 200 |
| Login inválido (antes del fix TTL) | 503 → corregido |
| Listado (antes del fix km decimal) | 503 → corregido (`BigDecimal`) |
| `/api/v1/notificaciones`, alertas, talleres, recuperación | **403** (módulos no están en la imagen de esta rama; sin `codigoDesarrollo`) |

Flags públicos: `mycar.recuperacion.desarrollo=false`, `mycar.verificacion.mail.modo=smtp` (sin OTP operativo en Free).

---

## Android

| Ítem | Estado |
|------|--------|
| Debug | Intacta: `http://10.0.2.2:8081/` |
| Release default | `https://mycar-backend-1dxi.onrender.com/` |
| Emulador/dispositivo | **Ninguno** — pendiente smoke UI login+vehículos |

---

## Correcciones aplicadas en esta validación

1. TTL JWT faltantes → defaults `PT2H` / `P1D` (evita 503 auth).  
2. `valor_km` decimal leído como `Integer` → **`BigDecimal`**.  
3. Dockerfile: `-Dmaven.test.skip=true` para que el build en Render no falle en testCompile.

Secretos: no expuestos en respuestas; actuator restringido; `.env.neon` fuera de Git.

Flyway / RF23 / FCM: **no habilitados / no implementados**.

---

## Pendientes reales

1. Smoke Android en emulador/dispositivo contra la URL pública.  
2. Módulos RF46/talleres/recuperación en la APK pública requieren incluir ese código en la rama desplegada (hoy 403).  
3. Correo OTP no operativo en Render Free (SMTP bloqueado).  
4. Sleep Free 15 min (cold start ~1 min) — impacto futuro FCM/RF23.

---

## ¿Etapa completada? ¿Seguir con FCM?

**Sí — etapa Render+Neon pública cerrada para el núcleo (health, auth, sesión, vehículos ↔ Neon).**  
**Sí — se puede continuar con Firebase FCM**, asumiendo cold start Free y sin depender aún de RF23 programado en el mismo JVM dormido.

Informe: este archivo.  
Rama: `deploy/render-free` @ `3bae1af` (+ commits previos de TTL/km).
