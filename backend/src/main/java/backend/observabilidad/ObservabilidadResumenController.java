package backend.observabilidad;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Métricas operativas agregadas (solo lectura).
 * Auth: misma cadena que cron interno ({@code X-MyCar-Cron-Secret}).
 */
@RestController
@RequestMapping("/api/v1/interno/observabilidad")
public class ObservabilidadResumenController {
    private final ObservabilidadResumenService service;

    public ObservabilidadResumenController(ObservabilidadResumenService service) {
        this.service = service;
    }

    @GetMapping("/resumen")
    public ResponseEntity<Map<String, Object>> resumen() {
        return ResponseEntity.ok(service.resumen());
    }
}
