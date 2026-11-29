# Release Candidate backend — MyCar 1.0.29 (+ fix SOAT OTRA)

| Ítem | Valor |
|------|--------|
| APK | 1.0.29 / vc 101 (sin nueva APK) |
| Backend prod actual | `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682` |
| Tip rama (deploy) | `1747a9b9b30337152281b3b6be801c26793859ad` |
| Commit fix código | `71f013f6fd2296e8416bb6b60b88fdd19997699a` |
| Delta | Solo anti-recursión `AseguradoraCatalogoService.perfil` + tests |
| Rama | `fix/soat-otra-perfil-recursion` |
| Migraciones nuevas | Ninguna |
| Secretos | Sin cambio |
| Deploy | **Bloqueado** hasta autorización del usuario |

## Riesgos residuales

1. Smoke SOAT OTRA aún no ejecutado en Render (código no desplegado).  
2. Render Free cold start puede alargar el primer request post-deploy.  
3. Nombres libres muy atípicos siguen sujetos a validación de póliza/fechas (esperado).  
4. Push: lote RF14 puede enviar varias PENDIENTE del mismo usuario (comportamiento ya auditado 34/68 — correcto).

## Matriz seguridad (delta)

| Control | Impacto del fix |
|---------|-----------------|
| IDOR SOAT | Sin cambio |
| Auth / OTP / MFA | Sin cambio |
| Validación vigencia / póliza | Conservada |
| Catálogo + OTRA | Conservados; deja de 500 en nombre libre |
| Push / outbox | Sin cambio de código |

## Matriz RF (delta)

| RF | Nota |
|----|------|
| RF30 registrar SOAT | OTRA/nombre libre deja de fallar por recursión |
| RF31 corregir/renovar | Mismo path de perfil; sin cambio de reglas |
| RF32 historial | Sin cambio |
| RF22/RF14 alertas-push | Sin cambio; 34/68 auditados OK |
