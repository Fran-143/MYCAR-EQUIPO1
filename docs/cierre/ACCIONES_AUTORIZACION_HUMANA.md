# Acciones que requieren aprobación humana

Solo lo pendiente de autorización. Lo ya verificado (APK 1.0.29 Samsung, 108/127 tests, health UP, backup 1.0.27, Release 1.0.8) no se repite.

| # | Acción | Estado |
|---|--------|--------|
| 1 | Confirmar en Render Dashboard `MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` (=`supabase`) y buckets privados — sin pegar secretos | **PENDIENTE** |
| 2 | Autorizar **deploy** de `cierre/desde-1.0.27-hardening` tip (`925b424`+) sobre Render Free (reemplaza `48c65fa`) | **PENDIENTE** |
| 3 | Tras deploy: autorizar smoke controlado (OTP ficticio, foto, push, eliminar vehículo de prueba, IDOR HTTP si hay JDBC) | **PENDIENTE** (post-deploy) |
| 4 | Cualquier GitHub Release / tocar v1.0.8 | **NO solicitado — no hacer** |
| 5 | Rotar secretos o salir de plan Free | **NO solicitado — no hacer** |

Sin el ítem **2**, el backend corregido permanece solo en git.
