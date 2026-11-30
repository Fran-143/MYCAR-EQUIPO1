package backend.cuentas;

import backend.localtest.SimulatedMailInbox;
import backend.registro.verificacion.MailGateway;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

/**
 * Política central de restricciones de recuperación.
 * <ul>
 *   <li>RF03 ({@code RECUPERAR_CONTRASENA}): máx. 3 solicitudes de código por ciclo → 1h/2h/4h/24h.</li>
 *   <li>RF51 ({@code REACTIVAR_CUENTA}): 5 contraseñas incorrectas → 1h/2h/4h; correo solo al activar 4h.
 *       Solicitudes repetidas (5/h) → correo informativo independiente (máx. 1/24h).</li>
 * </ul>
 * No modifica {@code estado_cuenta} ni la suspensión administrativa.
 */
@Service
public class RestriccionRecuperacionService {
    private static final Logger log = LoggerFactory.getLogger(RestriccionRecuperacionService.class);

    private static final int MAX_SOLICITUDES_CICLO_RF03 = 3;
    private static final Duration[] BLOQUEOS_RF03 = {
            Duration.ofHours(1),
            Duration.ofHours(2),
            Duration.ofHours(4),
            Duration.ofHours(24)
    };

    private static final int MAX_PASSWORD_FALLIDOS_RF51 = 5;
    private static final Duration[] BLOQUEOS_PASSWORD_RF51 = {
            Duration.ofHours(1),
            Duration.ofHours(2),
            Duration.ofHours(4)
    };

    private static final int UMBRAL_SOLICITUDES_RF51 = 5;
    private static final Duration VENTANA_SOLICITUDES_RF51 = Duration.ofHours(1);
    private static final Duration COOLDOWN_ALERTA_SOLICITUDES_RF51 = Duration.ofHours(24);

    private static final String TIPO_ALERTA_RF03 = "RECUPERACION_BLOQUEO";
    private static final String TIPO_ALERTA_RF51_4H = "RF51_BLOQUEO_4H";
    private static final String TIPO_ALERTA_RF51_SOLICITUDES = "RF51_SOLICITUDES_REPETIDAS";

    private final JdbcTemplate jdbc;
    private final MailGateway mail;
    private final ObjectProvider<SimulatedMailInbox> inbox;

    public RestriccionRecuperacionService(JdbcTemplate jdbc, MailGateway mail,
            ObjectProvider<SimulatedMailInbox> inbox) {
        this.jdbc = jdbc;
        this.mail = mail;
        this.inbox = inbox;
    }

    public record EstadoRestriccion(
            int solicitudesCiclo,
            int intentosFallidosCiclo,
            int nivelBloqueo,
            Instant bloqueadoHasta,
            String finalidad
    ) {
        public boolean bloqueado(Instant now) {
            return bloqueadoHasta != null && now.isBefore(bloqueadoHasta);
        }
    }

    /** Compat RF03: restricción de recuperar contraseña. */
    public Optional<EstadoRestriccion> estado(long userId) {
        return estado(userId, CuentaEstados.FINALIDAD_RECUPERAR);
    }

    public Optional<EstadoRestriccion> estado(long userId, String finalidad) {
        return jdbc.query("""
                SELECT solicitudes_ciclo, intentos_fallidos_ciclo, nivel_bloqueo, bloqueado_hasta_utc, finalidad
                  FROM mycar.restriccion_recuperacion
                 WHERE id_usuario=? AND finalidad=?
                """, (r, n) -> new EstadoRestriccion(
                r.getInt(1), r.getInt(2), r.getInt(3),
                r.getTimestamp(4) == null ? null : r.getTimestamp(4).toInstant(),
                r.getString(5)), userId, finalidad).stream().findFirst();
    }

    /** Cualquier restricción temporal activa (RF03 o RF51) para listados admin. */
    public Optional<EstadoRestriccion> estadoActivoCualquiera(long userId, Instant now) {
        Optional<EstadoRestriccion> rf51 = estado(userId, CuentaEstados.FINALIDAD_REACTIVAR)
                .filter(e -> e.bloqueado(now));
        if (rf51.isPresent()) return rf51;
        return estado(userId, CuentaEstados.FINALIDAD_RECUPERAR).filter(e -> e.bloqueado(now));
    }

    /** Lanza BLOQUEO_RECUPERACION si aplica; si no, registra la solicitud RF03 y puede activar bloqueo. */
    @Transactional
    public void registrarSolicitudOBloquear(long userId, String correo, Instant now, String origenHuella) {
        String finalidad = CuentaEstados.FINALIDAD_RECUPERAR;
        ensureRow(userId, finalidad, now);
        var row = lockRow(userId, finalidad);

        int solicitudes = row.solicitudesCiclo();
        int nivel = row.nivelBloqueo();
        Instant bloqueadoHasta = row.bloqueadoHasta();
        Instant alertaHasta = row.alertaEnviadaHasta();

        if (bloqueadoHasta != null && now.isBefore(bloqueadoHasta)) {
            throw bloqueo(finalidad, bloqueadoHasta, nivel);
        }

        Instant nuevoBloqueo = bloqueadoHasta;
        if (bloqueadoHasta != null && !now.isBefore(bloqueadoHasta)) {
            solicitudes = 0;
            nuevoBloqueo = null;
        }

        solicitudes += 1;
        int nuevoNivel = nivel;
        boolean activarBloqueo = solicitudes >= MAX_SOLICITUDES_CICLO_RF03;
        if (activarBloqueo) {
            nuevoNivel = nivel + 1;
            Duration d = BLOQUEOS_RF03[Math.min(nuevoNivel - 1, BLOQUEOS_RF03.length - 1)];
            nuevoBloqueo = now.plus(d);
            solicitudes = 0;
        }

        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion
                   SET solicitudes_ciclo=?, nivel_bloqueo=?, bloqueado_hasta_utc=?,
                       ultima_solicitud_utc=?, actualizado_utc=?
                 WHERE id_usuario=? AND finalidad=?
                """, solicitudes, nuevoNivel, utc(nuevoBloqueo), utc(now), utc(now), userId, finalidad);

        jdbc.update("""
                INSERT INTO mycar.evento_restriccion_recuperacion(
                    id_usuario, tipo, nivel, bloqueado_hasta_utc, origen_huella, creado_utc)
                VALUES (?,?,?,?,?,?)
                """, userId, activarBloqueo ? "BLOQUEO_PROGRESIVO" : "SOLICITUD_CODIGO",
                nuevoNivel, utc(nuevoBloqueo), origenHuella, utc(now));

        if (activarBloqueo && nuevoBloqueo != null) {
            enviarAlertaRf03(userId, correo, nuevoBloqueo, alertaHasta, now);
        }
    }

    /**
     * Rechaza si hay bloqueo temporal RF51 vigente.
     * Solo lectura: no inserta filas aquí para no bloquear {@code REQUIRES_NEW} posteriores.
     */
    public void exigirSinBloqueoRf51(long userId, Instant now) {
        estado(userId, CuentaEstados.FINALIDAD_REACTIVAR).ifPresent(e -> {
            if (e.bloqueado(now)) {
                throw bloqueo(CuentaEstados.FINALIDAD_REACTIVAR, e.bloqueadoHasta(), e.nivelBloqueo());
            }
        });
    }

    public record ResultadoIntentoPassword(boolean bloqueoActivado, Instant bloqueadoHasta, int nivelBloqueo) { }

    /**
     * Registra contraseña incorrecta en RF51. Al llegar a 5 intentos activa bloqueo progresivo 1h/2h/4h.
     * Al activar un bloqueo envía correo de seguridad (como el aviso de login), con texto reforzado en 4h.
     * Debe invocarse fuera de una TX del caller que vaya a hacer rollback (p. ej. sin @Transactional en iniciar).
     */
    @Transactional
    public ResultadoIntentoPassword registrarPasswordFallidaRf51(
            long userId, String correo, Instant now, String origenHuella) {
        String finalidad = CuentaEstados.FINALIDAD_REACTIVAR;
        ensureRow(userId, finalidad, now);
        var row = lockRow(userId, finalidad);

        if (row.bloqueadoHasta() != null && now.isBefore(row.bloqueadoHasta())) {
            return new ResultadoIntentoPassword(true, row.bloqueadoHasta(), row.nivelBloqueo());
        }

        int intentos = row.intentosFallidosCiclo();
        int nivel = row.nivelBloqueo();
        Instant nuevoBloqueo = null;
        if (row.bloqueadoHasta() != null && !now.isBefore(row.bloqueadoHasta())) {
            // Venció el bloqueo: se permite un nuevo ciclo; se conserva el nivel de escalamiento.
            intentos = 0;
        }

        intentos += 1;
        int nuevoNivel = nivel;
        boolean activarBloqueo = intentos >= MAX_PASSWORD_FALLIDOS_RF51;
        if (activarBloqueo) {
            nuevoNivel = nivel + 1;
            int idx = Math.min(nuevoNivel - 1, BLOQUEOS_PASSWORD_RF51.length - 1);
            nuevoBloqueo = now.plus(BLOQUEOS_PASSWORD_RF51[idx]);
            intentos = 0;
        }

        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion
                   SET intentos_fallidos_ciclo=?, nivel_bloqueo=?, bloqueado_hasta_utc=?,
                       actualizado_utc=?
                 WHERE id_usuario=? AND finalidad=?
                """, intentos, nuevoNivel, utc(nuevoBloqueo), utc(now), userId, finalidad);

        jdbc.update("""
                INSERT INTO mycar.evento_restriccion_recuperacion(
                    id_usuario, tipo, nivel, bloqueado_hasta_utc, origen_huella, creado_utc)
                VALUES (?,?,?,?,?,?)
                """, userId,
                activarBloqueo ? "BLOQUEO_PASSWORD_RF51" : "PASSWORD_FALLIDA_RF51",
                nuevoNivel, utc(nuevoBloqueo), origenHuella, utc(now));

        if (activarBloqueo && nuevoBloqueo != null) {
            Duration duracion = BLOQUEOS_PASSWORD_RF51[Math.min(nuevoNivel - 1, BLOQUEOS_PASSWORD_RF51.length - 1)];
            enviarAlertaIntentosFallidosRf51(userId, correo, nuevoBloqueo, duracion, now);
            return new ResultadoIntentoPassword(true, nuevoBloqueo, nuevoNivel);
        }
        return new ResultadoIntentoPassword(false, null, nuevoNivel);
    }

    /** Mensaje/HTTP de bloqueo temporal RF51 (minutos restantes incluidos). */
    public CuentaException excepcionBloqueoRf51(Instant hasta, int nivel) {
        return bloqueo(CuentaEstados.FINALIDAD_REACTIVAR, hasta, nivel);
    }

    /**
     * Registra una solicitud válida de inicio/reenvío RF51 y, si hay ≥5 en 1h,
     * envía un único aviso informativo (máx. 1 cada 24h por cuenta).
     */
    @Transactional
    public void registrarSolicitudRf51YAlertarSiRepetida(long userId, String correo, Instant now, String origenHuella) {
        String finalidad = CuentaEstados.FINALIDAD_REACTIVAR;
        ensureRow(userId, finalidad, now);
        var row = lockRow(userId, finalidad);
        if (row.bloqueadoHasta() != null && now.isBefore(row.bloqueadoHasta())) {
            throw bloqueo(finalidad, row.bloqueadoHasta(), row.nivelBloqueo());
        }

        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion
                   SET solicitudes_ciclo = solicitudes_ciclo + 1,
                       ultima_solicitud_utc=?, actualizado_utc=?
                 WHERE id_usuario=? AND finalidad=?
                """, utc(now), utc(now), userId, finalidad);

        jdbc.update("""
                INSERT INTO mycar.evento_restriccion_recuperacion(
                    id_usuario, tipo, nivel, bloqueado_hasta_utc, origen_huella, creado_utc)
                VALUES (?,'SOLICITUD_REACTIVACION',NULL,NULL,?,?)
                """, userId, origenHuella, utc(now));

        Instant desde = now.minus(VENTANA_SOLICITUDES_RF51);
        Integer enVentana = jdbc.queryForObject("""
                SELECT count(*) FROM mycar.evento_restriccion_recuperacion
                 WHERE id_usuario=? AND tipo='SOLICITUD_REACTIVACION' AND creado_utc >= ?
                """, Integer.class, userId, utc(desde));
        if (enVentana != null && enVentana >= UMBRAL_SOLICITUDES_RF51) {
            enviarAlertaSolicitudesRepetidasRf51(userId, correo, now);
        }
    }

    @Transactional
    public void reiniciarTrasRestablecimiento(long userId, Instant now) {
        String finalidad = CuentaEstados.FINALIDAD_RECUPERAR;
        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion
                   SET solicitudes_ciclo=0, intentos_fallidos_ciclo=0, nivel_bloqueo=0,
                       bloqueado_hasta_utc=NULL, alerta_enviada_hasta=NULL, actualizado_utc=?
                 WHERE id_usuario=? AND finalidad=?
                """, utc(now), userId, finalidad);
        jdbc.update("""
                INSERT INTO mycar.evento_restriccion_recuperacion(
                    id_usuario, tipo, nivel, bloqueado_hasta_utc, origen_huella, creado_utc)
                VALUES (?,'REINICIO_TRAS_RESTABLECIMIENTO',0,NULL,NULL,?)
                """, userId, utc(now));
    }

    private void ensureRow(long userId, String finalidad, Instant now) {
        jdbc.update("""
                INSERT INTO mycar.restriccion_recuperacion(id_usuario, finalidad, actualizado_utc)
                VALUES (?,?,?)
                ON CONFLICT (id_usuario, finalidad) DO NOTHING
                """, userId, finalidad, utc(now));
    }

    private record RowLock(
            int solicitudesCiclo,
            int intentosFallidosCiclo,
            int nivelBloqueo,
            Instant bloqueadoHasta,
            Instant alertaEnviadaHasta
    ) { }

    private RowLock lockRow(long userId, String finalidad) {
        return jdbc.query("""
                SELECT solicitudes_ciclo, intentos_fallidos_ciclo, nivel_bloqueo,
                       bloqueado_hasta_utc, alerta_enviada_hasta
                  FROM mycar.restriccion_recuperacion
                 WHERE id_usuario=? AND finalidad=?
                 FOR UPDATE
                """, (r, n) -> new RowLock(
                r.getInt(1), r.getInt(2), r.getInt(3),
                r.getTimestamp(4) == null ? null : r.getTimestamp(4).toInstant(),
                r.getTimestamp(5) == null ? null : r.getTimestamp(5).toInstant()
        ), userId, finalidad).stream().findFirst().orElseThrow();
    }

    private CuentaException bloqueo(String finalidad, Instant hasta, int nivel) {
        Map<String, Object> extras = new LinkedHashMap<>();
        extras.put("bloqueadoHastaUtc", hasta.toString());
        extras.put("nivelBloqueo", nivel);
        extras.put("finalidad", finalidad);
        extras.put("loginPermitido", CuentaEstados.FINALIDAD_RECUPERAR.equals(finalidad));
        long minutos = Math.max(1L, Duration.between(Instant.now(), hasta).toMinutes());
        extras.put("minutosRestantes", minutos);
        String msg;
        if (CuentaEstados.FINALIDAD_REACTIVAR.equals(finalidad)) {
            msg = "Tu cuenta está bloqueada temporalmente por intentos fallidos. "
                    + "Se desbloqueará en aproximadamente " + minutos + " minutos.";
        } else {
            msg = "Recuperación temporalmente bloqueada. Puedes iniciar sesión con tu contraseña actual.";
        }
        return CuentaException.bloqueoRecuperacion(msg, extras);
    }

    private void enviarAlertaRf03(long userId, String correo, Instant hasta, Instant alertaHasta, Instant now) {
        if (!insertAlertaDedup(userId, TIPO_ALERTA_RF03, hasta.toString(), now)) return;
        if (alertaHasta != null && alertaHasta.equals(hasta)) return;
        String when = DateTimeFormatter.ISO_OFFSET_DATE_TIME.format(hasta.atOffset(ZoneOffset.UTC));
        String body = """
                Hola:

                Detectamos múltiples solicitudes de códigos de recuperación de contraseña para tu cuenta de MyCar.
                Por seguridad, hemos bloqueado temporalmente la solicitud de nuevos códigos.

                Podrás volver a solicitar un código a partir de: %s.

                Si tú no realizaste estas solicitudes, es posible que otra persona esté intentando recuperar el acceso a tu cuenta.
                Te recomendamos contactar con Soporte MyCar.

                Importante: tu cuenta no está suspendida. Puedes seguir iniciando sesión con tu contraseña actual.

                Equipo de MyCar
                """.formatted(when);
        despacharCorreo(userId, correo, "MyCar — Alerta de bloqueo de recuperación",
                "ALERTA_BLOQUEO_RECUPERACION", body, "rf03-alerta/" + userId + "/" + hasta.toEpochMilli(), now);
        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion SET alerta_enviada_hasta=?
                 WHERE id_usuario=? AND finalidad=?
                """, utc(hasta), userId, CuentaEstados.FINALIDAD_RECUPERAR);
    }

    /** Aviso al titular cuando se activa un bloqueo por contraseñas incorrectas (análogo al de login). */
    private void enviarAlertaIntentosFallidosRf51(
            long userId, String correo, Instant hasta, Duration duracion, Instant now) {
        boolean es4h = duracion.equals(Duration.ofHours(4));
        String tipo = es4h ? TIPO_ALERTA_RF51_4H : TIPO_ALERTA_RF03;
        if (!insertAlertaDedup(userId, tipo, hasta.toString(), now)) {
            log.info("alerta_rf51_intentos_duplicada userId={} tipo={}", userId, tipo);
            return;
        }
        String when = DateTimeFormatter.ISO_OFFSET_DATE_TIME.format(hasta.atOffset(ZoneOffset.UTC));
        long horas = Math.max(1L, duracion.toHours());
        String body;
        String asunto;
        String tipoInbox;
        if (es4h) {
            asunto = "MyCar | Alerta de seguridad en tu cuenta";
            tipoInbox = "ALERTA_RF51_BLOQUEO_4H";
            body = """
                    Hola:

                    Detectamos múltiples intentos incorrectos de contraseña durante el proceso de recuperación de tu cuenta MyCar.
                    Por seguridad, hemos bloqueado temporalmente nuevos intentos de recuperación durante cuatro horas.

                    ¿Fuiste tú quien intentó recuperar la cuenta?

                    Si reconoces esta actividad, podrás volver a intentarlo cuando termine el período de bloqueo.
                    Si no reconoces estos intentos, te recomendamos comunicarte con el soporte oficial de MyCar.

                    Este aviso se envía para ayudarte a identificar actividades inusuales relacionadas con tu cuenta.

                    Equipo MyCar.
                    """;
        } else {
            asunto = "MyCar | Alerta de seguridad en tu cuenta";
            tipoInbox = "ALERTA_RF51_INTENTOS_FALLIDOS";
            body = """
                    Hola:

                    Detectamos varios intentos fallidos de contraseña al intentar recuperar tu cuenta MyCar.
                    Por seguridad, el acceso a la recuperación quedó bloqueado temporalmente (aproximadamente %d hora(s)).

                    Podrás volver a intentarlo a partir de: %s.

                    Si no reconoces esta actividad, es posible que otra persona esté intentando acceder a tu cuenta.
                    Te recomendamos comunicarte con el soporte oficial de MyCar.

                    Equipo MyCar.
                    """.formatted(horas, when);
        }
        despacharCorreo(userId, correo, asunto, tipoInbox, body,
                "rf51-intentos/" + userId + "/" + hasta.toEpochMilli(), now);
        jdbc.update("""
                UPDATE mycar.restriccion_recuperacion SET alerta_enviada_hasta=?
                 WHERE id_usuario=? AND finalidad=?
                """, utc(hasta), userId, CuentaEstados.FINALIDAD_REACTIVAR);
    }

    private void enviarAlertaSolicitudesRepetidasRf51(long userId, String correo, Instant now) {
        long bucket = now.getEpochSecond() / COOLDOWN_ALERTA_SOLICITUDES_RF51.getSeconds();
        String ventana = "rf51-sol/" + bucket;
        if (!insertAlertaDedup(userId, TIPO_ALERTA_RF51_SOLICITUDES, ventana, now)) {
            log.info("alerta_rf51_solicitudes_duplicada userId={}", userId);
            return;
        }
        String body = """
                Hola:

                Hemos detectado varias solicitudes recientes para recuperar el acceso a tu cuenta MyCar.

                ¿Eres tú quien está solicitando recuperar tu cuenta?

                Si reconoces estas solicitudes, puedes continuar con el proceso de recuperación siguiendo las indicaciones de MyCar.
                Si no has solicitado recuperar tu cuenta, te recomendamos comunicarte con el soporte oficial de MyCar.

                Por tu seguridad, no compartas tus contraseñas ni códigos de verificación con otras personas.

                Equipo MyCar.
                """;
        despacharCorreo(userId, correo, "MyCar | ¿Solicitaste recuperar tu cuenta?",
                "ALERTA_RF51_SOLICITUDES_REPETIDAS", body,
                "rf51-solicitudes/" + userId + "/" + ventana, now);
    }

    private boolean insertAlertaDedup(long userId, String tipo, String ventanaClave, Instant now) {
        var ids = jdbc.query("""
                INSERT INTO mycar.alerta_seguridad_enviada(id_usuario, tipo_evento, ventana_clave, enviado_utc)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (id_usuario, tipo_evento, ventana_clave) DO NOTHING
                RETURNING id_alerta
                """, (r, n) -> r.getInt(1), userId, tipo, ventanaClave, utc(now));
        return !ids.isEmpty();
    }

    private void despacharCorreo(long userId, String correo, String asunto, String tipoInbox,
            String body, String idempotencyKey, Instant now) {
        try {
            mail.send(new MailGateway.Message(correo, body, idempotencyKey));
        } catch (RuntimeException ex) {
            log.warn("alerta_seguridad_mail_fallo userId={} tipo={} err={}", userId, tipoInbox, ex.toString());
        }
        SimulatedMailInbox bandeja = inbox.getIfAvailable();
        if (bandeja != null && bandeja.enabled()) {
            bandeja.registrar(correo, tipoInbox, asunto, body, null, null, userId, now, null);
        }
    }

    private static OffsetDateTime utc(Instant instant) {
        return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
    }
}
