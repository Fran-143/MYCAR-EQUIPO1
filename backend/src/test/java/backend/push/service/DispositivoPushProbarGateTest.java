package backend.push.service;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.PushNotificationSender;
import backend.push.dao.DispositivoPushJdbcDao;
import backend.recordatorioskm.dao.RecordatorioKmJdbcDao;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

/** H-P1-03: probar* deshabilitado cuando mycar.fcm.probar-habilitado=false. */
class DispositivoPushProbarGateTest {

    @Test
    void probarRechazaSiFlagOff() {
        PushNotificationSender sender = mock(PushNotificationSender.class);
        when(sender.proveedor()).thenReturn("FCM");
        var servicio = new DispositivoPushService(
                mock(DispositivoPushJdbcDao.class),
                sender,
                mock(PreferenciaNotificacionJdbcDao.class),
                mock(RecordatorioKmJdbcDao.class),
                mock(JdbcTemplate.class),
                false);
        assertThrows(IllegalStateException.class, () -> servicio.probar(1L, null));
        assertThrows(IllegalStateException.class, () -> servicio.probarKm(1L, null));
    }
}
