package com.kidsgalaxy.manager

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.MintTokenDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.io.IOException

sealed interface QrMintError {
    data object Network : QrMintError

    data class Server(
        val statusCode: Int,
    ) : QrMintError

    data object CertificatesUnavailable : QrMintError

    data object CertificateExpired : QrMintError
}

data class TabletsUiState(
    val minted: MintedTokenDto? = null,
    val mintError: QrMintError? = null,
    val lastRole: String? = null,
    val minting: Boolean = false,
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
) : ViewModel() {
    private val _uiState = MutableStateFlow(TabletsUiState())
    val uiState: StateFlow<TabletsUiState> = _uiState.asStateFlow()
    private var lastAction: LastQrAction? = null

    fun mint(role: String) {
        if (_uiState.value.minting) {
            return
        }
        lastAction = LastQrAction.Mint(role)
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

    fun clearMinted() {
        _uiState.update { it.copy(minted = null, mintError = null) }
    }

    fun clearError() {
        _uiState.update { it.copy(mintError = null) }
    }

    private suspend fun applyMintResult(
        role: String,
        request: suspend () -> retrofit2.Response<MintedTokenDto>,
    ) {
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
                        it.copy(minted = body, lastRole = role, mintError = null, minting = false)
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

        fun factory(api: ManagerApi): ViewModelProvider.Factory =
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T {
                    require(modelClass.isAssignableFrom(TabletsViewModel::class.java)) {
                        "Unsupported ViewModel: ${modelClass.name}"
                    }
                    return TabletsViewModel(api) as T
                }
            }
    }
}
