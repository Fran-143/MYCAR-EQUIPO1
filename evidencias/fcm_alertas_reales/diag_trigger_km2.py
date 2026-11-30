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
    SELECT t.tgname, pg_get_triggerdef(t.oid)
    FROM pg_trigger t
    WHERE t.tgrelid = 'mycar.lectura_kilometraje'::regclass AND NOT t.tgisinternal
    """
)
for r in cur.fetchall():
    print(r[0])
    print(r[1])
    print("---")
c.close()
