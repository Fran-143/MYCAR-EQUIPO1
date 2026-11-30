package com.mycar.app.features.alertas.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.mycar.app.features.alertas.domain.AlertasRepository
import com.mycar.app.features.alertas.domain.CriterioAlerta
import com.mycar.app.features.alertas.domain.ReferenciaMantenimientoAlerta
import com.mycar.app.features.alertas.domain.TipoAlerta
import com.mycar.app.features.alertas.viewmodel.BorradorAlerta
import com.mycar.app.features.alertas.viewmodel.PasoProgramar
import com.mycar.app.features.alertas.viewmodel.ProgramarAlertaViewModel
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

private val Fondo = Color(0xFFF0F5FA)
private val Azul = Color(0xFF12285F)
private val Celeste = Color(0xFF007E98)
private val CampoLectura = Color(0xFFE8F4FA)

@Composable
fun ProgramarAlertaRoute(
    repository: AlertasRepository,
    idVehiculo: Long,
    vehiculos: List<Pair<Long, String>>,
    sesionFormulario: Int,
    borradorInicial: BorradorAlerta?,
    onVolver: () -> Unit,
    onExito: () -> Unit,
    onActualizarKm: ((Long) -> Unit)? = null,
    recargaContextoToken: Int = 0,
    onIrInicio: (() -> Unit)? = null,
    modifier: Modifier = Modifier
) {
    val vm: ProgramarAlertaViewModel = viewModel(key = "rf22-$idVehiculo-s$sesionFormulario") {
        ProgramarAlertaViewModel(repository, idVehiculo, borradorInicial)
    }
    val estado by vm.estado.collectAsStateWithLifecycle()
    LaunchedEffect(recargaContextoToken) {
        if (recargaContextoToken > 0) vm.cargar()
    }
    ProgramarAlertaScreen(
        estado = estado,
        vehiculos = vehiculos,
        onActualizar = vm::actualizar,
        onSeleccionarReferencia = vm::seleccionarReferencia,
        onCambiarVehiculo = vm::cambiarVehiculo,
        onRevisar = vm::revisar,
        onConfirmar = vm::confirmar,
        onVolverFormulario = vm::volverFormulario,
        onRecargar = vm::cargar,
        onVolver = onVolver,
        onExitoVolver = onExito,
        onActualizarKm = onActualizarKm,
        onIrInicio = onIrInicio,
        modifier = modifier
    )
}

@Composable
fun ProgramarAlertaScreen(
    estado: com.mycar.app.features.alertas.viewmodel.EstadoProgramarAlerta,
    vehiculos: List<Pair<Long, String>> = emptyList(),
    onActualizar: ((BorradorAlerta) -> BorradorAlerta) -> Unit,
    onSeleccionarReferencia: (Long) -> Unit = {},
    onCambiarVehiculo: (Long) -> Unit = {},
    onRevisar: () -> Unit,
    onConfirmar: () -> Unit,
    onVolverFormulario: () -> Unit,
    onRecargar: () -> Unit,
    onVolver: () -> Unit,
    onExitoVolver: () -> Unit,
    onActualizarKm: ((Long) -> Unit)? = null,
    onIrInicio: (() -> Unit)? = null,
    modifier: Modifier = Modifier
) {
    when (estado.paso) {
        PasoProgramar.EXITO -> PantallaExitoAlerta(estado.exito, onExitoVolver, onIrInicio, modifier)
        PasoProgramar.REVISION -> PantallaRevisionAlerta(estado, onConfirmar, onVolverFormulario, modifier)
        PasoProgramar.FORMULARIO -> PantallaFormularioAlerta(
            estado, vehiculos, onActualizar, onSeleccionarReferencia, onCambiarVehiculo,
            onRevisar, onRecargar, onVolver, onActualizarKm, modifier
        )
    }
}

@Composable
private fun PantallaExitoAlerta(
    idAlerta: Long?,
    onVerAlertas: () -> Unit,
    onIrInicio: (() -> Unit)?,
    modifier: Modifier
) {
    Column(
        modifier
            .fillMaxSize()
            .background(Fondo)
            .statusBarsPadding()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Surface(shape = CircleShape, color = Color(0xFFE0F2F1)) {
            Text("✓", Modifier.padding(28.dp), color = Celeste, style = MaterialTheme.typography.headlineLarge)
        }
        Spacer(Modifier.height(20.dp))
        Text("Alerta programada", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = Azul)
        Text(
            if (idAlerta != null) "La alerta #$idAlerta quedó registrada."
            else "La alerta quedó registrada.",
            color = Color(0xFF6881A5)
        )
        Spacer(Modifier.height(24.dp))
        Button(
            onClick = onVerAlertas,
            modifier = Modifier.fillMaxWidth(),
            colors = ButtonDefaults.buttonColors(containerColor = Azul),
            shape = RoundedCornerShape(12.dp)
        ) { Text("Ver alertas") }
        if (onIrInicio != null) {
            OutlinedButton(
                onClick = onIrInicio,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            ) { Text("Ir al inicio") }
        }
    }
}

@Composable
private fun PantallaRevisionAlerta(
    estado: com.mycar.app.features.alertas.viewmodel.EstadoProgramarAlerta,
    onConfirmar: () -> Unit,
    onVolverFormulario: () -> Unit,
    modifier: Modifier
) {
    val b = estado.borrador
    val r = estado.resumen
    val ctx = estado.contexto
    Column(modifier.fillMaxSize().background(Fondo)) {
        Surface(color = Color.White, shadowElevation = 1.dp) {
            Row(
                Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 8.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                TextButton(onClick = onVolverFormulario, enabled = !estado.enviando) { Text("Volver") }
                Text(
                    "Confirmar programación",
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold,
                    color = Azul,
                    modifier = Modifier.weight(1f)
                )
            }
        }
        Column(
            Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            if (estado.basesCambiaron) {
                Text(
                    estado.mensaje ?: "Las bases cambiaron. Confirma de nuevo con los valores actualizados.",
                    color = MaterialTheme.colorScheme.error
                )
            } else {
                estado.mensaje?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            }
            Card(
                Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = Color.White),
                elevation = CardDefaults.cardElevation(2.dp)
            ) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Resumen", fontWeight = FontWeight.Bold, color = Celeste)
                    FilaRevision("Tipo", ctx?.tipos?.firstOrNull { it.codigo == b.codigoTipo }?.nombre ?: b.codigoTipo)
                    if (b.codigoTipo == "OTRO") FilaRevision("Servicio", b.servicioOtro)
                    FilaRevision("Criterio", etiquetaCriterio(b.criterio))
                    FilaRevision(
                        "Origen",
                        when {
                            b.origenCalculo != "DESDE_MANTENIMIENTO" -> "Desde hoy"
                            r?.referencia != null ->
                                "Desde: ${etiquetaMantenimiento(nombreServicio(r.referencia, ctx?.tipos.orEmpty()), r.referencia)}"
                            else -> "Desde un mantenimiento (sin seleccionar)"
                        }
                    )
                    if (CriterioAlerta.usaTiempo(b.criterio)) {
                        FilaRevision("Intervalo temporal", "${b.cantidadTiempo} ${b.unidadTiempo.lowercase()}")
                    }
                    if (CriterioAlerta.usaKm(b.criterio)) {
                        FilaRevision("Intervalo km", "${b.intervaloKm} km")
                    }
                    FilaRevision("Fecha base", r?.fechaBase ?: "—")
                    FilaRevision("Kilometraje base", r?.kmBase?.let { "$it km" } ?: "—")
                    r?.fechaObjetivo?.let { FilaRevision("Fecha objetivo", it) }
                    r?.kmObjetivo?.let { FilaRevision("Kilometraje objetivo", "$it km") }
                    r?.referencia?.let { ref ->
                        FilaRevision(
                            "Mantenimiento de referencia",
                            etiquetaMantenimiento(nombreServicio(ref, ctx?.tipos.orEmpty()), ref)
                        )
                    }
                }
            }
            Text(
                "Estos valores se guardarán al confirmar. Aún no está programada.",
                style = MaterialTheme.typography.bodySmall,
                color = Color(0xFF6881A5)
            )
        }
        Surface(color = Color.White, shadowElevation = 4.dp) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = onConfirmar,
                    enabled = !estado.enviando,
                    modifier = Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(containerColor = Azul),
                    shape = RoundedCornerShape(12.dp)
                ) { Text(if (estado.enviando) "Guardando…" else "Programar alerta") }
                OutlinedButton(
                    onClick = onVolverFormulario,
                    enabled = !estado.enviando,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                ) { Text("Editar configuración") }
            }
        }
    }
}

@Composable
private fun FilaRevision(etiqueta: String, valor: String) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(etiqueta, style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
        Surface(Modifier.fillMaxWidth(), shape = RoundedCornerShape(10.dp), color = CampoLectura) {
            Text(valor, Modifier.padding(horizontal = 12.dp, vertical = 10.dp), color = Azul)
        }
    }
}

@Composable
private fun PantallaFormularioAlerta(
    estado: com.mycar.app.features.alertas.viewmodel.EstadoProgramarAlerta,
    vehiculos: List<Pair<Long, String>>,
    onActualizar: ((BorradorAlerta) -> BorradorAlerta) -> Unit,
    onSeleccionarReferencia: (Long) -> Unit,
    onCambiarVehiculo: (Long) -> Unit,
    onRevisar: () -> Unit,
    onRecargar: () -> Unit,
    onVolver: () -> Unit,
    onActualizarKm: ((Long) -> Unit)?,
    modifier: Modifier
) {
    val ctx = estado.contexto
    if (ctx == null) {
        PantallaFormularioAlertaSinContexto(estado, onVolver, onRecargar, modifier)
        return
    }
    val b = estado.borrador
    val tipos = ctx.tipos
    val refs = ProgramarAlertaViewModel.referenciasElegibles(b, ctx)
    val editable = !estado.enviando && estado.exito == null
    Column(modifier.fillMaxSize().background(Fondo)) {
        Surface(color = Color.White, shadowElevation = 1.dp) {
            Row(
                Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 8.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                TextButton(onClick = onVolver, enabled = !estado.enviando) { Text("Volver") }
                Text(
                    "Programar alerta",
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold,
                    color = Azul,
                    modifier = Modifier.weight(1f)
                )
            }
        }
        Column(
            Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            if (estado.cargando) LinearProgressIndicator(Modifier.fillMaxWidth(), color = Celeste)
            estado.mensaje?.let {
                Text(it, color = MaterialTheme.colorScheme.error)
                if (!estado.cargando) {
                    OutlinedButton(onClick = onRecargar, enabled = editable) { Text("Reintentar carga") }
                }
            }

            SeccionCard("Información") {
                Text("Vehículo", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                if (vehiculos.isEmpty()) {
                    Text("No hay vehículos activos para programar alertas.")
                } else {
                    SelectorSimple(
                        etiqueta = vehiculos.firstOrNull { it.first == estado.idVehiculo }?.second
                            ?: "Seleccionar vehículo",
                        opciones = vehiculos.map { it.first.toString() to it.second },
                        seleccionado = estado.idVehiculo.toString(),
                        enabled = editable && vehiculos.size > 1
                    ) { id -> onCambiarVehiculo(id.toLong()) }
                }
                Text("Tipo de servicio", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                if (tipos.isEmpty() && !estado.cargando) {
                    Text("No hay tipos disponibles. Comprueba la conexión e inténtalo de nuevo.")
                } else {
                    SelectorSimple(
                        etiqueta = tipos.firstOrNull { it.codigo == b.codigoTipo }?.nombre ?: "Seleccionar tipo",
                        opciones = tipos.map { it.codigo to it.nombre },
                        seleccionado = b.codigoTipo,
                        enabled = editable
                    ) { codigo ->
                        onActualizar {
                            it.copy(
                                codigoTipo = codigo,
                                servicioOtro = if (codigo == "OTRO") it.servicioOtro else "",
                                idReferencia = null
                            )
                        }
                    }
                }
                estado.errores["codigoTipo"]?.let {
                    Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                }
                if (b.codigoTipo == "OTRO") {
                    OutlinedTextField(
                        b.servicioOtro,
                        { v -> onActualizar { it.copy(servicioOtro = v, idReferencia = null) } },
                        label = { Text("Especificar servicio") },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = editable,
                        isError = estado.errores.containsKey("servicioOtro"),
                        supportingText = estado.errores["servicioOtro"]?.let { { Text(it) } }
                    )
                }
            }

            SeccionCard(
                if (b.origenCalculo == "DESDE_MANTENIMIENTO") "Datos de referencia"
                else "Datos actuales"
            ) {
                Text("¿Desde cuándo calcular?", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                val refSeleccionada = refs.firstOrNull { it.id == b.idReferencia }
                val faltaReferencia = b.origenCalculo == "DESDE_MANTENIMIENTO" && refSeleccionada == null
                val etiquetaOrigen = when {
                    b.origenCalculo == "DESDE_HOY" -> "Desde hoy"
                    refSeleccionada != null ->
                        "Desde: ${etiquetaMantenimiento(nombreServicio(refSeleccionada, tipos), refSeleccionada)}"
                    else -> "Selecciona cuál mantenimiento"
                }
                SelectorSimple(
                    etiqueta = etiquetaOrigen,
                    opciones = listOf(
                        "DESDE_HOY" to "Desde hoy",
                        "DESDE_MANTENIMIENTO" to "Desde un mantenimiento realizado"
                    ),
                    seleccionado = b.origenCalculo,
                    enabled = editable,
                    resaltarError = faltaReferencia && estado.errores.containsKey("idReferencia")
                ) { origen ->
                    onActualizar { it.copy(origenCalculo = origen, idReferencia = null) }
                }

                if (b.origenCalculo == "DESDE_HOY") {
                    CampoLectura("Fecha", estado.contexto?.fechaServidor?.take(10) ?: "—")
                    CampoLectura(
                        "Kilometraje vigente",
                        estado.contexto?.kmActual?.let { "%,d km".format(it).replace(',', ' ') } ?: "No registrado"
                    )
                    if (onActualizarKm != null) {
                        OutlinedButton(
                            onClick = { onActualizarKm(estado.idVehiculo) },
                            enabled = editable,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = Celeste)
                        ) { Text("Actualizar km") }
                    }
                } else {
                    Text(
                        "Se listan hasta 3 mantenimientos REALIZADOS del tipo de servicio seleccionado.",
                        style = MaterialTheme.typography.bodySmall,
                        color = Color(0xFF6881A5)
                    )
                    if (b.codigoTipo.isBlank() || (b.codigoTipo == "OTRO" && b.servicioOtro.isBlank())) {
                        Text(
                            "Selecciona el tipo de servicio (y especifica OTRO si aplica) para ver mantenimientos elegibles.",
                            color = Color(0xFF6881A5),
                            style = MaterialTheme.typography.bodySmall
                        )
                    } else if (refs.isEmpty()) {
                        Text(
                            "No hay mantenimientos realizados elegibles para este servicio. Puedes usar Desde hoy o registrar uno en el historial.",
                            color = MaterialTheme.colorScheme.error
                        )
                    } else {
                        refs.forEach { ref ->
                            CardReferencia(
                                ref = ref,
                                nombre = nombreServicio(ref, tipos),
                                seleccionada = b.idReferencia == ref.id,
                                enabled = editable,
                                onClick = { onSeleccionarReferencia(ref.id) }
                            )
                        }
                    }
                    estado.errores["idReferencia"]?.let {
                        Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }

            SeccionCard("Intervalos") {
                Text("Tipo de alerta", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                listOf(
                    "POR_TIEMPO" to "Por tiempo",
                    "POR_KILOMETRAJE" to "Por kilometraje",
                    "AMBOS" to "Ambos"
                ).forEach { (c, l) ->
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .selectable(
                                selected = b.criterio == c,
                                enabled = editable,
                                role = Role.RadioButton,
                                onClick = { onActualizar { it.copy(criterio = c) } }
                            )
                            .padding(vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(selected = b.criterio == c, onClick = null, enabled = editable)
                        Text(l, modifier = Modifier.padding(start = 8.dp), color = Azul)
                    }
                }
                if (CriterioAlerta.usaTiempo(b.criterio)) {
                    Text("Intervalo de tiempo", style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                        OutlinedTextField(
                            b.cantidadTiempo,
                            { v -> onActualizar { it.copy(cantidadTiempo = v) } },
                            modifier = Modifier.weight(1f),
                            enabled = editable,
                            isError = estado.errores.containsKey("cantidadTiempo"),
                            supportingText = estado.errores["cantidadTiempo"]?.let { { Text(it) } },
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                        SelectorSimple(
                            etiqueta = if (b.unidadTiempo == "SEMANAS") "Semanas" else "Meses",
                            opciones = listOf("SEMANAS" to "Semanas", "MESES" to "Meses"),
                            seleccionado = b.unidadTiempo,
                            enabled = editable,
                            modifier = Modifier.weight(1f)
                        ) { u -> onActualizar { it.copy(unidadTiempo = u) } }
                    }
                }
                if (CriterioAlerta.usaKm(b.criterio)) {
                    OutlinedTextField(
                        b.intervaloKm,
                        { v -> onActualizar { it.copy(intervaloKm = v) } },
                        label = { Text("Intervalo de kilometraje (km)") },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = editable,
                        isError = estado.errores.containsKey("intervaloKm"),
                        supportingText = estado.errores["intervaloKm"]?.let { { Text(it) } },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                    )
                }
                TarjetaProximoMantenimiento(estado.preview)
            }

            Button(
                onClick = onRevisar,
                enabled = editable && !estado.cargando && estado.contexto?.disponible == true && tipos.isNotEmpty() && vehiculos.isNotEmpty(),
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.buttonColors(containerColor = Azul),
                shape = RoundedCornerShape(12.dp)
            ) { Text("Revisar programación") }
        }
    }
}

@Composable
private fun CardReferencia(
    ref: ReferenciaMantenimientoAlerta,
    nombre: String,
    seleccionada: Boolean,
    enabled: Boolean,
    onClick: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(enabled = enabled, onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (seleccionada) Color(0xFFE2F5FF) else Color.White
        ),
        border = BorderStroke(
            width = if (seleccionada) 2.dp else 1.dp,
            color = if (seleccionada) Celeste else Color(0xFFD0DCE8)
        ),
        elevation = CardDefaults.cardElevation(if (seleccionada) 2.dp else 0.dp)
    ) {
        Row(
            Modifier.padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            RadioButton(selected = seleccionada, onClick = null, enabled = enabled)
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(nombre, fontWeight = FontWeight.SemiBold, color = Azul)
                Text(
                    "${formatearFechaCorta(ref.fecha)} · ${ref.kmServicio?.let { "%,d km".format(it).replace(',', ' ') } ?: "— km"}",
                    style = MaterialTheme.typography.bodySmall,
                    color = Color(0xFF6881A5)
                )
            }
        }
    }
}

@Composable
private fun SeccionCard(titulo: String, contenido: @Composable ColumnScope.() -> Unit) {
    Card(
        Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(2.dp)
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(titulo, fontWeight = FontWeight.Bold, color = Celeste, style = MaterialTheme.typography.titleMedium)
            contenido()
        }
    }
}

@Composable
private fun CampoLectura(etiqueta: String, valor: String) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(etiqueta, style = MaterialTheme.typography.labelMedium, color = Color(0xFF6881A5))
        Surface(Modifier.fillMaxWidth(), shape = RoundedCornerShape(10.dp), color = CampoLectura) {
            Text(valor, Modifier.padding(horizontal = 12.dp, vertical = 12.dp), color = Azul)
        }
    }
}

@Composable
private fun PantallaFormularioAlertaSinContexto(
    estado: com.mycar.app.features.alertas.viewmodel.EstadoProgramarAlerta,
    onVolver: () -> Unit,
    onRecargar: () -> Unit,
    modifier: Modifier
) {
    Column(modifier.fillMaxSize().background(Fondo)) {
        Surface(color = Color.White, shadowElevation = 1.dp) {
            Row(
                Modifier.fillMaxWidth().statusBarsPadding().padding(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                TextButton(onClick = onVolver) { Text("Volver") }
                Text("Programar alerta", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Azul)
            }
        }
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            if (estado.cargando) LinearProgressIndicator(Modifier.fillMaxWidth(), color = Celeste)
            estado.mensaje?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            OutlinedButton(onClick = onRecargar) { Text("Reintentar carga") }
        }
    }
}

@Composable
private fun TarjetaProximoMantenimiento(
    preview: com.mycar.app.features.alertas.viewmodel.ResumenAlerta?
) {
    Surface(
        Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = Color(0xFFE8F4FA)
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Próximo mantenimiento", fontWeight = FontWeight.SemiBold, color = Celeste)
            if (preview == null) {
                Text("Completa los datos para ver la vista previa.", color = Color(0xFF6881A5))
            } else {
                preview.fechaObjetivo?.let { Text("Fecha objetivo: $it", color = Azul) }
                preview.kmObjetivo?.let { Text("KM objetivo: $it km", color = Azul) }
                if (preview.fechaObjetivo == null && preview.kmObjetivo == null) {
                    Text("Faltan datos para calcular el próximo mantenimiento.", color = Color(0xFF6881A5))
                }
            }
        }
    }
}

@Composable
private fun SelectorSimple(
    etiqueta: String,
    opciones: List<Pair<String, String>>,
    seleccionado: String,
    enabled: Boolean,
    modifier: Modifier = Modifier,
    resaltarError: Boolean = false,
    onSelect: (String) -> Unit
) {
    var abierto by remember { mutableStateOf(false) }
    val colorTexto = if (resaltarError) MaterialTheme.colorScheme.error else Azul
    Box(modifier) {
        OutlinedButton(
            onClick = { abierto = true },
            enabled = enabled && opciones.isNotEmpty(),
            modifier = Modifier.fillMaxWidth(),
            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 14.dp),
            shape = RoundedCornerShape(10.dp),
            border = if (resaltarError) BorderStroke(1.dp, MaterialTheme.colorScheme.error) else null,
            colors = ButtonDefaults.outlinedButtonColors(contentColor = colorTexto)
        ) {
            Text(etiqueta, modifier = Modifier.weight(1f), color = colorTexto)
            Text("⌄")
        }
        DropdownMenu(
            expanded = abierto && enabled,
            onDismissRequest = { abierto = false },
            modifier = Modifier.heightIn(max = 320.dp)
        ) {
            opciones.forEach { (codigo, nombre) ->
                DropdownMenuItem(
                    text = { Text(if (codigo == seleccionado) "✓ $nombre" else nombre) },
                    onClick = { abierto = false; onSelect(codigo) }
                )
            }
        }
    }
}

private fun etiquetaCriterio(criterio: String): String = when (criterio) {
    "POR_TIEMPO" -> "Por tiempo"
    "POR_KILOMETRAJE" -> "Por kilometraje"
    "AMBOS" -> "Por tiempo y kilometraje"
    else -> criterio
}

private fun nombreServicio(ref: ReferenciaMantenimientoAlerta, tipos: List<TipoAlerta>): String {
    if (ref.codigoTipo == "OTRO") {
        return ref.servicioOtro?.takeIf { it.isNotBlank() } ?: "Otro servicio"
    }
    return tipos.firstOrNull { it.codigo == ref.codigoTipo }?.nombre
        ?: ref.codigoTipo.replace('_', ' ').lowercase().replaceFirstChar { it.titlecase(Locale.getDefault()) }
}

private fun etiquetaMantenimiento(nombre: String, ref: ReferenciaMantenimientoAlerta): String {
    val fecha = formatearFechaCorta(ref.fecha)
    val km = ref.kmServicio?.let { "%,d km".format(it).replace(',', ' ') } ?: "— km"
    return "$nombre · $fecha · $km"
}

private fun formatearFechaCorta(iso: String): String = runCatching {
    LocalDate.parse(iso.take(10)).format(DateTimeFormatter.ofPattern("dd/MM/yyyy"))
}.getOrDefault(iso.take(10))
