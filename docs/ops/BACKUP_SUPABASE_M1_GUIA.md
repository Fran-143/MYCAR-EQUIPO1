# FASE M1 — Crear usuario exclusivo de respaldo (opción A′)

**Qué hace esta fase:** solo crear un usuario Auth dedicado y anotar su UUID.  
**Qué NO hace:** no crea policies, no ejecuta SQL de escritura, no descarga objetos, no guarda `service_role`, no activa Task Scheduler, no cambia MYCAR/Neon/Render/Android.

Costo: **$0** (Free Auth).

Tras M1 el usuario **aún no podrá** listar/descargar Storage (RLS activo + 0 policies ⇒ denegado). Eso es correcto hasta M2.

---

## 1. Dónde ingresar en Supabase

1. Abre el navegador e inicia sesión en [https://supabase.com/dashboard](https://supabase.com/dashboard).
2. Selecciona el proyecto que hospeda los buckets  
   `mycar-fotos-privadas` y `mycar-documentos-privados`  
   (en docs: **mycar-documentos**).
3. En el menú izquierdo entra a **Authentication**.
4. Abre la pestaña **Users**.

(Opcional, en paralelo) **Project Settings → API Keys**: localiza la clave **publishable** / `anon` (pública por diseño). La necesitarás más tarde para Cred Manager; **no** abras ni copies `sb_secret_` / `service_role` a tu PC.

---

## 2. Cómo crear el usuario exclusivo de respaldo

1. En **Authentication → Users**, pulsa **Add user** (o **Create new user**).
2. Elige crear usuario con **email + password** (no uses “magic link” como único método si quieres automatizar después).
3. **Email** sugerido (interno, no compartido con usuarios de la app), por ejemplo:  
   `mycar-backup-storage@tudominio`  
   o un alias que solo tú controles.
4. **Password:** genera una contraseña larga (≥ 20 caracteres) en tu gestor de contraseñas.  
   No la pegues en el chat, Issues ni Git.
5. Marca la opción de tipo **Auto-confirm** / “Confirm email” si aparece, para que el usuario pueda autenticarse sin buzón (varía según UI).
6. Confirma la creación.
7. **No** asocies este usuario a la APK, a Render ni a roles de Dashboard (Owner/Admin del proyecto).

Comprobación: en la lista de Users debe aparecer el nuevo email con estado activo/confirmado.

---

## 3. Cómo configurar sus credenciales de manera segura

### Ahora (M1) — mínimo seguro

| Dato | Dónde guardarlo | Dónde NO |
|---|---|---|
| Email del usuario backup | Gestor de contraseñas (nota del ítem) | Git, chat, vault de blobs |
| Password | Gestor de contraseñas | Git, chat, `MyCarSecure\SupabaseStorage\` |
| UUID (paso 4) | Gestor de contraseñas + nota privada local | Git / PRs |
| `sb_secret_` / service_role / JWT Secret | **No copiar al PC** | — |

### Más adelante (tras M2, cuando autorices Cred Manager)

No hace falta hacerlo en M1. Flujo previsto:

1. Login una vez con email/password del backup (cliente Auth o script autorizado).
2. Guardar en Windows Credential Manager (`MyCar/SupabaseStorageBackup`) un blob JSON con:
   - `kind: auth_user`
   - `publishable` (clave publishable/anon)
   - `refresh_token` (rotado por Auth)
   - `user_id` (UUID)
3. Preferible **dejar de usar el password** en el día a día y renovar solo con refresh.
4. Script preparado: `scripts/ops/store_supabase_backup_credential.ps1` (hoy orientado a secret; en M2/M3 se adaptará o usará el blob `auth_user` — **sin service_role**).

Hasta que exista la policy SELECT (M2), un login del usuario backup **no** debe poder leer objetos; si algo lista archivos antes de M2, detente y avisa (sería una policy inesperada).

---

## 4. Cómo obtener el UUID para la siguiente fase

1. Sigue en **Authentication → Users**.
2. Haz clic en el usuario de respaldo recién creado.
3. Copia el campo **User UID** / **id** (formato UUID, p.ej. `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
4. Guárdalo en el gestor de contraseñas junto al email.
5. Cuando autorices **M2**, ese UUID sustituye `BACKUP_USER_UUID` en  
   `scripts/ops/supabase_m0_proposed_policies.sql`.

**No** publiques el UUID en Issues si no es necesario; no es un secreto de alto valor, pero identifica la cuenta de backup.

---

## 5. Checklist de cierre M1

- [ ] Usuario creado solo para backups  
- [ ] Email + password en gestor de contraseñas  
- [ ] UUID copiado y guardado  
- [ ] Ningún `sb_secret_` / service_role guardado en el PC por esta fase  
- [ ] Ninguna policy creada  
- [ ] Task `MyCar-SupabaseBackup-Sync` sigue **Disabled**  
- [ ] App MYCAR sin cambios  

Cuando termines, responde con: **“M1 listo”** (puedes indicar solo que el UUID está guardado, **sin** pegar password ni secretos). Entonces se podrá pedir autorización de **M2**.
