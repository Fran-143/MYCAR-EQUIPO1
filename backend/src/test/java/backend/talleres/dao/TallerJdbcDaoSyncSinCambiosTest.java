package backend.talleres.dao;

import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * BUG02 — el UPDATE de reactivación/copia admin no debe reescribir filas sin cambios
 * ni bumpear version_fila. Se valida el predicado SQL (IS DISTINCT FROM) sin Neon.
 */
class TallerJdbcDaoSyncSinCambiosTest {

    private static List<String> capturarSqls(JdbcTemplate jdbc) {
        List<String> sqls = new ArrayList<>();
        when(jdbc.update(anyString(), any(Object[].class))).thenAnswer(inv -> {
            sqls.add(inv.getArgument(0));
            return 0;
        });
        return sqls;
    }

    private static String step2(List<String> sqls) {
        return sqls.stream()
                .filter(s -> s.contains("SET estado = 'ACTIVO'"))
                .filter(s -> s.contains("FROM mycar.taller_global"))
                .findFirst()
                .orElseThrow(() -> new AssertionError("No se encontró UPDATE step2. SQLs=" + sqls));
    }

    @Test
    void sincronizarDesdeAdminSoloActualizaAsociadosCuandoHayCambioReal() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        List<String> sqls = capturarSqls(jdbc);

        new TallerJdbcDao(jdbc).sincronizarDesdeAdmin(7L, 0L);

        String step2 = step2(sqls);
        assertTrue(
                step2.toUpperCase().contains("IS DISTINCT FROM"),
                "Step2 debe condicionar el UPDATE con IS DISTINCT FROM para no bumpear version_fila sin cambios");
    }

    @Test
    void sincronizarDesdeAdminConservaPredicadoNullSafeEnStep2() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        List<String> sqls = capturarSqls(jdbc);

        new TallerJdbcDao(jdbc).sincronizarDesdeAdmin(42L, 0L);

        String upper = step2(sqls).toUpperCase();
        assertTrue(upper.contains("TELEFONO IS DISTINCT FROM"));
        assertTrue(upper.contains("CORREO IS DISTINCT FROM"));
        assertTrue(upper.contains("DIRECCION IS DISTINCT FROM"));
        assertTrue(upper.contains("TIENE_WHATSAPP IS DISTINCT FROM"));
        assertTrue(upper.contains("CONTACTO_AUTORIZADO IS DISTINCT FROM"));
        assertTrue(upper.contains("NOMBRE IS DISTINCT FROM"));
    }
}
