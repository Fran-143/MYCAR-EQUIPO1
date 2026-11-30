from pathlib import Path
import psycopg2

env = {}
for line in Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon").read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    env[k.strip()] = v.strip().strip('"').strip("'")
url = env.get("SPRING_DATASOURCE_URL") or env.get("DATABASE_URL")
if url.startswith("jdbc:"):
    url = url[5:]
c = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
cur = c.cursor()
# Sandbox activo: sin vencimiento automático
cur.execute(
    """
    UPDATE mycar.suscripcion s
       SET fin_utc = NULL
      FROM mycar.plan p
     WHERE s.id_plan = p.id_plan
       AND s.estado = 'ACTIVA'
       AND p.codigo = 'PREMIUM'
       AND s.modalidad = 'PAGO_SANDBOX'
       AND s.fin_utc IS NOT NULL
    RETURNING s.id_suscripcion, s.id_usuario
    """
)
print("SANDBOX_CLEAR_FIN", cur.fetchall())
# Prueba activa: alinear a 40 días desde inicio
cur.execute(
    """
    UPDATE mycar.suscripcion s
       SET fin_utc = s.inicio_utc + interval '40 days'
      FROM mycar.plan p
     WHERE s.id_plan = p.id_plan
       AND s.estado = 'ACTIVA'
       AND p.codigo = 'PREMIUM'
       AND s.modalidad = 'PRUEBA_GRATUITA'
    RETURNING s.id_suscripcion, s.id_usuario, s.fin_utc
    """
)
print("PRUEBA_40D", cur.fetchall())
c.commit()
c.close()
print("OK")
