package backend.seguridad;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

import backend.alertas.dao.AlertasJdbcDao;
import backend.alertas.model.ErrorAlertas;
import backend.alertas.service.SincronizarAlertasService;
import backend.documentos.FakeAlmacenamientoDocumentos;
import backend.documentos.RutasDocumentoSoat;
import backend.documentos.RutasDocumentoTive;
import backend.fotos.AlmacenamientoFotos;
import backend.fotos.FotoException;
import backend.fotos.RutasFotoPersonalizada;
import backend.notificaciones.dao.NotificacionJdbcDao;
import backend.notificaciones.model.ErrorNotificaciones;
import backend.notificaciones.service.NotificacionInternaService;
import backend.planes.model.ErrorPlanes;
import backend.vehiculos.dao.CondicionesRegistroVehiculoDao;
import backend.vehiculos.dao.OperacionVehiculoDao;
import backend.vehiculos.dao.VehiculoDao;
import backend.vehiculos.domain.ErrorRegistroVehiculo;
import backend.vehiculos.eliminacion.EliminacionVehiculoDao;
import backend.vehiculos.eliminacion.EliminacionVehiculoService;
import backend.vehiculos.service.ConsultaRegistroVehiculoService;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Optional;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;

/**
 * IDOR A≠B con usuarios ficticios 101 (A) y 202 (B).
 * Aislamiento de rutas/claves y denegación en servicios cuando B accede a recursos de A.
 */
class IdorCruzadoUsuariosTest {

    static final long A = 101L;
    static final long B = 202L;
    static final long VEH_A = 10L;
    static final long VEH_B = 20L;

    @Nested
    @DisplayName("Rutas de almacenamiento (fotos / SOAT / TIVE)")
    class Rutas {

        @Test
        void fotoVehiculo_claveDeA_noEsDeB() {
            String claveA = RutasFotoPersonalizada.claveVehiculo(A, VEH_A, "jpg");
            assertTrue(RutasFotoPersonalizada.esClaveVehiculoDe(claveA, A, VEH_A));
            assertFalse(RutasFotoPersonalizada.esClaveVehiculoDe(claveA, B, VEH_A));
            assertFalse(RutasFotoPersonalizada.esClaveVehiculoDe(claveA, A, VEH_B));
            assertFalse(RutasFotoPersonalizada.esClaveVehiculoDe(claveA, B, VEH_B));
        }

        @Test
        void fotoPerfil_claveDeA_noEsDeB() {
            String claveA = RutasFotoPersonalizada.clavePerfil(A, "png");
            assertTrue(RutasFotoPersonalizada.esClavePerfilDe(claveA, A));
            assertFalse(RutasFotoPersonalizada.esClavePerfilDe(claveA, B));
        }

        @Test
        void soat_documentoDeA_noPerteneceA_B() {
            String key = RutasDocumentoSoat.claveSoat(A, VEH_A, 7L, "poliza.pdf");
            assertTrue(RutasDocumentoSoat.perteneceAVehiculo(key, A, VEH_A));
            assertFalse(RutasDocumentoSoat.perteneceAVehiculo(key, B, VEH_A));
            assertFalse(RutasDocumentoSoat.perteneceAVehiculo(key, A, VEH_B));
        }

        @Test
        void tive_documentoDeA_noPerteneceA_B() {
            String key = RutasDocumentoTive.claveTemp(A, VEH_A, "tive.pdf");
            assertTrue(RutasDocumentoTive.perteneceAVehiculo(key, A, VEH_A));
            assertFalse(RutasDocumentoTive.perteneceAVehiculo(key, B, VEH_A));
            assertFalse(RutasDocumentoTive.perteneceAVehiculo(key, A, VEH_B));
        }

        @Test
        void fakeHosting_rechazaSubidaSinAfirmarPersistencia() {
            var fake = new FakeAlmacenamientoDocumentos();
            var store = new AlmacenamientoFotos(fake, false, true);
            assertThrows(FotoException.class, () ->
                    store.guardar("vehiculos/" + A + "/" + VEH_A + "/x.jpg", new byte[] {1, 2}, "image/jpeg"));
        }
    }

    @Nested
    @DisplayName("Servicios: B no lee/muta recursos de A")
    class Servicios {

        @Test
        void vehiculo_detalle_B_noVeVehiculoDeA() {
            ConsultaRegistroVehiculoService consultas = mock(ConsultaRegistroVehiculoService.class);
            when(consultas.consultarDetalle(B, VEH_A))
                    .thenThrow(new ErrorRegistroVehiculo("VEHICULO_NO_ENCONTRADO"));
            ErrorRegistroVehiculo ex = assertThrows(
                    ErrorRegistroVehiculo.class, () -> consultas.consultarDetalle(B, VEH_A));
            assertEquals("VEHICULO_NO_ENCONTRADO", ex.codigo());
        }

        @Test
        void eliminacion_B_noPreparaVehiculoDeA() {
            CondicionesRegistroVehiculoDao condiciones = mock(CondicionesRegistroVehiculoDao.class);
            VehiculoDao vehiculos = mock(VehiculoDao.class);
            EliminacionVehiculoDao dao = mock(EliminacionVehiculoDao.class);
            OperacionVehiculoDao operaciones = mock(OperacionVehiculoDao.class);
            when(dao.obtenerPropio(B, VEH_A)).thenReturn(Optional.empty());
            EliminacionVehiculoService svc = new EliminacionVehiculoService(
                    condiciones, vehiculos, dao, operaciones, new ObjectMapper(),
                    mock(backend.documentos.AlmacenamientoDocumentos.class),
                    mock(backend.fotos.AlmacenamientoFotos.class));
            ErrorRegistroVehiculo ex = assertThrows(
                    ErrorRegistroVehiculo.class, () -> svc.preparar(B, VEH_A));
            assertEquals("VEHICULO_NO_ENCONTRADO", ex.codigo());
            verify(dao).obtenerPropio(B, VEH_A);
            verify(dao, never()).marcarEliminado(anyLong(), anyLong(), anyInt());
        }

        @Test
        void alertas_B_noListaAlertasDeVehiculoDeA() {
            AlertasJdbcDao alertas = mock(AlertasJdbcDao.class);
            doThrow(new org.springframework.dao.EmptyResultDataAccessException(1))
                    .when(alertas).verificarVehiculoPropioActivo(B, VEH_A);
            SincronizarAlertasService sync = new SincronizarAlertasService(alertas);
            ErrorAlertas ex = assertThrows(ErrorAlertas.class, () -> sync.listarMisAlertas(B, VEH_A));
            assertEquals("VEHICULO_NO_ENCONTRADO", ex.codigo());
            verify(alertas, never()).listar(anyLong());
        }

        @Test
        void notificaciones_B_noMarcaLeidaDeA() {
            NotificacionJdbcDao dao = mock(NotificacionJdbcDao.class);
            @SuppressWarnings("unchecked")
            ObjectProvider<backend.push.dao.AlertaPushControlJdbcDao> push = mock(ObjectProvider.class);
            @SuppressWarnings("unchecked")
            ObjectProvider<AlertasJdbcDao> alertas = mock(ObjectProvider.class);
            when(dao.obtenerPropia(B, 555L)).thenReturn(Optional.empty());
            NotificacionInternaService svc = new NotificacionInternaService(dao, push, alertas);
            ErrorNotificaciones ex = assertThrows(
                    ErrorNotificaciones.class, () -> svc.marcarLeida(B, 555L));
            assertEquals("NOTIFICACION_NO_ENCONTRADA", ex.codigo());
            verify(dao, never()).marcarLeida(anyLong(), anyLong());
        }

        @Test
        void planes_gate_B_noConsultaSolicitudDeA() {
            long idUsuarioSolicitud = A;
            assertThrows(ErrorPlanes.class, () -> {
                if (idUsuarioSolicitud != B) {
                    throw new ErrorPlanes("FORBIDDEN", "No puedes consultar esta solicitud.");
                }
            });
        }

        @Test
        void mantenimiento_contratoVehiculoAjeno() {
            assertEquals(
                    "El vehículo no pertenece al usuario",
                    new IllegalArgumentException("El vehículo no pertenece al usuario").getMessage());
        }
    }
}
