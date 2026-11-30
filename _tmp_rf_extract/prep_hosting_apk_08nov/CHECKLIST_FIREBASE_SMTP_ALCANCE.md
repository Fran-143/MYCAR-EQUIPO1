# Decisión 2 — Firebase, SMTP y alcance

**applicationId Android (exacto):** `com.mycar.app`  
Registrar en Firebase una app Android con ese package (minSdk 26).

**No pegues** el JSON de service account ni contraseñas SMTP en chat público; indica solo rutas locales o “listo por canal seguro”.

## A) Firebase (si quieres push en la misma fase o la siguiente)

- [ ] Proyecto Firebase creado
- [ ] App Android package **`com.mycar.app`**
- [ ] `google-services.json` listo (ruta local: __________)
- [ ] Service account FCM HTTP v1 / Admin **solo servidor** (ruta local: __________)
- [ ] Project ID: __________

## B) SMTP producción (OTP RF01)

En local el default es `mycar.verificacion.mail.modo=desarrollo`. En cloud debe ser SMTP real.

- [ ] Proveedor SMTP (p. ej. Gmail App Password / otro): __________
- [ ] Credenciales listas por canal seguro (sin pegar aquí)
- [ ] Remitente `mycar.verificacion.mail.from` definido

## C) Alcance de la primera implementación (elige una)

- [ ] **Solo API + DB** en Railway (login, bandeja RF46/47, prefs RF48 online; **sin** push con app cerrada aún)
- [ ] **API + DB + FCM/outbox** (adaptador `PushNotificationSender` + outbox; MANT primero; sin tocar lógica interna RF46–48)

## D) Distribución APK

- [ ] Solo sideload interno
- [ ] También Play Store (Play Console / firma)

## E) Confirmaciones de arquitectura

- [ ] Confirmo: **no** migrar Postgres a otra tecnología
- [ ] Confirmo: **no** reconstruir RF22–24 ni RF46–48
- [ ] Confirmo: push vía adaptador intercambiable; FCM solo como primer proveedor
- [ ] Confirmo: **no** contratar mensajería de pago (OneSignal, etc.)

## Frase sugerida al autorizar

> Alcance: [solo API+DB | API+DB+FCM]. Firebase/SMTP listos. Autorizo implementación según plan hosting 08NOV.
