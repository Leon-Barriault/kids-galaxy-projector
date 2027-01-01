package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.JoinRequestDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.TabletDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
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
    private var now = 1_000L

    private val kid = TabletDto(tabletId = "t1", role = "kid", name = "Kid tablet 1", status = "linked", serial = "01")
    private val newKid = kid.copy(tabletId = "t2", name = "Kid tablet 2", serial = "02")

    @Before
    fun setUp() {
        Dispatchers.setMain(dispatcher)
        api = FakeManagerApi()
        viewModel = TabletsViewModel(api, now = { now })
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
    fun `the list stays while the room does not answer`() =
        runTest(dispatcher) {
            assertNull(viewModel.uiState.value.tablets)
            api.tablets = listOf(kid)
            viewModel.look()
            assertEquals(listOf(kid), viewModel.uiState.value.tablets)

            api.throwOnTablets = true
            viewModel.look()
            assertEquals(listOf(kid), viewModel.uiState.value.tablets)
        }

    @Test
    fun `a new tablet closes its code and is named`() =
        runTest(dispatcher) {
            api.tablets = listOf(kid)
            viewModel.look()
            viewModel.mint("kid")
            advanceUntilIdle()
            viewModel.look()
            assertNotNull(viewModel.uiState.value.minted)

            api.tablets = listOf(kid, newKid)
            viewModel.look()
            assertNull(viewModel.uiState.value.minted)
            assertEquals(TabletNews.Linked("Kid tablet 2"), viewModel.uiState.value.news)

            viewModel.clearNews()
            assertNull(viewModel.uiState.value.news)
        }

    @Test
    fun `the time runs out when the code stops working`() =
        runTest(dispatcher) {
            viewModel.mint("kid")
            advanceUntilIdle()

            now += 40
            assertEquals(300, viewModel.secondsLeft())
            now += 299_900
            assertEquals(1, viewModel.secondsLeft())
            now += 60
            assertEquals(0, viewModel.secondsLeft())
        }

    @Test
    fun `a tablet that is linked again waits for itself and not for another one`() =
        runTest(dispatcher) {
            val removed = kid.copy(status = "removed")
            api.tablets = listOf(removed)
            viewModel.look()
            viewModel.relink("t1", "kid")
            advanceUntilIdle()

            api.tablets = listOf(removed, newKid)
            viewModel.look()
            assertNotNull(viewModel.uiState.value.minted)

            api.tablets = listOf(kid.copy(serial = "03"), newKid)
            viewModel.look()
            assertNull(viewModel.uiState.value.minted)
            assertEquals(TabletNews.Linked("Kid tablet 1"), viewModel.uiState.value.news)
        }

    @Test
    fun `a code nobody looks at any more is cancelled in the room`() =
        runTest(dispatcher) {
            viewModel.mint("kid")
            advanceUntilIdle()

            viewModel.cancelCode()
            advanceUntilIdle()

            assertNull(viewModel.uiState.value.minted)
            assertEquals(listOf<String?>("kid"), api.cancelledRoles)
        }

    @Test
    fun `a code that arrives after the person went back is cancelled`() =
        runTest(dispatcher) {
            api.beforeMintAnswer = { viewModel.backToList() }
            viewModel.mint("kid")
            advanceUntilIdle()
            assertNull(viewModel.uiState.value.minted)
            assertEquals(listOf<String?>("kid"), api.cancelledRoles)

            api.mintFailure = MintFailure.Network
            viewModel.mint("kid")
            advanceUntilIdle()
            assertNull(viewModel.uiState.value.mintError)
        }

    @Test
    fun `another kind of tablet needs another code`() =
        runTest(dispatcher) {
            viewModel.sharing.open()
            viewModel.mint("kid")
            advanceUntilIdle()

            viewModel.addTabletFor("manager")
            advanceUntilIdle()
            assertEquals("manager", viewModel.sharing.state.value.role)
            assertNull(viewModel.uiState.value.minted)
            assertEquals(listOf<String?>("kid"), api.cancelledRoles)
        }

    @Test
    fun `a new tablet closes the link to its app`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.sharing.open()
            viewModel.sharing.shareApp()
            viewModel.mint("kid")
            advanceUntilIdle()

            api.tablets = listOf(newKid)
            viewModel.look()
            advanceUntilIdle()
            assertNull(viewModel.sharing.state.value.role)
            assertEquals(listOf("kid"), api.stoppedRoles)
        }

    private val newTablet = JoinRequestDto(id = "q1", number = "482913")

    @Test
    fun `an allowed tablet is asked about once and then named`() =
        runTest(dispatcher) {
            api.tablets = listOf(kid)
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.look()
            viewModel.watchForTablets()
            assertEquals("nobody adds a tablet", emptyList<String>(), api.watchedRoles)

            viewModel.addTablet()
            advanceUntilIdle()
            assertEquals(listOf(newTablet), viewModel.uiState.value.asking)
            viewModel.allow("q1")
            viewModel.allow("q1")
            advanceUntilIdle()
            assertEquals(listOf("q1"), api.allowed)
            assertTrue(viewModel.uiState.value.wasAllowed)
            assertEquals(emptyList<JoinRequestDto>(), viewModel.uiState.value.asking)

            viewModel.look()
            assertNull(viewModel.uiState.value.news)
            api.tablets = listOf(kid, newKid)
            viewModel.look()
            assertEquals(TabletNews.Linked("Kid tablet 2"), viewModel.uiState.value.news)
            assertNull(viewModel.sharing.state.value.role)
            assertFalse(viewModel.uiState.value.wasAllowed)
        }

    @Test
    fun `an answer that was on its way does not bring back a refused tablet`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            advanceUntilIdle()
            api.beforeWatchAnswer = {
                api.beforeWatchAnswer = {}
                viewModel.refuse("q1")
                advanceUntilIdle()
            }
            viewModel.watchForTablets()
            assertEquals(listOf("q1"), api.refused)
            assertEquals(emptyList<JoinRequestDto>(), viewModel.uiState.value.asking)
            assertFalse(viewModel.uiState.value.wasAllowed)
        }

    @Test
    fun `a slow yes is still said`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            advanceUntilIdle()
            api.beforeDecideAnswer = { viewModel.watchForTablets() }
            viewModel.allow("q1")
            advanceUntilIdle()
            assertTrue(viewModel.uiState.value.wasAllowed)
        }

    @Test
    fun `a second tap does not let the next tablet in`() =
        runTest(dispatcher) {
            val next = JoinRequestDto(id = "q2", number = "102030")
            api.asking = mapOf("kid" to listOf(newTablet, next))
            viewModel.addTablet()
            advanceUntilIdle()
            viewModel.allow("q1")
            runCurrent()
            assertEquals(listOf(next), viewModel.uiState.value.asking)
            viewModel.allow("q2")
            advanceUntilIdle()
            assertEquals(listOf("q1"), api.allowed)
            assertFalse(viewModel.uiState.value.isDeciding)
        }

    @Test
    fun `a question that somebody else has answered goes away`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            advanceUntilIdle()
            api.isOlder = true
            viewModel.allow("q1")
            advanceUntilIdle()
            assertEquals(emptyList<JoinRequestDto>(), viewModel.uiState.value.asking)
            assertFalse(viewModel.uiState.value.wasAllowed)
            assertNull(viewModel.uiState.value.joinTrouble)
        }

    @Test
    fun `an allowed tablet takes the code away, because the room has cancelled it`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            viewModel.mint("kid")
            advanceUntilIdle()
            assertNotNull(viewModel.uiState.value.minted)
            viewModel.allow("q1")
            advanceUntilIdle()
            assertNull(viewModel.uiState.value.minted)
        }

    @Test
    fun `a tablet of the other kind does not end the wait`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.addTablet()
            advanceUntilIdle()
            api.tablets = listOf(newKid.copy(role = "manager", name = "Manager tablet 2"))
            viewModel.look()
            assertNull(viewModel.uiState.value.news)
            assertEquals("kid", viewModel.sharing.state.value.role)
        }

    @Test
    fun `each kind of tablet has its own questions`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            advanceUntilIdle()
            viewModel.addTabletFor("manager")
            assertEquals(emptyList<JoinRequestDto>(), viewModel.uiState.value.asking)
            advanceUntilIdle()
            assertEquals(listOf("kid", "manager"), api.watchedRoles)

            viewModel.backToList()
            viewModel.watchForTablets()
            assertEquals("the door closes", listOf("kid", "manager"), api.watchedRoles)
        }

    @Test
    fun `a yes that the room refuses leaves the question, with the reason`() =
        runTest(dispatcher) {
            api.asking = mapOf("kid" to listOf(newTablet))
            viewModel.addTablet()
            advanceUntilIdle()
            api.refusal = "This tablet does not wait any more."
            viewModel.allow("q1")
            advanceUntilIdle()
            val state = viewModel.uiState.value
            assertEquals(StepTrouble(AddStep.LINK, "This tablet does not wait any more."), state.joinTrouble)
            assertEquals(listOf(newTablet), state.asking)
            assertFalse(state.isDeciding)
        }

    @Test
    fun `a tablet that could not be removed is said and stays`() =
        runTest(dispatcher) {
            api.tablets = listOf(kid)
            viewModel.look()
            api.removeTabletCode = 500
            viewModel.remove(kid)
            advanceUntilIdle()
            assertEquals(TabletNews.RemoveFailed, viewModel.uiState.value.news)
            assertEquals(listOf(kid), viewModel.uiState.value.tablets)

            viewModel.clearNews()
            api.removeTabletCode = 200
            viewModel.remove(kid)
            advanceUntilIdle()
            assertNull(viewModel.uiState.value.news)
            assertEquals(listOf(kid.copy(status = "removed")), viewModel.uiState.value.tablets)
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
