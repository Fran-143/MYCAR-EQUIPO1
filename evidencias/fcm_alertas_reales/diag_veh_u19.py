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
    SELECT id_vehiculo, placa, marca, modelo, estado_vehiculo,
           COALESCE(estado_registro,'VIGENTE'), es_principal,
           (SELECT count(*) FROM mycar.alerta a WHERE a.id_vehiculo=v.id_vehiculo) AS alertas,
           (SELECT count(*) FROM mycar.lectura_kilometraje l WHERE l.id_vehiculo=v.id_vehiculo) AS lecturas,
           (SELECT count(*) FROM mycar.mantenimiento m WHERE m.id_vehiculo=v.id_vehiculo) AS mant,
           (SELECT count(*) FROM mycar.notificacion n WHERE n.id_vehiculo=v.id_vehiculo) AS notifs,
           (SELECT count(*) FROM mycar.config_recordatorio_km c WHERE c.id_vehiculo=v.id_vehiculo) AS rf43
    FROM mycar.vehiculo v
    WHERE id_usuario=19
    ORDER BY id_vehiculo
    """
)
print("=== vehiculos u19 ===")
for r in cur.fetchall():
    print(r)
cur.execute(
    """
    SELECT plan_codigo, limite_vehiculos
    FROM mycar.suscripcion s
    JOIN mycar.plan p ON p.id_plan = s.id_plan
    WHERE s.id_usuario=19
    """
)
print("suscripcion", cur.fetchall())
c.close()
