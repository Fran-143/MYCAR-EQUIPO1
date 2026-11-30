"""Aplica V53 en Neon (índices parciales + auditoría). No borra datos de usuarios."""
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
sql = (raiz / "backend/src/main/resources/db/mvp/V53__rf62_eliminacion_definitiva_vehiculo.sql").read_text(encoding="utf-8")
c = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
c.autocommit = False
cur = c.cursor()
try:
    cur.execute(sql)
    # Registrar en flyway_schema_history si existe y aún no está V53
    cur.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables
            WHERE table_schema = 'mycar' AND table_name = 'flyway_schema_history'
        )
        """
    )
    if cur.fetchone()[0]:
        cur.execute("SELECT 1 FROM mycar.flyway_schema_history WHERE version = '53'")
        if cur.fetchone() is None:
            cur.execute(
                """
                INSERT INTO mycar.flyway_schema_history (
                    installed_rank, version, description, type, script,
                    checksum, installed_by, installed_on, execution_time, success
                )
                SELECT
                    COALESCE(MAX(installed_rank), 0) + 1,
                    '53',
                    'rf62 eliminacion definitiva vehiculo',
                    'SQL',
                    'V53__rf62_eliminacion_definitiva_vehiculo.sql',
                    NULL,
                    current_user,
                    now(),
                    0,
                    TRUE
                FROM mycar.flyway_schema_history
                """
            )
            print("flyway_schema_history: inserted 53")
        else:
            print("flyway_schema_history: 53 already present")
    cur.execute(
        """
        SELECT indexname FROM pg_indexes
        WHERE schemaname='mycar' AND indexname IN ('uq_vehiculo_placa_vigente','uq_vehiculo_vin_vigente')
        ORDER BY 1
        """
    )
    print("indexes", cur.fetchall())
    cur.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema='mycar' AND table_name='auditoria_vehiculo_eliminacion'
          AND column_name='placa_snapshot'
        """
    )
    print("placa_snapshot", cur.fetchall())
    c.commit()
    print("V53 OK")
except Exception:
    c.rollback()
    raise
finally:
    c.close()
