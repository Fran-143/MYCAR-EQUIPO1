"""Configura PREMIUM para simulación académica (sin cobro real)."""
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
    UPDATE mycar.plan
    SET precio_demo = 1.00,
        moneda = 'PEN',
        periodicidad = 'MENSUAL',
        descripcion_beneficios = 'Premium simulado — proyecto académico (sin cobro real). Hasta 20 vehículos registrados.',
        contratacion_sandbox_habilitada = TRUE
    WHERE codigo = 'PREMIUM'
    RETURNING id_plan, codigo, precio_demo, moneda, periodicidad, contratacion_sandbox_habilitada, max_vehiculos_registrados
    """
)
print("updated", cur.fetchone())
c.commit()
c.close()
