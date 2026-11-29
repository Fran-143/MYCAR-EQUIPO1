# Deploy preparado — fix SOAT OTRA (sin ejecutar)

**Estado:** LISTO PARA MANUAL DEPLOY · **NO desplegado** hasta autorización explícita.

## Objetivo

Desplegar **únicamente** el commit de `fix/soat-otra-perfil-recursion` (padre = tip actual de producción).

| Rol | SHA |
|-----|-----|
| Producción actual (rollback) | `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682` |
| Candidato deploy (tip rama) | `1747a9b9b30337152281b3b6be801c26793859ad` |
| Commit fix código SOAT | `71f013f6fd2296e8416bb6b60b88fdd19997699a` |

## Conservar (sin tocar)

Render Free · variables de entorno · Neon · Supabase privado · Firebase · Cloudflare `mycar-alertas-cron` · sandbox · P14D · reglas OTP/MFA/planes/alertas/push.

## Procedimiento (cuando se autorice)

1. Dashboard Render → servicio `mycar-backend-1dxi`.
2. Manual Deploy del **SHA candidato** de esta rama (no otro commit).
3. Esperar health UP.
4. Ejecutar smoke de `SMOKE_POST_DEPLOY_SOAT_OTRA_1.0.29.md`.
5. Si falla: redeploy inmediato de `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`.

## Rollback

Redeploy Manual del commit de producción actual:

```
7f0bc9ef0d8edae6aafd27af4104a0268b3d6682
```

APK 1.0.29 permanece. Neon/secretos sin cambio.
