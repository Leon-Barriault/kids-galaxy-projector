package com.kidsgalaxy.manager

import android.content.Context
import android.os.SystemClock
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.JoinRequestDto
import com.kidsgalaxy.manager.data.JoinWatchDto
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.MintTokenDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.TabletDto
import com.kidsgalaxy.manager.data.answerOrNull
import com.kidsgalaxy.manager.data.responseOrNull
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import okhttp3.ResponseBody
import retrofit2.Response
import java.io.IOException

sealed interface QrMintError {
    data object Network : QrMintError

    data class Server(
        val statusCode: Int,
    ) : QrMintError

    data object CertificatesUnavailable : QrMintError

    data object CertificateExpired : QrMintError
}

/** What has just happened to a tablet of the room. */
sealed interface TabletNews {
    data class Linked(
        val name: String,
    ) : TabletNews

    data object RemoveFailed : TabletNews

    data object ClearFailed : TabletNews
}

data class TabletsUiState(
    /** Null until the room has answered. */
    val tablets: List<TabletDto>? = null,
    val minted: MintedTokenDto? = null,
    /** When the code stops working, by the clock of this tablet. */
    val expiresAt: Long = 0,
    val mintError: QrMintError? = null,
    val lastRole: String? = null,
    val minting: Boolean = false,
    val news: TabletNews? = null,
    /** New tablets find this room by themselves. An older room needs the code. */
    val hearsTablets: Boolean = false,
    /** The new tablets that wait for a yes or a no. */
    val asking: List<JoinRequestDto> = emptyList(),
    val isDeciding: Boolean = false,
    val wasAllowed: Boolean = false,
    val joinTrouble: StepTrouble? = null,
)

private sealed interface LastQrAction {
    data class Mint(
        val role: String,
    ) : LastQrAction

    data class Relink(
        val tabletId: String,
        val role: String,
    ) : LastQrAction
}

class TabletsViewModel(
    private val api: ManagerApi,
    private val now: () -> Long = SystemClock::elapsedRealtime,
) : ViewModel() {
    private val _uiState = MutableStateFlow(TabletsUiState())
    val uiState: StateFlow<TabletsUiState> = _uiState.asStateFlow()

    /** The Wi-Fi and the app for a new tablet. */
    val sharing = Sharing(api, viewModelScope, now)
    private var lastAction: LastQrAction? = null

    /** Somebody waits for the code that was asked for last. */
    private var isCodeWanted = false

    /** The certificates that were in the room before somebody began to link a tablet. */
    private var serialsBefore: Set<String> = emptySet()

    /** An answer that was on its way must not bring back a tablet that got its yes or no. */
    private val decided = mutableSetOf<String>()

    /** Look at the tablets of the room once. What is known stays when the room does not answer. */
    suspend fun look() {
        sharing.look()
        val tablets = answerOrNull { api.tablets() }?.tablets ?: return
        val isWaiting = _uiState.value.minted != null || sharing.state.value.role != null
        val arrived = if (isWaiting) tablets.firstOrNull(::isTheNewOne) else null
        _uiState.update { it.copy(tablets = tablets) }
        if (arrived != null) {
            forgetQuestions()
            _uiState.update { it.copy(minted = null, news = TabletNews.Linked(arrived.name)) }
            sharing.close()
        }
    }

    /**
     * While this tablet asks, a new tablet of this kind may ask to join. The room closes the door
     * after 15 seconds of silence, so nothing slow may stand before this.
     */
    suspend fun watchForTablets() {
        val role = sharing.state.value.role ?: return
        val response = responseOrNull { api.watchForTablets(JoinWatchDto(role)) } ?: return
        if (role != sharing.state.value.role) return
        if (response.code() == NOT_THERE) _uiState.update { it.copy(hearsTablets = false) }
        if (!response.isSuccessful) return
        val asking =
            response
                .body()
                ?.requests
                .orEmpty()
                .filter { it.id !in decided }
        _uiState.update {
            it.copy(
                hearsTablets = true,
                asking = asking,
                wasAllowed = it.wasAllowed && asking.isEmpty(),
                joinTrouble = it.joinTrouble.takeIf { asking.isNotEmpty() },
            )
        }
    }

    fun allow(id: String) = decide(id, isAllowed = true) { api.allowTablet(id) }

    fun refuse(id: String) = decide(id, isAllowed = false) { api.refuseTablet(id) }

    private fun decide(
        id: String,
        isAllowed: Boolean,
        request: suspend () -> Response<ResponseBody>,
    ) {
        if (_uiState.value.isDeciding) return
        val role = sharing.state.value.role
        _uiState.update { it.copy(isDeciding = true, joinTrouble = null) }
        viewModelScope.launch {
            val response = responseOrNull(request)
            // Unless the person went back before the room answered.
            if (role == sharing.state.value.role) show(response, id, isAllowed)
            // The next question comes to the same place. A second tap must not answer it.
            delay(PAUSE_AFTER_ANSWER_MILLIS)
            _uiState.update { it.copy(isDeciding = false) }
        }
    }

    private fun show(
        response: Response<ResponseBody>?,
        id: String,
        isAllowed: Boolean,
    ) {
        // Not there any more: somebody else decided first, or the tablet has given up.
        val isDone = response?.isSuccessful == true
        if (isDone || response?.code() == NOT_THERE) {
            decided += id
            val wasAllowed = isAllowed && isDone
            _uiState.update { state ->
                state.copy(
                    asking = state.asking.filter { it.id != id },
                    wasAllowed = wasAllowed,
                    // The room cancels the codes of this kind when it lets a tablet in.
                    minted = state.minted.takeUnless { wasAllowed },
                )
            }
        } else {
            _uiState.update { it.copy(joinTrouble = StepTrouble(AddStep.LINK, response?.let(::sentenceOf))) }
        }
    }

    private fun forgetQuestions() {
        _uiState.update { it.copy(asking = emptyList(), wasAllowed = false, joinTrouble = null) }
    }

    private fun isTheNewOne(tablet: TabletDto): Boolean {
        val action = lastAction
        // Somebody else may add the other kind at the same time.
        val role = sharing.state.value.role
        return tablet.status == "linked" &&
            (role == null || tablet.role == role) &&
            tablet.serial !in serialsBefore &&
            (action !is LastQrAction.Relink || action.tabletId == tablet.tabletId)
    }

    fun remove(tablet: TabletDto) {
        viewModelScope.launch {
            if (answerOrNull { api.removeTablet(tablet.tabletId) } == null) {
                _uiState.update { it.copy(news = TabletNews.RemoveFailed) }
            }
            look()
        }
    }

    /** The removed tablets leave the list. The room still refuses them. */
    fun clearRemoved() {
        viewModelScope.launch {
            if (answerOrNull { api.forgetRemovedTablets() } == null) {
                _uiState.update { it.copy(news = TabletNews.ClearFailed) }
            }
            look()
        }
    }

    /** How long the code still works. The last second counts until it is over. */
    fun secondsLeft(): Int = ((_uiState.value.expiresAt - now() + 999) / 1_000).coerceAtLeast(0).toInt()

    /** Another code for the same tablet: a new one, or the one that is linked again. */
    fun renewCode() = retry()

    /** Somebody has a new tablet in the hand. */
    fun addTablet() {
        lastAction = null
        rememberTablets()
        sharing.open()
        viewModelScope.launch { watchForTablets() }
    }

    /** Another kind of tablet gets another app and another code. */
    fun addTabletFor(role: String) {
        if (role == sharing.state.value.role) return
        cancelCode()
        sharing.choose(role)
        viewModelScope.launch { watchForTablets() }
    }

    fun backToList() {
        cancelCode()
        sharing.close()
    }

    /** A code nobody looks at any more must not link a tablet. */
    fun cancelCode() {
        isCodeWanted = false
        clearError()
        forgetQuestions()
        val role = _uiState.value.minted?.role ?: return
        _uiState.update { it.copy(minted = null) }
        viewModelScope.launch { answerOrNull { api.cancelEnrollTokens(role) } }
    }

    fun clearNews() {
        _uiState.update { it.copy(news = null) }
    }

    fun mint(role: String) {
        if (_uiState.value.minting) {
            return
        }
        lastAction = LastQrAction.Mint(role)
        isCodeWanted = true
        viewModelScope.launch {
            _uiState.update { it.copy(minting = true, lastRole = role, mintError = null) }
            applyMintResult(role) { api.mintEnrollToken(MintTokenDto(role)) }
        }
    }

    fun relink(
        tabletId: String,
        role: String,
    ) {
        if (_uiState.value.minting) {
            return
        }
        lastAction = LastQrAction.Relink(tabletId, role)
        isCodeWanted = true
        viewModelScope.launch {
            _uiState.update { it.copy(minting = true, lastRole = role, mintError = null) }
            applyMintResult(role) { api.relinkTablet(tabletId) }
        }
    }

    fun retry() {
        when (val action = lastAction) {
            is LastQrAction.Mint -> mint(action.role)
            is LastQrAction.Relink -> relink(action.tabletId, action.role)
            null -> {
                val role = _uiState.value.lastRole ?: return
                mint(role)
            }
        }
    }

    private fun clearError() {
        _uiState.update { it.copy(mintError = null) }
    }

    private fun rememberTablets() {
        serialsBefore =
            _uiState.value.tablets
                .orEmpty()
                .map { it.serial }
                .toSet()
    }

    private suspend fun applyMintResult(
        role: String,
        request: suspend () -> Response<MintedTokenDto>,
    ) {
        rememberTablets()
        try {
            val response = request()
            if (response.isSuccessful) {
                val body = response.body()
                if (body == null || body.qrPngBase64.isBlank()) {
                    _uiState.update {
                        it.copy(
                            minted = null,
                            lastRole = role,
                            mintError = QrMintError.Server(response.code()),
                            minting = false,
                        )
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            minted = body,
                            expiresAt = now() + body.ttlSeconds * 1_000L,
                            lastRole = role,
                            mintError = null,
                            minting = false,
                        )
                    }
                }
            } else {
                _uiState.update {
                    it.copy(
                        minted = null,
                        lastRole = role,
                        mintError = errorFrom(response.code(), response.errorBody()?.string()),
                        minting = false,
                    )
                }
            }
        } catch (_: IOException) {
            _uiState.update {
                it.copy(minted = null, lastRole = role, mintError = QrMintError.Network, minting = false)
            }
        } catch (_: Exception) {
            _uiState.update {
                it.copy(minted = null, lastRole = role, mintError = QrMintError.Server(0), minting = false)
            }
        }
        // The person went back before the room answered.
        if (!isCodeWanted) cancelCode()
    }

    private fun errorFrom(
        statusCode: Int,
        body: String?,
    ): QrMintError {
        val code =
            ERROR_CODE
                .find(body.orEmpty())
                ?.groupValues
                ?.get(1)
                .orEmpty()
        return when (code) {
            "room_certificate_expired" -> QrMintError.CertificateExpired
            "enrollment_certs_unavailable" -> QrMintError.CertificatesUnavailable
            else -> QrMintError.Server(statusCode)
        }
    }

    companion object {
        private const val NOT_THERE = 404
        private const val PAUSE_AFTER_ANSWER_MILLIS = 1_000L
        private val ERROR_CODE = Regex(""""code"\s*:\s*"([^"]+)"""")

        fun factory(
            context: Context,
            baseUrl: String,
        ): ViewModelProvider.Factory {
            val appContext = context.applicationContext
            return object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    require(modelClass.isAssignableFrom(TabletsViewModel::class.java)) {
                        "Unsupported ViewModel: ${modelClass.name}"
                    }
                    return TabletsViewModel(ApiFactory.create(appContext, baseUrl)) as T
                }
            }
        }
    }
}
