package com.kidsgalaxy.manager

import android.content.Context
import android.os.SystemClock
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.BehaviorSettingsDto
import com.kidsgalaxy.manager.data.BehaviorStateDto
import com.kidsgalaxy.manager.data.CalendarDto
import com.kidsgalaxy.manager.data.GalaxyThemes
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.OneDaySkyDto
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExportClient
import com.kidsgalaxy.manager.data.PlanetExportHttpException
import com.kidsgalaxy.manager.data.PlanetExportPayloadException
import com.kidsgalaxy.manager.data.PlanetExports
import com.kidsgalaxy.manager.data.PlanetListResponse
import com.kidsgalaxy.manager.data.RoomHealthDto
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import retrofit2.Response
import java.io.IOException

sealed interface ManagerStatus {
    data class Removed(
        val name: String?,
    ) : ManagerStatus

    data class Cleared(
        val count: Int,
    ) : ManagerStatus

    data object NamesCleared : ManagerStatus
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

    data class BehaviorUpdateFailed(
        val code: Int,
    ) : ManagerError

    data object Network : ManagerError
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
    /** Nothing is known about the room before the first answer. */
    val hasLooked: Boolean = false,
    /** Why the last look at the room failed. The tablet keeps looking. */
    val lookError: ManagerError? = null,
    val planets: List<PlanetDto> = emptyList(),
    val idsOnWall: Set<String> = emptySet(),
    val deletingIds: Set<String> = emptySet(),
    val isClearing: Boolean = false,
    val isClearingNames: Boolean = false,
    val behaviorSettings: BehaviorSettingsDto = BehaviorSettingsDto(),
    /** The sky on the wall now. With the calendar it is not the one of the settings. */
    val themeToday: String = "default",
    /** When each holiday comes. An older room does not know it. */
    val calendar: CalendarDto? = null,
    val roomHealth: RoomHealthDto? = null,
    val error: ManagerError? = null,
    val status: ManagerStatus? = null,
    val preparingPrintId: String? = null,
    val preparingStlIds: Set<String> = emptySet(),
    val printJob: PrintJob? = null,
    val printFallback: PrintFallbackRequest? = null,
    val stlSave: StlSaveRequest? = null,
    val exportError: ExportError? = null,
    val exportNotice: ExportNotice? = null,
) {
    val planetsOnWall: List<PlanetDto> get() = planets.filter { it.id in idsOnWall }

    /** The wall shows the newest planets. The computer keeps more of them. */
    val olderPlanets: List<PlanetDto> get() = planets.filter { it.id !in idsOnWall }

    /** The room does not know this tablet any more: it was removed, or its card is too old. */
    val isRefused: Boolean get() = lookError == ManagerError.LoadFailed(NOT_LINKED)
}

private const val NOT_LINKED = 403

class ManagerViewModel(
    private val api: ManagerApi,
    private val exports: PlanetExports,
    decodePhoto: suspend (ByteArray) -> PlanetPhoto? = ::decodePlanetPhoto,
    now: () -> Long = SystemClock::elapsedRealtime,
) : ViewModel() {
    private val _uiState = MutableStateFlow(ManagerUiState())
    val uiState: StateFlow<ManagerUiState> = _uiState.asStateFlow()

    private val planetPictures = PlanetPictures(api, decodePhoto, now)
    val pictures: StateFlow<Map<String, PlanetPhoto>> = planetPictures.all
    private var loadingPictures: Job? = null

    /** What this tablet has changed in the room, and what it is changing now. */
    private var changesMade = 0
    private var changesUnderWay = 0

    /** The last setting that was pressed and has not left yet. */
    private var wanted: BehaviorSettingsDto? = null
    private var isSending = false

    private var pendingPrintPdf: ByteArray? = null
    private var pendingStl: ByteArray? = null
    private var lastPrintFallbackDetail: String? = null

    /** Look at the room once. Nobody asked for it, so a failure does not ask for an answer either. */
    suspend fun look() {
        val before = changesMade
        try {
            val listed = api.listPlanets(limit = LISTED_PLANETS)
            val onWall = api.scene()
            val behavior = api.getBehavior()
            val health = api.roomHealth()
            val refused = listOf(listed, onWall, behavior, health).firstOrNull { !it.isSuccessful }
            if (refused != null) {
                _uiState.update { it.copy(lookError = ManagerError.LoadFailed(refused.code())) }
                return
            }
            _uiState.update { it.copy(lookError = null, roomHealth = health.body()) }
            // An answer from before a change, or during one, would turn it back for a moment.
            if (changesUnderWay == 0 && before == changesMade) {
                show(listed.body(), onWall.body(), behavior.body())
            }
            loadPictures()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            _uiState.update { it.copy(lookError = ManagerError.Network) }
        }
    }

    private fun show(
        listed: PlanetListResponse?,
        onWall: PlanetListResponse?,
        behavior: BehaviorStateDto?,
    ) {
        if (listed == null || onWall == null || behavior == null) return
        _uiState.update {
            it
                .copy(
                    hasLooked = true,
                    planets = listed.planets,
                    idsOnWall = onWall.planets.map { planet -> planet.id }.toSet(),
                ).with(behavior)
        }
    }

    private fun ManagerUiState.with(behavior: BehaviorStateDto): ManagerUiState =
        copy(
            behaviorSettings = behavior.settings,
            themeToday = behavior.effective?.theme ?: themeToday,
            calendar = behavior.calendar ?: calendar,
        )

    /** The first look at an old gallery takes a while. The looks go on meanwhile. */
    private fun loadPictures() {
        if (loadingPictures?.isActive == true) return
        loadingPictures = viewModelScope.launch { planetPictures.load(_uiState.value.planets) }
    }

    fun setProjectorLanguage(language: String) {
        val normalized = language.lowercase()
        if (normalized !in setOf("en", "fr")) return
        updateBehavior { it.copy(projectorLanguage = normalized) }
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

    /** The calendar or a sky chosen by hand. Either one ends the sky for today. */
    fun setBehaviorMode(mode: String) {
        val normalized = mode.lowercase()
        if (normalized !in setOf("auto", "manual")) return
        updateBehavior { it.copy(mode = normalized, todayOnly = null) }
    }

    fun setManualTheme(theme: String) {
        val normalized = theme.lowercase()
        if (normalized !in GalaxyThemes) return
        updateBehavior { it.copy(manualTheme = normalized) }
    }

    /** One sky until midnight, with a few [words] on the wall. */
    fun setSkyForToday(
        theme: String,
        words: String,
    ) {
        val normalized = theme.lowercase()
        if (normalized !in GalaxyThemes) return
        updateBehavior { it.copy(todayOnly = OneDaySkyDto(normalized, words.trim().take(MOST_WALL_LETTERS))) }
    }

    fun setThemeEnabled(
        theme: String,
        enabled: Boolean,
    ) {
        val normalized = theme.lowercase()
        if (normalized !in GalaxyThemes || normalized in WITHOUT_A_DAY) return
        updateBehavior { current ->
            val themes = current.enabledThemes.toMutableSet()
            themes += "default"
            if (enabled) {
                themes += normalized
            } else {
                themes -= normalized
            }
            current.copy(enabledThemes = GalaxyThemes.filter { it in themes })
        }
    }

    fun setAmbientEffects(enabled: Boolean) {
        updateBehavior { it.copy(ambientEffects = enabled) }
    }

    fun setPlanetRendering(rendering: String) {
        val normalized = rendering.lowercase()
        if (normalized !in PLANET_RENDERINGS) return
        updateBehavior { it.copy(planetRendering = normalized) }
        // The wall paints every planet the other way and photographs it again.
        planetPictures.askAgain()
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

    /** Show it at once, then send it. Several quick presses go out as one. */
    private fun updateBehavior(transform: (BehaviorSettingsDto) -> BehaviorSettingsDto) {
        val state = _uiState.value
        if (!state.hasLooked) return
        val updated = transform(state.behaviorSettings)
        if (updated == state.behaviorSettings) return
        _uiState.update { it.copy(behaviorSettings = updated) }
        wanted = updated
        if (isSending) return
        isSending = true
        changesUnderWay += 1
        viewModelScope.launch {
            sendBehavior(before = state.behaviorSettings)
            isSending = false
            changesUnderWay -= 1
            changesMade += 1
        }
    }

    private suspend fun sendBehavior(before: BehaviorSettingsDto) {
        var inTheRoom = BehaviorStateDto(before)
        var error: ManagerError? = null
        try {
            while (error == null) {
                val settings = wanted ?: break
                wanted = null
                val response = api.updateBehavior(settings)
                val answer = response.body()
                if (response.isSuccessful && answer != null) {
                    inTheRoom = answer
                } else {
                    error = ManagerError.BehaviorUpdateFailed(response.code())
                }
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            error = ManagerError.Network
        }
        wanted = null
        _uiState.update { it.with(inTheRoom).copy(error = error ?: it.error) }
    }

    fun deletePlanet(id: String) {
        if (id in _uiState.value.deletingIds) return
        viewModelScope.launch {
            _uiState.update { it.copy(deletingIds = it.deletingIds + id, error = null) }
            val error =
                remove(
                    request = { api.deletePlanet(id) },
                    refusal = { ManagerError.DeleteFailed(it) },
                ) { state, answer ->
                    state.copy(
                        planets = state.planets.filterNot { it.id == id },
                        status = ManagerStatus.Removed(answer?.name),
                    )
                }
            _uiState.update { it.copy(deletingIds = it.deletingIds - id, error = error ?: it.error) }
        }
    }

    fun clearAll() {
        if (_uiState.value.isClearing) return
        viewModelScope.launch {
            _uiState.update { it.copy(isClearing = true, error = null) }
            val error =
                remove(
                    request = { api.clearPlanets() },
                    refusal = { ManagerError.ClearFailed(it) },
                ) { state, answer ->
                    state.copy(planets = emptyList(), status = ManagerStatus.Cleared(answer?.removed ?: 0))
                }
            _uiState.update { it.copy(isClearing = false, error = error ?: it.error) }
        }
    }

    fun clearPlanetNames() {
        if (_uiState.value.isClearingNames) return
        viewModelScope.launch {
            _uiState.update { it.copy(isClearingNames = true, error = null) }
            val error =
                remove(
                    request = { api.clearPlanetNames() },
                    refusal = { ManagerError.NamesClearFailed(it) },
                ) { state, _ ->
                    state.copy(
                        planets = state.planets.map { it.copy(name = "") },
                        status = ManagerStatus.NamesCleared,
                    )
                }
            _uiState.update { it.copy(isClearingNames = false, error = error ?: it.error) }
        }
    }

    /** @return what went wrong, or null when [whenGone] was applied */
    private suspend fun <T> remove(
        request: suspend () -> Response<T>,
        refusal: (Int) -> ManagerError,
        whenGone: (ManagerUiState, T?) -> ManagerUiState,
    ): ManagerError? {
        changesUnderWay += 1
        return try {
            val response = request()
            if (response.isSuccessful) {
                _uiState.update { whenGone(it, response.body()) }
                null
            } else {
                refusal(response.code())
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            ManagerError.Network
        } finally {
            changesUnderWay -= 1
            changesMade += 1
        }
    }

    fun clearError() {
        _uiState.update { it.copy(error = null) }
    }

    /** The sentence about the last change has been shown long enough. */
    fun clearStatus() {
        _uiState.update { it.copy(status = null) }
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
        /** More of them would be too small to read from across the room. */
        const val MOST_WALL_LETTERS = 40
        private const val LISTED_PLANETS = 30
        private val EVENT_FREQUENCIES = setOf("rare", "normal", "frequent")
        private val PLANET_RENDERINGS = setOf("classic", "front-view")
        private val CANADIAN_REGIONS =
            setOf("ca-qc", "ca-on", "ca-ab", "ca-bc", "ca-sk", "ca-nb", "ca-other")
        private val WITHOUT_A_DAY = setOf("default", "birthday", "night-sky")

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
