package backend.sistema.api.interno;

import backend.push.horario.VentanaPushLima;
import backend.push.service.OutboxPushService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Ping autenticado del Worker Cloudflare: mantiene Render despierto y Neon caliente.
 * En ventana diurna también drena outbox FCM (reintentos).
 */
@RestController
@RequestMapping("/api/v1/interno/sistema")
public class KeepAliveController {
    private final JdbcTemplate jdbc;
    private final OutboxPushService outbox;
    private final VentanaPushLima ventana;
    private final int lote;

    public KeepAliveController(
            JdbcTemplate jdbc,
            OutboxPushService outbox,
            VentanaPushLima ventana,
            @Value("${mycar.fcm.worker-lote:40}") int lote) {
        this.jdbc = jdbc;
        this.outbox = outbox;
        this.ventana = ventana;
        this.lote = lote;
    }

    public record Respuesta(
            boolean ok,
            boolean db,
            boolean ventanaPush,
            int enviados) {}

    @PostMapping("/keepalive")
    public ResponseEntity<Respuesta> keepalive() {
        boolean dbOk = false;
        try {
            Integer one = jdbc.queryForObject("SELECT 1", Integer.class);
            dbOk = one != null && one == 1;
        } catch (RuntimeException ignored) {
            dbOk = false;
        }
        boolean enVentana = ventana.enVentanaDespacho();
        int enviados = 0;
        if (dbOk && enVentana) {
            try {
                enviados = outbox.procesarLote(lote);
            } catch (RuntimeException ignored) {
                enviados = 0;
            }
        }
        return ResponseEntity.ok(new Respuesta(true, dbOk, enVentana, enviados));
    }
}
