# Gate de implementación FCM / outbox / APK release

**Estado:** CERRADO — no iniciar código.

Motivo (plan `Auditoria FCM APK`):

> Tras autorización: DDL tokens/outbox, Android FCM, worker gated RF48, APK release (**NO iniciar ahora**)

## Condiciones para ABRIR el gate

1. Revisión con ChatGPT del informe `INFORME_AUDITORIA_FCM_APK_PARA_CHATGPT.md`  
2. Checklist `CHECKLIST_INPUTS_USUARIO.md` completado (Firebase + URL/hosting + alcance)  
3. Mensaje explícito de autorización en el chat  

## Qué se hará entonces (recordatorio mínimo)

1. Flyway: `dispositivo_push` + `outbox_push`  
2. API registro token FCM  
3. Encolar afterCommit en hooks RF22–24 (MANT)  
4. Worker gated por RF48  
5. Android FCM service + deep link  
6. Release `API_BASE_URL` + firma APK  

## Qué no se hará en esa fase

- Emisores SOAT RF31–33 / RF44  
- Re-gatear emisión interna RF46 con prefs  
- Contratar mensajería de pago  

**Registro:** 2026-11-08 — gate cerrado al completar el plan de auditoría.
