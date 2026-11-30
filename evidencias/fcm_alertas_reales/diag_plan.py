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
cur.execute(
    """
    SELECT column_name FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='plan' ORDER BY 1
    """
)
print("plan cols", [r[0] for r in cur.fetchall()])
cur.execute("SELECT * FROM mycar.plan")
print("plan rows", cur.fetchall())
cur.execute(
    """
    SELECT column_name FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='suscripcion' ORDER BY 1
    """
)
print("sus cols", [r[0] for r in cur.fetchall()])
cur.execute("SELECT * FROM mycar.suscripcion WHERE id_usuario=19")
print("sus 19", cur.fetchall())
c.close()
