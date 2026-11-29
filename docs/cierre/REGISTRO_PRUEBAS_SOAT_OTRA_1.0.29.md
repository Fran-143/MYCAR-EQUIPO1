# Registro de pruebas — SOAT OTRA / nombre libre

## Unitarias (local, worktree fix)

Comando:

```
.\mvnw.cmd "-Dtest=AseguradoraCatalogoPerfilRecursionTest,ValidadorSoatTest,SoatAutorizacionDocumentoTest" test
```

| Caso | Resultado |
|------|-----------|
| Aseguradora catálogo (RIMAC) | PASS |
| OTRA activa + nombre libre | PASS |
| Nombre libre con espacios | PASS |
| Datos inválidos (póliza) | PASS |
| Vigencia anual OK | PASS |
| Vigencia inválida → DATOS_INVALIDOS | PASS |
| Sin StackOverflow / timeout 2s en perfil | PASS |
| Autorización documento SOAT | PASS |

## E2E producción (pre-fix SOAT)

Documentado en cierre previo: OTP, MFA, IDOR, Supabase, delete vehículos, PDF, Premium académico, push 119 Samsung — PASS.  
SOAT OTRA en prod: **HTTP 500** hasta este deploy.

## Post-deploy

Ver `SMOKE_POST_DEPLOY_SOAT_OTRA_1.0.29.md` (pendiente autorización).
