package com.mycar.app.features.historial.ui

import androidx.activity.compose.BackHandler
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.lifecycle.HasDefaultViewModelProviderFactory
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.LocalViewModelStoreOwner
import androidx.lifecycle.viewmodel.compose.viewModel
import com.mycar.app.features.historial.domain.EstadoHistorial
import com.mycar.app.features.historial.domain.HistorialRepository
import com.mycar.app.features.historial.viewmodel.HistorialViewModel
import com.mycar.app.features.mantenimiento.domain.MantenimientoRepository
import com.mycar.app.features.mantenimiento.ui.EntradaRegistroMantenimiento
import com.mycar.app.features.mantenimiento.viewmodel.OfertaProgramarAlerta

/** Host de producción. El equipo inyecta ambos repositorios autenticados y la clave opaca de cuenta. */
@Composable
fun FlujoHistorialMantenimiento(
    onVolverInicio: () -> Unit,
    modifier: Modifier = Modifier,
    historialRepository: HistorialRepository? = null,
    mantenimientoRepository: MantenimientoRepository? = null,
    kilometrajeRepository: com.mycar.app.features.vehiculos.domain.ActualizarKilometrajeRepository? = null,
    claveCuenta: String? = null,
    onIniciarSesion: (() -> Unit)? = null,
    onActualizarKm: ((Long) -> Unit)? = null,
    /** true mientras Actualizar KM cubre el historial: el formulario sigue montado. */
    kmEncima: Boolean = false,
    idVehiculoInicial: Long? = null,
    archivoPendiente: com.mycar.app.features.mantenimiento.data.ArchivoRegistroPendiente? = null,
    estadoEnSistema: Boolean = true,
    onRegistroAbierto: (Boolean) -> Unit = {},
    /** Incluye formulario/detalle de taller embebido (oculta barra inferior). */
    onFormularioOverlay: (Boolean) -> Unit = {},
    recargaRegistroToken: Int = 0,
    onProgramarAlerta: ((OfertaProgramarAlerta) -> Unit)? = null,
    talleresRepository: com.mycar.app.features.talleres.domain.TalleresRepository? = null,
    alertasRepository: com.mycar.app.features.alertas.domain.AlertasRepository? = null,
    onNotificaciones: (() -> Unit)? = null,
    onPerfil: (() -> Unit)? = null,
    abrirEnTalleres: Boolean = false,
    onAbrirEnTalleresConsumido: () -> Unit = {},
    avatarBytes: ByteArray? = null,
    iniciales: String? = null,
    exportarRepository: com.mycar.app.features.historial.export.ExportarHistorialRepository? = null,
    fotosRepository: com.mycar.app.features.fotos.domain.FotoPersonalizadaRepository? = null,
    onVerPlanes: (() -> Unit)? = null,
    onVerMisAlertas: ((idVehiculo: Long) -> Unit)? = null,
) {
    key(claveCuenta) {
        var registrando by rememberSaveable { mutableStateOf(false) }
        var vehiculoElegido by rememberSaveable { mutableStateOf<Long?>(idVehiculoInicial) }
        var tiposCatalogo by remember { mutableStateOf<List<Pair<String, String>>>(emptyList()) }
        LaunchedEffect(mantenimientoRepository) {
            val repo = mantenimientoRepository ?: return@LaunchedEffect
            tiposCatalogo = runCatching {
                repo.contexto().tipos.mapNotNull { tipo ->
                    val codigo = tipo.codigo.trim()
                    val nombre = tipo.nombre.trim()
                    if (codigo.isEmpty() || nombre.isEmpty()) null else codigo to nombre
                }
            }.getOrDefault(emptyList())
        }
        var tallerOverlay by remember { mutableStateOf(false) }
        LaunchedEffect(registrando, tallerOverlay) {
            onRegistroAbierto(registrando)
            onFormularioOverlay(registrando || tallerOverlay)
        }
        if (registrando) {
            AmbitoHistorial {
                EntradaRegistroMantenimiento(onCerrar = { registrando = false }, modifier = modifier,
                    repository = mantenimientoRepository, claveCuentaBorrador = claveCuenta,
                    idVehiculoInicial = vehiculoElegido,
                    onActualizarKm = onActualizarKm?.let { abrir ->
                        { id ->
                            registrando = true
                            abrir(id)
                        }
                    },
                    onSesionRequerida = onIniciarSesion, archivoPendiente = archivoPendiente,
                    estadoEnSistema = estadoEnSistema, recargaToken = recargaRegistroToken,
                    retrocesoHabilitado = !kmEncima,
                    onProgramarAlerta = { oferta ->
                        registrando = false
                        onProgramarAlerta?.invoke(oferta)
                    },
                    talleresRepository = talleresRepository,
                    alertasRepository = alertasRepository,
                    onVerMisAlertas = onVerMisAlertas)
            }
        } else {
            AmbitoHistorial {
                EntradaHistorialMantenimiento(repository = historialRepository, claveCuenta = claveCuenta,
                    idInicial = vehiculoElegido, onSeleccionConfirmada = { vehiculoElegido = it },
                    onVolver = onVolverInicio, modifier = modifier,
                    registroDisponible = mantenimientoRepository != null && !claveCuenta.isNullOrBlank(),
                    onRegistrar = { vehiculoElegido = it; registrando = true }, onIniciarSesion = onIniciarSesion,
                    kilometrajeRepository = kilometrajeRepository,
                    onActualizarKm = onActualizarKm,
                    talleresRepository = talleresRepository,
                    onNotificaciones = onNotificaciones,
                    onPerfil = onPerfil,
                    abrirEnTalleres = abrirEnTalleres,
                    onAbrirEnTalleresConsumido = onAbrirEnTalleresConsumido,
                    avatarBytes = avatarBytes,
                    iniciales = iniciales,
                    tiposCatalogo = tiposCatalogo,
                    onFormularioTallerAbierto = { tallerOverlay = it },
                    kmEncima = kmEncima,
                    exportarRepository = exportarRepository,
                    fotosRepository = fotosRepository,
                    onVerPlanes = onVerPlanes)
            }
        }
    }
}

/** Ámbito retirado al salir de cada pantalla; RF17 conserva el SavedStateHandle del host real. */
@Composable
private fun AmbitoHistorial(contenido: @Composable () -> Unit) {
    val padre = LocalViewModelStoreOwner.current
    val owner = remember(padre) {
        if (padre is HasDefaultViewModelProviderFactory) {
            object : ViewModelStoreOwner, HasDefaultViewModelProviderFactory {
                override val viewModelStore = ViewModelStore()
                override val defaultViewModelProviderFactory = padre.defaultViewModelProviderFactory
                override val defaultViewModelCreationExtras = padre.defaultViewModelCreationExtras
            }
        } else object : ViewModelStoreOwner { override val viewModelStore = ViewModelStore() }
    }
    DisposableEffect(owner) { onDispose { owner.viewModelStore.clear() } }
    CompositionLocalProvider(LocalViewModelStoreOwner provides owner, content = contenido)
}

@Composable
fun EntradaHistorialMantenimiento(
    repository: HistorialRepository?, claveCuenta: String?, idInicial: Long?,
    onSeleccionConfirmada: (Long) -> Unit, onVolver: () -> Unit, onRegistrar: (Long) -> Unit,
    modifier: Modifier = Modifier, registroDisponible: Boolean = false,
    onIniciarSesion: (() -> Unit)? = null,
    kilometrajeRepository: com.mycar.app.features.vehiculos.domain.ActualizarKilometrajeRepository? = null,
    onActualizarKm: ((Long) -> Unit)? = null,
    talleresRepository: com.mycar.app.features.talleres.domain.TalleresRepository? = null,
    onNotificaciones: (() -> Unit)? = null,
    onPerfil: (() -> Unit)? = null,
    abrirEnTalleres: Boolean = false,
    onAbrirEnTalleresConsumido: () -> Unit = {},
    avatarBytes: ByteArray? = null,
    iniciales: String? = null,
    tiposCatalogo: List<Pair<String, String>> = emptyList(),
    onFormularioTallerAbierto: (Boolean) -> Unit = {},
    kmEncima: Boolean = false,
    exportarRepository: com.mycar.app.features.historial.export.ExportarHistorialRepository? = null,
    fotosRepository: com.mycar.app.features.fotos.domain.FotoPersonalizadaRepository? = null,
    onVerPlanes: (() -> Unit)? = null
) {
    var detalleId by rememberSaveable { mutableStateOf<Long?>(null) }
    var correccionLecturaId by rememberSaveable { mutableStateOf<Long?>(null) }
    var exportandoId by rememberSaveable { mutableStateOf<Long?>(null) }
    BackHandler(enabled = !kmEncima, onBack = {
        when {
            exportandoId != null -> exportandoId = null
            correccionLecturaId != null -> correccionLecturaId = null
            detalleId != null -> detalleId = null
            else -> onVolver()
        }
    })
    if (repository == null || claveCuenta.isNullOrBlank()) {
        HistorialMantenimientoScreen(
            EstadoHistorial(), onVolver, {}, {}, {}, {}, modifier,
            registroDisponible = false, onIniciarSesion = onIniciarSesion,
            onNotificaciones = onNotificaciones, onPerfil = onPerfil,
            abrirEnTalleres = abrirEnTalleres,
            onAbrirEnTalleresConsumido = onAbrirEnTalleresConsumido,
            avatarBytes = avatarBytes,
            iniciales = iniciales,
            tiposCatalogo = tiposCatalogo,
            onFormularioTallerAbierto = onFormularioTallerAbierto
        )
        return
    }
    val fuenteKm = remember(kilometrajeRepository) {
        kilometrajeRepository?.let { repo ->
            com.mycar.app.features.historial.domain.FuenteLecturasKilometraje { id ->
                repo.listarLecturas(id).map {
                    com.mycar.app.features.historial.domain.LecturaKilometrajeHistorial(
                        it.idLectura, it.valorKm, it.origen, it.fechaLecturaUtc,
                        it.kmAnteriorCorreccion, it.motivoCorreccion, it.fechaRectificacionUtc
                    )
                }
            }
        }
    }
    val factory = remember(repository, claveCuenta, idInicial, fuenteKm) {
        object : ViewModelProvider.Factory {
            @Suppress("UNCHECKED_CAST")
            override fun <T : ViewModel> create(modelClass: Class<T>): T {
                require(modelClass.isAssignableFrom(HistorialViewModel::class.java))
                return HistorialViewModel(repository, idInicial, fuenteKm) as T
            }
        }
    }
    val vm: HistorialViewModel = viewModel(key = "rf18:$claveCuenta", factory = factory)
    val estado by vm.estado.collectAsStateWithLifecycle()
    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner, vm) {
        val observer = LifecycleEventObserver { _, evento ->
            if (evento == Lifecycle.Event.ON_RESUME && detalleId == null && correccionLecturaId == null) {
                vm.recargar()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(estado.seleccionado?.id, estado.fase) {
        if (estado.fase == com.mycar.app.features.historial.domain.FaseHistorial.LISTO)
            estado.seleccionado?.id?.let(onSeleccionConfirmada)
    }
    val idVehiculoDetalle = estado.seleccionado?.id
    val idCorreccion = correccionLecturaId
    val idExport = exportandoId
    LaunchedEffect(idExport) {
        onFormularioTallerAbierto(idExport != null)
    }
    when {
        idExport != null && exportarRepository != null -> {
            com.mycar.app.features.historial.export.ExportarHistorialRoute(
                idVehiculo = idExport,
                repository = exportarRepository,
                onVolver = { exportandoId = null },
                onVerPlanes = {
                    exportandoId = null
                    onVerPlanes?.invoke()
                },
                onIniciarSesion = { onIniciarSesion?.invoke() },
                fotosRepository = fotosRepository,
                modifier = modifier
            )
        }
        idCorreccion != null && idVehiculoDetalle != null && kilometrajeRepository != null -> {
            com.mycar.app.features.vehiculos.ui.CorregirKilometrajeRoute(
                clave = claveCuenta,
                idVehiculo = idVehiculoDetalle,
                idLectura = idCorreccion,
                repository = kilometrajeRepository,
                onVolver = { correccionLecturaId = null },
                onIniciarSesion = { onIniciarSesion?.invoke() },
                onVerHistorial = {
                    correccionLecturaId = null
                    vm.recargarKilometraje()
                },
                onVolverVehiculo = {
                    correccionLecturaId = null
                    onVolver()
                },
                modifier = modifier
            )
        }
        detalleId != null && idVehiculoDetalle != null -> {
            DetalleMantenimientoRoute(
                repository = repository,
                idVehiculo = idVehiculoDetalle,
                idMantenimiento = detalleId!!,
                onVolver = {
                    detalleId = null
                    vm.recargar()
                },
                modifier = modifier,
                talleresRepository = talleresRepository
            )
        }
        else -> {
            HistorialMantenimientoScreen(
                estado, onVolver, vm::seleccionar, vm::reintentar, vm::recargar,
                onRegistrar, modifier, registroDisponible, onIniciarSesion,
                onVerDetalle = { detalleId = it },
                onOrdenar = vm::ordenar,
                onFiltrarTipo = vm::filtrarTipo,
                onRecargarKm = vm::recargarKilometraje,
                onActualizarKm = onActualizarKm,
                onCorregirKm = { idLectura ->
                    if (kilometrajeRepository != null) correccionLecturaId = idLectura
                },
                vehiculoActivo = estado.seleccionado?.activo == true,
                talleresRepository = talleresRepository,
                onNotificaciones = onNotificaciones,
                onPerfil = onPerfil,
                abrirEnTalleres = abrirEnTalleres,
                onAbrirEnTalleresConsumido = onAbrirEnTalleresConsumido,
                avatarBytes = avatarBytes,
                iniciales = iniciales,
                tiposCatalogo = tiposCatalogo,
                onFormularioTallerAbierto = onFormularioTallerAbierto,
                onExportar = if (exportarRepository != null) {
                    {
                        estado.seleccionado?.id?.let { exportandoId = it }
                    }
                } else null
            )
        }
    }
}
