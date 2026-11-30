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
    SELECT pg_get_functiondef(p.oid)
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'mycar' AND p.proname = 'tr_lectura_inmutable'
    """
)
print(cur.fetchone()[0])
cur.execute(
    """
    SELECT tgname, tgenabled
    FROM pg_trigger
    WHERE tgrelid = 'mycar.lectura_kilometraje'::regclass AND NOT tgisinternal
    """
)
print("triggers", cur.fetchall())
cur.execute(
    """
    SELECT to_regclass('mycar.correccion_lectura_kilometraje')
    """
)
print("correccion table", cur.fetchone())
c.close()
