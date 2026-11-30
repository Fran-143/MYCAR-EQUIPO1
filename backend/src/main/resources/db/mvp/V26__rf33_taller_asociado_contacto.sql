-- RF33–RF36 (Excel vigente): MANUAL vs ASOCIADO, tiene_whatsapp, catálogo global.
-- RF24: preferencia de contacto por alerta (id_taller_contacto). Conserva historial de mantenimientos.

CREATE TABLE IF NOT EXISTS mycar.taller_global (
  id_taller_global BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre VARCHAR(140) NOT NULL CHECK (length(btrim(nombre)) > 0),
  telefono VARCHAR(30),
  correo VARCHAR(254),
  direccion VARCHAR(200),
  tiene_whatsapp BOOLEAN NOT NULL DEFAULT false,
  estado VARCHAR(16) NOT NULL DEFAULT 'ACTIVO'
    CHECK (estado IN ('ACTIVO', 'INACTIVO')),
  creado_utc TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_taller_global_wa_requiere_tel
    CHECK (NOT tiene_whatsapp OR (telefono IS NOT NULL AND btrim(telefono) <> ''))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_taller_global_nombre_activo
  ON mycar.taller_global (lower(btrim(nombre)))
  WHERE estado = 'ACTIVO';

ALTER TABLE mycar.taller
  ADD COLUMN IF NOT EXISTS origen VARCHAR(16) NOT NULL DEFAULT 'MANUAL',
  ADD COLUMN IF NOT EXISTS id_taller_global BIGINT
    REFERENCES mycar.taller_global(id_taller_global) ON DELETE RESTRICT,
  ADD COLUMN IF NOT EXISTS tiene_whatsapp BOOLEAN NOT NULL DEFAULT false;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_taller_origen'
  ) THEN
    ALTER TABLE mycar.taller
      ADD CONSTRAINT ck_taller_origen CHECK (origen IN ('MANUAL', 'ASOCIADO'));
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_taller_asociado_global'
  ) THEN
    ALTER TABLE mycar.taller
      ADD CONSTRAINT ck_taller_asociado_global CHECK (
        (origen = 'MANUAL' AND id_taller_global IS NULL)
        OR (origen = 'ASOCIADO' AND id_taller_global IS NOT NULL)
      );
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_taller_wa_requiere_tel'
  ) THEN
    ALTER TABLE mycar.taller
      ADD CONSTRAINT ck_taller_wa_requiere_tel
        CHECK (NOT tiene_whatsapp OR (telefono IS NOT NULL AND btrim(telefono) <> ''));
  END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_taller_vinculo_asociado_activo
  ON mycar.taller (id_usuario, id_taller_global)
  WHERE origen = 'ASOCIADO' AND estado = 'ACTIVO' AND id_taller_global IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_taller_telefono_manual_activo
  ON mycar.taller (id_usuario, telefono)
  WHERE origen = 'MANUAL' AND estado = 'ACTIVO' AND telefono IS NOT NULL;

ALTER TABLE mycar.alerta
  ADD COLUMN IF NOT EXISTS id_taller_contacto BIGINT
    REFERENCES mycar.taller(id_taller) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_alerta_taller_contacto
  ON mycar.alerta (id_taller_contacto)
  WHERE id_taller_contacto IS NOT NULL;

INSERT INTO mycar.taller_global (nombre, telefono, correo, direccion, tiene_whatsapp, estado)
SELECT v.nombre, v.telefono, v.correo, v.direccion, v.tiene_whatsapp, 'ACTIVO'
FROM (VALUES
  ('MYCAR TALLER DEMO LIMA', '999888777', NULL::varchar, 'LIMA', true),
  ('MYCAR TALLER DEMO AREQUIPA', '988777666', NULL::varchar, 'AREQUIPA', false)
) AS v(nombre, telefono, correo, direccion, tiene_whatsapp)
WHERE NOT EXISTS (
  SELECT 1 FROM mycar.taller_global g
  WHERE lower(btrim(g.nombre)) = lower(btrim(v.nombre)) AND g.estado = 'ACTIVO'
);
