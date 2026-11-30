package backend.push.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import backend.notificaciones.api.dto.ContratoPreferenciasNotificacion;
import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.PushNotificationSender;
import backend.push.PushNotificationSender.MensajePush;
import backend.push.PushNotificationSender.ResultadoEnvio;
import backend.push.dao.AlertaPushControlJdbcDao;
import backend.push.dao.DispositivoPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao;
import backend.push.horario.VentanaPushLima;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.jdbc.core.JdbcTemplate;

class OutboxPushServiceTest {
    OutboxPushJdbcDao outbox;
    DispositivoPushJdbcDao dispositivos;
    PushNotificationSender sender;
    PreferenciaNotificacionJdbcDao preferencias;
    AlertaPushControlJdbcDao control;
    JdbcTemplate jdbc;
    OutboxPushService servicio;

    @BeforeEach
    @SuppressWarnings("unchecked")
    void preparar() {
        outbox = mock(OutboxPushJdbcDao.class);
        dispositivos = mock(DispositivoPushJdbcDao.class);
        sender = mock(PushNotificationSender.class);
        preferencias = mock(PreferenciaNotificacionJdbcDao.class);
        control = mock(AlertaPushControlJdbcDao.class);
        jdbc = mock(JdbcTemplate.class);
        ObjectProvider<AlertaPushControlJdbcDao> ctrlProv = mock(ObjectProvider.class);
        when(ctrlProv.getIfAvailable()).thenReturn(control);
        when(sender.proveedor()).thenReturn("FCM");
        when(preferencias.consultar(anyLong())).thenReturn(Optional.of(
                new ContratoPreferenciasNotificacion.PreferenciasResponse(
                        true, true, true, "CONCEDIDO")));
        when(jdbc.query(contains("SELECT estado FROM mycar.alerta"), any(org.springframework.jdbc.core.ResultSetExtractor.class), anyLong()))
                .thenReturn("PENDIENTE");
        // Vigencia de alerta/vehículo/notificación (sigueVigenteParaEnvio).
        when(jdbc.query(contains("SELECT EXISTS"), any(org.springframework.jdbc.core.ResultSetExtractor.class), anyLong()))
                .thenReturn(Boolean.TRUE);
        // RF43 global ACTIVO para KM (todos los usuarios en prueba).
        when(jdbc.query(contains("config_recordatorio_km_usuario"),
                any(org.springframework.jdbc.core.ResultSetExtractor.class), anyLong()))
                .thenReturn(Boolean.TRUE);
        when(outbox.licenciaYaEnviadaHoy(anyLong(), any())).thenReturn(false);
        when(outbox.omitirHermanosLicenciaPendientes(anyLong(), anyLong(), any())).thenReturn(0);
        servicio = new OutboxPushService(
                outbox, dispositivos, sender, jdbc, preferencias,
                ctrlProv, new VentanaPushLima(), false);
    }

    @Test
    void procesarEnviaYMarcaEnviadoYControl() {
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        1L, 12L, 5L, 99L, "MANTENIMIENTO", "T", "C", "DETALLE_ALERTA", 0,
                        "MANT:5:2026-11-12:ENTRADA_ESTADO")));
        when(outbox.alertasDeOutbox(1L)).thenReturn(List.of(5L));
        when(dispositivos.listarActivos(12L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(outbox).marcar(1L, "ENVIADO", null);
        verify(control).upsertEnvio(eq(5L), eq("PENDIENTE"), any(), eq("ENTRADA_ESTADO"));
    }

    @Test
    void errorTemporalNoActualizaControl() {
        when(outbox.reclamarPendientes(anyInt())).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        2L, 12L, 5L, 99L, "MANTENIMIENTO", "T", "C", "DETALLE_ALERTA", 0,
                        "MANT:5:2026-11-12:ENTRADA_ESTADO")));
        when(dispositivos.listarActivos(12L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ERROR_TEMPORAL);

        assertEquals(0, servicio.procesarLote(5));
        verify(outbox).marcar(2L, "ERROR", "temporal");
        verify(control, never()).upsertEnvio(anyLong(), anyString(), any(), anyString());
    }

    @Test
    void sinProveedorNoProcesa() {
        when(sender.proveedor()).thenReturn("NONE");
        assertEquals(0, servicio.procesarLote(5));
        verify(outbox, never()).reclamarPendientes(anyInt());
    }

    @Test
    void resumenKmConJunctionNotificacionSeEnvia() {
        // Antes: resumen KM solo miraba outbox_push_alerta → OMITIDO falso.
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        416L, 20L, null, null, "KILOMETRAJE",
                        "Actualiza el kilometraje de 2 vehículos", "C", "BANDEJA", 0,
                        "KILOMETRAJE:USR:20:2026-11-30")));
        when(outbox.alertasDeOutbox(416L)).thenReturn(List.of());
        when(outbox.notificacionesDeOutbox(416L)).thenReturn(List.of(6757L, 6758L));
        when(dispositivos.listarActivos(20L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(outbox).marcar(416L, "ENVIADO", null);
        verify(outbox).notificacionesDeOutbox(416L);
    }

    @Test
    void resumenSinJunctionsSeOmite() {
        when(outbox.reclamarPendientes(5)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        99L, 24L, null, null, "KILOMETRAJE", "T", "C", "BANDEJA", 0,
                        "KILOMETRAJE:USR:24:2026-11-30")));
        when(outbox.alertasDeOutbox(99L)).thenReturn(List.of());
        when(outbox.notificacionesDeOutbox(99L)).thenReturn(List.of());

        assertEquals(0, servicio.procesarLote(5));
        verify(outbox).marcar(99L, "OMITIDO", "vehiculo_o_alerta_no_vigente");
        verify(sender, never()).enviar(any());
    }

    @Test
    void licenciaIndividualEnviaYRegistraControl() {
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        500L, 16L, 130L, 13696L, "LICENCIA",
                        "Licencia vencida", "Tu licencia está vencida.", "DETALLE_ALERTA", 0,
                        "LIC:130:2026-11-30")));
        when(outbox.alertasDeOutbox(500L)).thenReturn(List.of(130L));
        when(outbox.licenciaYaEnviadaHoy(eq(130L), any())).thenReturn(false);
        when(jdbc.query(contains("SELECT estado FROM mycar.alerta"),
                any(org.springframework.jdbc.core.ResultSetExtractor.class), eq(130L)))
                .thenReturn("VENCIDA");
        when(dispositivos.listarActivos(16L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(outbox).marcar(500L, "ENVIADO", null);
        verify(outbox).omitirHermanosLicenciaPendientes(eq(500L), eq(130L), any());
        verify(control).upsertEnvio(eq(130L), eq("VENCIDA"), any(), anyString());
    }

    @Test
    void licenciaPendienteEncoladaLuegoVencidaSoloUnDespacho() {
        // 00:10 encoló PENDIENTE; luego estado→VENCIDA y quedó otro outbox legacy.
        // A las 05:00 solo uno debe enviarse; el hermano se omite.
        var pendiente = new OutboxPushJdbcDao.OutboxFila(
                1L, 16L, 130L, 10L, "LICENCIA",
                "Licencia por vencer", "Corresponde renovar tu licencia de conducir.",
                "DETALLE_ALERTA", 0, "LIC:130:2026-11-12:ENTRADA_ESTADO:PENDIENTE");
        var vencida = new OutboxPushJdbcDao.OutboxFila(
                2L, 16L, 130L, 10L, "LICENCIA",
                "Licencia vencida", "Tu licencia de conducir está vencida.",
                "DETALLE_ALERTA", 0, "LIC:130:2026-11-12:ENTRADA_ESTADO:VENCIDA");
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(pendiente, vencida));
        when(outbox.licenciaYaEnviadaHoy(eq(130L), any()))
                .thenReturn(false)  // primer fila
                .thenReturn(true);  // segunda: ya enviada tras la primera
        when(jdbc.query(contains("SELECT estado FROM mycar.alerta"),
                any(org.springframework.jdbc.core.ResultSetExtractor.class), eq(130L)))
                .thenReturn("VENCIDA");
        when(dispositivos.listarActivos(16L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(sender, org.mockito.Mockito.times(1)).enviar(any(MensajePush.class));
        verify(outbox).marcar(1L, "ENVIADO", null);
        verify(outbox).marcar(2L, "OMITIDO", "licencia_ya_enviada_hoy");
        verify(outbox).omitirHermanosLicenciaPendientes(eq(1L), eq(130L), any());
        verify(outbox).actualizarContenido(eq(1L), eq("Licencia vencida"),
                contains("vencida"), anyString());
    }

    @Test
    void permisoDenegadoOmiteCualquierUsuario() {
        when(preferencias.consultar(anyLong())).thenReturn(Optional.of(
                new ContratoPreferenciasNotificacion.PreferenciasResponse(
                        true, true, true, "DENEGADO")));
        when(outbox.reclamarPendientes(5)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        7L, 99L, 130L, null, "LICENCIA", "T", "C", "DETALLE_ALERTA", 0,
                        "LIC:130:2026-11-30:ENTRADA_ESTADO:VENCIDA")));

        assertEquals(0, servicio.procesarLote(5));
        verify(outbox).marcar(7L, "OMITIDO", "rf48_off");
        verify(sender, never()).enviar(any());
    }

    @Test
    void licenciaRenovadaONoVigenteSeOmite() {
        when(jdbc.query(contains("SELECT EXISTS"),
                any(org.springframework.jdbc.core.ResultSetExtractor.class), anyLong()))
                .thenReturn(Boolean.FALSE);
        when(outbox.reclamarPendientes(5)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        8L, 16L, 130L, 13696L, "LICENCIA", "Licencia vencida", "C",
                        "DETALLE_ALERTA", 0, "LIC:130:2026-11-30:ENTRADA_ESTADO:VENCIDA")));

        assertEquals(0, servicio.procesarLote(5));
        verify(outbox).marcar(8L, "OMITIDO", "vehiculo_o_alerta_no_vigente");
        verify(sender, never()).enviar(any());
        verify(control, never()).upsertEnvio(anyLong(), anyString(), any(), anyString());
    }

    @Test
    void kmIndividualConIdNotificacionSeEnvia() {
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        414L, 16L, null, 6756L, "KILOMETRAJE",
                        "Actualiza el kilometraje de tu vehículo", "C", "BANDEJA", 0,
                        "KM:NOTIF:6756:2026-11-30")));
        when(dispositivos.listarActivos(16L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(outbox).marcar(414L, "ENVIADO", null);
        verify(control, never()).upsertEnvio(anyLong(), anyString(), any(), anyString());
    }

    @Test
    void soatYMantSiguenRegistrandoControlTrasEnvio() {
        when(outbox.reclamarPendientes(10)).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        11L, 12L, 44L, 88L, "SOAT", "SOAT vencido", "C", "BANDEJA", 0,
                        "SOAT:44:2026-11-30:HITO_SOAT:VENCIDA")));
        when(outbox.alertasDeOutbox(11L)).thenReturn(List.of(44L));
        when(jdbc.query(contains("SELECT estado FROM mycar.alerta"),
                any(org.springframework.jdbc.core.ResultSetExtractor.class), eq(44L)))
                .thenReturn("VENCIDA");
        when(dispositivos.listarActivos(12L, "FCM")).thenReturn(List.of(
                new DispositivoPushJdbcDao.TokenActivo("tok", UUID.randomUUID())));
        when(sender.enviar(any(MensajePush.class))).thenReturn(ResultadoEnvio.ENVIADO);

        assertEquals(1, servicio.procesarLote(10));
        verify(control).upsertEnvio(eq(44L), eq("VENCIDA"), any(), anyString());
    }
}
