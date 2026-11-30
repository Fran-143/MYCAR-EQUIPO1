package backend.observabilidad;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.UUID;
import org.slf4j.MDC;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Correlación técnica para logs estructurados. No altera reglas de negocio ni respuestas.
 * No registra cuerpos, tokens ni PII.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 20)
@ConditionalOnProperty(prefix = "mycar.observabilidad", name = "correlation-filter", havingValue = "true")
public class CorrelationIdFilter extends OncePerRequestFilter {

    public static final String HEADER = "X-Correlation-Id";
    public static final String MDC_KEY = "correlationId";

    @Override
    protected void doFilterInternal(
            HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {
        String incoming = request.getHeader(HEADER);
        String id;
        if (incoming == null || incoming.isBlank()) {
            id = UUID.randomUUID().toString().replace("-", "").substring(0, 16);
        } else {
            String cleaned = incoming.trim().replaceAll("[^a-zA-Z0-9\\-_]", "");
            id = cleaned.isEmpty()
                    ? UUID.randomUUID().toString().replace("-", "").substring(0, 16)
                    : cleaned.substring(0, Math.min(64, cleaned.length()));
        }
        MDC.put(MDC_KEY, id);
        MDC.put("component", "http");
        response.setHeader(HEADER, id);
        try {
            filterChain.doFilter(request, response);
        } finally {
            MDC.remove(MDC_KEY);
            MDC.remove("component");
            MDC.remove("eventType");
        }
    }
}
