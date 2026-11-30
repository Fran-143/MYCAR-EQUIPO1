package backend.observabilidad;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

/** Consultas de solo lectura sobre outbox_push. Sin escrituras. */
@Repository
public class OutboxMetricasDao {
    private final JdbcTemplate jdbc;

    public OutboxMetricasDao(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Map<String, Long> contarPorEstado() {
        List<Map<String, Object>> rows = jdbc.queryForList(
                """
                SELECT estado, COUNT(*) AS n
                FROM mycar.outbox_push
                GROUP BY estado
                """);
        Map<String, Long> out = new LinkedHashMap<>();
        out.put("PENDIENTE", 0L);
        out.put("ENVIADO", 0L);
        out.put("ERROR", 0L);
        out.put("OMITIDO", 0L);
        for (Map<String, Object> row : rows) {
            String estado = String.valueOf(row.get("estado"));
            long n = ((Number) row.get("n")).longValue();
            out.put(estado, n);
        }
        return out;
    }
}
