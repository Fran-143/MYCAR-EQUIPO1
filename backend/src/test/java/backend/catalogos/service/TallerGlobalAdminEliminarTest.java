package backend.catalogos.service;

import backend.catalogos.dao.CatalogoAuditoriaDao;
import backend.catalogos.dao.TallerGlobalAdminDao;
import backend.catalogos.dao.TallerGlobalAdminDao.TallerFila;
import backend.talleres.service.ValidadorTaller;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.Instant;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TallerGlobalAdminEliminarTest {
    @Mock TallerGlobalAdminDao dao;
    @Mock CatalogoAuditoriaDao auditoria;
    @Mock ValidadorTaller validador;
    @InjectMocks TallerGlobalAdminService service;

    @Test
    void eliminarBorraGlobalYAuditaAccionEliminar() {
        TallerFila actual = new TallerFila(
                9L, "Taller Demo", "3001234567", null, null,
                true, false, "ACTIVO", false, null, Instant.parse("2026-01-01T00:00:00Z"));
        when(dao.porId(9L)).thenReturn(Optional.of(actual));

        Map<String, Object> out = service.eliminar(42L, 9L);

        assertEquals(9L, out.get("id"));
        assertEquals(true, out.get("eliminado"));
        assertEquals("Taller Demo", out.get("nombre"));
        verify(dao).eliminar(9L);

        ArgumentCaptor<String> accion = ArgumentCaptor.forClass(String.class);
        verify(auditoria).registrar(
                eq("TALLER_GLOBAL"), eq(9L), accion.capture(),
                eq("Taller Demo"), isNull(), eq(42L), eq("OK"));
        assertEquals("ELIMINAR", accion.getValue());
        assertTrue(accion.getValue().length() <= 24);
    }
}
