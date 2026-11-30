# Informe — Publicar Spring Boot (Render Free) + Neon

**Fecha:** 2026-11-11  
**Presupuesto:** US$0  
**FCM:** no implementado  

---

## A. Estado del despliegue público

### **PREPARADO / PENDIENTE DE ACCESO RENDER+GITHUB**

| Pieza | Estado |
|-------|--------|
| Auditoría Render Free 512 MB | Hecha — viable con JVM afinada |
| Dockerfile multi-stage Java 21 | Listo (raíz del repo) |
| Perfil `neon,render` | Listo |
| Prueba local imagen con **límite 512 MB** + Neon | **OK** (health UP, ~270 MiB) |
| URL HTTPS pública `*.onrender.com` | **No obtenida** — falta login Render + repo en GitHub |
| FCM | Pospuesto (sin cambios) |

**Intervención tuya (única bloqueante):**

1. Inicia sesión en [https://dashboard.render.com](https://dashboard.render.com) (plan Free, sin pagar).  
2. Conecta el repo GitHub `Fran-143/MYCAR-EQUIPO1` (o haz push de la rama con `Dockerfile` / `render.yaml`).  
3. Crea **Web Service** → Docker → plan **Free** → health `/actuator/health`.  
4. Ejecuta `scripts/preparar_env_render.ps1` y pega en Render las env vars (password Neon solo en el panel).  
5. Avisa la URL `https://….onrender.com` para smoke final y APK release.

Sin esa autorización no se puede declarar despliegue exitoso (regla del encargo).

---

## B. URL HTTPS

**Aún no.** Placeholder Android release: `https://api.example.invalid/` hasta `-Pmycar.apiBaseUrl=https://TU.onrender.com/`.

---

## C. Conexión servidor → Neon

| Prueba | Resultado |
|--------|-----------|
| Contenedor `mycar-backend:render-free` con `--memory=512m` | Arranque OK |
| Perfiles | `neon,render` |
| Health `http://127.0.0.1:8082/actuator/health` | **UP** |
| POST login inválido | HTTP **400** (API viva) |
| Memoria | **~270 MiB / 512 MiB** |
| Flyway / RF23 | OFF |
| Neon JDBC | Mismas credenciales que `.env.neon` (no embebidas en imagen) |

Prueba en la nube Render: **pendiente** de tu login.

---

## D. API y Android

| Ítem | Resultado |
|------|-----------|
| Health / login smoke (contenedor local→Neon) | OK |
| Android debug | Sigue `http://10.0.2.2:8081/` (local) |
| Android release | Ahora acepta `-Pmycar.apiBaseUrl=…` sin romper debug |
| Prueba APK contra URL pública | Pendiente de URL |

---

## E. Cambios y correcciones

**Archivos nuevos/ajustados**

- `Dockerfile`, `.dockerignore`, `render.yaml`
- `backend/.../application-render.properties` (PORT, pool Hikari 3, skip `.env`)
- `application.properties`: `spring.config.import` **optional** (contenedor no falla sin `.env`)
- `android/app/build.gradle.kts`: release `API_BASE_URL` parametrizable
- `scripts/preparar_env_render.ps1`

**Error corregido (previo Neon, reutilizado):** no importar `.env.neon` como ConfigData.

**Secretos:** `.env*`, JWT y passwords **fuera** de la imagen (`.dockerignore`).

---

## F. Limitaciones Render Free (críticas para alertas/FCM)

| Límite | Impacto |
|--------|---------|
| **512 MB RAM** | Viable (~270 MiB medidos); riesgo OOM bajo picos |
| **Sleep 15 min sin HTTP** | RF23 `@Scheduled` **no corre** dormido; primer request ~1 min cold start |
| **750 h/mes** | 1 servicio 24/7 ≈ al límite; sleep ayuda a no gastar horas |
| **SMTP 465/587 bloqueados** en Free | OTP/correo desde Render Free **no fiable**; no se cambió el sistema de mail |
| Sin disco persistente | OK (estado en Neon) |
| Reinicios arbitrarios | Outbox/FCM futuro debe ser idempotente |

**Consecuencia FCM futura:** el worker push en el mismo JVM **no entregará** mientras el Free esté suspendido. Hace falta keep-alive externo, plan de pago, o worker aparte — **no implementado ahora**.

---

## G. Qué falta para FCM

1. URL HTTPS pública estable (este despliegue terminado).  
2. Cold start / sleep aceptado o mitigado.  
3. Luego: adaptador `PushNotificationSender` + outbox + SA + Android Messaging (etapa FCM).  

Neon ya está; falta el API público comprobado en Render.

---

## H. Conclusión operativa

- **Infra código:** lista para Render Free + Neon.  
- **Prueba local 512 MB + Neon:** exitosa.  
- **Despliegue público:** no declarado exitoso — **requiere tu login Render/GitHub**.  
- **FCM:** sin modificaciones; siguiente etapa tras URL pública.
