import psycopg2
from pathlib import Path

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
for t in [
    "soat_cambio",
    "historial_alerta",
    "outbox_push_notificacion",
    "repuesto_usado",
    "mantenimiento_repuesto",
    "correccion_kilometraje",
    "config_recordatorio_km",
]:
    cur.execute("SELECT to_regclass(%s)", (f"mycar.{t}",))
    print(t, cur.fetchone()[0])
cur.execute(
    """
    SELECT column_name, is_nullable
    FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='solicitud_soporte' AND column_name='id_vehiculo'
    """
)
print("soporte", cur.fetchall())
cur.execute(
    """
    SELECT table_name FROM information_schema.tables
    WHERE table_schema='mycar' AND table_name ILIKE '%repuesto%'
    """
)
print("repuesto tables", cur.fetchall())
c.close()
