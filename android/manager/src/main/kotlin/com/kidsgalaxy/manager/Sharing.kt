package com.kidsgalaxy.manager

import com.google.gson.Gson
import com.google.gson.JsonParseException
import com.kidsgalaxy.manager.data.AppLinkDto
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.RefusalDto
import com.kidsgalaxy.manager.data.SharedAppDto
import com.kidsgalaxy.manager.data.WifiCodeDto
import com.kidsgalaxy.manager.data.WifiDto
import com.kidsgalaxy.manager.data.answerOrNull
import com.kidsgalaxy.manager.data.responseOrNull
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import retrofit2.Response

/** What a new tablet needs, in this order. */
enum class AddStep { WIFI, APP, LINK }

/** A press in [step] did not work. [sentence] is what the room said, or null when it said nothing. */
data class StepTrouble(
    val step: AddStep,
    val sentence: String?,
)

data class SharingState(
    /** Who the new tablet is for: "kid" or "manager". Null while nobody adds a tablet. */
    val role: String? = null,
    /** The room has been asked once, so this tablet knows which steps it can show. */
    val hasLooked: Boolean = false,
    /** By role. Null in a room that cannot share its apps yet. */
    val apps: Map<String, SharedAppDto>? = null,
    val wifi: WifiCodeDto? = null,
    val isTypingWifi: Boolean = false,
    val link: AppLinkDto? = null,
    /** When the link closes, by the clock of this tablet. */
    val linkEndsAt: Long = 0,
    val wasClosed: Boolean = false,
    val isBusy: Boolean = false,
    val trouble: StepTrouble? = null,
) {
    val app: SharedAppDto? get() = role?.let { apps?.get(it) }
    val downloads: Int get() = app?.link?.downloads ?: 0

    /** An older room cannot share an app, but it links a tablet that has one. */
    val steps: List<AddStep> get() = if (app == null) listOf(AddStep.LINK) else AddStep.entries

    /** The first step that does not show its code yet. */
    val next: AddStep
        get() {
            val app = app
            return when {
                app == null -> AddStep.LINK
                wifi == null || isTypingWifi -> AddStep.WIFI
                app.problem == null && link == null -> AddStep.APP
                else -> AddStep.LINK
            }
        }
}

/** What a new tablet gets from the room: the Wi-Fi, and its app over a link that closes by itself. */
class Sharing(
    private val api: ManagerApi,
    private val scope: CoroutineScope,
    private val now: () -> Long,
) {
    private val _state = MutableStateFlow(SharingState())
    val state: StateFlow<SharingState> = _state.asStateFlow()

    /** Grows with every change made here. What the room said before it is not true any more. */
    private var changes = 0

    /** Somebody has a new tablet in the hand. */
    fun open() {
        _state.value = SharingState(role = "kid")
        scope.launch { look() }
    }

    fun choose(role: String) {
        if (role == _state.value.role) return
        dropLink()
        _state.update { it.copy(role = role, wasClosed = false, trouble = null) }
    }

    fun close() {
        dropLink()
        _state.value = SharingState()
    }

    /** Look at the room once, while somebody adds a tablet. */
    suspend fun look() {
        if (_state.value.role == null) return
        val before = changes
        val news = answerOrNull { api.sharedApps() }
        if (news == null) {
            _state.update { it.copy(hasLooked = true) }
            return
        }
        val known = _state.value.wifi
        val wifi =
            when (news.wifiName) {
                null -> null
                known?.name -> known
                else -> answerOrNull { api.wifiCode() }
            }
        if (before != changes) return
        _state.update { state ->
            val latest = state.copy(hasLooked = true, apps = news.apps, wifi = wifi)
            // Closed on the computer or on another tablet.
            val isGone = state.link != null && latest.app?.link == null
            if (isGone) latest.copy(link = null, wasClosed = true) else latest
        }
    }

    fun shareApp() {
        val role = _state.value.role ?: return
        press(AddStep.APP, { api.shareApp(role) }) { link ->
            if (role == _state.value.role) {
                _state.update {
                    it.copy(link = link, linkEndsAt = now() + link.ttlSeconds * 1_000L, wasClosed = false)
                }
            } else {
                answerOrNull { api.stopSharing(role) }
            }
        }
    }

    fun stopSharing() {
        dropLink()
        _state.update { it.copy(wasClosed = true) }
    }

    /** How long the link still works. The last second counts until it is over. */
    fun secondsLeft(): Int = ((_state.value.linkEndsAt - now() + 999) / 1_000).coerceAtLeast(0).toInt()

    /** The time is over. The room has closed the link by itself. */
    fun linkIsOver() {
        _state.update { it.copy(link = null, wasClosed = true) }
    }

    fun typeWifi() {
        _state.update { it.copy(isTypingWifi = true) }
    }

    fun rememberWifi(
        name: String,
        password: String,
    ) {
        press(AddStep.WIFI, { api.rememberWifi(WifiDto(name, password)) }) { wifi ->
            _state.update { it.copy(wifi = wifi, isTypingWifi = false) }
        }
    }

    /** Ask the room for something. When it does not give it, the step says why. */
    private fun <T : Any> press(
        step: AddStep,
        request: suspend () -> Response<T>,
        onAnswer: suspend (T) -> Unit,
    ) {
        if (_state.value.isBusy) return
        val role = _state.value.role
        _state.update { it.copy(isBusy = true, trouble = null) }
        scope.launch {
            val response = responseOrNull(request)
            val answer = response?.takeIf { it.isSuccessful }?.body()
            changes++
            _state.update { it.copy(isBusy = false) }
            if (answer != null) {
                onAnswer(answer)
            } else if (role == _state.value.role) {
                val trouble = StepTrouble(step, response?.let(::sentenceOf))
                _state.update { it.copy(trouble = trouble) }
            }
        }
    }

    /** A link nobody looks at any more must not give an app. */
    private fun dropLink() {
        val role = _state.value.role
        if (role == null || _state.value.link == null) return
        _state.update { it.copy(link = null) }
        scope.launch { answerOrNull { api.stopSharing(role) } }
    }
}

/** Why the room refused, in its own words. */
internal fun sentenceOf(refusal: Response<*>): String? =
    try {
        Gson().fromJson(refusal.errorBody()?.string(), RefusalDto::class.java)?.detail
    } catch (_: JsonParseException) {
        null
    }
