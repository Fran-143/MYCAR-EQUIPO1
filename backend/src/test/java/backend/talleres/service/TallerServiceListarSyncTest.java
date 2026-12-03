package backend.talleres.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import backend.talleres.dao.TallerDao;
import backend.talleres.model.DatosTaller.ListaTalleres;
import backend.talleres.model.DatosTaller.Taller;
import java.time.Instant;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.QueryTimeoutException;

/**
 * BUG03 — listar() no debe tragar RuntimeException de sync en silencio.
 */
class TallerServiceListarSyncTest {
    TallerDao dao;
    TallerService servicio;

    @BeforeEach
    void preparar() {
        dao = mock(TallerDao.class);
        servicio = new TallerService(dao, new ValidadorTaller(), 0L);
    }

    private Taller manual() {
        return new Taller(1L, "LOCAL", null, null, null, null, "ACTIVO", false, 0, Instant.now(),
                "MANUAL", false, null, true);
    }

    @Test
    void sincronizacionExitosaMarcaCompleta() {
        when(dao.listarActivos(eq(7L), eq("TODOS"), anyLong())).thenReturn(List.of(manual()));
        ListaTalleres r = servicio.listar(7);
        assertEquals(1, r.talleres().size());
        assertTrue(r.sincronizacionCompleta());
        verify(dao).sincronizarDesdeAdmin(eq(7L), anyLong());
    }

    @Test
    void errorBaseDatosRecuperableListaConSincronizacionIncompleta() {
        doThrow(new QueryTimeoutException("timeout sintetico"))
                .when(dao).sincronizarDesdeAdmin(eq(7L), anyLong());
        when(dao.listarActivos(eq(7L), eq("TODOS"), anyLong())).thenReturn(List.of(manual()));

        ListaTalleres r = servicio.listar(7);
        assertEquals(1, r.talleres().size());
        assertFalse(r.sincronizacionCompleta());
    }

    @Test
    void errorRestriccionListaConSincronizacionIncompleta() {
        doThrow(new DataIntegrityViolationException("uq sintetico"))
                .when(dao).sincronizarDesdeAdmin(eq(7L), anyLong());
        when(dao.listarActivos(eq(7L), eq("TODOS"), anyLong())).thenReturn(List.of(manual()));

        ListaTalleres r = servicio.listar(7);
        assertEquals(1, r.talleres().size());
        assertFalse(r.sincronizacionCompleta());
    }

    @Test
    void falloCriticoNoSeSilencia() {
        doThrow(new IllegalStateException("fallo critico sintetico"))
                .when(dao).sincronizarDesdeAdmin(eq(7L), anyLong());

        IllegalStateException ex = assertThrows(IllegalStateException.class, () -> servicio.listar(7));
        assertEquals("fallo critico sintetico", ex.getMessage());
    }
}
