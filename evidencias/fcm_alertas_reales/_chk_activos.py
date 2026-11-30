from pathlib import Path
import psycopg2
env={}
for line in Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon").read_text(encoding="utf-8").splitlines():
    line=line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k,v=line.split("=",1); env[k.strip()]=v.strip().strip('"').strip("'")
url=env.get("SPRING_DATASOURCE_URL"); url=url[5:] if url.startswith("jdbc:") else url
c=psycopg2.connect(url,user=env["SPRING_DATASOURCE_USERNAME"],password=env["SPRING_DATASOURCE_PASSWORD"])
cur=c.cursor()
cur.execute("""
SELECT u.correo,
  count(*) FILTER (WHERE v.estado_vehiculo='ACTIVO') AS activos,
  count(*) AS vigentes
FROM mycar.usuario u
JOIN mycar.vehiculo v ON v.id_usuario=u.id_usuario AND COALESCE(v.estado_registro,'VIGENTE')='VIGENTE'
JOIN mycar.suscripcion s ON s.id_usuario=u.id_usuario AND s.estado='ACTIVA'
JOIN mycar.plan p ON p.id_plan=s.id_plan AND p.codigo='FREE'
WHERE u.correo IN ('shuamanihuallpa@gmail.com','iqppxnsc@guerrillamailblock.com','usuario.pruebas.mycar@example.com')
GROUP BY u.correo
""")
print(cur.fetchall()); c.close()
