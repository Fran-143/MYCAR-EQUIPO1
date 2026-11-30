import psycopg2
from pathlib import Path

env = {}
for line in Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon").read_text(encoding="utf-8").splitlines():
    s = line.strip()
    if not s or s.startswith("#") or "=" not in s:
        continue
    k, v = s.split("=", 1)
    env[k.strip()] = v.strip()
url = env["SPRING_DATASOURCE_URL"]
if url.startswith("jdbc:"):
    url = url[5:]
conn = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
cur = conn.cursor()
cur.execute(
    """
    SELECT c.conname,
           c.confdeltype,
           pg_get_constraintdef(c.oid) AS def
    FROM pg_constraint c
    WHERE c.confrelid = 'mycar.vehiculo'::regclass
      AND c.contype = 'f'
    ORDER BY 1
    """
)
delmap = {"a": "NO ACTION", "r": "RESTRICT", "c": "CASCADE", "n": "SET NULL", "d": "SET DEFAULT"}
for name, d, definition in cur.fetchall():
    print(f"{name}\t{delmap.get(d, d)}\t{definition[:160]}")
cur.execute(
    """
    SELECT indexname, indexdef FROM pg_indexes
    WHERE schemaname='mycar' AND tablename='vehiculo'
      AND (indexdef ILIKE '%UNIQUE%' OR indexdef ILIKE '%placa%' OR indexdef ILIKE '%vin%')
    ORDER BY 1
    """
)
print("--- indexes ---")
for n, d in cur.fetchall():
    print(n, "=>", d[:200])
conn.close()
