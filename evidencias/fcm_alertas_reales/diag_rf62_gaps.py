"""Tablas/FK con id_vehiculo y gaps de purga RF62."""
from pathlib import Path
import psycopg2

raiz = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk")
env = {}
for line in (raiz / ".env.neon").read_text(encoding="utf-8").splitlines():
    s = line.strip()
    if s and not s.startswith("#") and "=" in s:
        k, v = s.split("=", 1)
        env[k.strip()] = v.strip()
url = env["SPRING_DATASOURCE_URL"]
if url.startswith("jdbc:"):
    url = url[5:]
c = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
cur = c.cursor()

cur.execute(
    """
    SELECT tc.table_name, kcu.column_name, rc.delete_rule
    FROM information_schema.table_constraints tc
    JOIN information_schema.key_column_usage kcu
      ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
    JOIN information_schema.referential_constraints rc
      ON tc.constraint_name = rc.constraint_name AND tc.table_schema = rc.constraint_schema
    JOIN information_schema.constraint_column_usage ccu
      ON rc.unique_constraint_name = ccu.constraint_name AND rc.constraint_schema = ccu.table_schema
    WHERE tc.constraint_type = 'FOREIGN KEY'
      AND tc.table_schema = 'mycar'
      AND ccu.table_name = 'vehiculo'
      AND ccu.column_name = 'id_vehiculo'
    ORDER BY 1
    """
)
print("=== FK → vehiculo ===")
for r in cur.fetchall():
    print(r)

for t in [
    "outbox_push_notificacion",
    "config_recordatorio_km",
    "config_recordatorio_km_usuario",
    "correccion_kilometraje",
    "lectura_kilometraje",
]:
    cur.execute("SELECT to_regclass(%s)", (f"mycar.{t}",))
    print("table", t, cur.fetchone()[0])

cur.execute(
    """
    SELECT column_name FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='outbox_push'
    ORDER BY ordinal_position
    """
)
print("outbox_push cols", [r[0] for r in cur.fetchall()])

cur.execute(
    """
    SELECT column_name FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='config_recordatorio_km'
    ORDER BY ordinal_position
    """
)
print("config_recordatorio_km cols", [r[0] for r in cur.fetchall()])

# flyway version tip
cur.execute(
    """
    SELECT version, description, installed_on, success
    FROM mycar.flyway_schema_history
    ORDER BY installed_rank DESC LIMIT 5
    """
)
print("flyway tip", cur.fetchall())
c.close()
