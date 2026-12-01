-- RF51 seguridad: restricción por finalidad (RF03 vs REACTIVAR_CUENTA),
-- contador de contraseñas incorrectas y tipos de alerta separados.

ALTER TABLE mycar.restriccion_recuperacion
    DROP CONSTRAINT IF EXISTS restriccion_recuperacion_finalidad_check;

ALTER TABLE mycar.restriccion_recuperacion
    DROP CONSTRAINT IF EXISTS restriccion_recuperacion_pkey;

ALTER TABLE mycar.restriccion_recuperacion
    ADD COLUMN IF NOT EXISTS intentos_fallidos_ciclo INT NOT NULL DEFAULT 0
        CHECK (intentos_fallidos_ciclo >= 0);

UPDATE mycar.restriccion_recuperacion
   SET finalidad = 'RECUPERAR_CONTRASENA'
 WHERE finalidad IS NULL OR btrim(finalidad) = '';

ALTER TABLE mycar.restriccion_recuperacion
    ALTER COLUMN finalidad SET DEFAULT 'RECUPERAR_CONTRASENA';

ALTER TABLE mycar.restriccion_recuperacion
    ADD CONSTRAINT restriccion_recuperacion_finalidad_check
        CHECK (finalidad IN ('RECUPERAR_CONTRASENA', 'REACTIVAR_CUENTA'));

ALTER TABLE mycar.restriccion_recuperacion
    ADD CONSTRAINT restriccion_recuperacion_pkey PRIMARY KEY (id_usuario, finalidad);

ALTER TABLE mycar.alerta_seguridad_enviada
    DROP CONSTRAINT IF EXISTS alerta_seguridad_enviada_tipo_evento_check;

ALTER TABLE mycar.alerta_seguridad_enviada
    ADD CONSTRAINT alerta_seguridad_enviada_tipo_evento_check
        CHECK (tipo_evento IN (
            'LOGIN_BLOQUEO',
            'RECUPERACION_BLOQUEO',
            'RF51_BLOQUEO_4H',
            'RF51_SOLICITUDES_REPETIDAS'
        ));
