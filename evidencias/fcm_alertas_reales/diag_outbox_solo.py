from pathlib import Path
import psycopg2
env={}
for line in Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon").read_text(encoding="utf-8").splitlines():
    s=line.strip()
    if s and not s.startswith("#") and "=" in s:
        k,v=s.split("=",1); env[k.strip()]=v.strip()
url=env["SPRING_DATASOURCE_URL"]
if url.startswith("jdbc:"): url=url[5:]
c=psycopg2.connect(url,user=env["SPRING_DATASOURCE_USERNAME"],password=env["SPRING_DATASOURCE_PASSWORD"])
cur=c.cursor()
cur.execute("SELECT estado, COUNT(*) FROM mycar.outbox_push GROUP BY 1 ORDER BY 1")
print("por_estado", cur.fetchall())
cur.execute("""
SELECT id_outbox, id_usuario, id_alerta, categoria, estado, intentos,
       left(coalesce(ultimo_error,''),80), left(clave_idempotencia,70), creado_utc
FROM mycar.outbox_push ORDER BY id_outbox DESC LIMIT 15
""")
print("recientes:")
for r in cur.fetchall():
    print(r)
c.close()
