package com.mycar.app.features.notificaciones.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mycar.app.features.notificaciones.domain.DetalleNotificacion
import com.mycar.app.features.notificaciones.domain.NotificacionItem
import com.mycar.app.features.notificaciones.domain.NotificacionesRepository
import com.mycar.app.features.notificaciones.domain.OrdenBandejaNotificaciones
import com.mycar.app.features.notificaciones.domain.ResultadoLectura
import java.io.IOException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class PestanaNotificaciones(val api: String, val etiqueta: String) {
    PENDIENTES("PENDIENTES", "Pendientes"),
    HISTORIAL("HISTORIAL", "Historial")
}

enum class CategoriaNotificaciones(val api: String, val etiqueta: String) {
    TODAS("TODAS", "Todas"),
    MANTENIMIENTO("MANTENIMIENTO", "Mantenimiento"),
    SOAT("SOAT", "SOAT"),
    KILOMETRAJE("KILOMETRAJE", "Kilometraje"),
    LICENCIA("LICENCIA", "Licencia")
}

/** RF46-EA11: filtro de lectura independiente de categoría y pestaña. */
enum class FiltroLecturaNotificaciones(val api: String, val etiqueta: String) {
    TODAS("TODAS", "Todas"),
    NO_LEIDAS("NO_LEIDAS", "No leídas"),
    LEIDAS("LEIDAS", "Leídas")
}

enum class FaseNotificaciones { CARGANDO, LISTO, VACIO, ERROR }

data class EstadoNotificaciones(
    val fase: FaseNotificaciones = FaseNotificaciones.CARGANDO,
    val pestana: PestanaNotificaciones = PestanaNotificaciones.PENDIENTES,
    val categoria: CategoriaNotificaciones = CategoriaNotificaciones.TODAS,
    val filtroLectura: FiltroLecturaNotificaciones = FiltroLecturaNotificaciones.TODAS,
    val contadorPendientesGlobal: Int = 0,
    val contadorNoLeidasGlobal: Int = 0,
    val contadorLeidasGlobal: Int = 0,
    val items: List<NotificacionItem> = emptyList(),
    val mensaje: String? = null,
    val abriendoId: Long? = null,
    val detalle: DetalleNotificacion? = null,
    val idResaltar: Long? = null,
    val marcandoTodas: Boolean = false
)

class NotificacionesViewModel(
    private val repository: NotificacionesRepository,
    categoriaInicial: CategoriaNotificaciones? = null,
    idResaltar: Long? = null
) : ViewModel() {
    private val _estado = MutableStateFlow(
        EstadoNotificaciones(
            categoria = categoriaInicial ?: CategoriaNotificaciones.TODAS,
            idResaltar = idResaltar
        )
    )
    val estado = _estado.asStateFlow()

    init { cargar() }

    fun seleccionarPestana(pestana: PestanaNotificaciones) {
        if (_estado.value.pestana == pestana) return
        _estado.update { it.copy(pestana = pestana) }
        cargar()
    }

    fun seleccionarCategoria(categoria: CategoriaNotificaciones) {
        if (_estado.value.categoria == categoria) return
        // EA10: volver a Todas no elimina el filtro de lectura.
        _estado.update { it.copy(categoria = categoria) }
        cargar()
    }

    fun seleccionarFiltroLectura(filtro: FiltroLecturaNotificaciones) {
        if (_estado.value.filtroLectura == filtro) return
        _estado.update { it.copy(filtroLectura = filtro) }
        cargar()
    }

    fun recargar() = cargar()

    /** Marca todas las no leídas del titular como leídas. */
    fun marcarTodasLeidas() {
        if (_estado.value.marcandoTodas) return
        if (_estado.value.contadorNoLeidasGlobal <= 0) return
        viewModelScope.launch {
            _estado.update { it.copy(marcandoTodas = true, mensaje = null) }
            try {
                val r = repository.marcarTodasLeidas()
                _estado.update { actual ->
                    actual.copy(
                        marcandoTodas = false,
                        contadorNoLeidasGlobal = r.contadorNoLeidasGlobal,
                        contadorLeidasGlobal = r.contadorLeidasGlobal,
                        // Refresco inmediato en UI; luego se alinea con el servidor.
                        items = actual.items.map { it.copy(leida = true) },
                        detalle = actual.detalle?.copy(leida = true)
                    )
                }
                cargar(silencioso = true)
            } catch (e: Exception) {
                _estado.update {
                    it.copy(
                        marcandoTodas = false,
                        mensaje = (e as? IOException)?.message ?: "No se pudieron marcar como leídas."
                    )
                }
            }
        }
    }

    /** Abre ficha de detalle (marca LEÍDA solo ese aviso; no navega aún). */
    fun abrirDetalle(item: NotificacionItem) {
        if (_estado.value.abriendoId != null) return
        viewModelScope.launch {
            _estado.update { it.copy(abriendoId = item.id, mensaje = null) }
            try {
                val detalle = repository.consultarDetalle(item.id)
                runCatching { repository.marcarLeida(item.id) }
                _estado.update { actual ->
                    actual.copy(
                        abriendoId = null,
                        detalle = detalle.copy(leida = true),
                        idResaltar = item.id
                    )
                }
                // Recarga silenciosa: contadores globales + listado según filtro (LEÍDAS/NO LEÍDAS).
                cargar(silencioso = true)
            } catch (e: Exception) {
                _estado.update {
                    it.copy(
                        abriendoId = null,
                        mensaje = (e as? IOException)?.message ?: "No se pudo abrir la notificación."
                    )
                }
            }
        }
    }

    fun cerrarDetalle() {
        _estado.update { it.copy(detalle = null) }
        cargar(silencioso = true)
    }

    fun ejecutarAccionDetalle(
        onDestino: (ResultadoLectura) -> Unit,
        onDestinoInvalido: (String) -> Unit
    ) {
        val d = _estado.value.detalle ?: return
        val lectura = ResultadoLectura(
            id = d.id,
            leida = true,
            estadoGestion = d.estadoGestion,
            destino = d.destino,
            idAlerta = d.idAlerta,
            idVehiculo = d.idVehiculo
        )
        _estado.update { it.copy(detalle = null) }
        when {
            d.categoria == "KILOMETRAJE" && (d.idVehiculo ?: 0) > 0 -> onDestino(lectura)
            d.categoria == "LICENCIA" -> onDestino(lectura)
            d.categoria == "SOAT" && (d.idVehiculo ?: 0) > 0 -> onDestino(lectura)
            d.categoria == "MANTENIMIENTO" && (d.idAlerta ?: 0) > 0 && (d.idVehiculo ?: 0) > 0 ->
                onDestino(lectura)
            else -> onDestinoInvalido(
                "Este aviso ya no tiene una acción disponible. Revisa el historial."
            )
        }
    }

    /** Compat: flujo anterior directo a destino. */
    fun abrir(
        item: NotificacionItem,
        onDestino: (ResultadoLectura) -> Unit,
        onDestinoInvalido: (String) -> Unit
    ) {
        abrirDetalle(item)
    }

    private fun cargar(silencioso: Boolean = false) {
        val pestana = _estado.value.pestana
        val categoria = _estado.value.categoria
        val filtroLectura = _estado.value.filtroLectura
        viewModelScope.launch {
            if (!silencioso) {
                _estado.update { it.copy(fase = FaseNotificaciones.CARGANDO, mensaje = null) }
            }
            try {
                val bandeja = repository.consultarBandeja(pestana.api, categoria.api, filtroLectura.api)
                val itemsOrdenados = OrdenBandejaNotificaciones.ordenar(bandeja.items)
                _estado.update {
                    it.copy(
                        fase = if (itemsOrdenados.isEmpty()) FaseNotificaciones.VACIO else FaseNotificaciones.LISTO,
                        pestana = pestana,
                        categoria = categoria,
                        filtroLectura = filtroLectura,
                        contadorPendientesGlobal = bandeja.contadorPendientesGlobal,
                        contadorNoLeidasGlobal = bandeja.contadorNoLeidasGlobal,
                        contadorLeidasGlobal = bandeja.contadorLeidasGlobal,
                        items = itemsOrdenados,
                        // Conserva el modal abierto tras recarga silenciosa.
                        detalle = it.detalle,
                        mensaje = if (itemsOrdenados.isEmpty()) {
                            mensajeVacio(pestana, categoria, filtroLectura)
                        } else null
                    )
                }
            } catch (e: Exception) {
                if (silencioso) return@launch
                _estado.update {
                    it.copy(
                        fase = FaseNotificaciones.ERROR,
                        mensaje = (e as? IOException)?.message ?: "No se pudieron cargar las notificaciones."
                    )
                }
            }
        }
    }

    private fun mensajeVacio(
        pestana: PestanaNotificaciones,
        categoria: CategoriaNotificaciones,
        lectura: FiltroLecturaNotificaciones
    ): String {
        val lecturaTxt = when (lectura) {
            FiltroLecturaNotificaciones.TODAS -> null
            FiltroLecturaNotificaciones.NO_LEIDAS -> "no leídas"
            FiltroLecturaNotificaciones.LEIDAS -> "leídas"
        }
        return when {
            categoria != CategoriaNotificaciones.TODAS && lecturaTxt != null ->
                "Sin avisos «${categoria.etiqueta.lowercase()}» $lecturaTxt en ${pestana.etiqueta.lowercase()}."
            categoria != CategoriaNotificaciones.TODAS ->
                "Sin avisos de «${categoria.etiqueta.lowercase()}» en ${pestana.etiqueta.lowercase()}."
            lecturaTxt != null ->
                "Sin notificaciones $lecturaTxt en ${pestana.etiqueta.lowercase()}."
            pestana == PestanaNotificaciones.PENDIENTES ->
                "No tienes notificaciones pendientes."
            else ->
                "Aún no hay notificaciones en el historial."
        }
    }

}
