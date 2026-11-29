# Smoke post-deploy SOAT OTRA — preparado (cuenta ficticia)

Base: `https://mycar-backend-1dxi.onrender.com`  
Cuenta: ficticia QA (mismo patrón Samsung 1.0.29). **No ejecutar hasta post-deploy autorizado.**

## Checklist

1. `GET /actuator/health` → UP  
2. Login cuenta ficticia (Bearer)  
3. Alta SOAT con aseguradora de **catálogo** (p. ej. RIMAC) + vigencia anual → 2xx, persistido  
4. Alta SOAT con **OTRA / nombre libre** (p. ej. `ASEGURADORA E2E LIBRE`) → 2xx, **sin HTTP 500**  
5. Nombre libre con espacios → 2xx  
6. Vigencia no anual (p. ej. +6 meses) → **HTTP 400** `DATOS_INVALIDOS`  
7. Consulta SOAT del vehículo → datos coherentes  
8. Renovación/historial si el caso lo permite → sin regresión  
9. Token de **otro usuario** → acceso denegado / 404 IDOR  
10. Spot-check: alertas / notifs / health sin regresiones obvias  

## No hacer en smoke

- `/run-push` global  
- Cambiar preferencias push / reglas  
- Regenerar APK  
- Alterar Neon fuera del alta SOAT de prueba  
