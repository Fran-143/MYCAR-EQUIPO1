package backend.historial.service;

import backend.historial.dao.HistorialMantenimientoDao;
import backend.historial.model.AnulacionBloqueadaPorAlerta;
import backend.historial.model.DatosHistorial.*;
import backend.historial.model.HistorialInconsistente;
import backend.historial.model.HistorialNoDisponible;
import backend.historial.model.MantenimientoNoDisponible;
import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.talleres.service.TallerService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import java.math.BigDecimal;
import java.util.List;

@Service
public class HistorialMantenimientoService {
    private final HistorialMantenimientoDao dao;
    private final TallerService talleres;

    public HistorialMantenimientoService(HistorialMantenimientoDao dao, TallerService talleres) {
        this.dao = dao;
        this.talleres = talleres;
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
    public Contexto contexto(long usuario) {
        exigirUsuario(usuario);
        var vehiculos = dao.vehiculosPropios(usuario);
        vehiculos.forEach(this::validarVehiculo);
        if (vehiculos.stream().filter(Vehiculo::principal).count() > 1
                || vehiculos.stream().map(Vehiculo::idVehiculo).distinct().count() != vehiculos.size()) {
            throw new HistorialInconsistente();
        }
        return new Contexto(vehiculos);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
    public Resultado consultar(long usuario, long idVehiculo) {
        exigirUsuario(usuario);
        if (idVehiculo <= 0) throw new IllegalArgumentException("El vehículo debe ser un identificador positivo");
        var vehiculo = dao.vehiculoPropio(usuario, idVehiculo).orElseThrow(HistorialNoDisponible::new);
        validarVehiculo(vehiculo);
        if (vehiculo.idVehiculo() != idVehiculo) throw new HistorialInconsistente();
        var registros = dao.mantenimientosPropios(usuario, idVehiculo);
        registros.forEach(this::validarRegistro);
        if (registros.stream().map(Mantenimiento::idMantenimiento).distinct().count() != registros.size()) {
            throw new HistorialInconsistente();
        }
        for (int i = 1; i < registros.size(); i++) {
            var anterior = registros.get(i - 1);
            var siguiente = registros.get(i);
            int fechas = anterior.fechaServicio().compareTo(siguiente.fechaServicio());
            if (fechas < 0 || (fechas == 0 && anterior.idMantenimiento() < siguiente.idMantenimiento())) {
                throw new HistorialInconsistente();
            }
        }
        // Contador y tarjetas pertenecen al mismo resultado/snapshot de lectura.
        return new Resultado(vehiculo, registros.size(), registros);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
    public DetalleMantenimiento detalle(long usuario, long idVehiculo, long idMantenimiento) {
        exigirUsuario(usuario);
        if (idVehiculo <= 0 || idMantenimiento <= 0) {
            throw new IllegalArgumentException("Identificadores inválidos");
        }
        dao.vehiculoPropio(usuario, idVehiculo).orElseThrow(HistorialNoDisponible::new);
        return dao.detallePropio(usuario, idVehiculo, idMantenimiento)
                .orElseThrow(MantenimientoNoDisponible::new);
    }

    /** RF20: solo costo, observaciones y taller (catálogo RF34 o Sin taller / Mantener). */
    @Transactional
    public DetalleMantenimiento modificar(long usuario, long idVehiculo, long idMantenimiento,
                                          ModificarMantenimientoRequest body) {
        try {
        exigirUsuario(usuario);
        if (idVehiculo <= 0 || idMantenimiento <= 0) {
            throw new IllegalArgumentException("Identificadores inválidos");
        }
        if (body == null) throw new IllegalArgumentException("Solicitud obligatoria");
        if (body.costoTotal() != null && body.costoTotal().signum() < 0) {
            throw new IllegalArgumentException("El costo no puede ser negativo");
        }
        if (Boolean.TRUE.equals(body.sinTaller()) && body.idTaller() != null) {
            throw new IllegalArgumentException("No combines sinTaller con idTaller");
        }
        String obs = body.observaciones() == null || body.observaciones().isBlank()
                ? null : body.observaciones().trim();
        var vehiculo = dao.vehiculoPropio(usuario, idVehiculo).orElseThrow(HistorialNoDisponible::new);
        if (!"ACTIVO".equals(vehiculo.estado())) {
            throw new MantenimientoNoDisponible(); // EA05: no editable si vehículo inactivo
        }
        var actual = dao.detallePropio(usuario, idVehiculo, idMantenimiento)
                .orElseThrow(MantenimientoNoDisponible::new);
        if (!actual.editable()) throw new MantenimientoNoDisponible();
        BigDecimal costo = body.costoTotal() != null ? body.costoTotal() : actual.costoTotal();
        if (obs == null && body.observaciones() == null) obs = actual.observaciones();

        Long idTaller;
        String nombreTaller;
        if (Boolean.TRUE.equals(body.sinTaller())) {
            idTaller = null;
            nombreTaller = null;
        } else if (body.idTaller() != null) {
            var t = talleres.exigirActivoPropioSiPresente(usuario, body.idTaller());
            idTaller = t.idTaller();
            nombreTaller = t.nombre();
        } else {
            // Mantener asociación actual (incl. taller INACTIVO o legacy texto).
            idTaller = actual.idTaller();
            nombreTaller = actual.taller();
        }
        if (!dao.modificarCamposAutorizados(usuario, idVehiculo, idMantenimiento, costo, obs, idTaller, nombreTaller)) {
            throw new MantenimientoNoDisponible();
        }
        var modificado = dao.detallePropio(usuario, idVehiculo, idMantenimiento)
                .orElseThrow(MantenimientoNoDisponible::new);
        OperacionCriticaLogger.info("mantenimiento", "RF20", "modificar mantenimiento",
                "Mantenimiento actualizado",
                IdentificadorMonitoreo.deEntidad("mnt", idMantenimiento), OperacionCriticaLogger.Resultado.OK);
        return modificado;
        } catch (MantenimientoNoDisponible | HistorialNoDisponible | IllegalArgumentException ex) {
            OperacionCriticaLogger.warn("mantenimiento", "RF20", "modificar mantenimiento",
                    "Modificación no completada",
                    IdentificadorMonitoreo.deUsuario(usuario), OperacionCriticaLogger.Resultado.FALLO);
            throw ex;
        }
    }

    /** RF21: anulación lógica; bloquea si hay alerta activa referenciando. */
    @Transactional
    public AnularMantenimientoResponse anular(long usuario, long idVehiculo, long idMantenimiento) {
        try {
        exigirUsuario(usuario);
        if (idVehiculo <= 0 || idMantenimiento <= 0) {
            throw new IllegalArgumentException("Identificadores inválidos");
        }
        var vehiculo = dao.vehiculoPropio(usuario, idVehiculo).orElseThrow(HistorialNoDisponible::new);
        if (!"ACTIVO".equals(vehiculo.estado())) {
            throw new MantenimientoNoDisponible(); // RF21: anulación solo con vehículo ACTIVO
        }
        var actual = dao.detallePropio(usuario, idVehiculo, idMantenimiento)
                .orElseThrow(MantenimientoNoDisponible::new);
        if (!actual.anulable() && actual.bloqueadoPorAlertaActiva()) {
            throw new AnulacionBloqueadaPorAlerta(
                    dao.alertaActivaReferenciando(idMantenimiento).orElse(0L));
        }
        if (!"REALIZADO".equals(actual.estado()) || !actual.anulable()) {
            throw new MantenimientoNoDisponible();
        }
        try {
            if (!dao.anularSiSinAlertaActiva(usuario, idVehiculo, idMantenimiento)) {
                throw new MantenimientoNoDisponible();
            }
        } catch (AnulacionBloqueadaPorAlerta ex) {
            throw ex;
        }
        var anulado = dao.detallePropio(usuario, idVehiculo, idMantenimiento)
                .orElseThrow(MantenimientoNoDisponible::new);
        var respuesta = new AnularMantenimientoResponse(idMantenimiento, "ANULADO", anulado.anuladoUtc());
        OperacionCriticaLogger.info("mantenimiento", "RF21", "anular mantenimiento",
                "Mantenimiento anulado",
                IdentificadorMonitoreo.deEntidad("mnt", idMantenimiento), OperacionCriticaLogger.Resultado.OK);
        return respuesta;
        } catch (MantenimientoNoDisponible | AnulacionBloqueadaPorAlerta | HistorialNoDisponible
                | IllegalArgumentException ex) {
            OperacionCriticaLogger.warn("mantenimiento", "RF21", "anular mantenimiento",
                    "Anulación no completada",
                    IdentificadorMonitoreo.deUsuario(usuario), OperacionCriticaLogger.Resultado.FALLO);
            throw ex;
        }
    }

    private void exigirUsuario(long usuario) {
        if (usuario <= 0) throw new IllegalArgumentException("Se requiere una identidad autenticada válida");
    }

    private void validarVehiculo(Vehiculo v) {
        if (v == null || v.idVehiculo() <= 0 || (!"ACTIVO".equals(v.estado()) && !"INACTIVO".equals(v.estado()))
                || v.placa() == null || v.placa().isBlank() || v.marca() == null || v.modelo() == null) {
            throw new HistorialInconsistente();
        }
    }

    private void validarRegistro(Mantenimiento m) {
        if (m == null || m.idMantenimiento() <= 0 || m.fechaServicio() == null
                || m.kmServicio() == null || m.kmServicio() <= 0
                || m.codigoTipo() == null || m.codigoTipo().isBlank() || m.tipo() == null || m.tipo().isBlank()
                || (!"REALIZADO".equals(m.estado()) && !"ANULADO".equals(m.estado()))
                || (m.costoTotal() != null && m.costoTotal().signum() < 0)
                || ("OTRO".equals(m.codigoTipo()) && (m.servicioOtro() == null || m.servicioOtro().isBlank()))) {
            throw new HistorialInconsistente();
        }
    }
}
