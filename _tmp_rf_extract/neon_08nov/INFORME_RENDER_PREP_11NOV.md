# Render Free — preparación corregida (11NOV)

## Estado

- Código de despliegue en GitHub: **sí** — rama `deploy/render-free` (`a007cdd`)
- Despliegue público HTTPS: **no** (falta tu login Render + secretos)
- Prueba local imagen 512 MB + Neon tras correcciones: **HEALTH=UP**

## Correcciones

| Ítem | Cambio |
|------|--------|
| Región | `virginia` (cerca de Neon us-east-1) |
| `mycar.recuperacion.desarrollo` | **false** (no códigos en API) |
| `mycar.verificacion.mail.modo` | **smtp** (único modo del código que no expone `codigoDesarrollo`) |
| Correo en Free | Documentado **no operativo** (SMTP 465/587 bloqueados); placeholders solo para arrancar bean |
| Flyway / RF23 | Siguen OFF |
| Secretos | `.env.neon` gitignored; no en imagen |

## Tu intervención

1. Login Render Free  
2. Blueprint con `render.yaml` **o** Web Service Docker  
3. Branch: **`deploy/render-free`**  
4. Env secretas: `SPRING_DATASOURCE_*`, `MYCAR_AUTH_JWT_SECRET_BASE64` (`scripts/preparar_env_render.ps1`)  
5. Pasar URL `https://….onrender.com` para smoke final  

## Pruebas mínimas post-deploy

1. `GET /actuator/health` → UP (1.er hit puede tardar ~1 min por sleep)  
2. `POST /api/v1/auth/login` con credencial inválida → 4xx (no 500)  
3. Confirmar en logs Render host Neon (sin password)  
4. Android: `-Pmycar.apiBaseUrl=https://TU.onrender.com/`  

**No declarar despliegue completo hasta URL real + Neon desde Render.**
