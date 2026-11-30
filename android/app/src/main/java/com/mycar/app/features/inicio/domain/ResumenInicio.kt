package com.mycar.app.features.inicio.domain

import com.mycar.app.features.historial.domain.MantenimientoHistorial
import com.mycar.app.features.vehiculos.data.VehiculoResumenDto
import java.time.Instant

enum class FaseInicio { SIN_SESION, CARGANDO, SIN_VEHICULOS, LISTO, ERROR, INCONSISTENTE }
enum class DisponibilidadInicio { CARGANDO, DISPONIBLE, NO_DISPONIBLE }
data class ResumenAlertaInicio(
    val id: Long,
    val titulo: String,
    val estado: String
)
/** Taller activo del catálogo del usuario (mayor id = más reciente). */
data class ResumenTallerInicio(
    val id: Long,
    val nombre: String,
    val origen: String? = null,
    val direccion: String? = null
)
data class BloquesInicio(
    val kilometraje: Int?, val fechaLectura: Instant? = null,
    val ultimoMantenimiento: MantenimientoHistorial? = null,
    /** Hasta 3 mantenimientos REALIZADO más recientes (fecha, luego id). */
    val mantenimientosRecientes: List<MantenimientoHistorial> = emptyList(),
    val historial: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val lectura: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val alertas: List<ResumenAlertaInicio> = emptyList(),
    val alertasDisponibilidad: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val totalAlertas: Int = 0,
    val ultimoTaller: ResumenTallerInicio? = null,
    /** Hasta 3 talleres activos más recientes. */
    val talleresRecientes: List<ResumenTallerInicio> = emptyList(),
    val talleresDisponibilidad: DisponibilidadInicio = DisponibilidadInicio.CARGANDO
)
data class EstadoResumenInicio(
    val fase: FaseInicio = FaseInicio.SIN_SESION,
    val vehiculos: List<VehiculoResumenDto> = emptyList(),
    val seleccionado: Long? = null, val bloques: BloquesInicio? = null,
    val mensaje: String? = null, val nombreUsuario: String? = null
) {
    val vehiculo: VehiculoResumenDto? get() = vehiculos.firstOrNull { it.idVehiculo == seleccionado }
}
interface ResumenInicioRepository {
    suspend fun vehiculosActivos(): List<VehiculoResumenDto>
    /** Incluye inactivos para detectar principal inactivo (RF50 + historial). */
    suspend fun vehiculosTodos(): List<VehiculoResumenDto> = emptyList()
    suspend fun bloques(vehiculo: VehiculoResumenDto): BloquesInicio
}
class ErrorResumenInicio(val sesion: Boolean = false, val inconsistente: Boolean = false) : Exception()

/** RF50: una selección de Inicio jamás cambia el principal ni persiste cambios. */
object ReglasResumenInicio {
    const val LIMITE_INICIO = 3

    fun validarYSeleccionar(vehiculos: List<VehiculoResumenDto>, anterior: Long?): Long? {
        if (vehiculos.isEmpty()) return null
        if (vehiculos.any { it.estadoVehiculo != "ACTIVO" || it.idVehiculo <= 0 } ||
            vehiculos.map { it.idVehiculo }.distinct().size != vehiculos.size ||
            vehiculos.count { it.principal } != 1) throw ErrorResumenInicio(inconsistente=true)
        return anterior?.takeIf { id -> vehiculos.any { it.idVehiculo == id } }
            ?: vehiculos.single { it.principal }.idVehiculo
    }

    /** Misma prioridad que Alertas/Notificaciones: VENCIDA → PENDIENTE → PRÓXIMA. */
    fun prioridadEstadoAlerta(estado: String): Int = when (estado.uppercase()) {
        "VENCIDA" -> 0
        "PENDIENTE" -> 1
        "PROXIMA" -> 2
        "PROGRAMADA" -> 3
        else -> 4
    }

    fun alertasParaInicio(lista: List<ResumenAlertaInicio>): List<ResumenAlertaInicio> {
        val activas = lista.filter { a ->
            val e = a.estado.uppercase()
            e == "VENCIDA" || e == "PENDIENTE" || e == "PROXIMA"
        }
        return activas
            .sortedWith(
                compareBy<ResumenAlertaInicio> { prioridadEstadoAlerta(it.estado) }
                    .thenByDescending { it.id }
            )
            .take(LIMITE_INICIO)
    }

    fun ultimoRealizado(lista: List<MantenimientoHistorial>): MantenimientoHistorial? =
        recientesRealizados(lista).firstOrNull()

    fun recientesRealizados(lista: List<MantenimientoHistorial>): List<MantenimientoHistorial> = lista
        .filter { it.estado == "REALIZADO" }
        .sortedWith(compareByDescending<MantenimientoHistorial> { it.fecha }.thenByDescending { it.id })
        .take(LIMITE_INICIO)

    fun talleresParaInicio(lista: List<ResumenTallerInicio>): List<ResumenTallerInicio> = lista
        .sortedByDescending { it.id }
        .take(LIMITE_INICIO)
}
