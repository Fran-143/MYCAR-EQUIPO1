"""Reencola OMITIDO/sin_tokens del usuario QA tras re-registro FCM. Solo prueba autorizada."""
from pathlib import Path
import psycopg2

env = {}
for line in Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon").read_text(encoding="utf-8").splitlines():
    s = line.strip()
    if s and not s.startswith("#") and "=" in s:
        k, v = s.split("=", 1)
        env[k.strip()] = v.strip()
url = env["SPRING_DATASOURCE_URL"]
if url.startswith("jdbc:"):
    url = url[5:]
c = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
cur = c.cursor()

cur.execute("""
SELECT id_dispositivo_push, activo, left(token,16)||'…', length(token), id_instalacion, actualizado_utc
FROM mycar.dispositivo_push WHERE id_usuario=19 ORDER BY actualizado_utc DESC NULLS LAST LIMIT 5
""")
print("=== tokens ===")
for r in cur.fetchall():
    print(r)

# Reencola solo filas OMITIDO por sin_tokens del día (QA)
cur.execute("""
UPDATE mycar.outbox_push
SET estado = 'PENDIENTE',
    intentos = 0,
    ultimo_error = NULL,
    actualizado_utc = clock_timestamp()
WHERE id_usuario = 19
  AND estado = 'OMITIDO'
  AND ultimo_error = 'sin_tokens'
  AND clave_idempotencia LIKE '%%2026-11-25%%'
RETURNING id_outbox, clave_idempotencia, estado
""")
rows = cur.fetchall()
c.commit()
print("=== requeued ===")
for r in rows:
    print(r)

cur.execute("""
SELECT id_outbox, estado, intentos, ultimo_error, clave_idempotencia, actualizado_utc
FROM mycar.outbox_push WHERE id_usuario=19 ORDER BY id_outbox DESC LIMIT 12
""")
print("=== outbox ===")
for r in cur.fetchall():
    print(r)
c.close()
