package com.mycar.app.features.vehiculos.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.mycar.app.R
import com.mycar.app.features.vehiculos.data.VehiculoResumenDto
import com.mycar.app.features.vehiculos.domain.ListadoVehiculosRepository
import com.mycar.app.features.vehiculos.viewmodel.*
import com.mycar.app.ui.theme.*

@Composable
fun ListadoVehiculosRoute(
    claveCuenta: String,
    repository: ListadoVehiculosRepository,
    onVolver: () -> Unit,
    onAgregar: () -> Unit,
    onIniciarSesion: () -> Unit,
    modifier: Modifier = Modifier,
    onVerDetalle: ((Long) -> Unit)? = null,
    estadoEnSistema: Boolean = true
) {
    val vm: ListadoVehiculosViewModel = viewModel(
        key = "rf09-$claveCuenta",
        factory = remember(repository, claveCuenta) {
            ListadoVehiculosViewModel.factory(repository, estadoEnSistema)
        }
    )
    val estado by vm.estado.collectAsStateWithLifecycle()
    LaunchedEffect(vm) { vm.cargar() }
    ListadoVehiculosScreen(
        estado, vm::cambiarBusqueda, vm::filtrar, vm::cargar,
        onVolver, onAgregar, onIniciarSesion, modifier = modifier, onVerDetalle = onVerDetalle
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ListadoVehiculosScreen(
    estado: EstadoListadoVehiculos,
    onBusqueda: (String) -> Unit,
    onFiltro: (String) -> Unit,
    onBuscar: () -> Unit,
    onVolver: () -> Unit,
    onAgregar: () -> Unit,
    onIniciarSesion: () -> Unit,
    modifier: Modifier = Modifier,
    onVerDetalle: ((Long) -> Unit)? = null
) {
    Scaffold(
        modifier = modifier.fillMaxSize().imePadding(),
        containerColor = MyCarBg,
        topBar = {
            Surface(color = Color.White, shadowElevation = 1.dp) {
                Row(
                    Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 8.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    TextButton(onClick = onVolver) { Text("Volver") }
                    Text(
                        "Mis vehículos",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = MyCarNavy,
                        modifier = Modifier.weight(1f)
                    )
                    TextButton(onClick = onAgregar) {
                        Text("+ Agregar", fontWeight = FontWeight.SemiBold, color = MyCarBlue)
                    }
                }
            }
        }
    ) { padding ->
        LazyColumn(
            Modifier.padding(padding).fillMaxSize().padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            contentPadding = PaddingValues(vertical = 12.dp)
        ) {
            item {
                OutlinedTextField(
                    value = estado.busqueda,
                    onValueChange = onBusqueda,
                    singleLine = true,
                    placeholder = { Text("Buscar por placa, marca o modelo") },
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = MyCarBlue,
                        unfocusedContainerColor = Color.White,
                        focusedContainerColor = Color.White
                    ),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    keyboardActions = KeyboardActions(onSearch = { onBuscar() }),
                    trailingIcon = {
                        TextButton(onClick = onBuscar) { Text("Buscar", color = MyCarBlue) }
                    }
                )
                Spacer(Modifier.height(10.dp))
                val c = estado.resultado?.resumen
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf(
                        Triple("TODOS", "Todos", c?.todos),
                        Triple("ACTIVO", "Activos", c?.activos),
                        Triple("INACTIVO", "Inactivos", c?.inactivos)
                    ).forEach { (codigo, etiqueta, cantidad) ->
                        FilterChip(
                            selected = estado.filtro == codigo,
                            onClick = { onFiltro(codigo) },
                            label = {
                                Text(etiqueta + if (cantidad == null) "" else " ($cantidad)")
                            },
                            colors = FilterChipDefaults.filterChipColors(
                                selectedContainerColor = MyCarNavy,
                                selectedLabelColor = Color.White,
                                containerColor = Color.White,
                                labelColor = MyCarNavy
                            )
                        )
                    }
                }
            }
            when (estado.fase) {
                FaseListado.CARGANDO -> item {
                    LinearProgressIndicator(Modifier.fillMaxWidth(), color = MyCarTeal)
                    Text("Consultando vehículos…", color = MyCarMuted)
                }
                FaseListado.SESION_REQUERIDA -> item {
                    Text(estado.mensaje ?: "Inicia sesión para continuar.")
                    Button(
                        onClick = onIniciarSesion,
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = MyCarNavy)
                    ) { Text("Iniciar sesión") }
                }
                FaseListado.ERROR -> item {
                    Text(estado.mensaje ?: "No se pudo cargar el listado.")
                    OutlinedButton(onClick = onBuscar, shape = RoundedCornerShape(12.dp)) {
                        Text("Reintentar")
                    }
                }
                FaseListado.LISTO -> {
                    val lista = estado.resultado
                    if (lista != null) {
                        if (lista.vehiculos.isEmpty()) item {
                            Card(
                                Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(16.dp),
                                colors = CardDefaults.cardColors(containerColor = Color.White)
                            ) {
                                Text(
                                    if (lista.resumen.todos == 0L) "Aún no tienes vehículos registrados."
                                    else "No hay coincidencias con esta búsqueda y filtro.",
                                    Modifier.padding(20.dp),
                                    color = MyCarMuted
                                )
                            }
                        }
                        items(lista.vehiculos, key = { it.idVehiculo }) { v ->
                            TarjetaVehiculoListado(v, onVerDetalle)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TarjetaVehiculoListado(v: VehiculoResumenDto, onVerDetalle: ((Long) -> Unit)?) {
    val activo = v.estadoVehiculo == "ACTIVO"
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Image(
                    painterResource(R.drawable.ic_vehiculo_predeterminado_rf08),
                    contentDescription = null,
                    modifier = Modifier
                        .size(78.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(MyCarTile)
                )
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text(
                        "${v.marca} ${v.modelo}",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = MyCarNavy
                    )
                    Text("${v.placa} · ${v.anioFabricacion}", color = MyCarMuted)
                    Text(
                        "${v.usoVehiculo} · ${v.kilometrajeActual?.let { "${com.mycar.app.features.vehiculos.domain.KilometrajeTexto.formatear(it)} km" } ?: "Sin km"}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MyCarMuted
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        if (v.principal) {
                            Surface(shape = RoundedCornerShape(50), color = MyCarSky.copy(alpha = 0.16f)) {
                                Text(
                                    "★ Principal",
                                    Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                    style = MaterialTheme.typography.labelSmall,
                                    fontWeight = FontWeight.SemiBold,
                                    color = MyCarBlue
                                )
                            }
                        }
                        Surface(
                            shape = RoundedCornerShape(50),
                            color = if (activo) MyCarStatusActivo.copy(alpha = 0.15f) else MyCarOutlineSoft
                        ) {
                            Text(
                                if (activo) "Activo" else "Inactivo",
                                Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = if (activo) MyCarStatusActivo else MyCarMuted
                            )
                        }
                    }
                }
            }
            if (onVerDetalle != null) {
                Button(
                    onClick = { onVerDetalle(v.idVehiculo) },
                    modifier = Modifier.fillMaxWidth().heightIn(min = 46.dp),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = MyCarNavy)
                ) { Text("Ver detalles", fontWeight = FontWeight.SemiBold) }
            }
        }
    }
}
