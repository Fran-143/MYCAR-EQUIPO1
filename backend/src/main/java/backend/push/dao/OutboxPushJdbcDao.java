package backend.push.dao;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class OutboxPushJdbcDao {
    private final JdbcTemplate jdbc;

    public OutboxPushJdbcDao(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /**
     * Idempotente por {@code clave_idempotencia}.
     * @return id_outbox si insertó; empty si conflicto (reintento duplicado del mismo ciclo).
     */
    public Optional<Long> encolarSiNuevo(
            long usuario, Long idAlerta, Long idNotificacion,
            String categoria, String titulo, String cuerpo, String destino,
            String claveIdempotencia) {
        Long id = jdbc.query("""
                INSERT INTO mycar.outbox_push (
                    id_usuario, id_alerta, id_notificacion, categoria,
                    titulo, cuerpo, destino, estado, intentos,
                    clave_idempotencia, creado_utc, actualizado_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDIENTE', 0, ?, clock_timestamp(), clock_timestamp())
                ON CONFLICT (clave_idempotencia) DO NOTHING
                RETURNING id_outbox
                """, rs -> rs.next() ? rs.getLong(1) : null,
                usuario, idAlerta, idNotificacion, categoria, titulo, cuerpo, destino, claveIdempotencia);
        return Optional.ofNullable(id);
    }

    public void vincularAlertas(long idOutbox, List<Long> idAlertas) {
        for (Long idAlerta : idAlertas) {
            if (idAlerta == null) {
                continue;
            }
            jdbc.update("""
                    INSERT INTO mycar.outbox_push_alerta(id_outbox, id_alerta)
                    VALUES (?, ?)
                    ON CONFLICT DO NOTHING
                    """, idOutbox, idAlerta);
        }
    }

    public void vincularNotificaciones(long idOutbox, List<Long> idNotificaciones) {
        if (idNotificaciones == null) {
            return;
        }
        for (Long idNotif : idNotificaciones) {
            if (idNotif == null) {
                continue;
            }
            jdbc.update("""
                    INSERT INTO mycar.outbox_push_notificacion(id_outbox, id_notificacion)
                    VALUES (?, ?)
                    ON CONFLICT DO NOTHING
                    """, idOutbox, idNotif);
        }
    }

    public List<Long> alertasDeOutbox(long idOutbox) {
        return jdbc.queryForList("""
                SELECT id_alerta FROM mycar.outbox_push_alerta WHERE id_outbox = ?
                ORDER BY id_alerta
                """, Long.class, idOutbox);
    }

    public List<Long> notificacionesDeOutbox(long idOutbox) {
        return jdbc.queryForList("""
                SELECT id_notificacion FROM mycar.outbox_push_notificacion WHERE id_outbox = ?
                ORDER BY id_notificacion
                """, Long.class, idOutbox);
    }

    public List<OutboxFila> reclamarPendientes(int limite) {
        return jdbc.query("""
                SELECT id_outbox, id_usuario, id_alerta, id_notificacion, categoria,
                       titulo, cuerpo, destino, intentos, clave_idempotencia
                FROM mycar.outbox_push
                WHERE estado IN ('PENDIENTE', 'ERROR') AND intentos < 8
                ORDER BY creado_utc
                LIMIT ?
                FOR UPDATE SKIP LOCKED
                """, (rs, i) -> new OutboxFila(
                rs.getLong("id_outbox"),
                rs.getLong("id_usuario"),
                (Long) rs.getObject("id_alerta"),
                (Long) rs.getObject("id_notificacion"),
                rs.getString("categoria"),
                rs.getString("titulo"),
                rs.getString("cuerpo"),
                rs.getString("destino"),
                rs.getInt("intentos"),
                rs.getString("clave_idempotencia")), limite);
    }

    public void marcar(long id, String estado, String error) {
        jdbc.update("""
                UPDATE mycar.outbox_push
                SET estado = ?,
                    intentos = intentos + 1,
                    ultimo_error = ?,
                    actualizado_utc = clock_timestamp()
                WHERE id_outbox = ?
                """, estado, error, id);
    }

    /**
     * Clave diaria estable LICENCIA (sin estado): un outbox por alerta y día Lima.
     * Si ya hay PENDIENTE/ERROR con esa clave, actualiza título/cuerpo al estado más reciente.
     * Si ya está ENVIADO, no inserta.
     */
    public Optional<Long> encolarLicenciaDiaOActualizar(
            long usuario, long idAlerta, Long idNotificacion,
            String titulo, String cuerpo, String destino, LocalDate hoyLima) {
        String clave = claveLicenciaDia(idAlerta, hoyLima);
        Long id = jdbc.query("""
                INSERT INTO mycar.outbox_push (
                    id_usuario, id_alerta, id_notificacion, categoria,
                    titulo, cuerpo, destino, estado, intentos,
                    clave_idempotencia, creado_utc, actualizado_utc)
                VALUES (?, ?, ?, 'LICENCIA', ?, ?, ?, 'PENDIENTE', 0, ?, clock_timestamp(), clock_timestamp())
                ON CONFLICT (clave_idempotencia) DO UPDATE SET
                    titulo = EXCLUDED.titulo,
                    cuerpo = EXCLUDED.cuerpo,
                    destino = EXCLUDED.destino,
                    id_notificacion = COALESCE(EXCLUDED.id_notificacion, mycar.outbox_push.id_notificacion),
                    estado = CASE
                        WHEN mycar.outbox_push.estado IN ('PENDIENTE', 'ERROR') THEN 'PENDIENTE'
                        ELSE mycar.outbox_push.estado
                    END,
                    intentos = CASE
                        WHEN mycar.outbox_push.estado IN ('PENDIENTE', 'ERROR') THEN 0
                        ELSE mycar.outbox_push.intentos
                    END,
                    ultimo_error = CASE
                        WHEN mycar.outbox_push.estado IN ('PENDIENTE', 'ERROR') THEN NULL
                        ELSE mycar.outbox_push.ultimo_error
                    END,
                    actualizado_utc = clock_timestamp()
                WHERE mycar.outbox_push.estado IN ('PENDIENTE', 'ERROR')
                RETURNING id_outbox
                """, rs -> rs.next() ? rs.getLong(1) : null,
                usuario, idAlerta, idNotificacion, titulo, cuerpo, destino, clave);
        return Optional.ofNullable(id);
    }

    /** Omite otros PENDIENTE/ERROR LICENCIA de la misma alerta en el día Lima (claves legacy). */
    public int omitirHermanosLicenciaPendientes(long idOutbox, long idAlerta, LocalDate hoyLima) {
        return jdbc.update("""
                UPDATE mycar.outbox_push
                SET estado = 'OMITIDO',
                    intentos = intentos + 1,
                    ultimo_error = 'licencia_superseded_mismo_dia',
                    actualizado_utc = clock_timestamp()
                WHERE categoria = 'LICENCIA'
                  AND id_alerta = ?
                  AND id_outbox <> ?
                  AND estado IN ('PENDIENTE', 'ERROR')
                  AND (creado_utc AT TIME ZONE 'America/Lima')::date = ?
                """, idAlerta, idOutbox, hoyLima);
    }

    public boolean licenciaYaEnviadaHoy(long idAlerta, LocalDate hoyLima) {
        Boolean ok = jdbc.query("""
                SELECT EXISTS (
                    SELECT 1 FROM mycar.outbox_push
                    WHERE categoria = 'LICENCIA'
                      AND id_alerta = ?
                      AND estado = 'ENVIADO'
                      AND (actualizado_utc AT TIME ZONE 'America/Lima')::date = ?
                )
                """, rs -> rs.next() && rs.getBoolean(1), idAlerta, hoyLima);
        return Boolean.TRUE.equals(ok);
    }

    public void actualizarContenido(long idOutbox, String titulo, String cuerpo, String destino) {
        jdbc.update("""
                UPDATE mycar.outbox_push
                SET titulo = ?, cuerpo = ?, destino = ?, actualizado_utc = clock_timestamp()
                WHERE id_outbox = ?
                """, titulo, cuerpo, destino, idOutbox);
    }

    public static String claveLicenciaDia(long idAlerta, LocalDate hoyLima) {
        return "LIC:" + idAlerta + ":" + hoyLima;
    }

    public record OutboxFila(
            long idOutbox,
            long idUsuario,
            Long idAlerta,
            Long idNotificacion,
            String categoria,
            String titulo,
            String cuerpo,
            String destino,
            int intentos,
            String claveIdempotencia) {
    }
}
