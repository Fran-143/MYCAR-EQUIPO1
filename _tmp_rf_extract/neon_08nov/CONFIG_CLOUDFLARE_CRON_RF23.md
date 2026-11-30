# Cloudflare Workers Cron → RF23 (documentación; no activar aún)

Render Free suspende el servicio por inactividad. Un Worker Cron gratuito puede
hacer un HTTP GET/POST periódico al backend para despertarlo y disparar la
evaluación de alertas **solo cuando el endpoint protegido esté listo**.

## Principios

- Autenticación obligatoria (header secreto, no endpoint público).
- Idempotencia: el backend debe tolerar reintentos (RF23 ya es reconciliación).
- Control de reintentos en el Worker (máx. 1 reintento, backoff corto).
- **No** activar `mycar.rf23.evaluacion-diaria-habilitada=true` en Render hasta
  validar efectos (carga Neon, volumen de upserts, outbox push).
- Presupuesto US$0: plan Free de Cloudflare Workers + Cron Triggers.

## Endpoint propuesto (aún no implementado / no exponer sin secreto)

```
POST /api/v1/interno/alertas/evaluar-programadas
Header: X-MyCar-Cron-Secret: <mismo valor que MYCAR_CRON_SECRET en Render>
```

Comportamiento esperado del backend (cuando se implemente):

1. Comparar secreto en tiempo constante.
2. Si inválido → 401 (sin detalle).
3. Si válido → ejecutar la misma lógica que el job RF23 (o un subconjunto
   acotado), responder 202/204.
4. Idempotente: segunda llamada el mismo día no duplica alertas ni push
   (outbox `ON CONFLICT DO NOTHING`).

## Worker (esqueleto; NO desplegar sin revisión)

`wrangler.toml`:

```toml
name = "mycar-rf23-cron"
main = "src/index.js"
compatibility_date = "2024-11-01"

[triggers]
crons = ["0 8 * * *"]  # 08:00 UTC diario — ajustar zona

[vars]
BACKEND_URL = "https://mycar-backend-1dxi.onrender.com"
```

Secretos (`wrangler secret put`):

- `CRON_SECRET` — mismo valor que `MYCAR_CRON_SECRET` en Render.

`src/index.js` (referencia):

```js
export default {
  async scheduled(event, env, ctx) {
    const url = `${env.BACKEND_URL}/api/v1/interno/alertas/evaluar-programadas`;
    const init = {
      method: "POST",
      headers: {
        "X-MyCar-Cron-Secret": env.CRON_SECRET,
        "Content-Type": "application/json",
      },
      body: "{}",
    };
    let res = await fetch(url, init);
    if (res.status >= 500) {
      await new Promise((r) => setTimeout(r, 2000));
      res = await fetch(url, init);
    }
    if (!res.ok) {
      console.log(`cron rf23 HTTP ${res.status}`);
    }
  },
};
```

## Checklist antes de activar

1. [ ] Implementar endpoint interno con secreto (no en esta entrega FCM).
2. [ ] Probar a mano con `curl` + secreto contra Render despierto.
3. [ ] Confirmar que RF23 no dispara push a usuarios reales en prueba.
4. [ ] Crear Worker + Cron en Cloudflare Free.
5. [ ] Poner `MYCAR_CRON_SECRET` en Render Environment.
6. [ ] Evaluar si conviene despertar con un GET `/actuator/health` 1 min antes.

## Estado actual

Documentado. **No configurado.** RF23 sigue `false` en perfiles `neon`/`render`.
