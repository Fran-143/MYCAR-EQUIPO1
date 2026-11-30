package backend.push.dao;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.DockerClientFactory;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

/**
 * Integración SQL real de {@link RecordatorioPushJdbcDao#SQL_KILOMETRAJE_ELEGIBLES_HOY}.
 * Cubre reutilización de id_notificacion entre días Lima, individual vs resumen,
 * y aislamiento por usuario/estado. Requiere Docker.
 */
@Testcontainers(disabledWithoutDocker = true)
class KilometrajeElegiblesSqlIT {

    private static final ZoneId LIMA = ZoneId.of("America/Lima");
    private static final LocalDate DIA_30 = LocalDate.of(2026, 11, 30);
    private static final LocalDate DIA_01 = LocalDate.of(2026, 12, 1);

    @Container
    @SuppressWarnings("resource")
    static PostgreSQLContainer<?> PG = new PostgreSQLContainer<>("postgres:16-alpine")
            .withDatabaseName("mycar_it")
            .withUsername("mycar")
            .withPassword("mycar");

    JdbcTemplate jdbc;
    RecordatorioPushJdbcDao dao;

    @BeforeAll
    static void requiereDocker() {
        assumeTrue(DockerClientFactory.instance().isDockerAvailable(), "Docker no disponible");
    }

    @BeforeEach
    void prepararEsquema() {
        var ds = new DriverManagerDataSource(PG.getJdbcUrl(), PG.getUsername(), PG.getPassword());
        jdbc = new JdbcTemplate(ds);
        dao = new RecordatorioPushJdbcDao(jdbc);
        jdbc.execute("CREATE SCHEMA IF NOT EXISTS mycar");
        jdbc.execute("DROP TABLE IF EXISTS mycar.outbox_push_notificacion CASCADE");
        jdbc.execute("DROP TABLE IF EXISTS mycar.outbox_push CASCADE");
        jdbc.execute("DROP TABLE IF EXISTS mycar.notificacion CASCADE");
        jdbc.execute("DROP TABLE IF EXISTS mycar.config_recordatorio_km_usuario CASCADE");
        jdbc.execute("DROP TABLE IF EXISTS mycar.vehiculo CASCADE");
        jdbc.execute("""
                CREATE TABLE mycar.vehiculo (
                    id_vehiculo BIGINT PRIMARY KEY,
                    id_usuario BIGINT NOT NULL,
                    marca VARCHAR(80),
                    modelo VARCHAR(80),
                    placa VARCHAR(20),
                    estado_vehiculo VARCHAR(20) NOT NULL,
                    estado_registro VARCHAR(20)
                )
                """);
        jdbc.execute("""
                CREATE TABLE mycar.config_recordatorio_km_usuario (
                    id_usuario BIGINT PRIMARY KEY,
                    estado_recordatorios VARCHAR(20) NOT NULL
                )
                """);
        jdbc.execute("""
                CREATE TABLE mycar.notificacion (
                    id_notificacion BIGINT PRIMARY KEY,
                    id_usuario BIGINT NOT NULL,
                    categoria VARCHAR(30) NOT NULL,
                    id_vehiculo BIGINT,
                    estado_gestion VARCHAR(20) NOT NULL,
                    titulo VARCHAR(200),
                    fecha_emision_utc TIMESTAMPTZ NOT NULL
                )
                """);
        jdbc.execute("""
                CREATE TABLE mycar.outbox_push (
                    id_outbox BIGINT PRIMARY KEY,
                    id_usuario BIGINT NOT NULL,
                    categoria VARCHAR(30) NOT NULL,
                    estado VARCHAR(20) NOT NULL,
                    clave_idempotencia VARCHAR(200) NOT NULL,
                    actualizado_utc TIMESTAMPTZ NOT NULL
                )
                """);
        jdbc.execute("""
                CREATE TABLE mycar.outbox_push_notificacion (
                    id_outbox BIGINT NOT NULL REFERENCES mycar.outbox_push(id_outbox),
                    id_notificacion BIGINT NOT NULL,
                    PRIMARY KEY (id_outbox, id_notificacion)
                )
                """);
    }

    @Test
    void individualEnviadoMismoDiaNoDuplica_yDiaSiguientePermiteConMismoId() {
        seedUsuarioVehiculo(16, 9, "ACTIVO", "VIGENTE", "ACTIVO");
        // Mismo id_notificacion reutilizado (comportamiento insertarNotificacionKm).
        insertNotif(6756, 16, 9, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        long outbox = insertOutbox(414, 16, "KILOMETRAJE", "ENVIADO",
                "KM:NOTIF:6756:2026-11-30", instanteLima(DIA_30, 5, 0));
        vincular(outbox, 6756);

        assertFalse(ids(DIA_30).contains(6756L), "30/11 ya ENVIADO → sin duplicado");

        // RF43 refresca fecha_emision al día siguiente conservando id.
        jdbc.update("""
                UPDATE mycar.notificacion
                SET fecha_emision_utc = ?
                WHERE id_notificacion = 6756
                """, Timestamp.from(instanteLima(DIA_01, 0, 10).toInstant()));

        assertTrue(ids(DIA_01).contains(6756L),
                "01/12 mismo id_notificacion → nuevo push permitido (ENVIADO previo es otro día Lima)");
    }

    @Test
    void resumenAgrupadoMismoDiaNoDuplica_yDiaSiguientePermite() {
        seedUsuarioVehiculo(20, 28, "ACTIVO", "VIGENTE", "ACTIVO");
        seedUsuarioVehiculo(20, 33, "ACTIVO", "VIGENTE", "ACTIVO");
        // config ya insertada por primer seed del usuario 20
        insertNotif(6757, 20, 28, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        insertNotif(6758, 20, 33, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        long outbox = insertOutbox(416, 20, "KILOMETRAJE", "ENVIADO",
                "KILOMETRAJE:USR:20:2026-11-30", instanteLima(DIA_30, 5, 0));
        vincular(outbox, 6757);
        vincular(outbox, 6758);

        Set<Long> dia30 = ids(DIA_30);
        assertFalse(dia30.contains(6757L));
        assertFalse(dia30.contains(6758L));

        jdbc.update("UPDATE mycar.notificacion SET fecha_emision_utc = ? WHERE id_notificacion IN (6757,6758)",
                Timestamp.from(instanteLima(DIA_01, 0, 10).toInstant()));

        Set<Long> dia01 = ids(DIA_01);
        assertTrue(dia01.contains(6757L));
        assertTrue(dia01.contains(6758L));
    }

    @Test
    void vehiculoInactivoYNotificacionGestionadaNoSalen() {
        seedUsuarioVehiculo(16, 9, "INACTIVO", "VIGENTE", "ACTIVO");
        insertNotif(1, 16, 9, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        assertTrue(ids(DIA_30).isEmpty(), "vehículo inactivo");

        jdbc.update("UPDATE mycar.vehiculo SET estado_vehiculo = 'ACTIVO' WHERE id_vehiculo = 9");
        jdbc.update("UPDATE mycar.notificacion SET estado_gestion = 'CERRADA' WHERE id_notificacion = 1");
        assertTrue(ids(DIA_30).isEmpty(), "gestión CERRADA");
    }

    @Test
    void usuariosDistintosNoSeContaminan() {
        seedUsuarioVehiculo(16, 9, "ACTIVO", "VIGENTE", "ACTIVO");
        seedUsuarioVehiculo(22, 17, "ACTIVO", "VIGENTE", "ACTIVO");
        insertNotif(6756, 16, 9, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        insertNotif(6759, 22, 17, "PENDIENTE", instanteLima(DIA_30, 0, 10));
        long out = insertOutbox(414, 16, "KILOMETRAJE", "ENVIADO",
                "KM:NOTIF:6756:2026-11-30", instanteLima(DIA_30, 5, 0));
        vincular(out, 6756);

        Set<Long> elegibles = ids(DIA_30);
        assertFalse(elegibles.contains(6756L));
        assertTrue(elegibles.contains(6759L), "usuario 22 sigue elegible");
        assertEquals(1, elegibles.size());
    }

    private Set<Long> ids(LocalDate hoyLima) {
        List<RecordatorioPushJdbcDao.NotifKmElegible> lista = dao.listarKilometrajeElegiblesHoy(hoyLima);
        Set<Long> s = new HashSet<>();
        for (var n : lista) {
            s.add(n.idNotificacion());
        }
        return s;
    }

    private void seedUsuarioVehiculo(
            long usuario, long vehiculo, String estadoVeh, String registro, String rf43) {
        jdbc.update("""
                INSERT INTO mycar.config_recordatorio_km_usuario(id_usuario, estado_recordatorios)
                VALUES (?, ?)
                ON CONFLICT (id_usuario) DO UPDATE SET estado_recordatorios = EXCLUDED.estado_recordatorios
                """, usuario, rf43);
        jdbc.update("""
                INSERT INTO mycar.vehiculo(
                    id_vehiculo, id_usuario, marca, modelo, placa, estado_vehiculo, estado_registro)
                VALUES (?, ?, 'TOYOTA', 'COROLLA', ?, ?, ?)
                ON CONFLICT (id_vehiculo) DO UPDATE SET
                    estado_vehiculo = EXCLUDED.estado_vehiculo,
                    estado_registro = EXCLUDED.estado_registro
                """, vehiculo, usuario, "ABC" + vehiculo, estadoVeh, registro);
    }

    private void insertNotif(
            long id, long usuario, long vehiculo, String gestion, ZonedDateTime emisionLima) {
        jdbc.update("""
                INSERT INTO mycar.notificacion(
                    id_notificacion, id_usuario, categoria, id_vehiculo, estado_gestion, titulo, fecha_emision_utc)
                VALUES (?, ?, 'KILOMETRAJE', ?, ?, 'Actualiza KM', ?)
                """, id, usuario, vehiculo, gestion, Timestamp.from(emisionLima.toInstant()));
    }

    private long insertOutbox(
            long id, long usuario, String cat, String estado, String clave, ZonedDateTime actualizadoLima) {
        jdbc.update("""
                INSERT INTO mycar.outbox_push(
                    id_outbox, id_usuario, categoria, estado, clave_idempotencia, actualizado_utc)
                VALUES (?, ?, ?, ?, ?, ?)
                """, id, usuario, cat, estado, clave, Timestamp.from(actualizadoLima.toInstant()));
        return id;
    }

    private void vincular(long idOutbox, long idNotif) {
        jdbc.update("""
                INSERT INTO mycar.outbox_push_notificacion(id_outbox, id_notificacion)
                VALUES (?, ?)
                """, idOutbox, idNotif);
    }

    private static ZonedDateTime instanteLima(LocalDate dia, int hora, int minuto) {
        return ZonedDateTime.of(LocalDateTime.of(dia, java.time.LocalTime.of(hora, minuto)), LIMA);
    }
}
