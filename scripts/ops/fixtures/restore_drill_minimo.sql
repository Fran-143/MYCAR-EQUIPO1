-- Dump sintético DESECHABLE para drill de restauración académica (sin PII).
-- No proviene de Neon producción.
CREATE SCHEMA IF NOT EXISTS mycar;
CREATE TABLE mycar.restore_drill_marker (
    id INT PRIMARY KEY,
    nota TEXT NOT NULL
);
INSERT INTO mycar.restore_drill_marker (id, nota) VALUES (1, 'mycar-restore-drill-ok');
