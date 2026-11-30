package backend.push.dao;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.List;
import java.util.Map;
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
 * Caso 00:10 PENDIENTE encolada → VENCIDA antes de 05:00: un solo outbox/día
 * y hermanos legacy OMITIDO. Requiere Docker.
 */
@Testcontainers(disabledWithoutDocker = true)
class LicenciaOutboxDiaSqlIT {

    private static final ZoneId LIMA = ZoneId.of("America/Lima");
    private static final LocalDate HOY = LocalDate.of(2026, 11, 30);

    @Container
    @SuppressWarnings("resource")
    static PostgreSQLContainer<?> PG = new PostgreSQLContainer<>("postgres:16-alpine")
            .withDatabaseName("mycar_lic_it")
            .withUsername("mycar")
            .withPassword("mycar");

    JdbcTemplate jdbc;
    OutboxPushJdbcDao dao;

    @BeforeAll
    static void requiereDocker() {
        assumeTrue(DockerClientFactory.instance().isDockerAvailable(), "Docker no disponible");
    }

    @BeforeEach
    void esquema() {
        var ds = new DriverManagerDataSource(PG.getJdbcUrl(), PG.getUsername(), PG.getPassword());
        jdbc = new JdbcTemplate(ds);
        dao = new OutboxPushJdbcDao(jdbc);
        jdbc.execute("CREATE SCHEMA IF NOT EXISTS mycar");
        jdbc.execute("DROP TABLE IF EXISTS mycar.outbox_push CASCADE");
        jdbc.execute("""
                CREATE TABLE mycar.outbox_push (
                    id_outbox BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    id_usuario BIGINT NOT NULL,
                    id_alerta BIGINT,
                    id_notificacion BIGINT,
                    categoria VARCHAR(24) NOT NULL,
                    titulo VARCHAR(160) NOT NULL,
                    cuerpo VARCHAR(320) NOT NULL,
                    destino VARCHAR(48) NOT NULL,
                    estado VARCHAR(16) NOT NULL,
                    intentos INT NOT NULL DEFAULT 0,
                    ultimo_error VARCHAR(240),
                    clave_idempotencia VARCHAR(96) NOT NULL,
                    creado_utc TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
                    actualizado_utc TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
                    CONSTRAINT uq_outbox_clave UNIQUE (clave_idempotencia)
                )
                """);
    }

    @Test
    void pendienteEncoladaLuegoVencidaActualizaMismaClaveDiaria() {
        var id1 = dao.encolarLicenciaDiaOActualizar(
                16L, 130L, 10L,
                "Licencia por vencer", "Corresponde renovar tu licencia de conducir.",
                "DETALLE_ALERTA", HOY);
        assertTrue(id1.isPresent());

        var id2 = dao.encolarLicenciaDiaOActualizar(
                16L, 130L, 10L,
                "Licencia vencida", "Tu licencia de conducir está vencida.",
                "DETALLE_ALERTA", HOY);
        assertTrue(id2.isPresent());
        assertEquals(id1.get(), id2.get(), "misma fila diaria, no segundo outbox");

        Map<String, Object> row = jdbc.queryForMap(
                "SELECT titulo, estado, clave_idempotencia FROM mycar.outbox_push WHERE id_outbox = ?",
                id1.get());
        assertEquals("Licencia vencida", row.get("titulo"));
        assertEquals("PENDIENTE", row.get("estado"));
        assertEquals("LIC:130:2026-11-30", row.get("clave_idempotencia"));
        assertEquals(1, jdbc.queryForObject("SELECT count(*) FROM mycar.outbox_push", Integer.class));
    }

    @Test
    void hermanosLegacyMismoDiaSeOmitenYSoloUnoEnviado() {
        // Simula claves antiguas con estado en la clave (bug previo).
        long legacyPend = insertLegacy(16, 130, "PENDIENTE",
                "LIC:130:2026-11-30:ENTRADA_ESTADO:PENDIENTE",
                "Licencia por vencer", instante(HOY, 0, 10));
        long legacyVenc = insertLegacy(16, 130, "PENDIENTE",
                "LIC:130:2026-11-30:ENTRADA_ESTADO:VENCIDA",
                "Licencia vencida", instante(HOY, 0, 15));

        int omitted = dao.omitirHermanosLicenciaPendientes(legacyPend, 130L, HOY);
        assertEquals(1, omitted);
        assertEquals("OMITIDO", estado(legacyVenc));
        assertEquals("PENDIENTE", estado(legacyPend));

        dao.actualizarContenido(legacyPend, "Licencia vencida",
                "Tu licencia de conducir está vencida.", "DETALLE_ALERTA");
        dao.marcar(legacyPend, "ENVIADO", null);
        assertTrue(dao.licenciaYaEnviadaHoy(130L, HOY));

        // Cualquier residual del mismo día no debe reenviarse.
        assertTrue(dao.licenciaYaEnviadaHoy(130L, HOY));
        List<Map<String, Object>> enviados = jdbc.queryForList(
                "SELECT id_outbox FROM mycar.outbox_push WHERE estado = 'ENVIADO'");
        assertEquals(1, enviados.size());
    }

    private long insertLegacy(
            long usuario, long alerta, String estado, String clave, String titulo, ZonedDateTime creado) {
        return jdbc.query("""
                INSERT INTO mycar.outbox_push(
                    id_usuario, id_alerta, categoria, titulo, cuerpo, destino,
                    estado, intentos, clave_idempotencia, creado_utc, actualizado_utc)
                VALUES (?, ?, 'LICENCIA', ?, 'cuerpo', 'DETALLE_ALERTA', ?, 0, ?, ?, ?)
                RETURNING id_outbox
                """, rs -> {
            rs.next();
            return rs.getLong(1);
        }, usuario, alerta, titulo, estado, clave,
                Timestamp.from(creado.toInstant()), Timestamp.from(creado.toInstant()));
    }

    private String estado(long id) {
        return jdbc.queryForObject(
                "SELECT estado FROM mycar.outbox_push WHERE id_outbox = ?", String.class, id);
    }

    private static ZonedDateTime instante(LocalDate dia, int h, int m) {
        return ZonedDateTime.of(LocalDateTime.of(dia, java.time.LocalTime.of(h, m)), LIMA);
    }
}
