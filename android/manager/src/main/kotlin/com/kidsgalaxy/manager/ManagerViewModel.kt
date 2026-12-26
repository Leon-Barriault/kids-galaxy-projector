package com.kidsgalaxy.manager

import android.content.Context
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.BehaviorSettingsDto
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExportClient
import com.kidsgalaxy.manager.data.PlanetExportHttpException
import com.kidsgalaxy.manager.data.PlanetExportPayloadException
import com.kidsgalaxy.manager.data.PlanetExports
import com.kidsgalaxy.manager.data.RoomHealthDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.io.IOException

sealed interface ManagerStatus {
    data class Stored(
        val count: Int,
    ) : ManagerStatus

    data class Removed(
        val name: String?,
    ) : ManagerStatus

    data class Cleared(
        val count: Int,
    ) : ManagerStatus

    data object NamesCleared : ManagerStatus

    data class ProjectorLanguageChanged(
        val language: String,
    ) : ManagerStatus
}

sealed interface ManagerError {
    data class LoadFailed(
        val code: Int,
    ) : ManagerError

    data class DeleteFailed(
        val code: Int,
    ) : ManagerError

    data class ClearFailed(
        val code: Int,
    ) : ManagerError

    data class NamesClearFailed(
        val code: Int,
    ) : ManagerError

    data class BehaviorLoadFailed(
        val code: Int,
    ) : ManagerError

    data class BehaviorUpdateFailed(
        val code: Int,
    ) : ManagerError

    data object Network : ManagerError

    data class RoomHealthFailed(
        val code: Int,
    ) : ManagerError
}

sealed interface ExportError {
    data class Server(
        val statusCode: Int,
    ) : ExportError

    data class InvalidPayload(
        val exportName: String,
    ) : ExportError

    data object Network : ExportError

    data class Diagnostic(
        val typeName: String,
    ) : ExportError

    data object PrintUnavailable : ExportError
}

sealed interface ExportNotice {
    data object StlPreparing : ExportNotice

    data class PrintFallbackSaving(
        val detail: String,
    ) : ExportNotice

    data class PrintStartFailed(
        val detail: String,
    ) : ExportNotice

    data object PrintFallbackSaved : ExportNotice
}

data class PrintJob(
    val planetId: String,
    val planetName: String,
)

data class PrintFallbackRequest(
    val planetId: String,
    val planetName: String,
    val detail: String,
)

data class StlSaveRequest(
    val planetId: String,
    val planetName: String,
)

data class ManagerUiState(
    val planets: List<PlanetDto> = emptyList(),
    val isLoading: Boolean = false,
    val deletingIds: Set<String> = emptySet(),
    val isClearing: Boolean = false,
    val isClearingNames: Boolean = false,
    val behaviorSettings: BehaviorSettingsDto = BehaviorSettingsDto(),
    val isBehaviorLoading: Boolean = true,
    val isUpdatingBehavior: Boolean = false,
    val error: ManagerError? = null,
    val status: ManagerStatus? = null,
    val preparingPrintId: String? = null,
    val preparingStlIds: Set<String> = emptySet(),
    val printJob: PrintJob? = null,
    val printFallback: PrintFallbackRequest? = null,
    val stlSave: StlSaveRequest? = null,
    val exportError: ExportError? = null,
    val exportNotice: ExportNotice? = null,
    val roomHealth: RoomHealthDto? = null,
    val isRoomHealthLoading: Boolean = false,
    val roomHealthReachable: Boolean = false,
) {
    val canClearAll: Boolean get() = planets.isNotEmpty() && !isClearing && !isLoading
    val projectorLanguage: String get() = behaviorSettings.projectorLanguage
    val isProjectorLanguageLoading: Boolean get() = isBehaviorLoading
    val isUpdatingProjectorLanguage: Boolean get() = isUpdatingBehavior
}

class ManagerViewModel(
    private val api: ManagerApi,
    private val exports: PlanetExports,
) : ViewModel() {
    private val _uiState = MutableStateFlow(ManagerUiState())
    val uiState: StateFlow<ManagerUiState> = _uiState.asStateFlow()

    private var pendingPrintPdf: ByteArray? = null
    private var pendingStl: ByteArray? = null
    private var lastPrintFallbackDetail: String? = null

    init {
        refresh()
        refreshBehavior()
        refreshRoomHealth()
    }

    fun refresh() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val response = api.listPlanets(limit = 30)
                if (response.isSuccessful) {
                    val planets = response.body()?.planets.orEmpty()
                    _uiState.update {
                        it.copy(
                            planets = planets,
                            isLoading = false,
                            status = ManagerStatus.Stored(planets.size),
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            error = ManagerError.LoadFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isLoading = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun refreshBehavior() {
        viewModelScope.launch {
            _uiState.update { it.copy(isBehaviorLoading = true) }
            try {
                val response = api.getBehavior()
                if (response.isSuccessful) {
                    val settings = response.body()?.settings
                    _uiState.update {
                        it.copy(
                            behaviorSettings = settings ?: it.behaviorSettings,
                            isBehaviorLoading = false,
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isBehaviorLoading = false,
                            error = ManagerError.BehaviorLoadFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isBehaviorLoading = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun setProjectorLanguage(language: String) {
        val normalized = language.lowercase()
        if (normalized !in setOf("en", "fr")) return
        updateBehavior(
            status = { ManagerStatus.ProjectorLanguageChanged(it.projectorLanguage) },
            transform = { it.copy(projectorLanguage = normalized) },
        )
    }

    fun setRegion(region: String) {
        val normalized = region.lowercase()
        if (normalized !in CANADIAN_REGIONS) return
        updateBehavior { it.copy(region = normalized) }
    }

    fun setAsteroidBeltEnabled(enabled: Boolean) {
        updateBehavior { it.copy(asteroidBeltEnabled = enabled) }
    }

    fun setCometsEnabled(enabled: Boolean) {
        updateBehavior { it.copy(cometsEnabled = enabled) }
    }

    fun setCometFrequency(frequency: String) {
        val normalized = frequency.lowercase()
        if (normalized !in EVENT_FREQUENCIES) return
        updateBehavior { it.copy(cometFrequency = normalized) }
    }

    fun setFlybyAsteroidsEnabled(enabled: Boolean) {
        updateBehavior { it.copy(flybyAsteroidsEnabled = enabled) }
    }

    fun setFlybyFrequency(frequency: String) {
        val normalized = frequency.lowercase()
        if (normalized !in EVENT_FREQUENCIES) return
        updateBehavior { it.copy(flybyFrequency = normalized) }
    }

    fun setBehaviorMode(mode: String) {
        val normalized = mode.lowercase()
        if (normalized !in setOf("auto", "manual")) return
        updateBehavior { it.copy(mode = normalized) }
    }

    fun setManualTheme(theme: String) {
        val normalized = theme.lowercase()
        if (normalized !in GALAXY_THEMES) return
        updateBehavior { it.copy(manualTheme = normalized) }
    }

    fun setThemeEnabled(
        theme: String,
        enabled: Boolean,
    ) {
        val normalized = theme.lowercase()
        if (normalized !in GALAXY_THEMES || normalized == "default" || normalized == "night-sky") return
        updateBehavior { current ->
            val themes = current.enabledThemes.toMutableSet()
            themes += "default"
            if (enabled) {
                themes += normalized
            } else {
                themes -= normalized
            }
            current.copy(enabledThemes = GALAXY_THEMES.filter { it in themes })
        }
    }

    fun setAmbientEffects(enabled: Boolean) {
        updateBehavior { it.copy(ambientEffects = enabled) }
    }

    fun setPlanetRendering(rendering: String) {
        val normalized = rendering.lowercase()
        if (normalized !in PLANET_RENDERINGS) return
        updateBehavior { it.copy(planetRendering = normalized) }
    }

    fun setCalmMode(enabled: Boolean) {
        updateBehavior { it.copy(calmMode = enabled) }
    }

    fun setCleanWall(enabled: Boolean) {
        updateBehavior { it.copy(cleanWall = enabled) }
    }

    fun setPlanetVisits(enabled: Boolean) {
        updateBehavior { it.copy(planetVisits = enabled) }
    }

    /** How long the wall names the newest planet. 0 is for as long as it is the newest. */
    fun setNewestNameSeconds(seconds: Int) {
        updateBehavior { it.copy(newestNameSeconds = seconds) }
    }

    fun refreshRoomHealth() {
        viewModelScope.launch {
            _uiState.update { it.copy(isRoomHealthLoading = true) }
            try {
                val response = api.roomHealth()
                if (response.isSuccessful) {
                    _uiState.update {
                        it.copy(
                            roomHealth = response.body(),
                            isRoomHealthLoading = false,
                            roomHealthReachable = true,
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isRoomHealthLoading = false,
                            roomHealthReachable = false,
                            error = ManagerError.RoomHealthFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isRoomHealthLoading = false,
                        roomHealthReachable = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    private fun updateBehavior(
        status: ((BehaviorSettingsDto) -> ManagerStatus?)? = null,
        transform: (BehaviorSettingsDto) -> BehaviorSettingsDto,
    ) {
        val currentState = _uiState.value
        if (currentState.isBehaviorLoading || currentState.isUpdatingBehavior) return
        val updated = transform(currentState.behaviorSettings)
        if (updated == currentState.behaviorSettings) return

        viewModelScope.launch {
            _uiState.update { it.copy(isUpdatingBehavior = true, error = null) }
            try {
                val response = api.updateBehavior(updated)
                if (response.isSuccessful) {
                    val settings = response.body()?.settings ?: updated
                    _uiState.update {
                        it.copy(
                            behaviorSettings = settings,
                            isUpdatingBehavior = false,
                            status = status?.invoke(settings) ?: it.status,
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isUpdatingBehavior = false,
                            error = ManagerError.BehaviorUpdateFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isUpdatingBehavior = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun deletePlanet(id: String) {
        if (id in _uiState.value.deletingIds) return
        viewModelScope.launch {
            _uiState.update { it.copy(deletingIds = it.deletingIds + id, error = null) }
            try {
                val response = api.deletePlanet(id)
                if (response.isSuccessful) {
                    val name = response.body()?.name
                    _uiState.update { state ->
                        state.copy(
                            planets = state.planets.filterNot { it.id == id },
                            deletingIds = state.deletingIds - id,
                            status = ManagerStatus.Removed(name),
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            deletingIds = it.deletingIds - id,
                            error = ManagerError.DeleteFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        deletingIds = it.deletingIds - id,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun clearAll() {
        if (_uiState.value.isClearing) return
        viewModelScope.launch {
            _uiState.update { it.copy(isClearing = true, error = null) }
            try {
                val response = api.clearPlanets()
                if (response.isSuccessful) {
                    val removed = response.body()?.removed ?: 0
                    _uiState.update {
                        it.copy(
                            planets = emptyList(),
                            deletingIds = emptySet(),
                            isClearing = false,
                            status = ManagerStatus.Cleared(removed),
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isClearing = false,
                            error = ManagerError.ClearFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isClearing = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun clearPlanetNames() {
        if (_uiState.value.isClearingNames) return
        viewModelScope.launch {
            _uiState.update { it.copy(isClearingNames = true, error = null) }
            try {
                val response = api.clearPlanetNames()
                if (response.isSuccessful) {
                    val listed = api.listPlanets(limit = 30)
                    val planets =
                        if (listed.isSuccessful) {
                            listed.body()?.planets.orEmpty()
                        } else {
                            _uiState.value.planets.map { planet -> planet.copy(name = "") }
                        }
                    _uiState.update {
                        it.copy(
                            planets = planets,
                            isClearingNames = false,
                            status = ManagerStatus.NamesCleared,
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            isClearingNames = false,
                            error = ManagerError.NamesClearFailed(response.code()),
                        )
                    }
                }
            } catch (_: Exception) {
                _uiState.update {
                    it.copy(
                        isClearingNames = false,
                        error = ManagerError.Network,
                    )
                }
            }
        }
    }

    fun clearError() {
        _uiState.update { it.copy(error = null) }
    }

    fun requestPrint(planet: PlanetDto) {
        if (_uiState.value.preparingPrintId != null) return
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    preparingPrintId = planet.id,
                    exportError = null,
                    exportNotice = null,
                )
            }
            try {
                pendingPrintPdf = exports.printPdf(planet.id)
                _uiState.update {
                    it.copy(
                        preparingPrintId = null,
                        printJob = PrintJob(planet.id, planet.name),
                    )
                }
            } catch (error: Exception) {
                pendingPrintPdf = null
                _uiState.update {
                    it.copy(
                        preparingPrintId = null,
                        printJob = null,
                        exportError = error.toExportError(),
                    )
                }
            }
        }
    }

    fun pendingPrintPdf(): ByteArray? = pendingPrintPdf

    fun markPrintLaunched() {
        pendingPrintPdf = null
        _uiState.update { it.copy(printJob = null, printFallback = null) }
    }

    fun requestPrintFallback(detail: String) {
        val job = _uiState.value.printJob ?: return
        if (pendingPrintPdf == null) return
        lastPrintFallbackDetail = detail
        _uiState.update {
            it.copy(
                printJob = null,
                printFallback = PrintFallbackRequest(job.planetId, job.planetName, detail),
                exportNotice = ExportNotice.PrintFallbackSaving(detail),
            )
        }
    }

    fun printFallbackDetail(): String? = lastPrintFallbackDetail

    fun acknowledgePrintFallbackLaunch() {
        _uiState.update { it.copy(printFallback = null, exportNotice = null) }
    }

    fun finishPrintFallback(
        saved: Boolean,
        cancelledDetail: String?,
    ) {
        pendingPrintPdf = null
        lastPrintFallbackDetail = null
        _uiState.update {
            it.copy(
                printFallback = null,
                exportNotice =
                    when {
                        saved -> ExportNotice.PrintFallbackSaved
                        cancelledDetail != null -> ExportNotice.PrintStartFailed(cancelledDetail)
                        else -> null
                    },
            )
        }
    }

    fun failPrintFallbackLaunch(detail: String) {
        pendingPrintPdf = null
        _uiState.update {
            it.copy(
                printJob = null,
                printFallback = null,
                exportNotice = ExportNotice.PrintStartFailed(detail),
            )
        }
    }

    fun requestStl(planet: PlanetDto) {
        if (_uiState.value.preparingStlIds.isNotEmpty() || pendingStl != null) return
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    preparingStlIds = it.preparingStlIds + planet.id,
                    exportError = null,
                    exportNotice = ExportNotice.StlPreparing,
                )
            }
            try {
                pendingStl = exports.stl(planet.id)
                _uiState.update {
                    it.copy(
                        preparingStlIds = it.preparingStlIds - planet.id,
                        stlSave = StlSaveRequest(planet.id, planet.name),
                    )
                }
            } catch (error: Exception) {
                pendingStl = null
                _uiState.update {
                    it.copy(
                        preparingStlIds = it.preparingStlIds - planet.id,
                        stlSave = null,
                        exportNotice = null,
                        exportError = error.toExportError(),
                    )
                }
            }
        }
    }

    fun pendingStl(): ByteArray? = pendingStl

    fun acknowledgeStlSaveLaunch() {
        _uiState.update { it.copy(stlSave = null, exportNotice = null) }
    }

    fun finishStlSave() {
        pendingStl = null
        _uiState.update { it.copy(stlSave = null) }
    }

    fun reportPrintUnavailable() {
        pendingPrintPdf = null
        _uiState.update {
            it.copy(
                printJob = null,
                printFallback = null,
                exportError = ExportError.PrintUnavailable,
            )
        }
    }

    fun reportExportWriteFailure(error: Exception) {
        pendingPrintPdf = null
        pendingStl = null
        lastPrintFallbackDetail = null
        _uiState.update {
            it.copy(
                printFallback = null,
                stlSave = null,
                exportError = error.toExportError(),
            )
        }
    }

    fun clearExportError() {
        _uiState.update { it.copy(exportError = null) }
    }

    fun clearExportNotice() {
        _uiState.update { it.copy(exportNotice = null) }
    }

    override fun onCleared() {
        pendingPrintPdf = null
        pendingStl = null
        super.onCleared()
    }

    companion object {
        private val EVENT_FREQUENCIES = setOf("rare", "normal", "frequent")
        private val PLANET_RENDERINGS = setOf("classic", "front-view")
        private val CANADIAN_REGIONS =
            setOf("ca-qc", "ca-on", "ca-ab", "ca-bc", "ca-sk", "ca-nb", "ca-other")
        private val GALAXY_THEMES =
            listOf(
                "default",
                "halloween",
                "easter",
                "christmas",
                "remembrance-day",
                "canada-day",
                "fete-nationale",
                "thanksgiving",
                "new-year",
                "family-day",
                "night-sky",
            )

        fun factory(
            context: Context,
            baseUrl: String = BuildConfig.SERVER_BASE_URL,
        ): ViewModelProvider.Factory {
            val appContext = context.applicationContext
            return object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    require(modelClass.isAssignableFrom(ManagerViewModel::class.java)) {
                        "Unsupported ViewModel: ${modelClass.name}"
                    }
                    return ManagerViewModel(
                        api = ApiFactory.create(appContext, baseUrl),
                        exports = PlanetExportClient(appContext, baseUrl),
                    ) as T
                }
            }
        }
    }
}

private fun Exception.toExportError(): ExportError =
    when (this) {
        is PlanetExportHttpException -> ExportError.Server(statusCode)
        is PlanetExportPayloadException -> ExportError.InvalidPayload(exportName)
        is IOException -> ExportError.Network
        else -> ExportError.Diagnostic(javaClass.simpleName)
    }
