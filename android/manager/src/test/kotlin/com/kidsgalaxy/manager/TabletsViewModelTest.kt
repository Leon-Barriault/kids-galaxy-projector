package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.MintedTokenDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import retrofit2.Response
import java.io.File

@OptIn(ExperimentalCoroutinesApi::class)
class TabletsViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    private lateinit var api: FakeManagerApi
    private lateinit var viewModel: TabletsViewModel

    @Before
    fun setUp() {
        Dispatchers.setMain(dispatcher)
        api = FakeManagerApi()
        viewModel = TabletsViewModel(api)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `successful mint shows the QR payload`() =
        runTest(dispatcher) {
            viewModel.mint("kid")
            advanceUntilIdle()
            val state = viewModel.uiState.value
            assertEquals("kid", state.minted?.role)
            assertNull(state.mintError)
        }

    @Test
    fun `missing certificates surface a retryable unavailable error`() =
        runTest(dispatcher) {
            api.mintFailure =
                MintFailure.Http(
                    503,
                    """{"detail":"Enrollment certificates are not available.","code":"enrollment_certs_unavailable"}""",
                )
            viewModel.mint("kid")
            advanceUntilIdle()
            assertNull(viewModel.uiState.value.minted)
            assertEquals(QrMintError.CertificatesUnavailable, viewModel.uiState.value.mintError)

            api.mintFailure = null
            viewModel.retry()
            advanceUntilIdle()
            assertNotNull(viewModel.uiState.value.minted)
            assertNull(viewModel.uiState.value.mintError)
        }

    @Test
    fun `expired room certificate is distinguished from a generic server error`() =
        runTest(dispatcher) {
            api.mintFailure =
                MintFailure.Http(
                    503,
                    """{"detail":"The room certificate has expired.","code":"room_certificate_expired"}""",
                )
            viewModel.mint("manager")
            advanceUntilIdle()
            assertEquals(QrMintError.CertificateExpired, viewModel.uiState.value.mintError)
            assertEquals("manager", viewModel.uiState.value.lastRole)
        }

    @Test
    fun `HTTP 400 and 500 stay visible instead of a blank QR screen`() =
        runTest(dispatcher) {
            api.mintFailure = MintFailure.Http(400, """{"detail":"bad role"}""")
            viewModel.mint("kid")
            advanceUntilIdle()
            assertEquals(QrMintError.Server(400), viewModel.uiState.value.mintError)

            api.mintFailure = MintFailure.Http(500, "Internal Server Error")
            viewModel.mint("kid")
            advanceUntilIdle()
            assertEquals(QrMintError.Server(500), viewModel.uiState.value.mintError)
            assertNull(viewModel.uiState.value.minted)
        }

    @Test
    fun `network failure is retryable`() =
        runTest(dispatcher) {
            api.mintFailure = MintFailure.Network
            viewModel.mint("kid")
            advanceUntilIdle()
            assertEquals(QrMintError.Network, viewModel.uiState.value.mintError)

            api.mintFailure = null
            viewModel.retry()
            advanceUntilIdle()
            assertNotNull(viewModel.uiState.value.minted)
        }

    @Test
    fun `relink failure retry replays prepare_relink with the same tablet id and role`() =
        runTest(dispatcher) {
            api.relinkRole = "manager"
            api.mintFailure =
                MintFailure.Http(
                    503,
                    """{"detail":"Enrollment certificates are not available.","code":"enrollment_certs_unavailable"}""",
                )
            viewModel.relink("tablet-42", "manager")
            advanceUntilIdle()
            assertEquals(QrMintError.CertificatesUnavailable, viewModel.uiState.value.mintError)
            assertEquals("tablet-42", api.lastRelinkId)
            assertEquals(1, api.relinkCalls)
            assertEquals(0, api.mintCalls)

            api.mintFailure = null
            viewModel.retry()
            advanceUntilIdle()
            assertEquals("tablet-42", api.lastRelinkId)
            assertEquals(2, api.relinkCalls)
            assertEquals(0, api.mintCalls)
            assertEquals(
                "manager",
                viewModel.uiState.value.minted
                    ?.role,
            )
            assertNull(viewModel.uiState.value.mintError)
        }
}

class ManagerQrErrorStringsTest {
    @Test
    fun englishAndFrenchQrFailureCopyIncludesRetryAndExpiredCertificate() {
        val english = resourceText("values/strings.xml")
        val french = resourceText("values-fr/strings.xml")
        listOf(
            "qr_mint_failed",
            "qr_mint_retry",
            "qr_certs_unavailable",
            "qr_room_certificate_expired",
        ).forEach { key ->
            assertTrueMessage(english, key)
            assertTrueMessage(french, key)
        }
        assertTrue(english.contains("The room certificate has expired"))
        assertTrue(french.contains("certificat de la salle a expiré"))
        assertTrue(english.contains("Try again"))
        assertTrue(french.contains("Réessayer"))
    }

    private fun resourceText(relative: String): String {
        val candidates =
            listOf(
                File("src/main/res/$relative"),
                File("manager/src/main/res/$relative"),
                File("android/manager/src/main/res/$relative"),
            )
        val file = candidates.firstOrNull { it.isFile } ?: error("Missing $relative")
        return file.readText()
    }

    private fun assertTrueMessage(
        xml: String,
        key: String,
    ) {
        org.junit.Assert.assertTrue("Missing $key", xml.contains("name=\"$key\""))
    }
}

sealed interface MintFailure {
    data class Http(
        val code: Int,
        val body: String,
    ) : MintFailure

    data object Network : MintFailure
}

internal fun mintFailureResponse(failure: MintFailure.Http): Response<MintedTokenDto> =
    Response.error(
        failure.code,
        failure.body.toResponseBody("application/json".toMediaType()),
    )
