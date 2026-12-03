package backend.talleres.dao;

import backend.talleres.model.DatosTaller.Taller;
import backend.talleres.model.DatosTaller.TallerGlobal;
import java.util.List;
import java.util.Optional;

public interface TallerDao {
    List<Taller> listarActivos(long idUsuario, String filtroOrigen, long idUsuarioPilotoDemo);

    Optional<Taller> propio(long idUsuario, long idTaller);

    Optional<Taller> propioActivo(long idUsuario, long idTaller);

    /** true si hay otro taller ACTIVO del usuario con ese nombre (excluye idExcluir si > 0). */
    boolean existeNombreActivo(long idUsuario, String nombre, long idExcluir);

    boolean existeTelefonoManualActivo(long idUsuario, String telefono, long idExcluir);

    Taller insertarManual(long idUsuario, String nombre, String telefono, String correo,
                          String direccion, String notas, boolean tieneWhatsapp);

    Optional<TallerGlobal> globalActivo(long idTallerGlobal);

    /** Catálogo global; filas es_demo solo visibles para {@code idUsuarioPilotoDemo}. */
    List<TallerGlobal> listarGlobalesActivos(long idUsuario, String busqueda, long idUsuarioPilotoDemo);

    /** Alta administrativa de ficha oficial (taller_global). */
    TallerGlobal insertarGlobal(String nombre, String telefono, String correo, String direccion,
                                boolean tieneWhatsapp, boolean contactoAutorizado, boolean esDemo);

    boolean existeVinculoAsociadoActivo(long idUsuario, long idTallerGlobal);

    /** Incluye vínculos retirados. */
    boolean existeVinculoAsociadoAlgunaVez(long idUsuario, long idTallerGlobal);

    Optional<Taller> vinculoAsociadoCualquierEstado(long idUsuario, long idTallerGlobal);

    Taller insertarAsociado(long idUsuario, long idTallerGlobal, String nombre, String telefono,
                            String correo, String direccion, boolean tieneWhatsapp,
                            boolean contactoAutorizado);

    /** Reactiva vínculo ASOCIADO y refresca datos desde el global. */
    boolean reactivarAsociado(long idUsuario, long idTaller, String nombre, String telefono,
                              String correo, String direccion, boolean tieneWhatsapp,
                              boolean contactoAutorizado);

    /** Refresca ficha ASOCIADO ACTIVA con lo último del admin. */
    boolean actualizarAsociadoDesdeGlobal(long idUsuario, long idTaller, String nombre, String telefono,
                                          String correo, String direccion, boolean tieneWhatsapp,
                                          boolean contactoAutorizado);

    /** Baja lógica de asociados cuyo global no está ACTIVO o es demo no autorizado. */
    int inactivarAsociadosObsoletos(long idUsuario, long idUsuarioPilotoDemo);

    /**
     * Una sola sync con admin: baja inactivos, reactiva/actualiza vigentes e inserta faltantes.
     * Fuente de verdad = taller_global ACTIVO.
     */
    void sincronizarDesdeAdmin(long idUsuario, long idUsuarioPilotoDemo);

    /** Cascada admin: al desactivar un global, apaga vínculos de todos los usuarios. */
    int inactivarVinculosPorGlobal(long idTallerGlobal);

    /** Cascada admin: al editar un global ACTIVO, actualiza copias ASOCIADO activas. */
    int sincronizarVinculosPorGlobal(long idTallerGlobal, String nombre, String telefono,
                                     String correo, String direccion, boolean tieneWhatsapp,
                                     boolean contactoAutorizado);

    boolean actualizarManual(long idUsuario, long idTaller, int versionFila,
                             String nombre, String telefono, String correo,
                             String direccion, String notas, boolean tieneWhatsapp);

    boolean retirar(long idUsuario, long idTaller, int versionFila);

    boolean marcarFavoritoAtomico(long idUsuario, long idTaller);

    boolean desmarcarFavorito(long idUsuario, long idTaller);

    Optional<Taller> favoritoActivo(long idUsuario);
}
