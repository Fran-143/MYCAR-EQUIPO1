package com.mycar.app.features.notificaciones.domain

/**
 * Prioridad de bandeja: no leídas primero; dentro de cada grupo, severidad de alerta
 * y luego más recientes.
 */
object OrdenBandejaNotificaciones {
    fun ordenar(items: List<NotificacionItem>): List<NotificacionItem> =
        items.sortedWith(
            compareBy<NotificacionItem> { it.leida }
                .thenBy { prioridadEstadoAlerta(it.estadoAlerta) }
                .thenByDescending { it.fechaEmisionUtc }
                .thenByDescending { it.id }
        )

    private fun prioridadEstadoAlerta(estado: String?): Int = when (estado?.uppercase()) {
        "VENCIDA" -> 0
        "PENDIENTE" -> 1
        "PROXIMA" -> 2
        "PROGRAMADA" -> 3
        "REALIZADA" -> 4
        else -> 5
    }
}
