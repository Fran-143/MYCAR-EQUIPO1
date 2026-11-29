package backend.catalogos.service;

import backend.catalogos.dao.AseguradoraSoatDao;
import backend.catalogos.dao.AseguradoraSoatDao.AseguradoraFila;
import backend.soat.api.dto.ContratoSoat;
import backend.soat.model.ErrorSoat;
import backend.soat.service.CatalogoAseguradorasSoat;
import backend.soat.service.ValidadorSoat;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/**
 * Regresión: con OTRA activa, perfil(nombre libre) no debe reentrar a
 * CatalogoAseguradorasSoat.perfil (StackOverflow → HTTP 500 en alta SOAT).
 */
class AseguradoraCatalogoPerfilRecursionTest {

    private AseguradoraCatalogoService catalogo;

    @BeforeEach
    void setUp() {
        Instant now = Instant.parse("2026-01-01T00:00:00Z");
        AseguradoraSoatDao dao = mock(AseguradoraSoatDao.class);
        when(dao.listarTodas()).thenReturn(List.of(
                new AseguradoraFila(1L, "RIMAC", "RIMAC SEGUROS", true, false,
                        "RIMAC", "Ayuda RIMAC", "012-4589", now, now),
                new AseguradoraFila(2L, "OTRA", "Otra aseguradora", true, true,
                        "OTRA ASEGURADORA", "Indica el nombre libre", null, now, now)
        ));
        catalogo = new AseguradoraCatalogoService(dao);
        catalogo.reload();
        CatalogoAseguradorasSoat.bind(catalogo);
    }

    @AfterEach
    void tearDown() {
        CatalogoAseguradorasSoat.bind(null);
    }

    @Test
    void perfilNombreLibreNoProvocaStackOverflow() {
        var perfil = assertTimeoutPreemptively(java.time.Duration.ofSeconds(2),
                () -> catalogo.perfil("ASEGURADORA E2E LIBRE"));
        assertNotNull(perfil);
        assertEquals("Validación general.", perfil.mensajeAyuda());
    }

    @Test
    void perfilNombreLibreConEspaciosYViaCatalogoEstatico() {
        assertTimeoutPreemptively(java.time.Duration.ofSeconds(2), () -> {
            assertNotNull(CatalogoAseguradorasSoat.perfil("  Mi Seguros Sur  "));
            assertNotNull(catalogo.perfil("  Mi Seguros Sur  "));
        });
    }

    @Test
    void catalogoActivoSigueResolviendoRimac() {
        assertTrue(CatalogoAseguradorasSoat.esActiva("RIMAC SEGUROS"));
        assertNotNull(catalogo.resolver("RIMAC SEGUROS"));
        var perfil = catalogo.perfil("RIMAC SEGUROS");
        assertEquals("RIMAC", perfil.id());
    }

    @Test
    void otraPermiteNombreLibreEnAlta() {
        assertTrue(catalogo.esOtraActiva());
        assertEquals("ASEGURADORA E2E LIBRE", catalogo.codigoParaAlta("ASEGURADORA E2E LIBRE"));
        assertTrue(CatalogoAseguradorasSoat.esActiva("ASEGURADORA E2E LIBRE"));
    }

    @Test
    void validadorAceptaCatalogoYNombreLibreSinRecursion() {
        LocalDate hoy = LocalDate.now(java.time.ZoneId.of("America/Lima"));
        assertDoesNotThrow(() -> ValidadorSoat.exigirRegistro(
                registro("RIMAC SEGUROS", "012-4589", hoy, hoy.plusYears(1))));
        assertDoesNotThrow(() -> ValidadorSoat.exigirRegistro(
                registro("ASEGURADORA E2E LIBRE", "12345678", hoy, hoy.plusYears(1))));
        assertDoesNotThrow(() -> ValidadorSoat.exigirRegistro(
                registro("Seguros del Valle SAC", "POL-99-88", hoy, hoy.plusYears(1))));
    }

    @Test
    void vigenciaInvalidaSigueSiendoDatosInvalidos() {
        LocalDate hoy = LocalDate.now(java.time.ZoneId.of("America/Lima"));
        ErrorSoat e = assertThrows(ErrorSoat.class, () ->
                ValidadorSoat.exigirRegistro(registro("RIMAC SEGUROS", "012-4589", hoy, hoy.plusMonths(6))));
        assertEquals("DATOS_INVALIDOS", e.codigo());
        assertTrue(e.getMessage().toLowerCase().contains("año")
                || e.getMessage().toLowerCase().contains("vigencia")
                || e.getMessage().toLowerCase().contains("365"));
    }

    @Test
    void datosInvalidosSiguenRechazados() {
        LocalDate hoy = LocalDate.now(java.time.ZoneId.of("America/Lima"));
        ErrorSoat e = assertThrows(ErrorSoat.class, () ->
                ValidadorSoat.exigirRegistro(registro("RIMAC SEGUROS", "ABC@123", hoy, hoy.plusYears(1))));
        assertEquals("DATOS_INVALIDOS", e.codigo());
        assertTrue(e.campos().containsKey("numeroPoliza"));
    }

    private static ContratoSoat.RegistrarRequest registro(
            String aseguradora, String poliza, LocalDate inicio, LocalDate venc) {
        return new ContratoSoat.RegistrarRequest(
                UUID.randomUUID(), aseguradora, poliza, inicio, venc, null, null, null, null);
    }
}
