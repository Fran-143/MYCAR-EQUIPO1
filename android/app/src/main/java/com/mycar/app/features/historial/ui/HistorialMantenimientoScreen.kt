package com.mycar.app.features.historial.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.mycar.app.R
import com.mycar.app.features.historial.domain.*
import java.math.RoundingMode
import java.text.DecimalFormat
import java.text.DecimalFormatSymbols
import java.time.format.DateTimeFormatter
import java.util.Locale

private val FondoHistorial = Color(0xFFF0F5FA)
private val AzulHistorial = Color(0xFF12285F)
private val CelesteHistorial = Color(0xFF007E98)

/** Vista real de producción; ejemplos de vehículos/registros viven únicamente en debug y pruebas. */
@Composable
fun HistorialMantenimientoScreen(
    estado: EstadoHistorial,
    onVolver: () -> Unit,
    onSeleccionar: (Long) -> Unit,
    onReintentar: () -> Unit,
    onActualizar: () -> Unit,
    onRegistrar: (Long) -> Unit,
    modifier: Modifier = Modifier,
    registroDisponible: Boolean = false,
    onIniciarSesion: (() -> Unit)? = null,
    onVerDetalle: ((Long) -> Unit)? = null,
    onFiltrarTipo: (String?) -> Unit = {},
    onOrdenar: (Boolean) -> Unit = {},
    onLimpiarFiltros: () -> Unit = {},
    onRecargarKm: () -> Unit = {},
    onCorregirKm: ((Long) -> Unit)? = null,
    vehiculoActivo: Boolean = false,
    talleresRepository: com.mycar.app.features.talleres.domain.TalleresRepository? = null
) {
    var pestana by remember { mutableStateOf(PestanaHistorial.MANTENIMIENTOS) }
    var talleresFormularioAbierto by remember { mutableStateOf(false) }
    LaunchedEffect(pestana) {
        if (pestana != PestanaHistorial.TALLERES) talleresFormularioAbierto = false
    }
    Column(modifier.fillMaxSize().background(FondoHistorial).testTag("rf18.pantalla")) {
        if (!(pestana == PestanaHistorial.TALLERES && talleresFormularioAbierto)) {
            Surface(color = Color.White) {
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    TextButton(onClick = onVolver, modifier = Modifier.testTag("rf18.volver")) { Text("Volver") }
                    Text(
                        "Historial",
                        Modifier.weight(1f),
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = AzulHistorial
                    )
                }
            }
        }
        // RF34–37: fuera del LazyColumn; formulario a pantalla completa (sin selector/pestañas).
        if (pestana == PestanaHistorial.TALLERES && talleresRepository != null) {
            Column(Modifier.weight(1f).fillMaxWidth().padding(horizontal = if (talleresFormularioAbierto) 0.dp else 16.dp)) {
                if (!talleresFormularioAbierto) {
                    if (estado.vehiculos.isNotEmpty()) {
                        Spacer(Modifier.height(14.dp))
                        SelectorVehiculoHistorial(estado, onSeleccionar)
                        Spacer(Modifier.height(14.dp))
                    }
                    PestanasHistorial(pestana) { pestana = it }
                    Spacer(Modifier.height(8.dp))
                }
                com.mycar.app.features.talleres.ui.TalleresRoute(
                    repository = talleresRepository,
                    embebidoEnHistorial = true,
                    onFormularioAbierto = { talleresFormularioAbierto = it },
                    modifier = Modifier.weight(1f).fillMaxWidth()
                )
            }
        } else {
            LazyColumn(
                Modifier.weight(1f).fillMaxWidth(),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                if (estado.vehiculos.isNotEmpty()) {
                    item { SelectorVehiculoHistorial(estado, onSeleccionar) }
                }
                item { PestanasHistorial(pestana) { pestana = it } }
                estado.aviso?.let { item { MensajeHistorial("Vehículo no disponible", it) } }
                when (pestana) {
                    PestanaHistorial.KILOMETRAJE -> {
                        item {
                            ContenidoKilometrajeHistorial(
                                estado, onRecargarKm, onReintentar, onOrdenar,
                                onCorregirKm = onCorregirKm,
                                vehiculoActivo = vehiculoActivo
                            )
                        }
                    }
                    PestanaHistorial.TALLERES -> {
                        item { ContenidoTalleresHistorial(estado) }
                    }
                    PestanaHistorial.MANTENIMIENTOS -> {
                        this.itemsMantenimientos(
                            estado = estado,
                            registroDisponible = registroDisponible,
                            onRegistrar = onRegistrar,
                            onFiltrarTipo = onFiltrarTipo,
                            onOrdenar = onOrdenar,
                            onLimpiarFiltros = onLimpiarFiltros,
                            onReintentar = onReintentar,
                            onIniciarSesion = onIniciarSesion,
                            onVerDetalle = onVerDetalle
                        )
                    }
                }
                if (pestana == PestanaHistorial.MANTENIMIENTOS &&
                    estado.fase !in setOf(FaseHistorial.SESION_REQUERIDA, FaseHistorial.CARGANDO_VEHICULOS)
                ) {
                    item {
                        TextButton(
                            onClick = onActualizar,
                            enabled = !estado.cargando,
                            modifier = Modifier.fillMaxWidth().testTag("rf18.actualizar")
                        ) { Text("Actualizar historial") }
                    }
                }
            }
        }
    }
}

private fun LazyListScope.itemsMantenimientos(
    estado: EstadoHistorial,
    registroDisponible: Boolean,
    onRegistrar: (Long) -> Unit,
    onFiltrarTipo: (String?) -> Unit,
    onOrdenar: (Boolean) -> Unit,
    onLimpiarFiltros: () -> Unit,
    onReintentar: () -> Unit,
    onIniciarSesion: (() -> Unit)?,
    onVerDetalle: ((Long) -> Unit)?
) {
    when (estado.fase) {
        FaseHistorial.SESION_REQUERIDA -> item {
            MensajeHistorial(
                "Tu historial, en un solo lugar",
                "Inicia sesión para consultar los mantenimientos de tus vehículos."
            ) {
                onIniciarSesion?.let { Button(onClick = it) { Text("Iniciar sesión") } }
            }
        }
        FaseHistorial.CARGANDO_VEHICULOS, FaseHistorial.CARGANDO_HISTORIAL -> item {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                LinearProgressIndicator(Modifier.fillMaxWidth().testTag("rf18.cargando"), color = CelesteHistorial)
                Text(
                    if (estado.fase == FaseHistorial.CARGANDO_VEHICULOS) "Cargando tus vehículos…"
                    else "Cargando el historial del vehículo…",
                    color = AzulHistorial
                )
            }
        }
        FaseHistorial.SIN_VEHICULOS -> item {
            MensajeHistorial(
                "No tienes vehículos registrados",
                "Registra un vehículo para consultar su historial."
            )
        }
        FaseHistorial.SIN_SELECCION -> item {
            MensajeHistorial(
                "Selecciona un vehículo para consultar su historial.",
                "Esta elección no cambia tu vehículo principal."
            )
        }
        FaseHistorial.ERROR_VEHICULOS, FaseHistorial.ERROR_HISTORIAL -> item {
            MensajeHistorial("No se pudo cargar el historial", estado.mensaje ?: "Inténtalo nuevamente") {
                Button(onClick = onReintentar, modifier = Modifier.testTag("rf18.reintentar")) { Text("Reintentar") }
            }
        }
        FaseHistorial.LISTO -> {
            item {
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        "Mantenimientos",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = AzulHistorial
                    )
                    val id = estado.seleccionado?.id
                    Button(
                        onClick = { id?.let(onRegistrar) },
                        enabled = estado.puedeRegistrar && registroDisponible && id != null,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.testTag("rf18.registrar"),
                        colors = ButtonDefaults.buttonColors(containerColor = CelesteHistorial)
                    ) { Text("+ Registrar") }
                }
            }
            if (estado.seleccionado?.activo == false) {
                item {
                    MensajeHistorial(
                        "Vehículo inactivo",
                        "Puedes consultar su historial. El registro de mantenimientos está disponible para vehículos activos."
                    )
                }
            }
            item {
                CardFiltrosMantenimientos(
                    estado = estado,
                    onFiltrarTipo = onFiltrarTipo,
                    onOrdenar = onOrdenar,
                    onLimpiarFiltros = onLimpiarFiltros
                )
            }
            when {
                estado.mantenimientos.isEmpty() -> item {
                    MensajeHistorial(
                        "Aún no hay mantenimientos registrados.",
                        "Este vehículo tiene 0 registros de mantenimiento."
                    )
                }
                estado.sinCoincidenciasFiltro -> item {
                    MensajeHistorial(
                        "Sin resultados",
                        "No se encontraron mantenimientos con los filtros seleccionados."
                    ) {
                        OutlinedButton(
                            onClick = onLimpiarFiltros,
                            modifier = Modifier.testTag("rf18.limpiarFiltros.empty")
                        ) { Text("Limpiar filtros") }
                    }
                }
                else -> items(estado.visibles, key = { it.id }) {
                    TarjetaMantenimientoHistorial(it, onVerDetalle = onVerDetalle)
                }
            }
        }
    }
}

@Composable
private fun CardFiltrosMantenimientos(
    estado: EstadoHistorial,
    onFiltrarTipo: (String?) -> Unit,
    onOrdenar: (Boolean) -> Unit,
    onLimpiarFiltros: () -> Unit
) {
    Card(
        Modifier.fillMaxWidth().testTag("rf18.filtros"),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(2.dp)
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Filtrar mantenimientos", fontWeight = FontWeight.SemiBold, color = CelesteHistorial)
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Tipo de servicio", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                    SelectorDropdown(
                        etiqueta = estado.tiposFiltro.firstOrNull { it.first == estado.filtroCodigoTipo }?.second
                            ?: "Todos",
                        opciones = listOf(null to "Todos") + estado.tiposFiltro.map { it.first to it.second },
                        tag = "rf18.filtro.tipo"
                    ) { codigo -> onFiltrarTipo(codigo) }
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Ordenar por", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                    SelectorDropdown(
                        etiqueta = if (estado.ordenRecientes) "Más recientes" else "Más antiguos",
                        opciones = listOf("REC" to "Más recientes", "ANT" to "Más antiguos"),
                        tag = "rf18.filtro.orden"
                    ) { clave -> onOrdenar(clave != "ANT") }
                }
            }
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    "${estado.contador ?: 0} registros",
                    Modifier.testTag("rf18.contador"),
                    style = MaterialTheme.typography.labelLarge,
                    color = AzulHistorial
                )
                OutlinedButton(
                    onClick = onLimpiarFiltros,
                    enabled = estado.filtrosActivos || estado.filtroCodigoTipo != null,
                    shape = RoundedCornerShape(20.dp),
                    modifier = Modifier.testTag("rf18.limpiarFiltros")
                ) { Text("Limpiar filtros") }
            }
        }
    }
}

@Composable
private fun SelectorDropdown(
    etiqueta: String,
    opciones: List<Pair<String?, String>>,
    tag: String,
    onSelect: (String?) -> Unit
) {
    var abierto by remember { mutableStateOf(false) }
    Box {
        OutlinedButton(
            onClick = { abierto = true },
            modifier = Modifier.fillMaxWidth().testTag(tag),
            shape = RoundedCornerShape(10.dp)
        ) {
            Text(etiqueta, Modifier.weight(1f), color = AzulHistorial, textAlign = TextAlign.Start)
            Text("▾")
        }
        DropdownMenu(expanded = abierto, onDismissRequest = { abierto = false }) {
            opciones.forEach { (codigo, nombre) ->
                DropdownMenuItem(
                    text = { Text(nombre) },
                    onClick = { abierto = false; onSelect(codigo) }
                )
            }
        }
    }
}

@Composable
private fun ContenidoKilometrajeHistorial(
    estado: EstadoHistorial,
    onRecargarKm: () -> Unit,
    onReintentar: () -> Unit,
    onOrdenar: (Boolean) -> Unit,
    onCorregirKm: ((Long) -> Unit)? = null,
    vehiculoActivo: Boolean = false
) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(
            "Historial de kilometraje",
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
            color = AzulHistorial
        )
        if (estado.seleccionado == null) {
            MensajeHistorial("Elige un vehículo", "Selecciona un vehículo para ver sus lecturas de kilometraje.")
            return
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(
                selected = estado.ordenRecientes,
                onClick = { onOrdenar(true) },
                label = { Text("Más reciente") }
            )
            FilterChip(
                selected = !estado.ordenRecientes,
                onClick = { onOrdenar(false) },
                label = { Text("Más antiguo") }
            )
        }
        when (estado.faseKm) {
            FaseKilometrajeHistorial.IDLE, FaseKilometrajeHistorial.CARGANDO -> {
                LinearProgressIndicator(Modifier.fillMaxWidth(), color = CelesteHistorial)
                Text("Cargando lecturas…", color = AzulHistorial)
            }
            FaseKilometrajeHistorial.ERROR -> {
                MensajeHistorial("No se pudo cargar el kilometraje", estado.mensajeKm ?: "Inténtalo de nuevo") {
                    Button(onClick = onReintentar) { Text("Reintentar") }
                }
            }
            FaseKilometrajeHistorial.VACIO -> {
                MensajeHistorial(
                    "Sin registros",
                    estado.mensajeKm ?: "Todavía no hay lecturas para este vehículo."
                )
            }
            FaseKilometrajeHistorial.LISTO -> {
                val idUltima = estado.lecturasKm.maxWithOrNull(
                    compareBy<LecturaKilometrajeHistorial>({ it.fechaUtc.orEmpty() }, { it.id })
                )?.id
                estado.lecturasKm.forEach { l ->
                    var menuAbierto by remember(l.id) { mutableStateOf(false) }
                    val esUltima = l.id == idUltima
                    val yaCorregida = l.kmAnteriorCorreccion != null
                    val puedeCorregir = esUltima && !yaCorregida && vehiculoActivo &&
                        onCorregirKm != null && estado.lecturasKm.size >= 2
                    Card(
                        Modifier.fillMaxWidth().testTag("rf15.lectura.${l.id}"),
                        shape = RoundedCornerShape(14.dp),
                        colors = CardDefaults.cardColors(containerColor = Color.White)
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Row(
                                Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(
                                        "${kilometrajeHistorial(l.km)} km",
                                        fontWeight = FontWeight.SemiBold,
                                        color = AzulHistorial
                                    )
                                    if (esUltima) {
                                        Text(
                                            if (yaCorregida) "Última lectura · Ya corregida" else "Última lectura",
                                            style = MaterialTheme.typography.labelMedium,
                                            color = CelesteHistorial
                                        )
                                    }
                                }
                                if (puedeCorregir) {
                                    Box {
                                        IconButton(
                                            onClick = { menuAbierto = true },
                                            modifier = Modifier
                                                .size(40.dp)
                                                .testTag("rf16.menu.${l.id}")
                                        ) {
                                            Surface(
                                                shape = CircleShape,
                                                color = Color(0xFFE8F4F7),
                                                modifier = Modifier.size(36.dp)
                                            ) {
                                                Box(contentAlignment = Alignment.Center) {
                                                    Icon(
                                                        painter = painterResource(R.drawable.ic_mas_opciones),
                                                        contentDescription = "Más opciones",
                                                        tint = CelesteHistorial,
                                                        modifier = Modifier.size(20.dp)
                                                    )
                                                }
                                            }
                                        }
                                        DropdownMenu(
                                            expanded = menuAbierto,
                                            onDismissRequest = { menuAbierto = false },
                                            shape = RoundedCornerShape(12.dp)
                                        ) {
                                            DropdownMenuItem(
                                                text = {
                                                    Text(
                                                        "Corregir kilometraje",
                                                        color = AzulHistorial,
                                                        fontWeight = FontWeight.Medium
                                                    )
                                                },
                                                onClick = {
                                                    menuAbierto = false
                                                    onCorregirKm?.invoke(l.id)
                                                }
                                            )
                                        }
                                    }
                                }
                            }
                            Text(
                                "Origen: ${etiquetaOrigenKm(l.origen)}",
                                style = MaterialTheme.typography.bodySmall,
                                color = Color(0xFF6881A5)
                            )
                            l.fechaUtc?.let {
                                Text(it, style = MaterialTheme.typography.bodySmall, color = Color(0xFF6881A5))
                            }
                            if (l.kmAnteriorCorreccion != null) {
                                Text(
                                    "Corregido desde ${kilometrajeHistorial(l.kmAnteriorCorreccion)} km",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = Color(0xFF6881A5)
                                )
                                l.motivoCorreccion?.let {
                                    Text("Motivo: $it", style = MaterialTheme.typography.bodySmall, color = Color(0xFF6881A5))
                                }
                            }
                        }
                    }
                }
                TextButton(onClick = onRecargarKm, modifier = Modifier.fillMaxWidth()) {
                    Text("Actualizar lecturas")
                }
            }
        }
    }
}

@Composable
private fun ContenidoTalleresHistorial(estado: EstadoHistorial) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(
            "Talleres",
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
            color = AzulHistorial
        )
        if (estado.seleccionado == null) {
            MensajeHistorial("Elige un vehículo", "Selecciona un vehículo para ver talleres anotados.")
            return
        }
        val talleres = estado.talleresDerivados
        if (talleres.isEmpty()) {
            MensajeHistorial(
                "No hay talleres disponibles para mostrar.",
                "Los talleres anotados en mantenimientos de este vehículo aparecerán aquí."
            )
        } else {
            talleres.forEach { nombre ->
                Card(
                    Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                    colors = CardDefaults.cardColors(containerColor = Color.White)
                ) {
                    Text(
                        nombre,
                        Modifier.padding(14.dp),
                        fontWeight = FontWeight.SemiBold,
                        color = AzulHistorial
                    )
                }
            }
        }
    }
}

private enum class PestanaHistorial { MANTENIMIENTOS, KILOMETRAJE, TALLERES }

@Composable
private fun SelectorVehiculoHistorial(estado: EstadoHistorial, onSeleccionar: (Long) -> Unit) {
    var abierto by remember { mutableStateOf(false) }
    Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(16.dp)) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("Vehículo", style = MaterialTheme.typography.labelMedium, color = AzulHistorial)
            Box {
                TextButton(onClick = { abierto = true }, modifier = Modifier.fillMaxWidth().testTag("rf18.selector")) {
                    Column(Modifier.weight(1f), horizontalAlignment = Alignment.Start) {
                        Text(
                            estado.seleccionado?.nombre ?: "Selecciona un vehículo",
                            color = AzulHistorial,
                            fontWeight = FontWeight.SemiBold
                        )
                        estado.seleccionado?.let {
                            Text(
                                "${it.placa} · ${if (it.activo) "Activo" else "Inactivo"}",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.bodySmall
                            )
                        }
                    }
                    Text("▾", color = CelesteHistorial)
                }
                DropdownMenu(expanded = abierto, onDismissRequest = { abierto = false }) {
                    estado.vehiculos.forEach { v ->
                        DropdownMenuItem(
                            text = {
                                Column {
                                    Text(v.nombre)
                                    Text(
                                        "${v.placa} · ${if (v.activo) "Activo" else "Inactivo"}${if (v.principal) " · Principal" else ""}",
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                }
                            },
                            onClick = { abierto = false; onSeleccionar(v.id) },
                            modifier = Modifier.testTag("rf18.vehiculo.${v.id}")
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun PestanasHistorial(activa: PestanaHistorial, onCambiar: (PestanaHistorial) -> Unit) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        listOf(
            PestanaHistorial.MANTENIMIENTOS to ("Mantenimientos" to "rf18.tab.mant"),
            PestanaHistorial.KILOMETRAJE to ("Kilometraje" to "rf18.tab.km"),
            PestanaHistorial.TALLERES to ("Talleres" to "rf18.tab.talleres")
        ).forEach { (pestana, etiqueta) ->
            val seleccionada = pestana == activa
            OutlinedButton(
                onClick = { onCambiar(pestana) },
                enabled = true,
                modifier = Modifier.weight(1f).testTag(etiqueta.second),
                shape = RoundedCornerShape(10.dp),
                contentPadding = PaddingValues(horizontal = 3.dp, vertical = 10.dp),
                border = BorderStroke(
                    1.dp, if (seleccionada) CelesteHistorial else AzulHistorial.copy(alpha = 0.25f)
                ),
                colors = ButtonDefaults.outlinedButtonColors(
                    containerColor = if (seleccionada) Color.White else Color.Transparent,
                    contentColor = if (seleccionada) CelesteHistorial else AzulHistorial
                )
            ) {
                Text(
                    etiqueta.first,
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = if (seleccionada) FontWeight.Bold else FontWeight.Normal,
                    textAlign = TextAlign.Center
                )
            }
        }
    }
}

@Composable
private fun TarjetaMantenimientoHistorial(
    m: MantenimientoHistorial,
    onVerDetalle: ((Long) -> Unit)? = null
) {
    val realizado = m.estado == "REALIZADO"
    Card(
        Modifier.fillMaxWidth().testTag("rf18.registro.${m.id}"),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(2.dp)
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Text(m.titulo, style = MaterialTheme.typography.titleMedium, color = AzulHistorial, fontWeight = FontWeight.SemiBold)
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Surface(
                    shape = RoundedCornerShape(20.dp),
                    color = if (realizado) Color(0xFFDBF8E7) else Color(0xFFFCE4E4)
                ) {
                    Text(
                        if (realizado) "REALIZADO" else "ANULADO",
                        Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                        color = if (realizado) Color(0xFF146943) else Color(0xFF943535),
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold
                    )
                }
                if (m.codigoTipo == "OTRO") Text("Otro", style = MaterialTheme.typography.labelSmall)
            }
            Text(
                "${m.fecha.format(DateTimeFormatter.ofPattern("dd/MM/uuuu"))} · ${kilometrajeHistorial(m.kmServicio)} km",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Text(
                if (m.costo == null) "Costo: No registrado"
                else "Costo: S/ ${m.costo.setScale(2, RoundingMode.UNNECESSARY).toPlainString()}",
                color = AzulHistorial,
                style = MaterialTheme.typography.bodyMedium
            )
            m.taller?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
            val puedeDetalle = onVerDetalle != null
            TextButton(
                onClick = { onVerDetalle?.invoke(m.id) },
                enabled = puedeDetalle,
                contentPadding = PaddingValues(0.dp),
                modifier = Modifier.testTag("rf18.detalle.${m.id}")
            ) { Text(if (puedeDetalle) "Ver detalle" else "Ver detalle · Próximamente") }
        }
    }
}

private fun kilometrajeHistorial(km: Number): String = DecimalFormat(
    "#,##0.##",
    DecimalFormatSymbols(Locale.ROOT).apply { groupingSeparator = ' ' }
).format(km)

private fun etiquetaOrigenKm(origen: String): String = when (origen) {
    "INICIAL" -> "Registro inicial"
    "ACTUALIZACION" -> "Actualización"
    else -> origen
}

@Composable
private fun MensajeHistorial(titulo: String, texto: String, acciones: @Composable () -> Unit = {}) {
    OutlinedCard(
        Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.outlinedCardColors(containerColor = Color.White)
    ) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(titulo, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold, color = AzulHistorial)
            Text(texto, style = MaterialTheme.typography.bodyMedium)
            acciones()
        }
    }
}
