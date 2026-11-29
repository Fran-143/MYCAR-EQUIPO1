package backend.push.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import backend.notificaciones.api.dto.ContratoPreferenciasNotificacion;
import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.PushNotificationSender;
import backend.push.dao.AlertaPushControlJdbcDao;
import backend.push.dao.DispositivoPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao;
import backend.push.horario.VentanaPushLima;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.jdbc.core.JdbcTemplate;

/** H-P1-09: junction vacío tras purga ⇒ OMITIDO, no envío. */
class OutboxVigenciaResumenTest {
    OutboxPushJdbcDao outbox;
    PreferenciaNotificacionJdbcDao preferencias;
    OutboxPushService servicio;

    @BeforeEach
    @SuppressWarnings("unchecked")
    void preparar() {
        outbox = mock(OutboxPushJdbcDao.class);
        preferencias = mock(PreferenciaNotificacionJdbcDao.class);
        PushNotificationSender sender = mock(PushNotificationSender.class);
        when(sender.proveedor()).thenReturn("FCM");
        when(preferencias.consultar(anyLong())).thenReturn(Optional.of(
                new ContratoPreferenciasNotificacion.PreferenciasResponse(
                        true, true, true, "CONCEDIDO")));
        ObjectProvider<AlertaPushControlJdbcDao> ctrl = mock(ObjectProvider.class);
        when(ctrl.getIfAvailable()).thenReturn(null);
        servicio = new OutboxPushService(
                outbox,
                mock(DispositivoPushJdbcDao.class),
                sender,
                mock(JdbcTemplate.class),
                preferencias,
                ctrl,
                new VentanaPushLima(),
                false);
    }

    @Test
    void resumenSinAlertasVinculadasSeOmite() {
        when(outbox.reclamarPendientes(anyInt())).thenReturn(List.of(
                new OutboxPushJdbcDao.OutboxFila(
                        99L, 12L, null, null, "MANTENIMIENTO", "T", "C", "BANDEJA", 0,
                        "MANTENIMIENTO:USR:12:VENCIDAS:2026-11-28")));
        when(outbox.alertasDeOutbox(99L)).thenReturn(List.of());

        assertEquals(0, servicio.procesarLote(10));
        verify(outbox).marcar(eq(99L), eq("OMITIDO"), eq("vehiculo_o_alerta_no_vigente"));
    }
}
