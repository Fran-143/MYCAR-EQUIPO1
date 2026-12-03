package backend.catalogos.dao;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.jdbc.core.JdbcTemplate;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TallerGlobalAdminDaoEliminarTest {
    @Mock JdbcTemplate jdbc;

    @Test
    void eliminarDesvinculaAlertasYMantenimientosAntesDeBorrar() {
        TallerGlobalAdminDao dao = new TallerGlobalAdminDao(jdbc);
        when(jdbc.update(anyString(), any(Object[].class))).thenReturn(1);
        when(jdbc.update(anyString(), eq(7L))).thenReturn(1);

        dao.eliminar(7L);

        var order = inOrder(jdbc);
        order.verify(jdbc).update(contains("UPDATE mycar.alerta"), eq(7L));
        order.verify(jdbc).update(contains("UPDATE mycar.mantenimiento"), eq(7L));
        order.verify(jdbc).update(contains("origen = 'ASOCIADO'"), eq(7L));
        order.verify(jdbc).update(eq("DELETE FROM mycar.taller_global WHERE id_taller_global = ?"), eq(7L));
    }

    @Test
    void eliminarFallaSiNoBorraLaFichaGlobal() {
        TallerGlobalAdminDao dao = new TallerGlobalAdminDao(jdbc);
        when(jdbc.update(anyString(), eq(3L))).thenReturn(0);

        assertThrows(IllegalStateException.class, () -> dao.eliminar(3L));
    }
}
