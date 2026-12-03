package com.mycar.app.features.inicio.domain

import com.mycar.app.features.alertas.domain.DatosAlerta
import com.mycar.app.features.historial.domain.MantenimientoHistorial
import com.mycar.app.features.talleres.domain.Taller
import com.mycar.app.features.vehiculos.data.VehiculoResumenDto
import java.time.Instant
import java.time.LocalDate

enum class FaseInicio { SIN_SESION, CARGANDO, SIN_VEHICULOS, LISTO, ERROR, INCONSISTENTE }
enum class DisponibilidadInicio { CARGANDO, DISPONIBLE, NO_DISPONIBLE }
data class ResumenAlertaInicio(
    val id: Long,
    val titulo: String,
    val estado: String
)
/** Taller activo del catálogo del usuario (mayor id = el más reciente registrado). */
data class ResumenTallerInicio(
    val id: Long,
    val nombre: String,
    val origen: String? = null,
    val direccion: String? = null
)
data class BloquesInicio(
    val kilometraje: Int?, val fechaLectura: Instant? = null,
    val ultimoMantenimiento: MantenimientoHistorial? = null,
    val mantenimientosRecientes: List<MantenimientoHistorial> = emptyList(),
    val historial: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val lectura: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val alertas: List<ResumenAlertaInicio> = emptyList(),
    val alertasDisponibilidad: DisponibilidadInicio = DisponibilidadInicio.CARGANDO,
    val totalAlertas: Int = 0,
    val ultimoTaller: ResumenTallerInicio? = null,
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

/**
 * RF50: la selección de Inicio no escribe el principal.
 * Si el principal del servidor cambia, Inicio se reancla a ese vehículo;
 * si no cambió, conserva la selección manual previa mientras siga activa.
 */
object ReglasResumenInicio {
    private val ESTADOS_RESUMEN = setOf("VENCIDA", "PROXIMA", "PENDIENTE")

    fun validarYSeleccionar(
        vehiculos: List<VehiculoResumenDto>,
        anterior: Long?,
        principalAnteriorConocido: Long? = null
    ): Long? {
        if (vehiculos.isEmpty()) return null
        if (vehiculos.any { it.estadoVehiculo != "ACTIVO" || it.idVehiculo <= 0 } ||
            vehiculos.map { it.idVehiculo }.distinct().size != vehiculos.size ||
            vehiculos.count { it.principal } != 1) throw ErrorResumenInicio(inconsistente=true)
        val principalActual = vehiculos.single { it.principal }.idVehiculo
        if (principalAnteriorConocido != null && principalAnteriorConocido != principalActual) {
            return principalActual
        }
        return anterior?.takeIf { id -> vehiculos.any { it.idVehiculo == id } }
            ?: principalActual
    }

    fun ultimoRealizado(lista: List<MantenimientoHistorial>): MantenimientoHistorial? =
        recientesRealizados(lista, 1).firstOrNull()

    /** Hasta [limite] mantenimientos REALIZADOS más recientes (fecha, luego id). */
    fun recientesRealizados(lista: List<MantenimientoHistorial>, limite: Int = 3): List<MantenimientoHistorial> =
        lista.asSequence()
            .filter { it.estado.equals("REALIZADO", ignoreCase = true) }
            .sortedWith(compareByDescending<MantenimientoHistorial> { it.fecha }.thenByDescending { it.id })
            .take(limite.coerceAtLeast(0))
            .toList()

    /**
     * Resumen Inicio: VENCIDA → PRÓXIMA → PENDIENTE; excluye REALIZADA/ANULADA/PROGRAMADA.
     * Máximo [limite] tras filtrar y ordenar.
     */
    fun alertasParaInicio(lista: List<DatosAlerta>, limite: Int = 3): List<ResumenAlertaInicio> {
        val hoy = LocalDate.now()
        return lista.asSequence()
            .filter { it.estado.uppercase() in ESTADOS_RESUMEN }
            .distinctBy { it.id }
            .sortedWith(
                compareBy<DatosAlerta> { prioridadEstadoInicio(it.estado) }
                    .thenBy { ordenDentroEstado(it, hoy) }
                    .thenBy { it.id }
            )
            .take(limite.coerceAtLeast(0))
            .map {
                ResumenAlertaInicio(
                    id = it.id,
                    titulo = it.tipo.ifBlank { it.codigoTipo }.ifBlank { "Alerta" },
                    estado = it.estado
                )
            }
            .toList()
    }

    fun talleresParaInicio(lista: List<Taller>, limite: Int = 3): List<ResumenTallerInicio> =
        lista.asSequence()
            // Regla asociados: primero ASOCIADO activo, luego favorito, luego más reciente.
            .sortedWith(
                compareByDescending<Taller> { it.esAsociado }
                    .thenByDescending { it.favorito }
                    .thenByDescending { it.id }
            )
            .distinctBy { it.id }
            .take(limite.coerceAtLeast(0))
            .map {
                ResumenTallerInicio(
                    id = it.id,
                    nombre = it.nombre,
                    origen = it.origen.takeIf { o -> o.isNotBlank() },
                    direccion = it.direccion?.takeIf { d -> d.isNotBlank() }
                )
            }
            .toList()

    private fun prioridadEstadoInicio(estado: String): Int = when (estado.uppercase()) {
        "VENCIDA" -> 0
        "PROXIMA" -> 1
        "PENDIENTE" -> 2
        else -> 9
    }

    /**
     * VENCIDA: más antigua primero (gravedad).
     * PRÓXIMA/PENDIENTE: más cercana a fecha/km objetivo primero.
     * Empates: id ascendente (determinista).
     */
    private fun ordenDentroEstado(a: DatosAlerta, hoy: LocalDate): Long {
        val estado = a.estado.uppercase()
        val fecha = a.fechaObjetivo?.let { runCatching { LocalDate.parse(it.take(10)) }.getOrNull() }
        return when (estado) {
            "VENCIDA" -> fecha?.toEpochDay() ?: Long.MAX_VALUE
            "PROXIMA", "PENDIENTE" -> when {
                fecha != null -> kotlin.math.abs(fecha.toEpochDay() - hoy.toEpochDay())
                a.kmObjetivo != null -> a.kmObjetivo!!.toLong().coerceAtLeast(0L)
                else -> Long.MAX_VALUE
            }
            else -> Long.MAX_VALUE
        }
    }
}
