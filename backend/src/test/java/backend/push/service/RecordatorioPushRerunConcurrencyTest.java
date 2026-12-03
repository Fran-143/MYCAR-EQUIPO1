package backend.push.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.dao.AlertaPushControlJdbcDao;
import backend.push.dao.RecordatorioPushJdbcDao;
import backend.push.horario.VentanaPushLima;
import backend.push.service.RecordatorioPushService.ResultadoProgramado;
import java.time.LocalDate;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

/**
 * BUG01 — rerunPendiente debe consumirse al liberar enCurso en cron y evaluación.
 * Sin FCM real: mocks + latches deterministas.
 */
class RecordatorioPushRerunConcurrencyTest {

    private RecordatorioPushJdbcDao alertas;
    private AlertaPushControlJdbcDao control;
    private OutboxPushService outbox;
    private PreferenciaNotificacionJdbcDao preferencias;
    private VentanaPushLima ventana;
    private AtomicInteger pasadasEncado;
    private CountDownLatch enMedioDePrimeraPasada;
    private CountDownLatch liberarPrimeraPasada;
    private ExecutorService pool;

    @BeforeEach
    void preparar() {
        alertas = mock(RecordatorioPushJdbcDao.class);
        control = mock(AlertaPushControlJdbcDao.class);
        outbox = mock(OutboxPushService.class);
        preferencias = mock(PreferenciaNotificacionJdbcDao.class);
        ventana = mock(VentanaPushLima.class);
        pasadasEncado = new AtomicInteger();
        enMedioDePrimeraPasada = new CountDownLatch(1);
        liberarPrimeraPasada = new CountDownLatch(1);
        pool = Executors.newFixedThreadPool(2);

        when(ventana.hoyLima()).thenReturn(LocalDate.of(2026, 12, 2));
        when(ventana.enVentanaDespacho()).thenReturn(true);
        when(outbox.procesarLote(anyInt())).thenReturn(0);
        when(alertas.listarSoatActivasPush()).thenReturn(List.of());
        when(alertas.listarKilometrajeElegiblesHoy(any())).thenReturn(List.of());
        when(alertas.listarMantenimientoActivasPush()).thenAnswer(inv -> {
            int n = pasadasEncado.incrementAndGet();
            if (n == 1) {
                enMedioDePrimeraPasada.countDown();
                assertTrue(liberarPrimeraPasada.await(5, TimeUnit.SECONDS));
            }
            return List.of();
        });
    }

    @AfterEach
    void cerrar() throws InterruptedException {
        pool.shutdownNow();
        assertTrue(pool.awaitTermination(5, TimeUnit.SECONDS));
    }

    private RecordatorioPushService servicio() {
        return new RecordatorioPushService(
                alertas, control, outbox, preferencias, ventana, 25, true);
    }

    @Test
    @Timeout(15)
    void cronDrenaRerunPendienteTrasCambioConcurrente() throws Exception {
        RecordatorioPushService svc = servicio();
        Future<ResultadoProgramado> cron = pool.submit(svc::ejecutarVentanaProgramada);
        assertTrue(enMedioDePrimeraPasada.await(5, TimeUnit.SECONDS));

        ResultadoProgramado concurrente = svc.encolarYDespacharTrasCambio();
        assertTrue(concurrente.omitidoEnCurso());
        liberarPrimeraPasada.countDown();

        ResultadoProgramado resultadoCron = cron.get(5, TimeUnit.SECONDS);
        assertFalse(resultadoCron.omitidoEnCurso());
        assertTrue(
                pasadasEncado.get() >= 2,
                "Se esperaba drain de rerunPendiente tras cron; pasadas=" + pasadasEncado.get());
    }

    @Test
    @Timeout(15)
    void evaluacionDrenaRerunPendienteTrasCambioConcurrente() throws Exception {
        RecordatorioPushService svc = servicio();
        Future<ResultadoProgramado> eval = pool.submit(svc::encolarCandidatosTrasEvaluacion);
        assertTrue(enMedioDePrimeraPasada.await(5, TimeUnit.SECONDS));

        ResultadoProgramado concurrente = svc.encolarYDespacharTrasCambio();
        assertTrue(concurrente.omitidoEnCurso());
        liberarPrimeraPasada.countDown();

        ResultadoProgramado resultadoEval = eval.get(5, TimeUnit.SECONDS);
        assertFalse(resultadoEval.omitidoEnCurso());
        assertTrue(
                pasadasEncado.get() >= 2,
                "Se esperaba drain de rerunPendiente tras evaluación; pasadas=" + pasadasEncado.get());
    }

    @Test
    @Timeout(15)
    void trasCambioDrenaRerunDeSegundoHiloSinDuplicarBloqueo() throws Exception {
        RecordatorioPushService svc = servicio();
        Future<ResultadoProgramado> primero = pool.submit(svc::encolarYDespacharTrasCambio);
        assertTrue(enMedioDePrimeraPasada.await(5, TimeUnit.SECONDS));

        ResultadoProgramado segundo = svc.encolarYDespacharTrasCambio();
        assertTrue(segundo.omitidoEnCurso());
        liberarPrimeraPasada.countDown();

        ResultadoProgramado resultado = primero.get(5, TimeUnit.SECONDS);
        assertFalse(resultado.omitidoEnCurso());
        assertTrue(pasadasEncado.get() >= 2);
    }

    @Test
    @Timeout(15)
    void excepcionLiberaEnCursoYPermiteEjecucionPosterior() {
        liberarPrimeraPasada.countDown();
        org.mockito.Mockito.doAnswer(inv -> {
            pasadasEncado.incrementAndGet();
            throw new IllegalStateException("fallo sintetico local");
        }).when(alertas).listarMantenimientoActivasPush();
        RecordatorioPushService svc = servicio();
        try {
            svc.ejecutarVentanaProgramada();
        } catch (IllegalStateException expected) {
            assertEquals("fallo sintetico local", expected.getMessage());
        }

        pasadasEncado.set(0);
        // doReturn evita reinvocar el stub que lanza al redefinir with when(...).
        org.mockito.Mockito.doReturn(List.of()).when(alertas).listarMantenimientoActivasPush();
        org.mockito.Mockito.doReturn(List.of()).when(alertas).listarSoatActivasPush();
        org.mockito.Mockito.doReturn(List.of()).when(alertas).listarKilometrajeElegiblesHoy(any());
        ResultadoProgramado r = svc.encolarYDespacharTrasCambio();
        assertFalse(r.omitidoEnCurso());
    }

    @Test
    @Timeout(15)
    void ejecucionNormalSinConcurrenciaUnaSolaPasada() {
        liberarPrimeraPasada.countDown();
        RecordatorioPushService svc = servicio();
        ResultadoProgramado r = svc.ejecutarVentanaProgramada();
        assertFalse(r.omitidoEnCurso());
        assertEquals(1, pasadasEncado.get());
    }
}
