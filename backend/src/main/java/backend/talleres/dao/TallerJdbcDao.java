package backend.talleres.dao;

import backend.talleres.model.DatosTaller.Taller;
import backend.talleres.model.DatosTaller.TallerGlobal;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class TallerJdbcDao implements TallerDao {
    private static final String COLS = """
            id_taller, nombre, telefono, correo, direccion, notas,
            estado, favorito, version_fila, creado_utc, origen, tiene_whatsapp,
            contacto_autorizado, id_taller_global
            """;

    private final JdbcTemplate jdbc;

    public TallerJdbcDao(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    private static final String COLS_T = """
            t.id_taller, t.id_usuario, t.nombre, t.telefono, t.correo, t.direccion, t.notas,
            t.estado, t.favorito, t.version_fila, t.creado_utc, t.origen, t.tiene_whatsapp,
            t.contacto_autorizado, t.id_taller_global
            """;

    /** ASOCIADO: datos vivos del admin (taller_global); MANUAL: copia local. */
    private static final String COLS_T_ADMIN = """
            t.id_taller, t.id_usuario,
            CASE WHEN t.origen = 'ASOCIADO' AND g.nombre IS NOT NULL THEN g.nombre ELSE t.nombre END AS nombre,
            CASE WHEN t.origen = 'ASOCIADO' THEN g.telefono ELSE t.telefono END AS telefono,
            CASE WHEN t.origen = 'ASOCIADO' THEN g.correo ELSE t.correo END AS correo,
            CASE WHEN t.origen = 'ASOCIADO' THEN g.direccion ELSE t.direccion END AS direccion,
            t.notas, t.estado, t.favorito, t.version_fila, t.creado_utc, t.origen,
            CASE WHEN t.origen = 'ASOCIADO'
                 THEN COALESCE(g.tiene_whatsapp, false) ELSE t.tiene_whatsapp END AS tiene_whatsapp,
            CASE WHEN t.origen = 'ASOCIADO'
                 THEN COALESCE(g.contacto_autorizado, false) ELSE COALESCE(t.contacto_autorizado, false)
            END AS contacto_autorizado,
            t.id_taller_global
            """;

    @Override
    public List<Taller> listarActivos(long idUsuario, String filtroOrigen, long idUsuarioPilotoDemo) {
        String origen = filtroOrigen == null ? "TODOS" : filtroOrigen.trim().toUpperCase();
        // ASOCIADO solo si admin lo tiene ACTIVO y no es demo. Piloto/demo no se mezcla en Mis talleres.
        if ("MANUAL".equals(origen)) {
            return jdbc.query("""
                    SELECT %s FROM mycar.taller t
                    WHERE t.id_usuario = ? AND t.estado = 'ACTIVO' AND t.origen = 'MANUAL'
                    ORDER BY t.favorito DESC, lower(t.nombre), t.id_taller
                    """.formatted(COLS_T), this::map, idUsuario);
        }
        // ORDER BY no puede usar lower(nombre): con JOIN es ambiguo (t.nombre vs g.nombre) y tumba el API.
        String ordenNombreAdmin = """
                lower(CASE WHEN t.origen = 'ASOCIADO' AND g.nombre IS NOT NULL
                           THEN g.nombre ELSE t.nombre END)
                """;
        if ("ASOCIADO".equals(origen)) {
            return jdbc.query("""
                    SELECT %s FROM mycar.taller t
                    JOIN mycar.taller_global g ON g.id_taller_global = t.id_taller_global
                    WHERE t.id_usuario = ? AND t.estado = 'ACTIVO' AND t.origen = 'ASOCIADO'
                      AND g.estado = 'ACTIVO'
                      AND COALESCE(g.es_demo, false) = false
                    ORDER BY t.favorito DESC, %s, t.id_taller
                    """.formatted(COLS_T_ADMIN, ordenNombreAdmin), this::map, idUsuario);
        }
        return jdbc.query("""
                SELECT %s FROM mycar.taller t
                LEFT JOIN mycar.taller_global g ON g.id_taller_global = t.id_taller_global
                WHERE t.id_usuario = ? AND t.estado = 'ACTIVO'
                  AND (
                    t.origen = 'MANUAL'
                    OR (
                      t.origen = 'ASOCIADO'
                      AND g.estado = 'ACTIVO'
                      AND COALESCE(g.es_demo, false) = false
                    )
                  )
                ORDER BY t.favorito DESC, %s, t.id_taller
                """.formatted(COLS_T_ADMIN, ordenNombreAdmin), this::map, idUsuario);
    }

    @Override
    public Optional<Taller> propio(long idUsuario, long idTaller) {
        return jdbc.query("""
                SELECT %s FROM mycar.taller t
                LEFT JOIN mycar.taller_global g ON g.id_taller_global = t.id_taller_global
                WHERE t.id_usuario = ? AND t.id_taller = ?
                """.formatted(COLS_T_ADMIN), this::map, idUsuario, idTaller).stream().findFirst();
    }

    @Override
    public Optional<Taller> propioActivo(long idUsuario, long idTaller) {
        return propio(idUsuario, idTaller).filter(t -> "ACTIVO".equals(t.estado()));
    }

    @Override
    public boolean existeNombreActivo(long idUsuario, String nombre, long idExcluir) {
        Integer n = jdbc.queryForObject("""
                SELECT count(*)::int FROM mycar.taller
                WHERE id_usuario = ? AND estado = 'ACTIVO' AND nombre = ?
                  AND (? <= 0 OR id_taller <> ?)
                """, Integer.class, idUsuario, nombre, idExcluir, idExcluir);
        return n != null && n > 0;
    }

    @Override
    public boolean existeTelefonoManualActivo(long idUsuario, String telefono, long idExcluir) {
        if (telefono == null || telefono.isBlank()) return false;
        Integer n = jdbc.queryForObject("""
                SELECT count(*)::int FROM mycar.taller
                WHERE id_usuario = ? AND estado = 'ACTIVO' AND origen = 'MANUAL'
                  AND telefono = ? AND (? <= 0 OR id_taller <> ?)
                """, Integer.class, idUsuario, telefono, idExcluir, idExcluir);
        return n != null && n > 0;
    }

    @Override
    public Taller insertarManual(long idUsuario, String nombre, String telefono, String correo,
                                 String direccion, String notas, boolean tieneWhatsapp) {
        return jdbc.queryForObject("""
                INSERT INTO mycar.taller (
                    id_usuario, nombre, telefono, correo, direccion, notas,
                    estado, favorito, version_fila, origen, tiene_whatsapp, contacto_autorizado, id_taller_global)
                VALUES (?, ?, ?, ?, ?, ?, 'ACTIVO', false, 0, 'MANUAL', ?, false, NULL)
                RETURNING %s
                """.formatted(COLS), this::map,
                idUsuario, nombre, telefono, correo, direccion, notas, tieneWhatsapp);
    }

    @Override
    public Optional<TallerGlobal> globalActivo(long idTallerGlobal) {
        return jdbc.query("""
                SELECT id_taller_global, nombre, telefono, correo, direccion, tiene_whatsapp,
                       COALESCE(contacto_autorizado, false) AS contacto_autorizado, estado,
                       COALESCE(es_demo, false) AS es_demo
                FROM mycar.taller_global
                WHERE id_taller_global = ? AND estado = 'ACTIVO'
                """, this::mapGlobal, idTallerGlobal).stream().findFirst();
    }

    @Override
    public List<TallerGlobal> listarGlobalesActivos(long idUsuario, String busqueda, long idUsuarioPilotoDemo) {
        String q = busqueda == null ? "" : busqueda.trim();
        // Catálogo usuario: solo oficiales ACTIVO no demo (admin es la fuente).
        if (q.isEmpty()) {
            return jdbc.query("""
                    SELECT id_taller_global, nombre, telefono, correo, direccion, tiene_whatsapp,
                           COALESCE(contacto_autorizado, false) AS contacto_autorizado, estado,
                           COALESCE(es_demo, false) AS es_demo
                    FROM mycar.taller_global
                    WHERE estado = 'ACTIVO'
                      AND COALESCE(es_demo, false) = false
                    ORDER BY lower(nombre), id_taller_global
                    """, this::mapGlobal);
        }
        String like = "%" + q.toUpperCase() + "%";
        return jdbc.query("""
                SELECT id_taller_global, nombre, telefono, correo, direccion, tiene_whatsapp,
                       COALESCE(contacto_autorizado, false) AS contacto_autorizado, estado,
                       COALESCE(es_demo, false) AS es_demo
                FROM mycar.taller_global
                WHERE estado = 'ACTIVO'
                  AND COALESCE(es_demo, false) = false
                  AND upper(nombre) LIKE ?
                ORDER BY lower(nombre), id_taller_global
                """, this::mapGlobal, like);
    }

    @Override
    public TallerGlobal insertarGlobal(String nombre, String telefono, String correo, String direccion,
                                       boolean tieneWhatsapp, boolean contactoAutorizado, boolean esDemo) {
        return jdbc.queryForObject("""
                INSERT INTO mycar.taller_global
                    (nombre, telefono, correo, direccion, tiene_whatsapp, contacto_autorizado, es_demo, estado)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVO')
                RETURNING id_taller_global, nombre, telefono, correo, direccion, tiene_whatsapp,
                          COALESCE(contacto_autorizado, false) AS contacto_autorizado, estado,
                          COALESCE(es_demo, false) AS es_demo
                """, this::mapGlobal,
                nombre, telefono, correo, direccion, tieneWhatsapp, contactoAutorizado, esDemo);
    }

    @Override
    public boolean existeVinculoAsociadoActivo(long idUsuario, long idTallerGlobal) {
        Integer n = jdbc.queryForObject("""
                SELECT count(*)::int FROM mycar.taller
                WHERE id_usuario = ? AND id_taller_global = ?
                  AND origen = 'ASOCIADO' AND estado = 'ACTIVO'
                """, Integer.class, idUsuario, idTallerGlobal);
        return n != null && n > 0;
    }

    @Override
    public boolean existeVinculoAsociadoAlgunaVez(long idUsuario, long idTallerGlobal) {
        Integer n = jdbc.queryForObject("""
                SELECT count(*)::int FROM mycar.taller
                WHERE id_usuario = ? AND id_taller_global = ?
                  AND origen = 'ASOCIADO'
                """, Integer.class, idUsuario, idTallerGlobal);
        return n != null && n > 0;
    }

    @Override
    public Optional<Taller> vinculoAsociadoCualquierEstado(long idUsuario, long idTallerGlobal) {
        return jdbc.query("""
                SELECT %s FROM mycar.taller
                WHERE id_usuario = ? AND id_taller_global = ? AND origen = 'ASOCIADO'
                ORDER BY CASE WHEN estado = 'ACTIVO' THEN 0 ELSE 1 END, id_taller DESC
                LIMIT 1
                """.formatted(COLS), this::map, idUsuario, idTallerGlobal).stream().findFirst();
    }

    @Override
    public Taller insertarAsociado(long idUsuario, long idTallerGlobal, String nombre, String telefono,
                                   String correo, String direccion, boolean tieneWhatsapp,
                                   boolean contactoAutorizado) {
        return jdbc.queryForObject("""
                INSERT INTO mycar.taller (
                    id_usuario, nombre, telefono, correo, direccion, notas,
                    estado, favorito, version_fila, origen, tiene_whatsapp, contacto_autorizado, id_taller_global)
                VALUES (?, ?, ?, ?, ?, NULL, 'ACTIVO', false, 0, 'ASOCIADO', ?, ?, ?)
                RETURNING %s
                """.formatted(COLS), this::map,
                idUsuario, nombre, telefono, correo, direccion, tieneWhatsapp, contactoAutorizado, idTallerGlobal);
    }

    @Override
    public boolean reactivarAsociado(long idUsuario, long idTaller, String nombre, String telefono,
                                     String correo, String direccion, boolean tieneWhatsapp,
                                     boolean contactoAutorizado) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET estado = 'ACTIVO', nombre = ?, telefono = ?, correo = ?, direccion = ?,
                    tiene_whatsapp = ?, contacto_autorizado = ?, favorito = false,
                    version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND origen = 'ASOCIADO'
                """, nombre, telefono, correo, direccion, tieneWhatsapp, contactoAutorizado,
                idTaller, idUsuario) == 1;
    }

    @Override
    public boolean actualizarAsociadoDesdeGlobal(long idUsuario, long idTaller, String nombre, String telefono,
                                                 String correo, String direccion, boolean tieneWhatsapp,
                                                 boolean contactoAutorizado) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET nombre = ?, telefono = ?, correo = ?, direccion = ?,
                    tiene_whatsapp = ?, contacto_autorizado = ?,
                    version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND origen = 'ASOCIADO' AND estado = 'ACTIVO'
                """, nombre, telefono, correo, direccion, tieneWhatsapp, contactoAutorizado,
                idTaller, idUsuario) == 1;
    }

    @Override
    public int inactivarAsociadosObsoletos(long idUsuario, long idUsuarioPilotoDemo) {
        boolean verDemo = idUsuario > 0 && idUsuario == idUsuarioPilotoDemo;
        return jdbc.update("""
                UPDATE mycar.taller t
                SET estado = 'INACTIVO', favorito = false, version_fila = version_fila + 1
                WHERE t.id_usuario = ? AND t.origen = 'ASOCIADO' AND t.estado = 'ACTIVO'
                  AND NOT EXISTS (
                    SELECT 1 FROM mycar.taller_global g
                    WHERE g.id_taller_global = t.id_taller_global
                      AND g.estado = 'ACTIVO'
                      AND (COALESCE(g.es_demo, false) = false OR ?)
                  )
                """, idUsuario, verDemo);
    }

    @Override
    public void sincronizarDesdeAdmin(long idUsuario, long idUsuarioPilotoDemo) {
        // Fuente de verdad = taller_global.estado. Demos NUNCA entran a Mis talleres.
        // 1) Ocultar todo lo que admin no tiene ACTIVO (incl. INACTIVO / demo / huérfanos)
        jdbc.update("""
                UPDATE mycar.taller t
                SET estado = 'INACTIVO', favorito = false, version_fila = version_fila + 1
                WHERE t.id_usuario = ? AND t.origen = 'ASOCIADO' AND t.estado = 'ACTIVO'
                  AND NOT EXISTS (
                    SELECT 1 FROM mycar.taller_global g
                    WHERE g.id_taller_global = t.id_taller_global
                      AND g.estado = 'ACTIVO'
                      AND COALESCE(g.es_demo, false) = false
                  )
                """, idUsuario);
        // 2) Admin ACTIVO (no demo) + vínculo previo → reactivar y copiar datos
        // Solo escribe / bumpea version_fila si hay cambio real (NULL-safe vía IS DISTINCT FROM).
        jdbc.update("""
                UPDATE mycar.taller t
                SET estado = 'ACTIVO',
                    nombre = CASE
                        WHEN EXISTS (
                            SELECT 1 FROM mycar.taller o
                            WHERE o.id_usuario = t.id_usuario AND o.estado = 'ACTIVO'
                              AND o.nombre = g.nombre AND o.id_taller <> t.id_taller
                        ) THEN left(g.nombre, 120) || ' #' || g.id_taller_global::text
                        ELSE g.nombre
                    END,
                    telefono = g.telefono,
                    correo = g.correo,
                    direccion = g.direccion,
                    tiene_whatsapp = COALESCE(g.tiene_whatsapp, false),
                    contacto_autorizado = COALESCE(g.contacto_autorizado, false),
                    version_fila = t.version_fila + 1
                FROM mycar.taller_global g
                WHERE t.id_usuario = ?
                  AND t.origen = 'ASOCIADO'
                  AND t.id_taller_global = g.id_taller_global
                  AND g.estado = 'ACTIVO'
                  AND COALESCE(g.es_demo, false) = false
                  AND (
                    t.estado IS DISTINCT FROM 'ACTIVO'
                    OR t.telefono IS DISTINCT FROM g.telefono
                    OR t.correo IS DISTINCT FROM g.correo
                    OR t.direccion IS DISTINCT FROM g.direccion
                    OR t.tiene_whatsapp IS DISTINCT FROM COALESCE(g.tiene_whatsapp, false)
                    OR t.contacto_autorizado IS DISTINCT FROM COALESCE(g.contacto_autorizado, false)
                    OR t.nombre IS DISTINCT FROM (
                        CASE
                            WHEN EXISTS (
                                SELECT 1 FROM mycar.taller o
                                WHERE o.id_usuario = t.id_usuario AND o.estado = 'ACTIVO'
                                  AND o.nombre = g.nombre AND o.id_taller <> t.id_taller
                            ) THEN left(g.nombre, 120) || ' #' || g.id_taller_global::text
                            ELSE g.nombre
                        END
                    )
                  )
                """, idUsuario);
        // 3) Admin ACTIVO (no demo) sin vínculo → crear ASOCIADO
        jdbc.update("""
                INSERT INTO mycar.taller (
                    id_usuario, nombre, telefono, correo, direccion, notas,
                    estado, favorito, version_fila, origen, tiene_whatsapp,
                    contacto_autorizado, id_taller_global)
                SELECT
                    ?,
                    CASE
                        WHEN EXISTS (
                            SELECT 1 FROM mycar.taller o
                            WHERE o.id_usuario = ? AND o.estado = 'ACTIVO' AND o.nombre = g.nombre
                        ) THEN left(g.nombre, 120) || ' #' || g.id_taller_global::text
                        ELSE g.nombre
                    END,
                    g.telefono, g.correo, g.direccion, NULL,
                    'ACTIVO', false, 0, 'ASOCIADO',
                    COALESCE(g.tiene_whatsapp, false),
                    COALESCE(g.contacto_autorizado, false),
                    g.id_taller_global
                FROM mycar.taller_global g
                WHERE g.estado = 'ACTIVO'
                  AND COALESCE(g.es_demo, false) = false
                  AND NOT EXISTS (
                    SELECT 1 FROM mycar.taller t
                    WHERE t.id_usuario = ? AND t.id_taller_global = g.id_taller_global
                      AND t.origen = 'ASOCIADO'
                  )
                """, idUsuario, idUsuario, idUsuario);
    }

    @Override
    public int inactivarVinculosPorGlobal(long idTallerGlobal) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET estado = 'INACTIVO', favorito = false, version_fila = version_fila + 1
                WHERE id_taller_global = ? AND origen = 'ASOCIADO' AND estado = 'ACTIVO'
                """, idTallerGlobal);
    }

    @Override
    public int sincronizarVinculosPorGlobal(long idTallerGlobal, String nombre, String telefono,
                                            String correo, String direccion, boolean tieneWhatsapp,
                                            boolean contactoAutorizado) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET nombre = ?, telefono = ?, correo = ?, direccion = ?,
                    tiene_whatsapp = ?, contacto_autorizado = ?,
                    version_fila = version_fila + 1
                WHERE id_taller_global = ? AND origen = 'ASOCIADO' AND estado = 'ACTIVO'
                """, nombre, telefono, correo, direccion, tieneWhatsapp, contactoAutorizado,
                idTallerGlobal);
    }

    @Override
    public boolean actualizarManual(long idUsuario, long idTaller, int versionFila,
                                    String nombre, String telefono, String correo,
                                    String direccion, String notas, boolean tieneWhatsapp) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET nombre = ?, telefono = ?, correo = ?, direccion = ?, notas = ?,
                    tiene_whatsapp = ?, version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND estado = 'ACTIVO'
                  AND origen = 'MANUAL' AND version_fila = ?
                """, nombre, telefono, correo, direccion, notas, tieneWhatsapp,
                idTaller, idUsuario, versionFila) == 1;
    }

    @Override
    public boolean retirar(long idUsuario, long idTaller, int versionFila) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET estado = 'INACTIVO', favorito = false, version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND estado = 'ACTIVO'
                  AND version_fila = ?
                """, idTaller, idUsuario, versionFila) == 1;
    }

    @Override
    public boolean marcarFavoritoAtomico(long idUsuario, long idTaller) {
        // Bloqueo por usuario (todas las filas ACTIVO, orden estable) para serializar
        // marcas concurrentes sin tocar talleres de otros usuarios.
        var ids = jdbc.query("""
                SELECT id_taller FROM mycar.taller
                WHERE id_usuario = ? AND estado = 'ACTIVO'
                ORDER BY id_taller
                FOR UPDATE
                """, (rs, n) -> rs.getLong(1), idUsuario);
        if (ids.stream().noneMatch(id -> id == idTaller)) return false;
        jdbc.update("""
                UPDATE mycar.taller SET favorito = false, version_fila = version_fila + 1
                WHERE id_usuario = ? AND favorito = true AND estado = 'ACTIVO' AND id_taller <> ?
                """, idUsuario, idTaller);
        return jdbc.update("""
                UPDATE mycar.taller
                SET favorito = true, version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND estado = 'ACTIVO'
                """, idTaller, idUsuario) == 1;
    }

    @Override
    public boolean desmarcarFavorito(long idUsuario, long idTaller) {
        return jdbc.update("""
                UPDATE mycar.taller
                SET favorito = false, version_fila = version_fila + 1
                WHERE id_taller = ? AND id_usuario = ? AND estado = 'ACTIVO' AND favorito = true
                """, idTaller, idUsuario) == 1;
    }

    @Override
    public Optional<Taller> favoritoActivo(long idUsuario) {
        return jdbc.query("""
                SELECT %s FROM mycar.taller
                WHERE id_usuario = ? AND estado = 'ACTIVO' AND favorito = true
                ORDER BY id_taller LIMIT 1
                """.formatted(COLS), this::map, idUsuario).stream().findFirst();
    }

    private Taller map(ResultSet r, int n) throws SQLException {
        Timestamp ts = r.getTimestamp("creado_utc");
        String origen = r.getString("origen");
        if (origen == null || origen.isBlank()) origen = "MANUAL";
        boolean editable = "MANUAL".equals(origen);
        Long idGlobal = r.getObject("id_taller_global") == null ? null : r.getLong("id_taller_global");
        boolean contactoAutorizado = false;
        try {
            contactoAutorizado = r.getBoolean("contacto_autorizado");
        } catch (SQLException ignored) {
            // Tests legacy sin columna.
        }
        return new Taller(
                r.getLong("id_taller"),
                r.getString("nombre"),
                r.getString("telefono"),
                r.getString("correo"),
                r.getString("direccion"),
                r.getString("notas"),
                r.getString("estado"),
                r.getBoolean("favorito"),
                r.getInt("version_fila"),
                ts == null ? null : ts.toInstant(),
                origen,
                r.getBoolean("tiene_whatsapp"),
                contactoAutorizado,
                idGlobal,
                editable);
    }

    private TallerGlobal mapGlobal(ResultSet r, int n) throws SQLException {
        boolean esDemo = false;
        boolean contactoAutorizado = false;
        try {
            esDemo = r.getBoolean("es_demo");
        } catch (SQLException ignored) {
            // Columnas legacy en tests sin es_demo.
        }
        try {
            contactoAutorizado = r.getBoolean("contacto_autorizado");
        } catch (SQLException ignored) {
            // Columnas legacy en tests sin contacto_autorizado.
        }
        return new TallerGlobal(
                r.getLong("id_taller_global"),
                r.getString("nombre"),
                r.getString("telefono"),
                r.getString("correo"),
                r.getString("direccion"),
                r.getBoolean("tiene_whatsapp"),
                contactoAutorizado,
                r.getString("estado"),
                esDemo);
    }
}
