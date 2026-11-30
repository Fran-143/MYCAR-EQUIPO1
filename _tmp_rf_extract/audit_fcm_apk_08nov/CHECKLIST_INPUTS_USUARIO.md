# Checklist — insumos que debes aportar (bloqueantes)

Completa y responde en el chat cuando autorices implementación. **No pegues secretos de service account en chat público**; usa archivo local o canal seguro.

## 1. Firebase

- [ ] Autorizo crear / usar proyecto Firebase en mi cuenta Google  
- [ ] `google-services.json` de la app Android `com.mycar.app` listo (ruta local: __________)  
- [ ] Service account JSON para FCM HTTP v1 / Admin **solo servidor** (ruta local: __________)  
- [ ] Project ID Firebase: __________  

## 2. Hosting backend

- [ ] URL HTTPS definitiva del API: `https://________________/`  
  **o**  
- [ ] Autorizo desplegar en host gratuito concreto: __________ (Railway / Render / Cloud Run / otro)  
- [ ] OK costes de hosting (si los hay): sí / no  

## 3. Distribución APK

- [ ] Solo sideload interno  
- [ ] También Play Store (requiere Play Console / firma)  

## 4. Alcance de la primera implementación push

- [ ] Confirmo: solo tubo FCM + MANT (RF22–24), **sin** RF31–33 ni RF44 emisores aún  
- [ ] Confirmo: **no** contratar mensajería de pago (OneSignal, etc.)  

## 5. Autorización explícita de código

Cuando lo anterior esté listo, escribe en el chat algo como:

> Autorizo implementar FCM + outbox + APK release según auditoría 08NOV.

Hasta entonces **no** se modifica código de push.
