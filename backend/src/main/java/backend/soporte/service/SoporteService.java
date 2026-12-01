package backend.soporte.service;

import backend.documentos.AlmacenamientoDocumentos;
import backend.documentos.ErrorAlmacenamiento;
import backend.documentos.RutasDocumentoSoporte;
import backend.soporte.api.dto.ContratoSoporte;
import backend.soporte.dao.SoporteJdbcDao;
import backend.soporte.model.ErrorSoporte;
import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.monitoreo.OperacionCriticaLogger.Resultado;
import backend.tive.dao.TiveJdbcDao;
import backend.vehiculos.dao.OperacionVehiculoDao;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class SoporteService {
    private static final String TIPO_VIN = "CORRECCION_VIN";
    private static final String TIPO_GENERAL = "INCIDENCIA_GENERAL";
    private static final String OP_VIN = "SOLICITAR_CORRECCION_VIN";
    private static final String OP_GENERAL = "CREAR_INCIDENCIA_GENERAL";

    private final SoporteJdbcDao dao;
    private final TiveJdbcDao tiveDao;
    private final OperacionVehiculoDao operaciones;
    private final AlmacenamientoDocumentos almacenamiento;
    private final ObjectMapper json;

    public SoporteService(SoporteJdbcDao dao, TiveJdbcDao tiveDao, OperacionVehiculoDao operaciones,
            AlmacenamientoDocumentos almacenamiento, ObjectMapper json) {
        this.dao = dao;
        this.tiveDao = tiveDao;
        this.operaciones = operaciones;
        this.almacenamiento = almacenamiento;
        this.json = json;
    }

    @Transactional(readOnly = true)
    public List<ContratoSoporte.VehiculoElegibleDto> vehiculosElegibles(long usuario) {
        return dao.vehiculosElegibles(usuario);
    }

    @Transactional(readOnly = true)
    public List<ContratoSoporte.SolicitudResumenDto> listar(long usuario) {
        return dao.listarPropias(usuario);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.ResumenSoporteDto resumen(long usuario) {
        return dao.resumenPropio(usuario);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.SolicitudDetalleDto detalle(long usuario, String codigo) {
        var fila = dao.porCodigoPropia(usuario, codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        return aDetalle(fila);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.EvidenciaPayload evidenciaPropia(long usuario, String codigo) {
        var fila = dao.porCodigoPropia(usuario, codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        return leerEvidencia(fila);
    }

    @Transactional
    public ContratoSoporte.CrearResponse crearCorreccionVin(
            long usuario, UUID idOperacion, long idVehiculo, String vinPropuestoRaw, String motivoRaw,
            String contentType, String nombreOriginal, byte[] bytes) {
        try {
        ValidadorSoporte.exigirIdOperacion(idOperacion);
        String motivo = ValidadorSoporte.motivo(motivoRaw);
        ValidadorSoporte.validarEvidenciaOpcional(contentType, bytes);
        boolean conEvidencia = bytes != null && bytes.length > 0;

        var ctx = dao.vehiculoPropio(usuario, idVehiculo)
                .orElseThrow(() -> new ErrorSoporte("VEHICULO_NO_ENCONTRADO", "Vehículo no encontrado."));
        if (!ctx.tieneTive()) {
            throw new ErrorSoporte("TIVE_REQUERIDA",
                    "Debes registrar la TIVE del vehículo antes de solicitar una corrección de VIN.",
                    Set.of("idVehiculo"));
        }
        if (ctx.numeroVin() == null || ctx.numeroVin().isBlank()) {
            throw new ErrorSoporte("VIN_AUSENTE", "El vehículo no tiene VIN registrado.");
        }
        String vinReg = ctx.numeroVin().strip().toUpperCase(Locale.ROOT);
        String vinProp = ValidadorSoporte.normalizarVinPropuesto(vinPropuestoRaw, vinReg);
        if (dao.vinUsadoPorOtro(vinProp, idVehiculo)) {
            throw new ErrorSoporte("VIN_DUPLICADO", "El VIN propuesto ya está en otro vehículo.",
                    Set.of("vinPropuesto"));
        }

        var huellaMap = new java.util.LinkedHashMap<String, Object>();
        huellaMap.put("contrato", "SOLICITAR_CORRECCION_VIN_V1");
        huellaMap.put("idVehiculo", idVehiculo);
        huellaMap.put("vinPropuesto", vinProp);
        huellaMap.put("motivo", motivo);
        huellaMap.put("tamano", conEvidencia ? bytes.length : 0);
        huellaMap.put("conEvidencia", conEvidencia);
        String huella = hash(huellaMap);
        boolean nueva = operaciones.reservar(idOperacion, usuario, OP_VIN, huella);
        var op = operaciones.buscarParaActualizar(idOperacion, usuario, OP_VIN)
                .orElseThrow(() -> new ErrorSoporte("CONFLICTO_IDEMPOTENCIA", "Operación no disponible."));
        if (!Objects.equals(op.hashSolicitud(), huella)) {
            throw new ErrorSoporte("CONFLICTO_IDEMPOTENCIA", "Esta operación ya existe con otros datos.");
        }
        if ("CONFIRMADA".equals(op.estado())) {
            return leerCreacion(op.respuestaJson());
        }
        if (!nueva || !"EN_PROCESO".equals(op.estado())) {
            throw new ErrorSoporte("OPERACION_EN_PROCESO", "La operación sigue en proceso.", true);
        }

        dao.bloquearVehiculo(idVehiculo);
        if (dao.existeAbierta(idVehiculo, TIPO_VIN)) {
            String codigo = dao.codigoAbierta(idVehiculo, TIPO_VIN).orElse("?");
            throw new ErrorSoporte("SOLICITUD_ABIERTA",
                    "Ya existe una solicitud abierta para este vehículo: " + codigo,
                    Set.of("idVehiculo"));
        }

        String key = null;
        String ct = null;
        Integer tamano = null;
        String nombre = null;
        if (conEvidencia) {
            nombre = RutasDocumentoSoporte.nombreSeguro(nombreOriginal);
            key = RutasDocumentoSoporte.claveTemp(usuario, idVehiculo, nombre);
            ct = contentType;
            tamano = bytes.length;
            try {
                almacenamiento.guardar(key, bytes, contentType);
                if (!almacenamiento.confirmarExistencia(key)) {
                    throw new ErrorSoporte("DOCUMENTO_NO_ENCONTRADO", "No se pudo confirmar la evidencia.");
                }
            } catch (ErrorAlmacenamiento ex) {
                throw new ErrorSoporte(ex.codigo(), ex.getMessage());
            }
        }

        String codigo = nuevoCodigoVin();
        try {
            long id = dao.insertarSolicitud(codigo, TIPO_VIN, usuario, idVehiculo);
            dao.insertarCorreccionVin(id, vinReg, vinProp, motivo, key, ct, tamano,
                    nombreOriginal == null || nombreOriginal.isBlank() ? nombre : nombreOriginal);
            dao.insertarEvento(id, null, "PENDIENTE", usuario, "Solicitud creada por el titular");
            var resp = new ContratoSoporte.CrearResponse(idOperacion, codigo, "PENDIENTE");
            confirmar(idOperacion, usuario, OP_VIN, huella, resp);
            OperacionCriticaLogger.info("soporte", "RF66", "solicitar corrección VIN",
                    "Solicitud de corrección VIN creada",
                    IdentificadorMonitoreo.deEntidad("veh", idVehiculo), Resultado.OK);
            return resp;
        } catch (DataIntegrityViolationException ex) {
            if (key != null) {
                try { almacenamiento.borrarLogicoHuerfano(key); } catch (Exception ignored) { }
            }
            throw new ErrorSoporte("SOLICITUD_ABIERTA", "Ya existe una solicitud abierta para este vehículo.");
        }
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF66", "solicitar corrección VIN",
                    "Solicitud no registrada: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public ContratoSoporte.CrearResponse crearIncidenciaGeneral(
            long usuario, UUID idOperacion, String categoriaRaw, String temaOtroRaw,
            String asuntoRaw, String descripcionRaw,
            String contentType, String nombreOriginal, byte[] bytes) {
        try {
        ValidadorSoporte.exigirIdOperacion(idOperacion);
        String categoria = ValidadorIncidenciaGeneral.categoria(categoriaRaw);
        String temaOtro = ValidadorIncidenciaGeneral.temaOtro(categoria, temaOtroRaw);
        String asunto = ValidadorIncidenciaGeneral.asunto(asuntoRaw);
        String descripcion = ValidadorIncidenciaGeneral.descripcion(descripcionRaw);
        ValidadorSoporte.validarEvidenciaOpcional(contentType, bytes);
        boolean conEvidencia = bytes != null && bytes.length > 0;

        var huellaMap = new java.util.LinkedHashMap<String, Object>();
        huellaMap.put("contrato", "CREAR_INCIDENCIA_GENERAL_V1");
        huellaMap.put("categoria", categoria);
        huellaMap.put("temaOtro", temaOtro == null ? "" : temaOtro);
        huellaMap.put("asunto", asunto);
        huellaMap.put("descripcion", descripcion);
        huellaMap.put("tamano", conEvidencia ? bytes.length : 0);
        huellaMap.put("conEvidencia", conEvidencia);
        String huella = hash(huellaMap);
        boolean nueva = operaciones.reservar(idOperacion, usuario, OP_GENERAL, huella);
        var op = operaciones.buscarParaActualizar(idOperacion, usuario, OP_GENERAL)
                .orElseThrow(() -> new ErrorSoporte("CONFLICTO_IDEMPOTENCIA", "Operación no disponible."));
        if (!Objects.equals(op.hashSolicitud(), huella)) {
            throw new ErrorSoporte("CONFLICTO_IDEMPOTENCIA", "Esta operación ya existe con otros datos.");
        }
        if ("CONFIRMADA".equals(op.estado())) {
            return leerCreacion(op.respuestaJson());
        }
        if (!nueva || !"EN_PROCESO".equals(op.estado())) {
            throw new ErrorSoporte("OPERACION_EN_PROCESO", "La operación sigue en proceso.", true);
        }

        String key = null;
        String ct = null;
        Integer tamano = null;
        String nombre = null;
        if (conEvidencia) {
            nombre = RutasDocumentoSoporte.nombreSeguro(nombreOriginal);
            key = RutasDocumentoSoporte.claveTempIncidencia(usuario, nombre);
            ct = contentType;
            tamano = bytes.length;
            try {
                almacenamiento.guardar(key, bytes, contentType);
                if (!almacenamiento.confirmarExistencia(key)) {
                    throw new ErrorSoporte("DOCUMENTO_NO_ENCONTRADO", "No se pudo confirmar la evidencia.");
                }
            } catch (ErrorAlmacenamiento ex) {
                throw new ErrorSoporte(ex.codigo(), ex.getMessage());
            }
        }

        String codigo = nuevoCodigoIncidencia();
        try {
            long id = dao.insertarSolicitud(codigo, TIPO_GENERAL, usuario, null);
            dao.insertarIncidenciaGeneral(id, categoria, temaOtro, asunto, descripcion, key, ct, tamano,
                    nombreOriginal == null || nombreOriginal.isBlank() ? nombre : nombreOriginal);
            dao.insertarEvento(id, null, "PENDIENTE", usuario, "Incidencia registrada por el usuario");
            var resp = new ContratoSoporte.CrearResponse(idOperacion, codigo, "PENDIENTE");
            confirmar(idOperacion, usuario, OP_GENERAL, huella, resp);
            OperacionCriticaLogger.info("soporte", "RF63", "reportar incidencia",
                    "Incidencia general registrada",
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.OK);
            return resp;
        } catch (DataIntegrityViolationException ex) {
            if (key != null) {
                try { almacenamiento.borrarLogicoHuerfano(key); } catch (Exception ignored) { }
            }
            throw new ErrorSoporte("CONFLICTO", "No se pudo registrar la incidencia. Intenta de nuevo.");
        }
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF63", "reportar incidencia",
                    "Incidencia no registrada: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional(readOnly = true)
    public List<ContratoSoporte.SolicitudResumenDto> listarAdmin(String estado, String q) {
        return dao.listarAdmin(estado, q);
    }

    @Transactional(readOnly = true)
    public List<ContratoSoporte.SolicitudResumenDto> listarAdminGenerales(String estado, String q) {
        return dao.listarAdminGenerales(estado, q);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.ContadoresIncidenciaDto contadoresGenerales() {
        return dao.contadoresGenerales();
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.SolicitudDetalleDto detalleAdmin(String codigo) {
        var fila = dao.porCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        return aDetalle(fila);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.SolicitudDetalleDto detalleAdminGeneral(String codigo) {
        var fila = dao.porCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        if (!TIPO_GENERAL.equals(fila.tipo())) {
            throw new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada.");
        }
        return aDetalle(fila);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.EvidenciaPayload evidenciaAdmin(String codigo) {
        var fila = dao.porCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        return leerEvidencia(fila);
    }

    @Transactional(readOnly = true)
    public ContratoSoporte.EvidenciaPayload evidenciaAdminGeneral(String codigo) {
        var fila = dao.porCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        if (!TIPO_GENERAL.equals(fila.tipo())) {
            throw new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada.");
        }
        return leerEvidencia(fila);
    }

    @Transactional
    public ContratoSoporte.AccionResponse iniciarRevision(long adminId, String codigo) {
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_VIN);
        if (!"PENDIENTE".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Solo se puede iniciar revisión desde PENDIENTE.");
        }
        if (dao.actualizarEstado(fila.idSolicitud(), "EN_REVISION", null, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        dao.insertarEvento(fila.idSolicitud(), "PENDIENTE", "EN_REVISION", adminId, "Revisión iniciada");
        return new ContratoSoporte.AccionResponse(codigo, "EN_REVISION", fila.versionFila() + 1);
    }

    @Transactional
    public ContratoSoporte.AccionResponse rechazar(long adminId, String codigo, String motivoRaw) {
        String motivo = ValidadorSoporte.motivo(motivoRaw);
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_VIN);
        if ("APROBADA".equals(fila.estado()) || "RECHAZADA".equals(fila.estado())) {
            throw new ErrorSoporte("CASO_CERRADO", "El caso ya está cerrado.");
        }
        if (!"PENDIENTE".equals(fila.estado()) && !"EN_REVISION".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Estado no permite rechazo.");
        }
        String ant = fila.estado();
        if (dao.actualizarEstado(fila.idSolicitud(), "RECHAZADA", motivo, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        dao.insertarEvento(fila.idSolicitud(), ant, "RECHAZADA", adminId, motivo);
        return new ContratoSoporte.AccionResponse(codigo, "RECHAZADA", fila.versionFila() + 1);
    }

    @Transactional
    public ContratoSoporte.AccionResponse aprobar(long adminId, String codigo) {
        try {
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_VIN);
        if ("APROBADA".equals(fila.estado()) || "RECHAZADA".equals(fila.estado())) {
            throw new ErrorSoporte("CASO_CERRADO", "El caso ya está cerrado.");
        }
        if (!"EN_REVISION".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Debes iniciar revisión antes de aprobar.");
        }
        long idVehiculo = fila.idVehiculo() == null ? 0L : fila.idVehiculo();
        dao.bloquearVehiculo(idVehiculo);
        // RF62: no aplicar VIN a vehículo eliminado; conserva el expediente.
        if (dao.vehiculoPropio(fila.idUsuario(), idVehiculo).isEmpty()) {
            throw new ErrorSoporte("VEHICULO_ELIMINADO",
                    "El vehículo fue eliminado; no se puede aplicar la corrección de VIN.");
        }
        var veh = tiveDao.vehiculoPropio(fila.idUsuario(), idVehiculo)
                .orElseThrow(() -> new ErrorSoporte("VEHICULO_NO_ENCONTRADO", "Vehículo no encontrado."));
        String vinActual = veh.numeroVin() == null ? "" : veh.numeroVin().strip().toUpperCase(Locale.ROOT);
        if (!vinActual.equals(fila.vinRegistrado())) {
            throw new ErrorSoporte("VIN_ACTUAL_CAMBIO",
                    "El VIN del vehículo ya no coincide con el de la solicitud.");
        }
        if (!tiveDao.existeParaVehiculo(idVehiculo)) {
            throw new ErrorSoporte("TIVE_INCONSISTENTE", "No hay TIVE asociada al vehículo.");
        }
        if (dao.vinUsadoPorOtro(fila.vinPropuesto(), idVehiculo)) {
            throw new ErrorSoporte("VIN_DUPLICADO", "El VIN propuesto ya está en uso.");
        }
        int sync = tiveDao.actualizarVinVehiculoYTive(idVehiculo, fila.vinPropuesto());
        if (sync < 2) {
            throw new ErrorSoporte("APROBACION_FALLIDA", "No se pudo sincronizar el VIN.");
        }
        if (dao.actualizarEstado(fila.idSolicitud(), "APROBADA", null, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        dao.insertarEvento(fila.idSolicitud(), "EN_REVISION", "APROBADA", adminId,
                "VIN actualizado a " + fila.vinPropuesto());
        var respuesta = new ContratoSoporte.AccionResponse(codigo, "APROBADA", fila.versionFila() + 1);
        OperacionCriticaLogger.info("soporte", "RF66", "aprobar corrección VIN",
                "Corrección de VIN aprobada",
                IdentificadorMonitoreo.deProceso("rf66-vin"), Resultado.OK);
        return respuesta;
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF66", "aprobar corrección VIN",
                    "Aprobación no completada: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(adminId), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public ContratoSoporte.AccionResponse aceptarGeneral(long adminId, String codigo, String observacionRaw) {
        String obs = ValidadorIncidenciaGeneral.observacionOpcional(observacionRaw);
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_GENERAL);
        if (!"PENDIENTE".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Solo se puede aceptar desde PENDIENTE.");
        }
        if (dao.actualizarEstado(fila.idSolicitud(), "ACEPTADA", null, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        String eventoObs = obs == null || obs.isBlank() ? "Solicitud aceptada" : obs;
        dao.insertarEvento(fila.idSolicitud(), "PENDIENTE", "ACEPTADA", adminId, eventoObs);
        return new ContratoSoporte.AccionResponse(codigo, "ACEPTADA", fila.versionFila() + 1);
    }

    @Transactional
    public ContratoSoporte.AccionResponse iniciarAtencionGeneral(long adminId, String codigo, String observacionRaw) {
        try {
        String obs = ValidadorIncidenciaGeneral.observacionOpcional(observacionRaw);
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_GENERAL);
        if (!"ACEPTADA".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Solo se puede iniciar atención desde ACEPTADA.");
        }
        if (dao.actualizarEstado(fila.idSolicitud(), "EN_PROCESO", null, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        String eventoObs = obs == null || obs.isBlank()
                ? "Atención iniciada"
                : obs;
        dao.insertarEvento(fila.idSolicitud(), "ACEPTADA", "EN_PROCESO", adminId, eventoObs);
        var respuesta = new ContratoSoporte.AccionResponse(codigo, "EN_PROCESO", fila.versionFila() + 1);
        OperacionCriticaLogger.info("soporte", "RF61", "iniciar atención incidencia",
                "Atención de incidencia iniciada",
                IdentificadorMonitoreo.deProceso("rf61-" + codigo), Resultado.OK);
        return respuesta;
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF61", "iniciar atención incidencia",
                    "Inicio de atención no completado: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(adminId), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public ContratoSoporte.AccionResponse terminarGeneral(long adminId, String codigo, String respuestaRaw) {
        try {
        String respuesta = ValidadorIncidenciaGeneral.respuestaAdmin(respuestaRaw);
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_GENERAL);
        if (!"EN_PROCESO".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Solo se puede terminar desde EN_PROCESO.");
        }
        if (dao.actualizarEstado(fila.idSolicitud(), "RESUELTA", null, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        dao.cerrarIncidenciaGeneral(fila.idSolicitud(), respuesta);
        dao.insertarEvento(fila.idSolicitud(), "EN_PROCESO", "RESUELTA", adminId, respuesta);
        var accion = new ContratoSoporte.AccionResponse(codigo, "RESUELTA", fila.versionFila() + 1);
        OperacionCriticaLogger.info("soporte", "RF61", "terminar atención incidencia",
                "Atención de incidencia finalizada",
                IdentificadorMonitoreo.deProceso("rf61-" + codigo), Resultado.OK);
        return accion;
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF61", "terminar atención incidencia",
                    "Cierre de atención no completado: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(adminId), Resultado.FALLO);
            throw ex;
        }
    }

    @Transactional
    public ContratoSoporte.AccionResponse rechazarGeneral(long adminId, String codigo, String motivoRaw) {
        try {
        String motivo = ValidadorIncidenciaGeneral.motivoRechazo(motivoRaw);
        var fila = dao.bloquearPorCodigo(codigo)
                .orElseThrow(() -> new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada."));
        exigirTipo(fila, TIPO_GENERAL);
        if ("RESUELTA".equals(fila.estado()) || "RECHAZADA".equals(fila.estado())) {
            throw new ErrorSoporte("CASO_CERRADO", "El caso ya está cerrado.");
        }
        if (!"PENDIENTE".equals(fila.estado())
                && !"ACEPTADA".equals(fila.estado())
                && !"EN_PROCESO".equals(fila.estado())) {
            throw new ErrorSoporte("ESTADO_INVALIDO", "Estado no permite rechazo.");
        }
        String ant = fila.estado();
        if (dao.actualizarEstado(fila.idSolicitud(), "RECHAZADA", motivo, fila.versionFila()) != 1) {
            throw new ErrorSoporte("CONFLICTO_VERSION", "El caso cambió. Recarga.");
        }
        dao.cerrarIncidenciaGeneral(fila.idSolicitud(), null);
        dao.insertarEvento(fila.idSolicitud(), ant, "RECHAZADA", adminId, motivo);
        var accion = new ContratoSoporte.AccionResponse(codigo, "RECHAZADA", fila.versionFila() + 1);
        OperacionCriticaLogger.info("soporte", "RF61", "rechazar atención incidencia",
                "Incidencia rechazada",
                IdentificadorMonitoreo.deProceso("rf61-" + codigo), Resultado.OK);
        return accion;
        } catch (ErrorSoporte ex) {
            OperacionCriticaLogger.warn("soporte", "RF61", "rechazar atención incidencia",
                    "Rechazo no completado: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(adminId), Resultado.FALLO);
            throw ex;
        }
    }

    private static void exigirTipo(SoporteJdbcDao.FilaSolicitud fila, String tipo) {
        if (!tipo.equals(fila.tipo())) {
            throw new ErrorSoporte("SOLICITUD_NO_ENCONTRADA", "Solicitud no encontrada.");
        }
    }

    private ContratoSoporte.SolicitudDetalleDto aDetalle(SoporteJdbcDao.FilaSolicitud fila) {
        return new ContratoSoporte.SolicitudDetalleDto(
                fila.codigo(), fila.tipo(), fila.estado(), fila.idVehiculo(), fila.placa(),
                fila.marca(), fila.modelo(), fila.nombreUsuario(), fila.correoUsuario(),
                fila.vinRegistrado(), fila.vinPropuesto(), fila.motivo(), fila.motivoRechazo(),
                fila.storageObjectKey() != null, fila.contentType(), fila.nombreOriginal(),
                fila.tamanoBytes(), fila.versionFila(),
                fila.creadoUtc(), fila.actualizadoUtc(), dao.eventos(fila.idSolicitud()),
                fila.categoria(), fila.temaOtro(), fila.asunto(), fila.descripcion(),
                fila.respuestaAdmin(), fila.cerradoUtc());
    }

    private ContratoSoporte.EvidenciaPayload leerEvidencia(SoporteJdbcDao.FilaSolicitud fila) {
        if (fila.storageObjectKey() == null) {
            throw new ErrorSoporte("DOCUMENTO_NO_DISPONIBLE", "La evidencia no está disponible.");
        }
        try {
            byte[] bytes = almacenamiento.leer(fila.storageObjectKey());
            String ct = fila.contentType() == null || fila.contentType().isBlank()
                    ? "application/octet-stream"
                    : fila.contentType();
            String nombre = fila.nombreOriginal() == null || fila.nombreOriginal().isBlank()
                    ? "evidencia"
                    : fila.nombreOriginal();
            return new ContratoSoporte.EvidenciaPayload(bytes, ct, nombre);
        } catch (ErrorAlmacenamiento ex) {
            throw new ErrorSoporte(ex.codigo(), ex.getMessage());
        }
    }

    private String nuevoCodigoVin() {
        String dia = LocalDate.now(ZoneId.of("America/Lima")).format(DateTimeFormatter.BASIC_ISO_DATE);
        int n = ThreadLocalRandom.current().nextInt(1000, 9999);
        return "VIN-" + dia + "-" + n;
    }

    private String nuevoCodigoIncidencia() {
        String dia = LocalDate.now(ZoneId.of("America/Lima")).format(DateTimeFormatter.BASIC_ISO_DATE);
        int n = ThreadLocalRandom.current().nextInt(1000, 9999);
        return "INC-" + dia + "-" + n;
    }

    private void confirmar(UUID idOperacion, long usuario, String op, String huella, Object resp) {
        try {
            String payload = json.writeValueAsString(resp);
            if (!operaciones.confirmar(idOperacion, usuario, op, huella, payload)) {
                throw new ErrorSoporte("OPERACION_EN_PROCESO", "No se pudo confirmar.", true);
            }
        } catch (ErrorSoporte ex) {
            throw ex;
        } catch (Exception ex) {
            throw new IllegalStateException(ex);
        }
    }

    private ContratoSoporte.CrearResponse leerCreacion(String payload) {
        try {
            return json.readValue(payload, ContratoSoporte.CrearResponse.class);
        } catch (Exception ex) {
            throw new ErrorSoporte("OPERACION_EN_PROCESO", "Resultado pendiente.", true);
        }
    }

    private String hash(Object body) {
        try {
            byte[] digest = java.security.MessageDigest.getInstance("SHA-256")
                    .digest(json.writeValueAsBytes(body));
            return java.util.HexFormat.of().formatHex(digest);
        } catch (Exception ex) {
            throw new IllegalStateException(ex);
        }
    }
}
