-- Permite auditar eliminación definitiva de talleres globales (admin).
-- Aditivo: solo amplía el CHECK de accion; no altera datos existentes.

ALTER TABLE mycar.catalogo_auditoria
    DROP CONSTRAINT IF EXISTS catalogo_auditoria_accion_check;

ALTER TABLE mycar.catalogo_auditoria
    ADD CONSTRAINT catalogo_auditoria_accion_check
        CHECK (accion IN ('CREAR', 'EDITAR', 'DESACTIVAR', 'REACTIVAR', 'ELIMINAR'));
