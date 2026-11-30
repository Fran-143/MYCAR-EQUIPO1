"""Aplica V54 en Neon (Flyway desactivado en Render). Solo funciones de trigger."""
from pathlib import Path
import psycopg2

raiz = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk")
sql = (raiz / "backend/src/main/resources/db/mvp/V54__rf62_purga_triggers_km_historial.sql").read_text(encoding="utf-8")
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
cur.execute(sql)
# Registrar en flyway_schema_history si no existe
cur.execute(
    """
    SELECT 1 FROM mycar.flyway_schema_history WHERE version = '54'
    """
)
if cur.fetchone() is None:
    cur.execute(
        """
        INSERT INTO mycar.flyway_schema_history(
            installed_rank, version, description, type, script, checksum,
            installed_by, installed_on, execution_time, success
        )
        SELECT COALESCE(MAX(installed_rank), 0) + 1, '54',
               'rf62 purga triggers km historial', 'SQL',
               'V54__rf62_purga_triggers_km_historial.sql', NULL,
               current_user, clock_timestamp(), 0, TRUE
        FROM mycar.flyway_schema_history
        """
    )
    print("flyway 54 registered")
else:
    print("flyway 54 already present")
c.commit()
# smoke: DELETE permitido con flag
cur.execute("SELECT set_config('mycar.rf62_purga', '1', true)")
print("V54 OK")
c.close()
