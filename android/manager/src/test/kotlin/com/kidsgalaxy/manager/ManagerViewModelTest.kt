package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.BehaviorSettingsDto
import com.kidsgalaxy.manager.data.GalaxyThemes
import com.kidsgalaxy.manager.data.OneDaySkyDto
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExportHttpException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.IOException

@OptIn(ExperimentalCoroutinesApi::class)
class ManagerViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    private lateinit var api: FakeManagerApi
    private lateinit var exports: FakePlanetExports
    private lateinit var viewModel: ManagerViewModel

    private val planet = PlanetDto(id = "p1", name = "Nova", url = "/uploads/p1.png")
    private val olderPlanet = PlanetDto(id = "p0", name = "Lava", url = "/uploads/p0.png")

    private val state: ManagerUiState get() = viewModel.uiState.value

    @Before
    fun setUp() {
        Dispatchers.setMain(dispatcher)
        api = FakeManagerApi().apply { planets = listOf(planet) }
        exports = FakePlanetExports()
        viewModel = ManagerViewModel(api, exports, decodePhoto = { null }, now = { 0 })
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `nothing is shown as known before the first answer`() =
        runTest(dispatcher) {
            advanceUntilIdle()

            assertFalse(state.hasLooked)
            viewModel.setCleanWall(true)
            advanceUntilIdle()
            assertTrue(api.sentBehaviors.isEmpty())
        }

    @Test
    fun `a look brings the planets, the wall, the sky and the health of the room`() =
        runTest(dispatcher) {
            api.placesOnWall = 1
            api.planets = listOf(planet, olderPlanet)
            viewModel.look()

            assertTrue(state.hasLooked)
            assertEquals(listOf(planet), state.planetsOnWall)
            assertEquals(listOf(olderPlanet), state.olderPlanets)
            assertEquals("christmas", state.themeToday)
            assertEquals(true, state.behaviorSettings.calmMode)
            assertEquals(true, state.roomHealth?.wallConnected)
            assertEquals(1, state.roomHealth?.kidTablets)
            assertNull(state.lookError)
        }

    @Test
    fun `a room that does not answer is said without a question and what is known stays`() =
        runTest(dispatcher) {
            viewModel.look()

            api.throwOnList = true
            viewModel.look()
            assertEquals(ManagerError.Network, state.lookError)
            assertNull(state.error)
            assertEquals(listOf(planet), state.planets)

            api.throwOnList = false
            api.listCode = 503
            viewModel.look()
            assertEquals(ManagerError.LoadFailed(503), state.lookError)

            api.listCode = 200
            viewModel.look()
            assertNull(state.lookError)
        }

    @Test
    fun `a tablet that was removed knows it from the next look`() =
        runTest(dispatcher) {
            viewModel.look()
            assertFalse(state.isRefused)

            api.listCode = 503
            viewModel.look()
            assertFalse("the room has a problem, not this tablet", state.isRefused)

            api.listCode = 403
            viewModel.look()
            assertTrue(state.isRefused)
        }

    @Test
    fun `an answer from before a removal does not bring the planet back`() =
        runTest(dispatcher) {
            viewModel.look()
            val answer = CompletableDeferred<Unit>()
            api.beforeListAnswer = { answer.await() }
            val look = launch { viewModel.look() }
            runCurrent()

            viewModel.deletePlanet("p1")
            runCurrent()
            answer.complete(Unit)
            look.join()

            assertTrue(state.planets.isEmpty())
        }

    @Test
    fun `delete removes the planet on success and keeps it on failure`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.deletePlanet("p1")
            advanceUntilIdle()
            assertTrue(state.planets.isEmpty())
            assertEquals(ManagerStatus.Removed("Nova"), state.status)

            api.planets = listOf(planet)
            api.deleteCode = 409
            viewModel.look()
            viewModel.deletePlanet("p1")
            advanceUntilIdle()
            assertEquals(listOf(planet), state.planets)
            assertEquals(ManagerError.DeleteFailed(409), state.error)
        }

    @Test
    fun `clear all and clear names update the gallery`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.clearAll()
            advanceUntilIdle()
            assertTrue(state.planets.isEmpty())
            assertEquals(ManagerStatus.Cleared(1), state.status)

            api.planets = listOf(planet)
            viewModel.look()
            viewModel.clearPlanetNames()
            advanceUntilIdle()
            assertEquals("", state.planets.single().name)
            assertEquals(ManagerStatus.NamesCleared, state.status)

            viewModel.clearStatus()
            assertNull(state.status)
        }

    @Test
    fun `every setting of the wall reaches the room`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.setProjectorLanguage("fr")
            viewModel.setCalmMode(false)
            viewModel.setCleanWall(true)
            viewModel.setPlanetVisits(false)
            viewModel.setNewestNameSeconds(0)
            viewModel.setPlanetRendering("front-view")
            viewModel.setCometsEnabled(true)
            viewModel.setCometFrequency("rare")
            advanceUntilIdle()

            val sent = api.behavior
            assertEquals("fr", sent.projectorLanguage)
            assertFalse(sent.calmMode)
            assertTrue(sent.cleanWall)
            assertFalse(sent.planetVisits)
            assertEquals(0, sent.newestNameSeconds)
            assertEquals("front-view", sent.planetRendering)
            assertTrue(sent.cometsEnabled)
            assertEquals("rare", sent.cometFrequency)
            assertEquals(sent, state.behaviorSettings)
        }

    @Test
    fun `a press shows at once and presses during a request go out together`() =
        runTest(dispatcher) {
            viewModel.look()
            val answer = CompletableDeferred<Unit>()
            api.beforeBehaviorAnswer = { answer.await() }

            viewModel.setCleanWall(true)
            runCurrent()
            viewModel.setCalmMode(false)
            viewModel.setCometsEnabled(true)
            runCurrent()
            assertTrue(state.behaviorSettings.cleanWall)
            assertTrue(state.behaviorSettings.cometsEnabled)
            assertEquals(1, api.sentBehaviors.size)

            answer.complete(Unit)
            advanceUntilIdle()
            assertEquals(2, api.sentBehaviors.size)
            assertEquals(api.behavior, state.behaviorSettings)
            assertFalse(api.behavior.calmMode)
        }

    @Test
    fun `a look during a press does not turn the press back`() =
        runTest(dispatcher) {
            viewModel.look()
            val answer = CompletableDeferred<Unit>()
            api.beforeBehaviorAnswer = { answer.await() }

            viewModel.setCleanWall(true)
            runCurrent()
            viewModel.look()
            assertTrue(state.behaviorSettings.cleanWall)

            answer.complete(Unit)
            advanceUntilIdle()
            assertTrue(state.behaviorSettings.cleanWall)
        }

    @Test
    fun `a press the room refuses goes back`() =
        runTest(dispatcher) {
            viewModel.look()
            api.updateBehaviorCode = 500
            viewModel.setCleanWall(true)
            advanceUntilIdle()

            assertFalse(state.behaviorSettings.cleanWall)
            assertEquals(ManagerError.BehaviorUpdateFailed(500), state.error)
        }

    @Test
    fun `a day of the year can be skipped and comes back in its place`() =
        runTest(dispatcher) {
            viewModel.look()
            val everyDay = state.behaviorSettings.enabledThemes

            viewModel.setThemeEnabled("easter", false)
            advanceUntilIdle()
            assertEquals(everyDay - "easter", api.behavior.enabledThemes)

            viewModel.setThemeEnabled("easter", true)
            advanceUntilIdle()
            assertEquals(everyDay, api.behavior.enabledThemes)
        }

    @Test
    fun `the sky of today follows a theme that is chosen by hand`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.setBehaviorMode("manual")
            viewModel.setManualTheme("halloween")
            advanceUntilIdle()

            assertEquals("halloween", state.themeToday)
        }

    @Test
    fun `the sky for one day goes to the room and any other choice ends it`() =
        runTest(dispatcher) {
            viewModel.look()
            assertEquals("new-year", state.calendar?.next?.theme)
            viewModel.setSkyForToday("Birthday", "  Happy birthday, Léa!  ")
            advanceUntilIdle()
            assertEquals(OneDaySkyDto("birthday", "Happy birthday, Léa!"), api.behavior.todayOnly)
            assertEquals("birthday", state.themeToday)

            viewModel.setBehaviorMode("auto")
            advanceUntilIdle()
            assertNull(api.behavior.todayOnly)
            assertEquals("christmas", state.themeToday)
        }

    @Test
    fun `the words are short enough for the wall and an unknown sky is not sent`() =
        runTest(dispatcher) {
            viewModel.look()
            viewModel.setSkyForToday("mars", "")
            advanceUntilIdle()
            assertTrue(api.sentBehaviors.isEmpty())

            viewModel.setSkyForToday("birthday", "a".repeat(60))
            advanceUntilIdle()
            assertEquals("a".repeat(ManagerViewModel.MOST_WALL_LETTERS), api.behavior.todayOnly?.words)
        }

    @Test
    fun `a sky without a day cannot be turned off in the calendar`() =
        runTest(dispatcher) {
            viewModel.look()
            listOf("default", "birthday", "night-sky").forEach { viewModel.setThemeEnabled(it, false) }
            viewModel.setThemeEnabled("valentine", false)
            advanceUntilIdle()

            assertEquals(GalaxyThemes - "valentine", api.behavior.enabledThemes)
        }

    @Test
    fun `an older room has no dates`() =
        runTest(dispatcher) {
            api.isOlder = true
            viewModel.look()

            assertTrue(state.hasLooked)
            assertNull(state.calendar)
        }

    @Test
    fun `no sky for today is said to the room and not left out`() {
        // Left out would mean: this tablet does not know the sky for one day, so keep it.
        val sent = ApiFactory.json.toJsonTree(BehaviorSettingsDto()).asJsonObject

        assertTrue(sent.has("today_only"))
        assertTrue(sent.get("today_only").isJsonNull)
    }

    @Test
    fun `print keeps PDF bytes in the ViewModel until the job is consumed`() =
        runTest(dispatcher) {
            viewModel.requestPrint(planet)
            advanceUntilIdle()

            assertEquals("p1", exports.lastPrintId)
            assertEquals(PrintJob("p1", "Nova"), state.printJob)
            assertArrayEquals(FakeManagerApi.pdfBytes(), viewModel.pendingPrintPdf())

            viewModel.markPrintLaunched()
            assertNull(state.printJob)
            assertNull(viewModel.pendingPrintPdf())
        }

    @Test
    fun `print HTTP failure becomes an export error`() =
        runTest(dispatcher) {
            exports.printError = PlanetExportHttpException(401, "Print")
            viewModel.requestPrint(planet)
            advanceUntilIdle()

            assertEquals(ExportError.Server(401), state.exportError)
            assertNull(viewModel.pendingPrintPdf())
        }

    @Test
    fun `STL keeps bytes across a pending save request`() =
        runTest(dispatcher) {
            viewModel.requestStl(planet)
            advanceUntilIdle()

            assertEquals("p1", exports.lastStlId)
            assertEquals(StlSaveRequest("p1", "Nova"), state.stlSave)
            assertArrayEquals(FakeManagerApi.stlBytes(), viewModel.pendingStl())

            viewModel.acknowledgeStlSaveLaunch()
            assertNull(state.stlSave)
            assertArrayEquals(FakeManagerApi.stlBytes(), viewModel.pendingStl())

            viewModel.finishStlSave()
            assertNull(viewModel.pendingStl())
        }

    @Test
    fun `STL network failure is reported without leaving bytes behind`() =
        runTest(dispatcher) {
            exports.stlError = IOException("offline")
            viewModel.requestStl(planet)
            advanceUntilIdle()

            assertEquals(ExportError.Network, state.exportError)
            assertNull(viewModel.pendingStl())
            assertTrue(state.preparingStlIds.isEmpty())
        }
}
