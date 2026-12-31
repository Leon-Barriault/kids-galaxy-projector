package com.kidsgalaxy.manager

import android.content.Context
import android.os.SystemClock
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.MintTokenDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.TabletDto
import com.kidsgalaxy.manager.data.answerOrNull
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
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

    /** The certificates that were in the room before the code was made. */
    private var serialsBefore: Set<String> = emptySet()

    /** Look at the tablets of the room once. What is known stays when the room does not answer. */
    suspend fun look() {
        sharing.look()
        val tablets = answerOrNull { api.tablets() }?.tablets ?: return
        val arrived = if (_uiState.value.minted == null) null else tablets.firstOrNull(::isTheNewOne)
        _uiState.update { it.copy(tablets = tablets) }
        if (arrived != null) {
            _uiState.update { it.copy(minted = null, news = TabletNews.Linked(arrived.name)) }
            sharing.close()
        }
    }

    private fun isTheNewOne(tablet: TabletDto): Boolean {
        val action = lastAction
        return tablet.status == "linked" &&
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

    /** Another kind of tablet gets another app and another code. */
    fun addTabletFor(role: String) {
        cancelCode()
        sharing.choose(role)
    }

    fun backToList() {
        cancelCode()
        sharing.close()
    }

    /** A code nobody looks at any more must not link a tablet. */
    fun cancelCode() {
        isCodeWanted = false
        clearError()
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

    private suspend fun applyMintResult(
        role: String,
        request: suspend () -> Response<MintedTokenDto>,
    ) {
        serialsBefore =
            _uiState.value.tablets
                .orEmpty()
                .map { it.serial }
                .toSet()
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
