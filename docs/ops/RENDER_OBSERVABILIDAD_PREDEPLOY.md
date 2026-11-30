# Observabilidad — deploy candidato (NO ejecutar sin autorización)

## Confirmación SHA en Render
La API pública **no** expone el commit desplegado.  
Evidencia en repo (última documentada):

| Fuente | SHA | Notas |
|---|---|---|
| `origin/deploy/render-free` | `48c65fadc016736d882fb770648510d0f19d11cf` | Tip de rama de deploy |
| Tip SOAT documentado | `7b406c30fb320980c27ff48b3fcfdc8d4a75e530` | Incluye fix OTRA `71f013f` |
| **Esta rama limpia** | ver tip `ops/observabilidad-prod-segura` | Base = `7b406c3` + solo observabilidad |

**Acción humana:** en Render Dashboard → servicio → Events/Deploy confirmar SHA exacto. Si Render sigue en `48c65fa`, NO asumir que ya tiene el tip SOAT.

## Commit seguro de observabilidad
Rama: `ops/observabilidad-prod-segura`  
Base: `7b406c3` (SOAT OTRA + tip documentado)  
Contenido: únicamente paquete `observabilidad`, profile props, logback, tests, GET interno protegido, scripts/ops, workflow backup cifrado.

## Activación Render
```
SPRING_PROFILES_ACTIVE=neon,render,observabilidad
```
No abrir metrics Actuator en público.

## Rollback
1. Quitar `,observabilidad` del profile (volver a `neon,render`).
2. Redeploy del SHA que Render tenía **antes** de este cambio (anotar en el momento del deploy).
3. Health UP.

## Conservación verificada en la base 7b406c3
SOAT OTRA, seguridad, OTP, MFA, planes/sandbox, Supabase, push/outbox/cron — no tocados por el diff de observabilidad (solo archivos nuevos + 1 matcher en CronInterno).
