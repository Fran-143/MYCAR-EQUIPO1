package backend.talleres.service;

import backend.talleres.dao.TallerDao;
import backend.talleres.model.DatosTaller.*;
import backend.talleres.model.TallerAsociacionNoAutorizada;
import backend.talleres.model.TallerAsociadoNoEditable;
import backend.talleres.model.TallerFavoritoFallido;
import backend.talleres.model.TallerNombreDuplicado;
import backend.talleres.model.TallerNoDisponible;
import backend.talleres.model.TallerTelefonoDuplicado;
import backend.talleres.model.TallerVersionConflicto;
import backend.talleres.model.TallerYaVinculado;
import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.monitoreo.OperacionCriticaLogger.Resultado;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.lang.Nullable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class TallerService {
    private final TallerDao dao;
    private final ValidadorTaller validador;
    private final long idUsuarioPilotoDemo;
    private final TransactionTemplate txNueva;

    public TallerService(
            TallerDao dao,
            ValidadorTaller validador,
            @Value("${mycar.taller-piloto.usuario-id:0}") long idUsuarioPilotoDemo,
            @Nullable PlatformTransactionManager transactionManager) {
        this.dao = dao;
        this.validador = validador;
        this.idUsuarioPilotoDemo = idUsuarioPilotoDemo;
        if (transactionManager == null) {
            this.txNueva = null;
        } else {
            this.txNueva = new TransactionTemplate(transactionManager);
            this.txNueva.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        }
    }

    /** Compat tests unitarios sin PlatformTransactionManager. */
    public TallerService(TallerDao dao, ValidadorTaller validador, long idUsuarioPilotoDemo) {
        this(dao, validador, idUsuarioPilotoDemo, null);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ListaTalleres listar(long idUsuario) {
        return listar(idUsuario, "TODOS");
    }

    /**
     * Lista Mis talleres según administración: cada taller_global ACTIVO se vincula
     * solo (ASOCIADO). NOT_SUPPORTED evita que la TX de lectura no vea los inserts.
     */
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ListaTalleres listar(long idUsuario, String filtroOrigen) {
        exigirUsuario(idUsuario);
        reconciliarAsociadosConCatalogo(idUsuario);
        String f = normalizarFiltro(filtroOrigen);
        var lista = dao.listarActivos(idUsuario, f, idUsuarioPilotoDemo).stream()
                .map(this::sanitizarTaller).toList();
        // Si faltan oficiales activos, reintenta vínculos una vez (sin tragar el error duro).
        if ("TODOS".equals(f) || "ASOCIADO".equals(f)) {
            var oficiales = dao.listarGlobalesActivos(idUsuario, null, idUsuarioPilotoDemo);
            long vinculados = lista.stream().filter(t -> "ASOCIADO".equalsIgnoreCase(t.origen())).count();
            if (vinculados < oficiales.size()) {
                for (var global : oficiales) {
                    ejecutarEnTxNueva(() -> vincularOReactivarOficial(idUsuario, global));
                }
                lista = dao.listarActivos(idUsuario, f, idUsuarioPilotoDemo).stream()
                        .map(this::sanitizarTaller).toList();
            }
        }
        return new ListaTalleres(lista);
    }

    @Transactional(readOnly = true)
    public Taller detalle(long idUsuario, long idTaller) {
        exigirUsuario(idUsuario);
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        return sanitizarTaller(dao.propio(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new));
    }

    @Transactional(readOnly = true)
    public ListaTalleresGlobales listarCatalogoGlobal(long idUsuario, String busqueda) {
        exigirUsuario(idUsuario);
        return new ListaTalleresGlobales(
                dao.listarGlobalesActivos(idUsuario, busqueda, idUsuarioPilotoDemo).stream()
                        .map(this::sanitizarGlobal).toList());
    }

    /**
     * Alta de ficha oficial en {@code taller_global}. Solo vía endpoint admin (secreto).
     * {@code contactoAutorizado} default false; no activa contactos sin flag explícito.
     */
    @Transactional
    public TallerGlobal registrarGlobalAdmin(RegistrarTallerGlobalRequest body) {
        if (body == null) throw new IllegalArgumentException("Solicitud obligatoria");
        String nombre = validador.nombreObligatorio(body.nombre());
        String telefono = validador.telefonoOpcional(body.telefono());
        boolean wa = validador.whatsappCoherente(telefono, body.tieneWhatsapp());
        boolean autorizado = Boolean.TRUE.equals(body.contactoAutorizado());
        if (autorizado && (telefono == null || !wa)) {
            throw new IllegalArgumentException(
                    "contactoAutorizado requiere teléfono válido y tieneWhatsapp=true");
        }
        boolean esDemo = Boolean.TRUE.equals(body.esDemo());
        try {
            return dao.insertarGlobal(
                    nombre, telefono,
                    validador.correoOpcional(body.correo()),
                    validador.direccionOpcional(body.direccion()),
                    wa, autorizado, esDemo);
        } catch (DataIntegrityViolationException ex) {
            throw new TallerNombreDuplicado();
        }
    }

    /** RF33 — registrar taller MANUAL (formulario personal). */
    @Transactional
    public Taller registrar(long idUsuario, RegistrarTallerRequest body) {
        return registrar(idUsuario, body, false);
    }

    @Transactional
    public Taller registrar(long idUsuario, RegistrarTallerRequest body, boolean solicitanteAdmin) {
        try {
        exigirUsuario(idUsuario);
        if (body == null) throw new IllegalArgumentException("Solicitud obligatoria");
        if (body.intentaMarcarGlobalOAsociado() && !solicitanteAdmin) {
            throw new TallerAsociacionNoAutorizada();
        }
        String nombre = validador.nombreObligatorio(body.nombre());
        exigirNombreLibre(idUsuario, nombre, 0);
        String telefono = validador.telefonoOpcional(body.telefono());
        boolean wa = validador.whatsappCoherente(telefono, body.tieneWhatsapp());
        if (telefono != null && dao.existeTelefonoManualActivo(idUsuario, telefono, 0)) {
            throw new TallerTelefonoDuplicado();
        }
        try {
            var taller = dao.insertarManual(idUsuario, nombre, telefono,
                    validador.correoOpcional(body.correo()),
                    validador.direccionOpcional(body.direccion()),
                    validador.notasOpcional(body.notas()),
                    wa);
            OperacionCriticaLogger.info("talleres", "RF34", "registrar taller",
                    "Taller registrado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.OK);
            return taller;
        } catch (DataIntegrityViolationException ex) {
            throw mapIntegridadAlta(ex);
        }
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF34", "registrar taller",
                    "Registro de taller no completado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** RF34 — el usuario autenticado vincula un taller oficial a su cuenta. */
    @Transactional
    public Taller vincularAsociado(long idUsuario, VincularAsociadoRequest body) {
        return vincularAsociado(idUsuario, body, true);
    }

    @Transactional
    public Taller vincularAsociado(long idUsuario, VincularAsociadoRequest body, boolean solicitanteAutenticado) {
        try {
        if (!solicitanteAutenticado) throw new TallerAsociacionNoAutorizada();
        exigirUsuario(idUsuario);
        if (body == null || body.idTallerGlobal() <= 0) {
            throw new IllegalArgumentException("idTallerGlobal inválido");
        }
        var global = dao.globalActivo(body.idTallerGlobal()).orElseThrow(TallerNoDisponible::new);
        if (global.esDemo() && idUsuario != idUsuarioPilotoDemo) {
            throw new TallerNoDisponible();
        }
        if (dao.existeVinculoAsociadoActivo(idUsuario, global.idTallerGlobal())) {
            throw new TallerYaVinculado();
        }
        try {
            var taller = sanitizarTaller(dao.insertarAsociado(
                    idUsuario, global.idTallerGlobal(), global.nombre(), global.telefono(),
                    global.correo(), global.direccion(), global.tieneWhatsapp(),
                    global.contactoAutorizado()));
            OperacionCriticaLogger.info("talleres", "RF34", "vincular taller asociado",
                    "Taller asociado vinculado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.OK);
            return taller;
        } catch (DataIntegrityViolationException ex) {
            if (dao.existeVinculoAsociadoActivo(idUsuario, global.idTallerGlobal())) {
                throw new TallerYaVinculado();
            }
            throw new TallerNoDisponible();
        }
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF34", "vincular taller asociado",
                    "Vinculación no completada",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    /**
     * Admin = fuente de verdad de asociados:
     * global ACTIVO → vínculo ACTIVO; global INACTIVO/demo no autorizado → se oculta.
     */
    private void reconciliarAsociadosConCatalogo(long idUsuario) {
        Runnable baja = () -> dao.inactivarAsociadosObsoletos(idUsuario, idUsuarioPilotoDemo);
        ejecutarEnTxNueva(baja);
        for (var global : dao.listarGlobalesActivos(idUsuario, null, idUsuarioPilotoDemo)) {
            ejecutarEnTxNueva(() -> vincularOReactivarOficial(idUsuario, global));
        }
    }

    private void ejecutarEnTxNueva(Runnable accion) {
        if (txNueva != null) {
            try {
                txNueva.executeWithoutResult(status -> accion.run());
            } catch (RuntimeException ignored) {
                // No tumbar el listado por un oficial conflictivo.
            }
        } else {
            try {
                accion.run();
            } catch (RuntimeException ignored) {
                // Tests / sin gestor de TX.
            }
        }
    }

    private void vincularOReactivarOficial(long idUsuario, TallerGlobal global) {
        String nombre = global.nombre() == null ? "" : global.nombre().trim();
        if (nombre.isBlank()) {
            return;
        }
        var previo = dao.vinculoAsociadoCualquierEstado(idUsuario, global.idTallerGlobal());
        if (previo.isPresent()) {
            long idExcluir = previo.get().idTaller();
            String nombreFinal = nombre;
            if (dao.existeNombreActivo(idUsuario, nombreFinal, idExcluir)) {
                nombreFinal = nombreUnicoAsociado(idUsuario, nombreFinal);
            }
            if ("ACTIVO".equalsIgnoreCase(previo.get().estado())) {
                // Ya vinculado: igualar ficha a lo que tiene el admin ahora.
                dao.actualizarAsociadoDesdeGlobal(
                        idUsuario, idExcluir, nombreFinal, global.telefono(),
                        global.correo(), global.direccion(), global.tieneWhatsapp(),
                        global.contactoAutorizado());
                return;
            }
            dao.reactivarAsociado(
                    idUsuario, idExcluir, nombreFinal, global.telefono(),
                    global.correo(), global.direccion(), global.tieneWhatsapp(),
                    global.contactoAutorizado());
            return;
        }
        if (dao.existeVinculoAsociadoActivo(idUsuario, global.idTallerGlobal())) {
            return;
        }
        String nombreAlta = nombre;
        if (dao.existeNombreActivo(idUsuario, nombreAlta, 0)) {
            nombreAlta = nombreUnicoAsociado(idUsuario, nombreAlta);
        }
        try {
            dao.insertarAsociado(
                    idUsuario, global.idTallerGlobal(), nombreAlta, global.telefono(),
                    global.correo(), global.direccion(), global.tieneWhatsapp(),
                    global.contactoAutorizado());
        } catch (DataIntegrityViolationException ex) {
            if (!dao.existeVinculoAsociadoActivo(idUsuario, global.idTallerGlobal())) {
                throw ex;
            }
        }
    }

    private String nombreUnicoAsociado(long idUsuario, String base) {
        for (int i = 2; i <= 99; i++) {
            String sufijo = " (" + i + ")";
            int maxBase = Math.max(1, 140 - sufijo.codePointCount(0, sufijo.length()));
            String recortado = base.codePointCount(0, base.length()) <= maxBase
                    ? base
                    : base.substring(0, base.offsetByCodePoints(0, maxBase));
            String candidato = recortado + sufijo;
            if (!dao.existeNombreActivo(idUsuario, candidato, 0)) {
                return candidato;
            }
        }
        return (base.length() > 120 ? base.substring(0, 120) : base) + " MYCAR";
    }

    /** RF34 — solo MANUAL. */
    @Transactional
    public Taller actualizar(long idUsuario, long idTaller, ActualizarTallerRequest body) {
        try {
        exigirUsuario(idUsuario);
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        if (body == null) throw new IllegalArgumentException("Solicitud obligatoria");
        var actual = dao.propioActivo(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new);
        if ("ASOCIADO".equals(actual.origen())) throw new TallerAsociadoNoEditable();
        if (actual.versionFila() != body.versionFila()) throw new TallerVersionConflicto();
        String nombre = validador.nombreObligatorio(body.nombre());
        exigirNombreLibre(idUsuario, nombre, idTaller);
        String telefono = validador.telefonoOpcional(body.telefono());
        boolean wa = validador.whatsappCoherente(telefono,
                body.tieneWhatsapp() != null ? body.tieneWhatsapp() : actual.tieneWhatsapp());
        if (telefono != null && dao.existeTelefonoManualActivo(idUsuario, telefono, idTaller)) {
            throw new TallerTelefonoDuplicado();
        }
        try {
            if (!dao.actualizarManual(idUsuario, idTaller, body.versionFila(), nombre, telefono,
                    validador.correoOpcional(body.correo()),
                    validador.direccionOpcional(body.direccion()),
                    validador.notasOpcional(body.notas()),
                    wa)) {
                throw new TallerVersionConflicto();
            }
        } catch (DataIntegrityViolationException ex) {
            throw mapIntegridadAlta(ex);
        }
        var taller = sanitizarTaller(dao.propio(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new));
        OperacionCriticaLogger.info("talleres", "RF35", "actualizar taller",
                "Taller actualizado",
                IdentificadorMonitoreo.deEntidad("tll", idTaller), Resultado.OK);
        return taller;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF35", "actualizar taller",
                    "Actualización no completada",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** RF35 — retirar solo MANUAL. ASOCIADO lo controla administración. */
    @Transactional
    public Taller retirar(long idUsuario, long idTaller, RetirarTallerRequest body) {
        try {
        exigirUsuario(idUsuario);
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        if (body == null) throw new IllegalArgumentException("Solicitud obligatoria");
        var actual = dao.propioActivo(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new);
        if ("ASOCIADO".equals(actual.origen())) throw new TallerAsociadoNoEditable();
        if (actual.versionFila() != body.versionFila()) throw new TallerVersionConflicto();
        if (!dao.retirar(idUsuario, idTaller, body.versionFila())) {
            throw new TallerVersionConflicto();
        }
        var taller = sanitizarTaller(dao.propio(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new));
        OperacionCriticaLogger.info("talleres", "RF35", "retirar taller",
                "Taller retirado",
                IdentificadorMonitoreo.deEntidad("tll", idTaller), Resultado.OK);
        return taller;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF35", "retirar taller",
                    "Retiro no completado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public Taller marcarFavorito(long idUsuario, long idTaller) {
        try {
        exigirUsuario(idUsuario);
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        var actual = dao.propioActivo(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new);
        if (actual.favorito()) return sanitizarTaller(actual);
        if (!dao.marcarFavoritoAtomico(idUsuario, idTaller)) {
            throw new TallerFavoritoFallido();
        }
        var taller = sanitizarTaller(dao.propio(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new));
        OperacionCriticaLogger.info("talleres", "RF37", "marcar favorito taller",
                "Taller marcado como favorito",
                IdentificadorMonitoreo.deEntidad("tll", idTaller), Resultado.OK);
        return taller;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF37", "marcar favorito taller",
                    "Marcado favorito no completado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public Taller desmarcarFavorito(long idUsuario, long idTaller) {
        try {
        exigirUsuario(idUsuario);
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        dao.propioActivo(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new);
        if (!dao.desmarcarFavorito(idUsuario, idTaller)) {
            throw new TallerFavoritoFallido();
        }
        var taller = sanitizarTaller(dao.propio(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new));
        OperacionCriticaLogger.info("talleres", "RF37", "desmarcar favorito taller",
                "Taller desmarcado como favorito",
                IdentificadorMonitoreo.deEntidad("tll", idTaller), Resultado.OK);
        return taller;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.warn("talleres", "RF37", "desmarcar favorito taller",
                    "Desmarcado favorito no completado",
                    IdentificadorMonitoreo.deUsuario(idUsuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** RF17/RF20/RF24: valida taller ACTIVO propio; null = Sin taller. */
    @Transactional(readOnly = true)
    public Taller exigirActivoPropioSiPresente(long idUsuario, Long idTaller) {
        if (idTaller == null) return null;
        if (idTaller <= 0) throw new IllegalArgumentException("idTaller inválido");
        return dao.propioActivo(idUsuario, idTaller).orElseThrow(TallerNoDisponible::new);
    }

    @Transactional(readOnly = true)
    public OptionalTaller favoritoActivo(long idUsuario) {
        exigirUsuario(idUsuario);
        return new OptionalTaller(dao.favoritoActivo(idUsuario).orElse(null));
    }

    public record OptionalTaller(Taller taller) { }

    private void exigirNombreLibre(long idUsuario, String nombre, long idExcluir) {
        if (dao.existeNombreActivo(idUsuario, nombre, idExcluir)) {
            throw new TallerNombreDuplicado();
        }
    }

    private static String normalizarFiltro(String raw) {
        if (raw == null || raw.isBlank()) return "TODOS";
        String f = raw.trim().toUpperCase();
        if (!f.equals("TODOS") && !f.equals("MANUAL") && !f.equals("ASOCIADO")) {
            throw new IllegalArgumentException("Filtro de origen no válido");
        }
        return f;
    }

    private static RuntimeException mapIntegridadAlta(DataIntegrityViolationException ex) {
        String m = ex.getMostSpecificCause() != null ? ex.getMostSpecificCause().getMessage() : "";
        if (m != null && m.contains("uq_taller_telefono_manual_activo")) {
            return new TallerTelefonoDuplicado();
        }
        if (m != null && m.contains("uq_taller_vinculo_asociado_activo")) {
            return new TallerYaVinculado();
        }
        return new TallerNombreDuplicado();
    }

    private static void exigirUsuario(long idUsuario) {
        if (idUsuario <= 0) throw new IllegalArgumentException("Usuario inválido");
    }

    /** ASOCIADO sin autorización: no devolver teléfono accionable. MANUAL conserva su teléfono. */
    private Taller sanitizarTaller(Taller t) {
        if (!"ASOCIADO".equalsIgnoreCase(t.origen()) || t.contactoAutorizado()) return t;
        return new Taller(
                t.idTaller(), t.nombre(), null, t.correo(), t.direccion(), t.notas(),
                t.estado(), t.favorito(), t.versionFila(), t.creadoUtc(),
                t.origen(), false, false, t.idTallerGlobal(), t.editable());
    }

    private TallerGlobal sanitizarGlobal(TallerGlobal g) {
        if (g.contactoAutorizado()) return g;
        return new TallerGlobal(
                g.idTallerGlobal(), g.nombre(), null, g.correo(), g.direccion(),
                false, false, g.estado(), g.esDemo());
    }
}
