# Post-deploy validación — fix SOAT OTRA (1.0.29)

Fecha: 2026-11-29  
Commit autorizado: `7b406c30fb320980c27ff48b3fcfdc8d4a75e530`  
Rollback: `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`  
APK: 1.0.29 / vc 101

## Render

| Check | Resultado |
|-------|-----------|
| Health | **UP** (`/actuator/health`) |
| SHA vía API Render | No verificable aquí (sin `RENDER_API_KEY`; dashboard requiere login) |
| Evidencia conductual del fix | **Sí** — nombre libre / OTRA deja de devolver HTTP 500 |

## SOAT (cuenta Premium sandbox E2E ficticia)

| Prueba | Resultado |
|--------|-----------|
| Registro catálogo (PACÍFICO) veh 44 | **201** idSoat 14, VIGENTE |
| Corregir → nombre libre | **200**, sin 500; consulta `Seguros Premium Libre E2E` |
| Registro OTRA/nombre libre con espacios veh 45 | **201** idSoat 15; consulta `Mi Aseguradora Libre Sur` |
| Vigencia no anual | **400** `DATOS_INVALIDOS` (mensaje vigencia anual) |
| Persistencia/consulta | **PASS** |
| IDOR Premium↔QA | **404** `VEHICULO_NO_ENCONTRADO` |
| Restaurar catálogo en 44 | **200** PACIFICO |

## Regresión

| Ítem | Resultado |
|------|-----------|
| Login QA + Premium | PASS |
| SOAT existente QAA101 (id 4) | RIMAC / VIGENTE |
| Notificaciones | 200 |
| Preferencias notificación | 200 |
| Suscripción Premium sandbox E2E | PREMIUM_PRUEBA_ACTIVA |
| Foto ausente | 404 `FOTO_NO_ENCONTRADA` (esperado, no 500) |
| Samsung 1.0.29 | Sesión Premium Fran; ABC589; SOAT **Vigente** visible |

## Rollback

No ejecutado (sin defecto crítico atribuible al deploy).

## Veredicto

**RELEASE CANDIDATA CON SMOKE SOAT PASS.**  
SHA de Render no leído por API; comportamiento post-deploy coincide con el fix anti-recursión.
