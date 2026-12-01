-- Compat: ensureRow usa ON CONFLICT (id_usuario); PK histórica es (id_usuario, finalidad).
CREATE UNIQUE INDEX IF NOT EXISTS uq_restriccion_recuperacion_id_usuario
    ON mycar.restriccion_recuperacion (id_usuario);
