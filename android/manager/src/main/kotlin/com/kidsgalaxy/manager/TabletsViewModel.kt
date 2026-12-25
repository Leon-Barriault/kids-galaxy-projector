package com.kidsgalaxy.manager

import androidx.lifecycle.ViewModel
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

class TabletsViewModel(
    private val api: ManagerApi,
) : ViewModel() {
    private val _uiState = MutableStateFlow(TabletsUiState())
    val uiState: StateFlow<TabletsUiState> = _uiState.asStateFlow()

    fun mint(role: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(minting = true, lastRole = role, mintError = null) }
            try {
                val response = api.mintEnrollToken(MintTokenDto(role))
                if (response.isSuccessful) {
                    val body = response.body()
                    if (body == null || body.qrPngBase64.isBlank()) {
                        _uiState.update {
                            it.copy(minted = null, mintError = QrMintError.Server(response.code()), minting = false)
                        }
                    } else {
                        _uiState.update { it.copy(minted = body, mintError = null, minting = false) }
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            minted = null,
                            mintError = errorFrom(response.code(), response.errorBody()?.string()),
                            minting = false,
                        )
                    }
                }
            } catch (_: IOException) {
                _uiState.update {
                    it.copy(minted = null, mintError = QrMintError.Network, minting = false)
                }
            }
        }
    }

    fun relink(
        tabletId: String,
        role: String,
    ) {
        viewModelScope.launch {
            _uiState.update { it.copy(minting = true, lastRole = role, mintError = null) }
            try {
                val response = api.relinkTablet(tabletId)
                if (response.isSuccessful) {
                    val body = response.body()
                    if (body == null || body.qrPngBase64.isBlank()) {
                        _uiState.update {
                            it.copy(minted = null, mintError = QrMintError.Server(response.code()), minting = false)
                        }
                    } else {
                        _uiState.update { it.copy(minted = body, mintError = null, minting = false) }
                    }
                } else {
                    _uiState.update {
                        it.copy(
                            minted = null,
                            mintError = errorFrom(response.code(), response.errorBody()?.string()),
                            minting = false,
                        )
                    }
                }
            } catch (_: IOException) {
                _uiState.update {
                    it.copy(minted = null, mintError = QrMintError.Network, minting = false)
                }
            }
        }
    }

    fun retry() {
        val role = _uiState.value.lastRole ?: return
        mint(role)
    }

    fun clearMinted() {
        _uiState.update { it.copy(minted = null, mintError = null) }
    }

    fun clearError() {
        _uiState.update { it.copy(mintError = null) }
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
    }
}
