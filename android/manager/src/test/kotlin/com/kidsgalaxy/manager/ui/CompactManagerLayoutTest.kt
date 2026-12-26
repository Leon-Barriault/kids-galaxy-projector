package com.kidsgalaxy.manager.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.ui.test.DeviceConfigurationOverride
import androidx.compose.ui.test.ForcedSize
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.manager.FakeManagerApi
import com.kidsgalaxy.manager.FakePlanetExports
import com.kidsgalaxy.manager.ManagerViewModel
import okhttp3.OkHttpClient
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
class CompactManagerLayoutTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val galaxy = GalaxyTarget.create("Room Galaxy With A Long Name", "http://10.0.2.2:8000/")

    @Test
    fun `english compact manager screens keep primary actions visible`() {
        renderManager(360.dp, 640.dp, UiLanguage.ENGLISH)
        composeRule.onNodeWithText("Kids Galaxy Manager").assertIsDisplayed()
        composeRule.onNodeWithText("Planets").assertIsDisplayed()
        composeRule.onNodeWithText("System").assertIsDisplayed()
        composeRule.onNodeWithText("Before you leave").assertIsDisplayed()
        composeRule.onNodeWithText("System").performClick()
        composeRule.onNodeWithText("System controls").assertIsDisplayed()
        composeRule.onNodeWithText("Classic").assertIsDisplayed()
        composeRule.onNodeWithText("Like the drawing").assertIsDisplayed()
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `french compact manager screens keep primary actions visible`() {
        renderManager(360.dp, 640.dp, UiLanguage.FRENCH)
        composeRule.onNodeWithText("Gestionnaire Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithText("Planètes").assertIsDisplayed()
        composeRule.onNodeWithText("Système").assertIsDisplayed()
        composeRule.onNodeWithText("Avant de partir").assertIsDisplayed()
        composeRule.onNodeWithText("Système").performClick()
        composeRule.onNodeWithText("Contrôles du système").assertIsDisplayed()
        composeRule.onNodeWithText("Classique").assertIsDisplayed()
        composeRule.onNodeWithText("Comme le dessin").assertIsDisplayed()
    }

    @Test
    fun `tablet manager layout still shows planets and galaxy controls`() {
        renderManager(800.dp, 1280.dp, UiLanguage.ENGLISH)
        composeRule.onNodeWithText("Kids Galaxy Manager").assertIsDisplayed()
        composeRule.onNodeWithText("Tablets").assertIsDisplayed()
        composeRule.onNodeWithText("System").performClick()
        composeRule.onNodeWithText("System controls").assertIsDisplayed()
        composeRule.onNodeWithText("Health").performClick()
        composeRule.onNodeWithText("Room health").assertIsDisplayed()
        composeRule.onNodeWithContentDescription("Check again").assertIsDisplayed()
    }

    @Test
    fun `the manager chooses how long the newest planet is named`() {
        var chosen = -1
        renderManager(
            800.dp,
            1280.dp,
            UiLanguage.ENGLISH,
            isLoading = false,
            onNewestNameSecondsChange = { chosen = it },
        )
        composeRule.onNodeWithText("System").performClick()
        val settings = composeRule.onNode(hasScrollToNodeAction())
        settings.performScrollToNode(hasText("Name of the newest planet"))

        settings.performScrollToNode(hasText("1 min"))
        composeRule.onNodeWithText("1 min").performClick()
        assertEquals(60, chosen)
        settings.performScrollToNode(hasText("Always"))
        composeRule.onNodeWithText("Always").performClick()
        assertEquals(0, chosen)
    }

    private fun renderManager(
        width: androidx.compose.ui.unit.Dp,
        height: androidx.compose.ui.unit.Dp,
        language: UiLanguage,
        isLoading: Boolean = true,
        onNewestNameSecondsChange: (Int) -> Unit = {},
    ) {
        val viewModel = ManagerViewModel(FakeManagerApi(), FakePlanetExports())
        val state = viewModel.uiState.value.copy(isBehaviorLoading = isLoading)
        composeRule.setContent {
            DeviceConfigurationOverride(
                DeviceConfigurationOverride.ForcedSize(DpSize(width, height)),
            ) {
                MaterialTheme(colorScheme = darkColorScheme()) {
                    ManagerTabbedScreen(
                        state = state,
                        galaxy = galaxy,
                        language = language,
                        httpClient = OkHttpClient(),
                        viewModel = viewModel,
                        onToggleLanguage = {},
                        onProjectorLanguageChange = {},
                        onConfigureGalaxy = {},
                        onRefresh = {},
                        onDelete = {},
                        onClearAll = {},
                        onClearNames = {},
                        onClearError = {},
                        onRegionChange = {},
                        onAsteroidBeltChange = {},
                        onCometsChange = {},
                        onCometFrequencyChange = {},
                        onFlybyAsteroidsChange = {},
                        onFlybyFrequencyChange = {},
                        onBehaviorModeChange = {},
                        onManualThemeChange = {},
                        onThemeEnabledChange = { _, _ -> },
                        onAmbientEffectsChange = {},
                        onPlanetRenderingChange = {},
                        onCalmModeChange = {},
                        onCleanWallChange = {},
                        onPlanetVisitsChange = {},
                        onNewestNameSecondsChange = onNewestNameSecondsChange,
                        onRefreshRoomHealth = {},
                    )
                }
            }
        }
        composeRule.waitForIdle()
    }
}
