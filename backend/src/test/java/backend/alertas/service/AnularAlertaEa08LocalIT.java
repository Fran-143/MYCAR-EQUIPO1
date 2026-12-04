package backend.alertas.service;

import backend.alertas.api.dto.ContratoRf22;
import backend.alertas.dao.AlertasJdbcDao;
import backend.alertas.dao.OperacionAlertaJdbcDao;
import backend.mantenimiento.service.RegistroMantenimientoService;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.transaction.annotation.AnnotationTransactionAttributeSource;
import org.springframework.transaction.interceptor.TransactionInterceptor;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.mock;

/**
 * RF24-EA08 contra Postgres local de integración.
 * Activa: -Dmycar.rf24.ea08.local=true
 * Prefiere MYCAR_EA08_JDBC_URL (BD desechable). Si no hay, usa mycar_mvp local.
 * Autosembrado Lima-safe: no depende de seed previo ni de CURRENT_DATE UTC.
 */
@EnabledIfSystemProperty(named = "mycar.rf24.ea08.local", matches = "true")
class AnularAlertaEa08LocalIT {

    private static final String HOY_LIMA = "(clock_timestamp() AT TIME ZONE 'America/Lima')::date";

    @Test
    void anulaConMotivoEIdempotenciaPorIdOperacion() {
        String url = env("MYCAR_EA08_JDBC_URL", env("MYCAR_JDBC_URL", "jdbc:postgresql://127.0.0.1:5432/mycar_mvp"));
        exigirLocalhostDesechableOMvp(url);
        String user = env("POSTGRES_USER", env("MYCAR_DB_USER", "mycar"));
        String pass = env("POSTGRES_PASSWORD", env("MYCAR_DB_PASSWORD", "mycar"));
        var ds = new DriverManagerDataSource(url, user, pass);
        var jdbc = new JdbcTemplate(ds);
        var txm = new DataSourceTransactionManager(ds);

        Long idAlerta = buscarAnulable(jdbc);
        if (idAlerta == null) {
            idAlerta = sembrarAlertaAnulable(jdbc);
        }
        assertNotNull(idAlerta, "Se requiere al menos una alerta anulable (seed Lima-safe)");
        long vehiculo = jdbc.queryForObject(
                "SELECT id_vehiculo FROM mycar.alerta WHERE id_alerta=?", Long.class, idAlerta);
        long usuario = jdbc.queryForObject(
                "SELECT id_usuario FROM mycar.vehiculo WHERE id_vehiculo=?", Long.class, vehiculo);
        Long idRef = jdbc.queryForObject(
                "SELECT id_mantenimiento_referencia FROM mycar.alerta WHERE id_alerta=?", Long.class, idAlerta);
        String estadoRefAntes = idRef == null ? null : jdbc.queryForObject(
                "SELECT estado FROM mycar.mantenimiento WHERE id_mantenimiento=?", String.class, idRef);

        var alertas = new AlertasJdbcDao(jdbc);
        var operaciones = new OperacionAlertaJdbcDao(jdbc, new ObjectMapper());
        var servicio = transactional(new AtenderAlertaService(
                alertas, mock(RegistroMantenimientoService.class), operaciones, new ObjectMapper()), txm);

        UUID op = UUID.randomUUID();
        String motivo = "MotivoEA08Local";
        var r1 = servicio.anular(usuario, vehiculo, idAlerta, new ContratoRf22.AnularRequest(op, motivo));
        assertEquals("ANULADA", r1.estado());
        assertEquals(op, r1.idOperacion());

        String estado = jdbc.queryForObject("SELECT estado FROM mycar.alerta WHERE id_alerta=?", String.class, idAlerta);
        assertEquals("ANULADA", estado);
        String motivoHist = jdbc.queryForObject("""
                SELECT motivo FROM mycar.historial_alerta
                WHERE id_alerta=? AND estado_nuevo='ANULADA'
                ORDER BY version_destino DESC LIMIT 1
                """, String.class, idAlerta);
        assertEquals(motivo, motivoHist);
        Integer ops = jdbc.queryForObject("""
                SELECT count(*) FROM mycar.operacion_idempotente
                WHERE id_operacion=? AND tipo_operacion='ANULAR_ALERTA' AND estado='CONFIRMADA'
                """, Integer.class, op);
        assertEquals(1, ops);

        if (idRef != null) {
            String estadoRefDespues = jdbc.queryForObject(
                    "SELECT estado FROM mycar.mantenimiento WHERE id_mantenimiento=?", String.class, idRef);
            assertEquals(estadoRefAntes, estadoRefDespues);
        }

        Integer histAntes = jdbc.queryForObject(
                "SELECT count(*) FROM mycar.historial_alerta WHERE id_alerta=? AND estado_nuevo='ANULADA'",
                Integer.class, idAlerta);
        var r2 = servicio.anular(usuario, vehiculo, idAlerta, new ContratoRf22.AnularRequest(op, motivo));
        assertEquals("ANULADA", r2.estado());
        Integer histDespues = jdbc.queryForObject(
                "SELECT count(*) FROM mycar.historial_alerta WHERE id_alerta=? AND estado_nuevo='ANULADA'",
                Integer.class, idAlerta);
        assertEquals(histAntes, histDespues);

        UUID op2 = UUID.randomUUID();
        var r3 = servicio.anular(usuario, vehiculo, idAlerta, new ContratoRf22.AnularRequest(op2, "OtroMotivo"));
        assertEquals("ANULADA", r3.estado());
        Integer histFinal = jdbc.queryForObject(
                "SELECT count(*) FROM mycar.historial_alerta WHERE id_alerta=? AND estado_nuevo='ANULADA'",
                Integer.class, idAlerta);
        assertEquals(histAntes, histFinal);
    }

    private static Long buscarAnulable(JdbcTemplate jdbc) {
        return jdbc.query("""
                SELECT a.id_alerta
                FROM mycar.alerta a
                JOIN mycar.vehiculo v ON v.id_vehiculo = a.id_vehiculo
                WHERE a.estado IN ('PROGRAMADA','PROXIMA','PENDIENTE','VENCIDA')
                  AND a.categoria = 'MANTENIMIENTO'
                ORDER BY a.id_alerta
                LIMIT 1
                """, (rs, n) -> rs.getLong(1)).stream().findFirst().orElse(null);
    }

    /** Crea usuario+vehículo+alerta POR_TIEMPO con fechas America/Lima (aisladas por correo único). */
    private static long sembrarAlertaAnulable(JdbcTemplate jdbc) {
        String correo = "ea08_it_" + UUID.randomUUID() + "@test.local";
        // Placa oficial V7: LNLNNN o LLLNNN
        String placa = String.format("A1B%03d", Math.floorMod(Math.abs(correo.hashCode()), 1000));
        long usuario = jdbc.queryForObject("""
                INSERT INTO mycar.usuario(correo,password_hash,nombre,apellido,fecha_nacimiento,
                    consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,estado_cuenta)
                VALUES (?,repeat('x',60),'EA08','IT',%s - interval '30 years',
                    clock_timestamp(),'1.0','ACTIVA') RETURNING id_usuario
                """.formatted(HOY_LIMA), Long.class, correo);
        long vehiculo = jdbc.queryForObject("""
                INSERT INTO mycar.vehiculo(id_usuario,placa,marca,modelo,uso_vehiculo_codigo,anio_fabricacion,color,
                    id_tipo_motor,id_combustible)
                VALUES (?,?,'Toyota','Yaris','PARTICULAR',2018,'Azul',
                    (SELECT id_tipo_motor FROM mycar.tipo_motor WHERE codigo='COMBUSTION'),
                    (SELECT id_combustible FROM mycar.combustible WHERE codigo='GASOLINA'))
                RETURNING id_vehiculo
                """, Long.class, usuario, placa);
        String firma = UUID.randomUUID().toString().replace("-", "") + UUID.randomUUID().toString().replace("-", "");
        firma = firma.substring(0, 64);
        return jdbc.queryForObject("""
                INSERT INTO mycar.alerta(id_vehiculo,id_tipo_mantenimiento,categoria,criterio,origen_calculo,
                    unidad_tiempo,cantidad_tiempo,fecha_base,fecha_objetivo,estado,firma_equivalencia)
                SELECT ?, id_tipo_mantenimiento, 'MANTENIMIENTO', 'POR_TIEMPO', 'DESDE_HOY',
                       'SEMANAS', 8, %s, %s + 56, 'PROGRAMADA', ?
                FROM mycar.tipo_mantenimiento WHERE codigo='MANTENIMIENTO_GENERAL'
                RETURNING id_alerta
                """.formatted(HOY_LIMA, HOY_LIMA), Long.class, vehiculo, firma);
    }

    private static void exigirLocalhostDesechableOMvp(String url) {
        if (url == null || url.isBlank()) {
            throw new IllegalStateException("JDBC URL vacía");
        }
        boolean ok = url.matches("jdbc:postgresql://127\\.0\\.0\\.1:\\d+/mycar_mvp")
                || url.matches("jdbc:postgresql://127\\.0\\.0\\.1:\\d+/mycar_mvp_test_[a-z0-9_]+")
                || url.matches("jdbc:postgresql://127\\.0\\.0\\.1:\\d+/mycar_ea08_test_[a-z0-9_]+");
        if (!ok) {
            throw new IllegalStateException("EA08 solo admite mycar_mvp local o BD test desechable en 127.0.0.1");
        }
    }

    private static AtenderAlertaService transactional(AtenderAlertaService target, DataSourceTransactionManager txm) {
        ProxyFactory pf = new ProxyFactory(target);
        pf.setProxyTargetClass(true);
        pf.addAdvice(new TransactionInterceptor(txm, new AnnotationTransactionAttributeSource()));
        return (AtenderAlertaService) pf.getProxy();
    }

    private static String env(String key, String def) {
        String v = System.getenv(key);
        return (v == null || v.isBlank()) ? def : v;
    }
}
