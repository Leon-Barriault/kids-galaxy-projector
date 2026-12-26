package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExportHttpException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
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

    private val planet =
        PlanetDto(
            id = "p1",
            name = "Nova",
            url = "/uploads/p1.png",
        )

    @Before
    fun setUp() {
        Dispatchers.setMain(dispatcher)
        api = FakeManagerApi().apply { planets = listOf(planet) }
        exports = FakePlanetExports()
        viewModel = ManagerViewModel(api, exports)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `loads planets and behavior on start`() =
        runTest(dispatcher) {
            advanceUntilIdle()

            val state = viewModel.uiState.value
            assertEquals(listOf(planet), state.planets)
            assertEquals(false, state.isLoading)
            assertEquals(ManagerStatus.Stored(1), state.status)
            assertEquals(false, state.isBehaviorLoading)
            assertEquals(true, state.behaviorSettings.calmMode)
        }

    @Test
    fun `refresh reports HTTP and network failures`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            api.listCode = 503
            viewModel.refresh()
            advanceUntilIdle()
            assertEquals(ManagerError.LoadFailed(503), viewModel.uiState.value.error)

            viewModel.clearError()
            api.throwOnList = true
            viewModel.refresh()
            advanceUntilIdle()
            assertEquals(ManagerError.Network, viewModel.uiState.value.error)
        }

    @Test
    fun `delete removes the planet on success and keeps it on failure`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.deletePlanet("p1")
            advanceUntilIdle()
            assertTrue(
                viewModel.uiState.value.planets
                    .isEmpty(),
            )
            assertEquals(ManagerStatus.Removed("Nova"), viewModel.uiState.value.status)

            api.planets = listOf(planet)
            api.deleteCode = 409
            viewModel.refresh()
            advanceUntilIdle()
            viewModel.deletePlanet("p1")
            advanceUntilIdle()
            assertEquals(listOf(planet), viewModel.uiState.value.planets)
            assertEquals(ManagerError.DeleteFailed(409), viewModel.uiState.value.error)
        }

    @Test
    fun `clear all and clear names update gallery state`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.clearAll()
            advanceUntilIdle()
            assertTrue(
                viewModel.uiState.value.planets
                    .isEmpty(),
            )
            assertEquals(ManagerStatus.Cleared(1), viewModel.uiState.value.status)

            api.planets = listOf(planet)
            viewModel.refresh()
            advanceUntilIdle()
            viewModel.clearPlanetNames()
            advanceUntilIdle()
            assertEquals(
                "",
                viewModel.uiState.value.planets
                    .single()
                    .name,
            )
            assertEquals(ManagerStatus.NamesCleared, viewModel.uiState.value.status)
        }

    @Test
    fun `projector language updates through the behavior API`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.setProjectorLanguage("fr")
            advanceUntilIdle()
            assertEquals("fr", viewModel.uiState.value.projectorLanguage)
            assertEquals(
                ManagerStatus.ProjectorLanguageChanged("fr"),
                viewModel.uiState.value.status,
            )
        }

    @Test
    fun `calm mode and clean wall update through the behavior API`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.setCalmMode(true)
            advanceUntilIdle()
            assertEquals(true, viewModel.uiState.value.behaviorSettings.calmMode)

            viewModel.setCleanWall(true)
            advanceUntilIdle()
            assertEquals(true, viewModel.uiState.value.behaviorSettings.cleanWall)
        }

    @Test
    fun `planet visits start on and can be turned off`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            assertEquals(true, viewModel.uiState.value.behaviorSettings.planetVisits)

            viewModel.setPlanetVisits(false)
            advanceUntilIdle()
            assertEquals(false, viewModel.uiState.value.behaviorSettings.planetVisits)
        }

    @Test
    fun `the newest planet is named for half a minute unless the manager chooses`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            assertEquals(30, viewModel.uiState.value.behaviorSettings.newestNameSeconds)

            viewModel.setNewestNameSeconds(0)
            advanceUntilIdle()
            assertEquals(0, viewModel.uiState.value.behaviorSettings.newestNameSeconds)
        }

    @Test
    fun `room health loads the latest snapshot`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            assertEquals(true, viewModel.uiState.value.roomHealthReachable)
            assertEquals(
                true,
                viewModel.uiState.value.roomHealth
                    ?.wallConnected,
            )
            assertEquals(
                1,
                viewModel.uiState.value.roomHealth
                    ?.kidTablets,
            )
        }

    @Test
    fun `print keeps PDF bytes in the ViewModel until the job is consumed`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.requestPrint(planet)
            advanceUntilIdle()

            assertEquals("p1", exports.lastPrintId)
            assertEquals(PrintJob("p1", "Nova"), viewModel.uiState.value.printJob)
            assertArrayEquals(FakeManagerApi.pdfBytes(), viewModel.pendingPrintPdf())

            viewModel.markPrintLaunched()
            assertNull(viewModel.uiState.value.printJob)
            assertNull(viewModel.pendingPrintPdf())
        }

    @Test
    fun `print HTTP failure becomes an export error`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            exports.printError = PlanetExportHttpException(401, "Print")
            viewModel.requestPrint(planet)
            advanceUntilIdle()

            assertEquals(ExportError.Server(401), viewModel.uiState.value.exportError)
            assertNull(viewModel.pendingPrintPdf())
        }

    @Test
    fun `STL keeps bytes across a pending save request`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            viewModel.requestStl(planet)
            advanceUntilIdle()

            assertEquals("p1", exports.lastStlId)
            assertEquals(StlSaveRequest("p1", "Nova"), viewModel.uiState.value.stlSave)
            assertArrayEquals(FakeManagerApi.stlBytes(), viewModel.pendingStl())

            viewModel.acknowledgeStlSaveLaunch()
            assertNull(viewModel.uiState.value.stlSave)
            assertArrayEquals(FakeManagerApi.stlBytes(), viewModel.pendingStl())

            viewModel.finishStlSave()
            assertNull(viewModel.pendingStl())
        }

    @Test
    fun `STL network failure is reported without leaving bytes behind`() =
        runTest(dispatcher) {
            advanceUntilIdle()
            exports.stlError = IOException("offline")
            viewModel.requestStl(planet)
            advanceUntilIdle()

            assertEquals(ExportError.Network, viewModel.uiState.value.exportError)
            assertNull(viewModel.pendingStl())
            assertTrue(
                viewModel.uiState.value.preparingStlIds
                    .isEmpty(),
            )
        }
}
