package backend.cuentas;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.MethodOrderer;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestMethodOrder;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Seguridad RF51: intentos de contraseña, correos 4h / solicitudes repetidas, admin vs temporal.
 * Solo PostgreSQL local. No Neon/Render.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class CuentasRf51SeguridadTest {

    private static final String PASS = "PruebaRf51Seg35!";
    private static final String CORREO = "it.rf51.seguridad@mycar.test";

    @DynamicPropertySource
    static void localOnly(DynamicPropertyRegistry r) {
        r.add("spring.datasource.url", () -> "jdbc:postgresql://127.0.0.1:5432/mycar_mvp");
        r.add("spring.datasource.username", () -> System.getenv().getOrDefault("POSTGRES_USER", "mycar"));
        r.add("spring.datasource.password", () -> System.getenv().getOrDefault("POSTGRES_PASSWORD", "root"));
        r.add("mycar.seguridad.exigir-datasource-local", () -> "true");
        r.add("mycar.recuperacion.desarrollo", () -> "true");
        r.add("mycar.local-test.enabled", () -> "true");
        r.add("mycar.auth.login-auto-alta", () -> "false");
        r.add("spring.flyway.enabled", () -> "true");
        r.add("mycar.auth.jwt-secret-base64", () -> "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=");
        r.add("server.port", () -> "0");
    }

    @Autowired JdbcTemplate jdbc;
    @Autowired ReactivacionCuentaService reactivacion;
    @Autowired RestriccionRecuperacionService restriccion;
    @Autowired CuentaAdminService admin;
    @Autowired @Qualifier("registrationPasswordEncoder") PasswordEncoder passwords;

    private long userId;
    private long adminId;

    @BeforeEach
    void seed() throws Exception {
        var meta = jdbc.getDataSource().getConnection().getMetaData();
        String u = meta.getURL();
        Assumptions.assumeTrue(u.contains("127.0.0.1") || u.contains("localhost"));
        Assumptions.assumeFalse(u.contains("neon.tech"));
        Integer v51 = jdbc.queryForObject(
                "SELECT count(*) FROM mycar.flyway_schema_history WHERE version='51' AND success", Integer.class);
        Assumptions.assumeTrue(v51 != null && v51 > 0, "V51 requerida");

        adminId = ensureUser("it.admin.rf51seg@mycar.test", "Admin", "Seg", "ADMIN", "ACTIVA");
        userId = ensureUser(CORREO, "Titular", "Seg", "USUARIO", "PENDIENTE_ELIMINACION");
        resetUser();
        Instant now = Instant.parse("2026-11-24T15:00:00Z");
        jdbc.update("""
                INSERT INTO mycar.solicitud_eliminacion(id_usuario,estado,solicitada_utc,vence_utc,origen)
                VALUES (?,'VIGENTE',?,?, 'TITULAR')
                """, userId, utc(now.minus(1, ChronoUnit.DAYS)), utc(now.plus(20, ChronoUnit.DAYS)));
    }

    private void resetUser() {
        jdbc.update("""
                UPDATE mycar.usuario SET estado_cuenta='PENDIENTE_ELIMINACION', tipo_bloqueo=NULL,
                  bloqueo_admin_hasta_utc=NULL, login_bloqueo_hasta_utc=NULL, motivo_estado=NULL
                 WHERE id_usuario=?
                """, userId);
        jdbc.update("""
                UPDATE mycar.solicitud_eliminacion SET estado='CANCELADA', cancelada_utc=clock_timestamp()
                 WHERE id_usuario=? AND estado='VIGENTE'
                """, userId);
        jdbc.update("DELETE FROM mycar.restriccion_recuperacion WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.evento_restriccion_recuperacion WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.alerta_seguridad_enviada WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.correo_simulado WHERE id_usuario=?", userId);
        jdbc.update("""
                UPDATE mycar.codigo_recuperacion SET estado='INVALIDADO'
                 WHERE id_usuario=? AND estado='ACTIVO'
                """, userId);
        jdbc.update("DELETE FROM mycar.codigo_recuperacion WHERE id_usuario=?", userId);
    }

    private long ensureUser(String correo, String nombre, String apellido, String rol, String estado) {
        var existing = jdbc.query("SELECT id_usuario FROM mycar.usuario WHERE lower(correo)=lower(?)",
                (rs, n) -> rs.getLong(1), correo);
        if (!existing.isEmpty()) {
            jdbc.update("UPDATE mycar.usuario SET codigo_rol=?, estado_cuenta=?, password_hash=? WHERE id_usuario=?",
                    rol, estado, passwords.encode(PASS), existing.getFirst());
            return existing.getFirst();
        }
        return jdbc.queryForObject("""
                INSERT INTO mycar.usuario(correo,password_hash,estado_cuenta,nombre,apellido,fecha_nacimiento,
                  consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,codigo_rol)
                VALUES (?,?,?,?,?,DATE '1990-01-01',clock_timestamp(),'1.0',?)
                RETURNING id_usuario
                """, Long.class, correo, passwords.encode(PASS), estado, nombre, apellido, rol);
    }

    private static OffsetDateTime utc(Instant i) {
        return OffsetDateTime.ofInstant(i, ZoneOffset.UTC);
    }

    @Test
    @Order(1)
    void ea03_primerBloqueoUnaHoraTrasCincoPasswordFallidas() {
        Instant now = Instant.parse("2026-11-24T16:00:00Z");
        for (int i = 0; i < 4; i++) {
            Instant t = now.plusSeconds(i);
            CuentaException ex = assertThrows(CuentaException.class,
                    () -> reactivacion.iniciar(CORREO, "mala", t));
            assertEquals(CuentaException.Reason.VALIDACION, ex.reason());
        }
        Instant t5 = now.plusSeconds(10);
        CuentaException bloqueo = assertThrows(CuentaException.class,
                () -> reactivacion.iniciar(CORREO, "mala", t5));
        assertEquals(CuentaException.Reason.BLOQUEO_RECUPERACION, bloqueo.reason());
        var estado = restriccion.estado(userId, CuentaEstados.FINALIDAD_REACTIVAR).orElseThrow();
        assertEquals(1, estado.nivelBloqueo());
        assertTrue(estado.bloqueado(now.plusSeconds(10)));
        long mins = ChronoUnit.MINUTES.between(now.plusSeconds(10), estado.bloqueadoHasta());
        assertTrue(Math.abs(mins - 60) <= 2, "mins=" + mins);
        assertEquals(0, countAlertas("RF51_BLOQUEO_4H"));
        // Como login: se notifica al titular ya en el primer bloqueo (1h).
        assertEquals(1, countAlertas("RECUPERACION_BLOQUEO"));
        assertTrue(bloqueo.getMessage().contains("bloqueada temporalmente"));
        assertTrue(bloqueo.getMessage().contains("minutos"));
    }

    @Test
    @Order(2)
    void ea04_ea05_ea06_segundoYTercerBloqueo_correoSoloEn4h() {
        Instant cursor = Instant.parse("2026-11-24T18:00:00Z");
        // Nivel 1 ya puede existir; forzar limpio
        jdbc.update("DELETE FROM mycar.restriccion_recuperacion WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.alerta_seguridad_enviada WHERE id_usuario=?", userId);

        int[] horas = {1, 2, 4};
        for (int nivel = 1; nivel <= 3; nivel++) {
            Instant cycle = cursor;
            for (int i = 0; i < 4; i++) {
                Instant t = cycle.plusSeconds(i);
                assertThrows(CuentaException.class,
                        () -> reactivacion.iniciar(CORREO, "x", t));
            }
            Instant tLock = cycle.plusSeconds(20);
            CuentaException bloq = assertThrows(CuentaException.class,
                    () -> reactivacion.iniciar(CORREO, "x", tLock));
            assertEquals(CuentaException.Reason.BLOQUEO_RECUPERACION, bloq.reason());
            var estado = restriccion.estado(userId, CuentaEstados.FINALIDAD_REACTIVAR).orElseThrow();
            assertEquals(nivel, estado.nivelBloqueo());
            long mins = ChronoUnit.MINUTES.between(tLock, estado.bloqueadoHasta());
            assertTrue(Math.abs(mins - horas[nivel - 1] * 60L) <= 2, "nivel=" + nivel + " mins=" + mins);
            cursor = estado.bloqueadoHasta().plusSeconds(5);
        }
        assertEquals(1, countAlertas("RF51_BLOQUEO_4H"));
        // Reintento HTTP no duplica
        Instant tRetry = cursor;
        assertThrows(CuentaException.class, () -> reactivacion.iniciar(CORREO, "x", tRetry));
        assertEquals(1, countAlertas("RF51_BLOQUEO_4H"));
    }

    @Test
    @Order(3)
    void ea07_rechazoDuranteBloqueo() {
        Instant now = Instant.parse("2026-11-25T10:00:00Z");
        Instant hasta = now.plus(2, ChronoUnit.HOURS);
        jdbc.update("""
                INSERT INTO mycar.restriccion_recuperacion(
                    id_usuario, finalidad, intentos_fallidos_ciclo, nivel_bloqueo, bloqueado_hasta_utc, actualizado_utc)
                VALUES (?,'REACTIVAR_CUENTA',0,1,?,?)
                ON CONFLICT (id_usuario, finalidad) DO UPDATE
                  SET nivel_bloqueo=1, bloqueado_hasta_utc=EXCLUDED.bloqueado_hasta_utc
                """, userId, utc(hasta), utc(now));
        CuentaException ex = assertThrows(CuentaException.class,
                () -> reactivacion.iniciar(CORREO, PASS, now.plusSeconds(30)));
        assertEquals(CuentaException.Reason.BLOQUEO_RECUPERACION, ex.reason());
        assertTrue(ex.getMessage().contains("bloqueada temporalmente"));
        assertTrue(ex.getMessage().contains("minutos"));
    }

    @Test
    @Order(4)
    void ea12_ea13_ea14_solicitudesRepetidasGeneranUnCorreo() {
        Instant now = Instant.parse("2026-11-25T12:00:00Z");
        jdbc.update("DELETE FROM mycar.restriccion_recuperacion WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.alerta_seguridad_enviada WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.evento_restriccion_recuperacion WHERE id_usuario=?", userId);
        jdbc.update("DELETE FROM mycar.correo_simulado WHERE id_usuario=?", userId);

        // Contador de solicitudes (independiente del cooldown OTP).
        for (int i = 0; i < 4; i++) {
            restriccion.registrarSolicitudRf51YAlertarSiRepetida(userId, CORREO, now.plusSeconds(i * 30L), "t");
        }
        assertEquals(0, countAlertas("RF51_SOLICITUDES_REPETIDAS"));
        restriccion.registrarSolicitudRf51YAlertarSiRepetida(userId, CORREO, now.plusSeconds(150), "t");
        assertEquals(1, countAlertas("RF51_SOLICITUDES_REPETIDAS"));
        restriccion.registrarSolicitudRf51YAlertarSiRepetida(userId, CORREO, now.plusSeconds(180), "t");
        assertEquals(1, countAlertas("RF51_SOLICITUDES_REPETIDAS"));

        // Una solicitud real vía iniciar también contabiliza (tras limpiar OTP).
        jdbc.update("DELETE FROM mycar.codigo_recuperacion WHERE id_usuario=?", userId);
        Instant tInicio = now.plus(2, ChronoUnit.HOURS);
        Map<String, Object> ok = reactivacion.iniciar(CORREO, PASS, tInicio);
        assertEquals("OTP_ENVIADO", ok.get("resultado"));

        Integer mails = jdbc.queryForObject("""
                SELECT count(*) FROM mycar.correo_simulado
                 WHERE id_usuario=? AND tipo_mensaje='ALERTA_RF51_SOLICITUDES_REPETIDAS'
                """, Integer.class, userId);
        assertEquals(1, mails);
    }

    @Test
    @Order(5)
    void ea20_ea21_ea22_adminNoConfundeConRestriccionTemporal() {
        Instant now = Instant.parse("2026-11-25T14:00:00Z");
        // Cuenta ACTIVA con restricción RF03 visible como BLOQUEADA
        jdbc.update("UPDATE mycar.usuario SET estado_cuenta='ACTIVA' WHERE id_usuario=?", userId);
        jdbc.update("""
                UPDATE mycar.solicitud_eliminacion SET estado='CANCELADA', cancelada_utc=clock_timestamp()
                 WHERE id_usuario=? AND estado='VIGENTE'
                """, userId);
        Instant hasta = now.plus(3, ChronoUnit.HOURS);
        jdbc.update("""
                INSERT INTO mycar.restriccion_recuperacion(
                    id_usuario, finalidad, solicitudes_ciclo, nivel_bloqueo, bloqueado_hasta_utc, actualizado_utc)
                VALUES (?,'RECUPERAR_CONTRASENA',0,1,?,?)
                ON CONFLICT (id_usuario, finalidad) DO UPDATE
                  SET bloqueado_hasta_utc=EXCLUDED.bloqueado_hasta_utc, nivel_bloqueo=1
                """, userId, utc(hasta), utc(now));

        CuentaException noAdmin = assertThrows(CuentaException.class,
                () -> admin.desbloquear(adminId, userId, "Intento erróneo"));
        assertEquals(CuentaException.Reason.ESTADO_INVALIDO, noAdmin.reason());
        assertTrue(noAdmin.getMessage().contains("restricción temporal"));

        // Bloqueo administrativo real + restricción temporal coexisten
        Map<String, Object> bloq = admin.bloquear(adminId, userId, "Prueba admin", 60, null);
        assertEquals("BLOQUEADA", bloq.get("estado"));
        Map<String, Object> unlock = admin.desbloquear(adminId, userId, "Levantar admin");
        assertEquals("ACTIVA", unlock.get("estado"));
        assertEquals(true, unlock.get("restriccionRecuperacionActiva"));
        var sigue = restriccion.estado(userId, CuentaEstados.FINALIDAD_RECUPERAR).orElseThrow();
        assertTrue(sigue.bloqueado(now.plusSeconds(1)));
        assertEquals("ACTIVA", jdbc.queryForObject(
                "SELECT estado_cuenta FROM mycar.usuario WHERE id_usuario=?", String.class, userId));
    }

    @Test
    @Order(6)
    void ea19_suspendidaNoRecuperaPorRf51() {
        Instant now = Instant.parse("2026-11-25T16:00:00Z");
        jdbc.update("UPDATE mycar.usuario SET estado_cuenta='SUSPENDIDA' WHERE id_usuario=?", userId);
        CuentaException ex = assertThrows(CuentaException.class,
                () -> reactivacion.iniciar(CORREO, PASS, now));
        assertEquals(CuentaException.Reason.ESTADO_INVALIDO, ex.reason());
    }

    private int countAlertas(String tipo) {
        Integer n = jdbc.queryForObject(
                "SELECT count(*) FROM mycar.alerta_seguridad_enviada WHERE id_usuario=? AND tipo_evento=?",
                Integer.class, userId, tipo);
        return n == null ? 0 : n;
    }
}
