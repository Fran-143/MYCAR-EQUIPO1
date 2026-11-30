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
vid = 15
checks = [
    ("vehiculo", "SELECT id_vehiculo, placa, estado_registro, estado_vehiculo, es_principal FROM mycar.vehiculo WHERE id_vehiculo=%s"),
    ("alerta", "SELECT count(*) FROM mycar.alerta WHERE id_vehiculo=%s"),
    ("historial", "SELECT count(*) FROM mycar.historial_alerta h JOIN mycar.alerta a ON a.id_alerta=h.id_alerta WHERE a.id_vehiculo=%s"),
    ("notificacion", "SELECT count(*) FROM mycar.notificacion WHERE id_vehiculo=%s"),
    ("mantenimiento", "SELECT count(*) FROM mycar.mantenimiento WHERE id_vehiculo=%s"),
    ("lectura", "SELECT count(*) FROM mycar.lectura_kilometraje WHERE id_vehiculo=%s"),
    ("correccion", "SELECT count(*) FROM mycar.correccion_lectura_kilometraje WHERE id_vehiculo=%s"),
    ("config_rf43", "SELECT count(*) FROM mycar.config_recordatorio_km WHERE id_vehiculo=%s"),
    ("soat", "SELECT count(*) FROM mycar.soat WHERE id_vehiculo=%s"),
    ("tive", "SELECT count(*) FROM mycar.tive WHERE id_vehiculo=%s"),
    ("outbox_alerta", """SELECT count(*) FROM mycar.outbox_push o
        WHERE o.id_alerta IN (SELECT id_alerta FROM mycar.alerta WHERE id_vehiculo=%s)
           OR o.estado IN ('PENDIENTE','ERROR') AND o.clave_idempotencia LIKE '%%' """),
]
print("=== post-elim id=15 ===")
for name, sql in checks:
    try:
        if "%s" in sql:
            cur.execute(sql, (vid,))
        else:
            cur.execute(sql)
        print(name, cur.fetchall())
    except Exception as e:
        print(name, "ERR", e)
        c.rollback()

cur.execute(
    """
    SELECT id_outbox, estado, ultimo_error, clave_idempotencia, id_alerta, id_notificacion
    FROM mycar.outbox_push
    WHERE id_usuario=19 AND (
      id_alerta IN (SELECT id_alerta FROM mycar.alerta WHERE id_vehiculo=15)
      OR id_notificacion IN (SELECT id_notificacion FROM mycar.notificacion WHERE id_vehiculo=15)
      OR (estado IN ('PENDIENTE','ERROR') AND actualizado_utc > now() - interval '1 day')
    )
    ORDER BY id_outbox DESC LIMIT 20
    """
)
print("outbox related", cur.fetchall())

cur.execute(
    """
    SELECT id_vehiculo, placa, COALESCE(estado_registro,'VIGENTE'), es_principal
    FROM mycar.vehiculo WHERE id_usuario=19 ORDER BY id_vehiculo
    """
)
print("all veh", cur.fetchall())

cur.execute(
    """
    SELECT estado_recordatorios FROM mycar.config_recordatorio_km_usuario WHERE id_usuario=19
    """
)
print("rf43 global", cur.fetchall())

cur.execute(
    """
    SELECT permiso_dispositivo, mantenimiento, kilometraje
    FROM mycar.preferencia_notificacion WHERE id_usuario=19
    """
)
print("rf48", cur.fetchall())

# orphans: notifs pointing to missing alertas of deleted
cur.execute(
    """
    SELECT count(*) FROM mycar.notificacion n
    WHERE n.id_vehiculo=15 OR n.id_alerta IN (
      SELECT id_alerta FROM mycar.alerta WHERE id_vehiculo=15
    )
    """
)
print("orphan notifs 15", cur.fetchone())
c.close()
