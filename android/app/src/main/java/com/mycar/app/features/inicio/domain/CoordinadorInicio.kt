package com.mycar.app.features.inicio.domain

import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Un coordinador por ciclo de cuenta. Respuestas viejas nunca reemplazan el vehículo seleccionado. */
class CoordinadorInicio(private val repository: ResumenInicioRepository, private val scope: CoroutineScope) {
    private val mutable = MutableStateFlow(EstadoResumenInicio(fase=FaseInicio.CARGANDO))
    val estado = mutable.asStateFlow()
    private var revision=0L
    private var trabajo: Job?=null
    /** Último id marcado como principal en una carga exitosa; detecta RF13 para reanclar Inicio. */
    private var principalConocido: Long?=null
    /**
     * Tras RF13 (cambio de principal): limpia la selección sticky de Inicio para que la
     * próxima [cargar] muestre el nuevo principal (foto, km y alertas) sin elegir a mano.
     */
    fun reanclarTrasCambioPrincipal() {
        trabajo?.cancel()
        principalConocido = null
        mutable.value = mutable.value.copy(seleccionado = null, bloques = null, mensaje = null)
    }
    fun cargar(): Job {
        val turno=++revision; trabajo?.cancel()
        val anterior=mutable.value.seleccionado
        val principalPrev=principalConocido
        mutable.value=mutable.value.copy(fase=FaseInicio.CARGANDO,mensaje=null,bloques=null)
        return scope.launch {
            try {
                val lista=repository.vehiculosActivos()
                if (lista.isEmpty()) {
                    val todos = runCatching { repository.vehiculosTodos() }.getOrElse { emptyList() }
                    val principalInactivo = todos.any {
                        it.principal && it.estadoVehiculo.equals("INACTIVO", ignoreCase = true)
                    }
                    if (turno != revision) return@launch
                    principalConocido = null
                    if (principalInactivo) {
                        mutable.value = EstadoResumenInicio(
                            fase = FaseInicio.INCONSISTENTE,
                            mensaje = "Tu vehículo principal está inactivo. Consúltalo en Historial o actívalo en Vehículos."
                        )
                        return@launch
                    }
                    mutable.value = EstadoResumenInicio(fase = FaseInicio.SIN_VEHICULOS)
                    return@launch
                }
                val elegido=try {
                    ReglasResumenInicio.validarYSeleccionar(lista, anterior, principalPrev)
                } catch (e: ErrorResumenInicio) {
                    if (e.inconsistente) {
                        val todos = runCatching { repository.vehiculosTodos() }.getOrElse { emptyList() }
                        if (todos.any { it.principal && it.estadoVehiculo.equals("INACTIVO", ignoreCase = true) }) {
                            if (turno != revision) return@launch
                            mutable.value = EstadoResumenInicio(
                                fase = FaseInicio.INCONSISTENTE,
                                mensaje = "Tu vehículo principal está inactivo. Consúltalo en Historial o actívalo en Vehículos."
                            )
                            return@launch
                        }
                    }
                    throw e
                }
                if(turno!=revision) return@launch
                principalConocido = lista.firstOrNull { it.principal }?.idVehiculo
                mutable.value=EstadoResumenInicio(
                    fase = if(elegido==null) FaseInicio.SIN_VEHICULOS else FaseInicio.LISTO,
                    vehiculos = lista,
                    seleccionado = elegido,
                    nombreUsuario = mutable.value.nombreUsuario
                )
                if(elegido!=null) cargarBloques(turno,lista.single { it.idVehiculo==elegido })
            } catch(e: CancellationException) { throw e }
            catch(e: Exception) { if(turno==revision) publicarError(e) }
        }.also { trabajo=it }
    }
    fun actualizarNombreUsuario(nombre: String?) {
        val limpio = nombre?.trim()?.takeIf { it.isNotBlank() }
        if (mutable.value.nombreUsuario == limpio) return
        mutable.value = mutable.value.copy(nombreUsuario = limpio)
    }

    fun seleccionar(id: Long): Job? {
        val v=mutable.value.vehiculos.firstOrNull { it.idVehiculo==id } ?: return null
        if(mutable.value.seleccionado==id) return null
        val turno=++revision; trabajo?.cancel()
        mutable.value=mutable.value.copy(seleccionado=id,bloques=null,mensaje=null,fase=FaseInicio.LISTO)
        return scope.launch { cargarBloques(turno,v) }.also { trabajo=it }
    }
    private suspend fun cargarBloques(turno: Long, v: com.mycar.app.features.vehiculos.data.VehiculoResumenDto) {
        try {
            val b=repository.bloques(v)
            if(turno==revision && mutable.value.seleccionado==v.idVehiculo) mutable.value=mutable.value.copy(bloques=b)
        } catch(e: CancellationException) { throw e }
        catch(e: Exception) {
            if(turno==revision) {
                if(e is ErrorResumenInicio && e.sesion) publicarError(e)
                else mutable.value=mutable.value.copy(bloques=BloquesInicio(v.kilometrajeActual,
                    historial=DisponibilidadInicio.NO_DISPONIBLE,lectura=DisponibilidadInicio.NO_DISPONIBLE,
                    alertasDisponibilidad=DisponibilidadInicio.NO_DISPONIBLE,
                    talleresDisponibilidad=DisponibilidadInicio.NO_DISPONIBLE))
            }
        }
    }
    private fun publicarError(e: Exception) {
        val error=e as? ErrorResumenInicio
        mutable.value=EstadoResumenInicio(fase=when {
            error?.sesion==true -> FaseInicio.SIN_SESION
            error?.inconsistente==true -> FaseInicio.INCONSISTENTE
            else -> FaseInicio.ERROR
        },mensaje=when {
            error?.sesion==true -> "Inicia sesión para consultar tu resumen."
            error?.inconsistente==true -> "No se pudo identificar un único vehículo principal activo. Revisa tus vehículos."
            else -> "No se pudo cargar tu resumen. Inténtalo de nuevo."
        })
    }
}
